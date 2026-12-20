#!/usr/bin/env python3
"""Checks English text for patterns that read as machine-written.

Usage:
    python3 check.py FILE [FILE ...]
    python3 check.py - <<'EOF'
    Text
    EOF

Findings are hints, not verdicts. Exit code 0 without findings, 1 with
findings, 2 on errors (for example when a word list is missing).

Python standard library only, Python 3.9 or later.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_WORDLIST = SKILL_DIR / "references" / "american.md"
DEFAULT_VOCABULARY = SKILL_DIR / "references" / "ai-vocabulary.md"
DEFAULT_ARTIFACTS = SKILL_DIR / "references" / "artifacts.md"

# Dash characters, written as escapes so this file contains none of them.
EN_DASH = "\u2013"
EM_DASH = "\u2014"
HORIZONTAL_BAR = "\u2015"
APOS = "['\u2019]"

VOCABULARY_MIN_ROWS = 3
VOCABULARY_WORDS_PER_BLOCK = 1000

RULES = {
    "em-dash": "em dash or a stand-in for one, use a comma, period, colon or parentheses",
    "en-dash": "en dash outside a number range, use \"to\", a hyphen or a minus sign",
    "range": "range with a hyphen, use an en dash between numbers or \"to\"",
    "contrast": "contrast figure, check whether it is needed (avoid piling them up)",
    "connector": "several paragraphs open with a connector word",
    "colon-reveal": "colon used as a reveal, better as a full sentence",
    "keyword-list": "keywords before a colon without a verb, better a sentence that ties them in",
    "filler": "filler phrase or chat leftover, usually removable",
    "transition-question": "rhetorical transition question, say it directly",
    "inline-header": "list with a bold lead-in and colon",
    "bullet-char": "pasted bullet character, use the list format of the target system",
    "bold": "a lot of bold, highlight only a few key terms",
    "quotes": "quotation marks inconsistent, use one style per text",
    "verb-evasive": "evasive verb, \"is\" or \"has\" often does the job",
    "verb-stiff": "stiff verb, use a plainer one",
    "british": "British spelling or word",
    "ai-vocabulary": "several words typical of machine-written text",
    "artifact": "leftover from another tool, remove it",
    "placeholder": "placeholder in the text",
    "emoji": "emoji at the start of a line",
    "divider": "decorative divider line",
    "title-case": "heading in title case, use sentence case",
}


class CheckError(Exception):
    """Error that makes checking impossible (exit code 2)."""


@dataclass
class Finding:
    file: str
    line: int
    rule: str
    excerpt: str
    hint: str


# ---------------------------------------------------------------------------
# Data sources
# ---------------------------------------------------------------------------

def read_table(path: Path, required: tuple[str, ...]) -> list[dict[str, str]]:
    """Reads the first Markdown table that has all required columns."""
    if not path.is_file():
        raise CheckError(f"File not found: {path}")
    header: list[str] | None = None
    rows: list[dict[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("|"):
            if header is not None and rows:
                break
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if header is None:
            if all(r in cells for r in required):
                header = cells
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(dict(zip(header, cells)))
    if header is None or not rows:
        columns = ", ".join(required)
        raise CheckError(f"No table with the columns {columns} in {path}")
    return rows


def form_pattern(form: str) -> re.Pattern[str]:
    core = re.escape(form).replace(r"\ ", r"\s+")
    return re.compile(r"(?<![\w-])" + core + r"(?![\w-])", re.IGNORECASE)


def split_forms(cell: str) -> list[str]:
    forms = []
    for form in cell.split("/"):
        form = form.strip().strip("`").strip()
        if form:
            forms.append(form)
    return forms


def load_wordlist(path: Path) -> list[tuple[re.Pattern[str], str, str]]:
    entries = []
    for row in read_table(path, ("Instead", "Better", "Check")):
        if row.get("Check", "").strip().lower() != "yes":
            continue
        better = row.get("Better", "").strip()
        for form in split_forms(row.get("Instead", "")):
            entries.append((form_pattern(form), form, better))
    if not entries:
        raise CheckError(f"Word list without rows marked \"yes\": {path}")
    return entries


def load_vocabulary(path: Path) -> list[tuple[int, re.Pattern[str], str]]:
    entries = []
    for index, row in enumerate(read_table(path, ("Word", "Plainer"))):
        plainer = row.get("Plainer", "").strip()
        for form in split_forms(row.get("Word", "")):
            entries.append((index, form_pattern(form), plainer))
    if not entries:
        raise CheckError(f"Vocabulary list without rows: {path}")
    return entries


def load_artifacts(path: Path) -> list[tuple[str, str]]:
    entries = []
    for row in read_table(path, ("Pattern", "Source")):
        pattern = row.get("Pattern", "").strip().strip("`")
        if pattern:
            entries.append((pattern, row.get("Source", "").strip()))
    if not entries:
        raise CheckError(f"Artifact list without rows: {path}")
    return entries


# ---------------------------------------------------------------------------
# Masking: regions that are not checked
# ---------------------------------------------------------------------------

RE_URL = re.compile(r"(?:https?://|www\.)\S+")
RE_FILE = re.compile(
    r"[\w./-]+\.(?:md|txt|py|js|ts|json|ya?ml|csv|pdf|docx?|xlsx?|pptx?|html?|png|jpe?g|svg|zip)\b",
    re.IGNORECASE,
)
RE_INLINE_CODE = re.compile(r"`[^`\n]*`")
RE_QUOTE_STRAIGHT = re.compile(r'(?<!\w)"[^"\n]{0,300}?"(?=[\s.,;:!?)\]]|$)')
RE_QUOTE_CURLY = re.compile("\u201c[^\u201c\u201d\n]{0,300}\u201d")
RE_QUOTE_GERMAN = re.compile("\u201e[^\u201c\u201e\n]{0,300}\u201c")
RE_BLOCKQUOTE = re.compile(r"^\s*(?:>\s?)+")


def blank(chars: list[str], start: int, end: int) -> None:
    for i in range(start, end):
        chars[i] = " "


def mask(line: str, quotes: bool, urls: bool = True) -> str:
    """Replaces regions that are not checked with spaces (positions stay).

    Blockquote markers at the start of the line are blanked as well, so lists
    inside blockquotes are treated like ordinary lists.
    """
    chars = list(line)
    block = RE_BLOCKQUOTE.match(line)
    if block:
        blank(chars, 0, block.end())
    for m in RE_INLINE_CODE.finditer(line):
        blank(chars, m.start(), m.end())
    if urls:
        for rx in (RE_URL, RE_FILE):
            for m in rx.finditer(line):
                blank(chars, m.start(), m.end())
    if quotes:
        # Quotes are searched only after inline code is gone, so quotation
        # marks inside code do not shift the pairing.
        visible = "".join(chars)
        if visible.count('"') % 2 == 0:
            for m in RE_QUOTE_STRAIGHT.finditer(visible):
                blank(chars, m.start(), m.end())
        for rx in (RE_QUOTE_CURLY, RE_QUOTE_GERMAN):
            for m in rx.finditer(visible):
                blank(chars, m.start(), m.end())
    return "".join(chars)


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------

MONTHS = (
    r"January|February|March|April|May|June|July|August|September|October|November|December"
    r"|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec"
)
DAYS = r"Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Mon|Tue|Tues|Wed|Thu|Thur|Thurs|Fri|Sat|Sun"
DAYPART = r"(?:a\.m\.|p\.m\.|(?:am|pm|AM|PM)\b)"
UNITS = (
    r"days?|weeks?|months?|years?|hours?|minutes?|seconds?|times|people|percent|miles?"
    r"|feet|foot|inches|pounds|dollars|items|pages|steps|members|users|students|points"
)

RE_RANGES = [
    # Years: 2020-2024, 1998-99. ISO dates and longer number chains excluded.
    re.compile(
        r"(?<![\d.\-/])(?:1[6-9]|20)\d{2}\s?-\s?(?:(?:1[6-9]|20)\d{2}|\d{2})(?![\d\-/]|\.\d)"
    ),
    # Times: 9-11 a.m., 9 AM-5 PM, 9:30-11:00 am
    re.compile(
        r"(?<![\d.:])(?:[01]?\d|2[0-3])(?::[0-5]\d)?\s?" + DAYPART + r"?\s?-\s?"
        r"(?:[01]?\d|2[0-3])(?::[0-5]\d)?\s?" + DAYPART
    ),
    # Pages: p. 12-18, pp. 12-18, pages 12-18
    re.compile(r"(?<!\w)(?:pp?\.|pages?)\s?\d+\s?-\s?\d+\b"),
    # Days of a month: March 3-5
    re.compile(r"\b(?:" + MONTHS + r")\.?\s\d{1,2}\s?-\s?\d{1,2}\b"),
    # Number to number before a unit or percent sign: 2-3 days, 10-15%
    re.compile(
        r"(?<![\d.,\-/$])\d+(?:\.\d+)?\s?-\s?\d+(?:\.\d+)?(?:\s?%|\s(?:" + UNITS + r")\b)"
    ),
    # Amounts: $10-$20, $10-20
    re.compile(r"\$\d[\d,]*(?:\.\d+)?\s?-\s?\$?\d"),
    # Weekdays and months: Monday-Friday, June-August
    re.compile(r"\b(?:" + DAYS + "|" + MONTHS + r")\s?-\s?(?:" + DAYS + "|" + MONTHS + r")\b"),
]
RE_EM_DASH = re.compile("[" + EM_DASH + HORIZONTAL_BAR + "]")
RE_DOUBLE_HYPHEN = re.compile(r"(?<=\w)--(?=\w)")
RE_FREE_HYPHEN = re.compile(r"(?<=[^\s|]) -{1,2} (?=[^\s|])")
RE_EN_DASH = re.compile(EN_DASH)
RE_EN_DASH_LEFT = re.compile(r"(?:\d|%|\d0s|(?<!\w)(?:a\.m\.|p\.m\.|am|pm|AM|PM))\s?$")
RE_EN_DASH_RIGHT = re.compile(r"^\s?[\d$]")

RE_CONTRAST = [
    re.compile(r"\bnot only\b[^.!?]{0,150}?\bbut\b", re.IGNORECASE),
    re.compile(r"\bnot just\b[^.!?]{0,150}?\bbut\b", re.IGNORECASE),
    re.compile(
        r"\b(?:it|this|that)(?:" + APOS + r"s| is| was)(?: not|n" + APOS + r"t)\b[^.!?;:]{1,80}?[,.;]\s*"
        r"(?:it|this|that)(?:" + APOS + r"s| is| was)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:is|was)(?: not|n" + APOS + r"t)\s+(?:just\s+|only\s+|really\s+)?about\b[^.!?]{1,80}?[,.;]\s*"
        r"(?:it|this|that)(?:" + APOS + r"s| is| was)\s+(?:really\s+)?about\b",
        re.IGNORECASE,
    ),
]

RE_CONNECTOR_START = re.compile(
    r"^\s*(?:[-*+]\s+)?(?:Moreover|Furthermore|Additionally|In addition|Ultimately|Consequently"
    r"|Notably|Importantly|Conversely|Nevertheless|Overall|In conclusion|Indeed|Thus|Hence"
    r"|Accordingly|On the other hand|At the same time)\s*,"
)

RE_COLON_REVEAL = re.compile(
    r"(?:^\s*(?:[-*+>]\s+)?|(?<=[.!?] ))"
    r"(?:The result|The catch|The kicker|The bottom line|The takeaway|The answer|The problem"
    r"|The truth|The reason|The upshot|The twist|The best part|The good news|The bad news"
    r"|Here(?:" + APOS + r"s| is) the (?:thing|deal)|The short version|Bottom line"
    r"|Translation|Spoiler)\s?:",
    re.IGNORECASE,
)

# Keyword list instead of a sentence: nouns joined by "or", or by commas and
# "and", in front of a colon, followed by a full clause. A comma alone is not
# enough, because it also stands between adjectives. English has no capitalized nouns, so
# a segment counts as verbless only when none of its words marks a verb or a
# clause (pronoun, auxiliary, "to" before a verb, a past form without an
# article). Segments that open with a preposition, a number word or an
# interjection, items with a capital letter (names) and gerund lists are left
# out, as are list items, headings, tables and bold labels.
RE_KEYWORD_SEGMENT = re.compile(r"(?:^\s*|(?<=[.!?] ))([^.!?:;\n]{3,160}?):\s+(\S[^\n]*)")
RE_KEYWORD_SPLIT = re.compile(r",\s*(?:(?:or|and)\s+)?|\s+or\s+")
RE_KEYWORD_WORD = re.compile(r"[A-Za-z'\u2019]+")
KEYWORD_CLAUSE_WORDS = set(
    "i you we they he she it me us them is are was were be been being am have has had do does did"
    " can could will would shall should may might must let please here there what how why when where"
    " who whom which whose if whether while because so but than that this these those not no yes"
    " hi hello hey dear thanks thank note".split()
)
KEYWORD_LEADS = set(
    "about above across after against along among around as at before behind below beside between"
    " beyond by during except for from in including inside into like near of off on onto out outside"
    " over per since such through throughout to toward under unlike until upon via with within without"
    " one two three four five six seven eight nine ten both either neither all most many several few".split()
)
KEYWORD_INTERJECTIONS = set(
    "okay ok alright so well now also first second third finally plus again today tomorrow yesterday"
    " then still instead otherwise anyway honestly frankly sorry oh yes no great good perfect sure".split()
)
KEYWORD_DETERMINERS = set(
    "a an the my your our their his her its this that these those any some every each one".split()
)


def keyword_lists(masked: str) -> list[tuple[int, int]]:
    s = masked.strip()
    if not s or s[0] in "#|-*+" or re.match(r"\d+[.)]\s", s) or "**" in s or "__" in s:
        return []
    found = []
    for m in RE_KEYWORD_SEGMENT.finditer(masked):
        before, after = m.group(1).strip(), m.group(2)
        if not re.search(r"\bor\b|,.*\band\b", before) or re.search(r"\d", before):
            continue
        items = [x.strip() for x in RE_KEYWORD_SPLIT.split(before) if x.strip()]
        if len(items) < 2 or any(x[0].isupper() for x in items[1:]):
            continue
        words = RE_KEYWORD_WORD.findall(before)
        if not 2 <= len(words) <= 14 or not words[0][0].isupper():
            continue
        low = [w.lower() for w in words]
        if any(w in KEYWORD_CLAUSE_WORDS or "'" in w or "\u2019" in w for w in low):
            continue
        if any(w.endswith("ed") and (i == 0 or low[i - 1] not in KEYWORD_DETERMINERS)
               for i, w in enumerate(low)):
            continue
        if any(a == "to" and b not in KEYWORD_DETERMINERS for a, b in zip(low, low[1:])):
            continue
        heads = [RE_KEYWORD_WORD.findall(x) for x in items]
        if any(h and h[0].lower() in KEYWORD_LEADS for h in heads):
            continue
        if all(h and h[0].lower().endswith("ing") for h in heads):
            continue
        if len(heads[0]) == 1 and heads[0][0].lower() in KEYWORD_INTERJECTIONS:
            continue
        if len(RE_KEYWORD_WORD.findall(after)) < 3:
            continue
        found.append((m.start(1), m.end(1) + 1))
    return found


RE_FILLER = re.compile(
    r"\b(?:it" + APOS + r"s worth noting|it is worth noting|worth mentioning"
    r"|it" + APOS + r"s important to (?:note|remember|understand)"
    r"|it is important to (?:note|remember|understand)"
    r"|in today" + APOS + r"s (?:fast-paced |rapidly changing |ever-changing |digital )?(?:world|landscape|age)"
    r"|let" + APOS + r"s dive in(?:to)?|let us dive in(?:to)?"
    r"|let(?:" + APOS + r"s| us) take a (?:closer )?look"
    r"|i hope this helps|i hope this (?:email|message|note) finds you well|great question"
    r"|here(?: is|" + APOS + r"s) (?:the|a|your) (?:revised|updated|rewritten|improved|polished)"
    r"|without further ado|as an ai)\b"
    r"|(?:^|(?<=\s))(?:certainly|absolutely|of course|sure|great)!",
    re.IGNORECASE,
)

RE_TRANSITION_QUESTION = re.compile(
    r"\b(?:So,? what does (?:this|that|it) mean(?: for [^?]{1,40})?|What does (?:this|that) mean(?: for [^?]{1,40})?"
    r"|(?:So )?why does (?:this|that|it) matter|Why is (?:this|that) important|(?:And )?the best part"
    r"|What(?:" + APOS + r"s| is) the catch|The catch|The result|Sound (?:complicated|familiar|too good to be true)"
    r"|How does it work|What(?:" + APOS + r"s| is) next|Now what)\?",
    re.IGNORECASE,
)

RE_INLINE_HEADER = re.compile(
    r"^\s*(?:[-*+\u2022]|\d+[.)])\s+(?:\*\*|__)[^*_\n]{1,60}?(?::(?:\*\*|__)|(?:\*\*|__)\s*:)"
)
RE_BULLET_CHAR = re.compile("^\\s*[\u2022\u25cf\u25aa\u25e6]\\s")
RE_BOLD = re.compile(r"\*\*[^*\n]+?\*\*|__[^_\n]+?__")

RE_VERB_EVASIVE = re.compile(
    r"\b(?:serves|served|stands|stood) as\b|\bboasts\b|\bboasting\b",
    re.IGNORECASE,
)
RE_VERB_STIFF = re.compile(
    r"\b(?:utilize|utilizes|utilized|utilizing|utilization|utilise|utilises|utilised|utilising"
    r"|commence|commences|commenced|commencing|penned|ascertain|ascertains|ascertained|ascertaining"
    r"|endeavor to|endeavors to|endeavored to)\b",
    re.IGNORECASE,
)

RE_PLACEHOLDER = re.compile(
    r"\[[^\]\n]*?(?:insert|placeholder|name|date|company|TBD|XXX|TODO)[^\]\n]*\](?!\()"
    r"|\bLorem ipsum\b|\bX{3,}\b",
    re.IGNORECASE,
)
RE_EMOJI = re.compile(
    "^\\s*(?:[-*+>]\\s+|#{1,6}\\s+)?[\U0001F300-\U0001FAFF\u2600-\u27bf\u2b50\u2705]"
)
RE_DIVIDER = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
RE_HEADING = re.compile(r"^\s*#{1,6}\s+(.+?)\s*#*\s*$")
RE_MARKER = re.compile(r"^\s*<!--\s*check:(off|on)\s*-->\s*$")
FUNCTION_WORDS = {
    "a", "an", "the", "and", "or", "but", "nor", "of", "in", "on", "at", "to", "for", "with",
    "by", "from", "as", "into", "onto", "over", "per", "via", "vs", "is", "are", "be", "if",
    "so", "up", "out", "off",
}
RE_WORD = re.compile(r"[A-Za-z0-9'\u2019-]+")
RE_SENTENCE_LEAD = re.compile(r"^\s*(?:(?:[-*+>]|\d+[.)]|#{1,6})\s*)*$")


def excerpt(line: str, start: int, end: int, margin: int = 30) -> str:
    a = max(0, start - margin)
    b = min(len(line), end + margin)
    text = line[a:b].strip()
    return ("\u2026" if a > 0 else "") + text + ("\u2026" if b < len(line) else "")


def at_sentence_start(line: str, pos: int) -> bool:
    before = line[:pos].rstrip().rstrip("\"'(\u201c\u2018[").rstrip()
    if RE_SENTENCE_LEAD.match(before):
        return True
    return before[-1] in ".!?:"


def is_proper_name(line: str, start: int, end: int) -> bool:
    """A listed British form that is capitalized is treated as part of a name.

    Mid-sentence, capitalization alone counts. At the start of a sentence,
    list item or heading, the next word must be capitalized as well.
    """
    if not line[start].isupper():
        return False
    if not at_sentence_start(line, start):
        return True
    following = re.match(r"\s+([A-Za-z]+)", line[end:])
    return bool(following and following.group(1)[0].isupper())


def en_dash_allowed(line: str, pos: int) -> bool:
    return bool(RE_EN_DASH_LEFT.search(line[:pos]) and RE_EN_DASH_RIGHT.match(line[pos + 1:]))


def heading_words(title: str) -> list[str]:
    return [w.strip("\"'.,:;!?()[]\u201c\u201d\u2018\u2019") for w in title.split()]


def capitalized_function_word(title: str) -> str | None:
    for part in title.split(":"):
        words = [w for w in heading_words(part) if w]
        for word in words[1:]:
            if word[:1].isupper() and word.lower() in FUNCTION_WORDS:
                return word
    return None


def all_content_words_capitalized(title: str) -> bool:
    words = [w for w in heading_words(title) if w]
    if len(words) < 3:
        return False
    content = []
    for word in words[1:]:
        if word.lower() in FUNCTION_WORDS or not word[:1].isalpha():
            continue
        if word.isupper() or any(c.isupper() for c in word[1:]):
            continue
        content.append(word)
    return bool(content) and all(w[0].isupper() for w in content)


def check_text(
    text: str,
    name: str,
    wordlist: list[tuple[re.Pattern[str], str, str]],
    vocabulary: list[tuple[int, re.Pattern[str], str]],
    artifacts: list[tuple[str, str]],
    ignored: set[str] | None = None,
) -> list[Finding]:
    ignored = ignored or set()
    findings: list[Finding] = []

    def report(nr: int, rule: str, raw: str, start: int, end: int, hint: str | None = None) -> None:
        if rule in ignored:
            return
        findings.append(Finding(name, nr, rule, excerpt(raw, start, end), hint or RULES[rule]))

    lines = text.splitlines()

    # Active lines: code blocks, check:off regions and front matter
    # delimiters are skipped. Markers count only as a comment line of their own.
    active: list[tuple[int, str] | None] = []
    in_code = False
    off_since: int | None = None
    front_matter = bool(lines) and lines[0].strip() == "---"
    for index, raw in enumerate(lines):
        nr = index + 1
        s = raw.strip()
        if front_matter:
            if index == 0:
                active.append(None)
                continue
            if s == "---":
                front_matter = False
                active.append(None)
                continue
        marker = None if in_code else RE_MARKER.match(raw)
        if marker:
            off_since = nr if marker.group(1) == "off" else None
            active.append(None)
            continue
        if s.startswith("```") or s.startswith("~~~"):
            in_code = not in_code
            active.append(None)
            continue
        if in_code or off_since is not None:
            active.append(None)
            continue
        active.append((nr, raw))
    if off_since is not None:
        raise CheckError(f"{name}: check:off in line {off_since} has no matching check:on")

    paragraph_starts: list[tuple[int, str, re.Match[str]]] = []
    new_paragraph = True
    straight: list[tuple[int, str, int]] = []
    curly: list[tuple[int, str, int]] = []
    german: list[tuple[int, str, int]] = []
    single: list[tuple[int, str, int, int]] = []
    bold_words = 0
    bold_spans = 0
    first_bold: tuple[int, str, int, int] | None = None
    total_words = 0
    vocabulary_hits: list[tuple[int, int, str, int, int, str]] = []
    title_case_headings: list[tuple[int, str]] = []

    for entry in active:
        if entry is None:
            new_paragraph = True
            continue
        nr, raw = entry
        # An empty line, also an empty blockquote line (">"), ends a paragraph.
        if not RE_BLOCKQUOTE.sub("", raw).strip():
            new_paragraph = True
            continue

        masked = mask(raw, quotes=True)
        masked_unquoted = mask(raw, quotes=False)
        is_heading = bool(RE_HEADING.match(raw))

        # Artifacts often sit in URLs, so URLs stay visible here.
        # Quoted mentions ("[cite: 1]" in a change list) do not count.
        masked_artifact = mask(raw, quotes=True, urls=False)
        for pattern, source in artifacts:
            pos = masked_artifact.find(pattern)
            if pos >= 0:
                report(nr, "artifact", raw, pos, pos + len(pattern), f"leftover from {source}: {pattern}")

        # Ranges first, so their hyphens do not count twice.
        taken: set[int] = set()
        for rx in RE_RANGES:
            for m in rx.finditer(masked):
                if taken.intersection(range(m.start(), m.end())):
                    continue
                report(nr, "range", raw, m.start(), m.end())
                taken.update(range(m.start(), m.end()))
        for m in RE_EM_DASH.finditer(masked):
            report(nr, "em-dash", raw, m.start(), m.end())
        for m in RE_DOUBLE_HYPHEN.finditer(masked):
            report(nr, "em-dash", raw, m.start(), m.end(), "double hyphen as a dash")
        for m in RE_FREE_HYPHEN.finditer(masked):
            if m.start() not in taken and m.start() + 1 not in taken:
                report(nr, "em-dash", raw, m.start(), m.end(), "free-standing hyphen as a dash")
        for m in RE_EN_DASH.finditer(masked):
            if not en_dash_allowed(masked, m.start()):
                report(nr, "en-dash", raw, m.start(), m.end())

        contrast_taken: set[int] = set()
        for rx in RE_CONTRAST:
            for m in rx.finditer(masked):
                if contrast_taken.intersection(range(m.start(), m.end())):
                    continue
                report(nr, "contrast", raw, m.start(), m.end())
                contrast_taken.update(range(m.start(), m.end()))

        if new_paragraph and not is_heading:
            m = RE_CONNECTOR_START.match(masked)
            if m:
                paragraph_starts.append((nr, raw, m))
        new_paragraph = False

        for m in RE_COLON_REVEAL.finditer(masked):
            report(nr, "colon-reveal", raw, m.start(), m.end())
        if not is_heading:
            for start, end in keyword_lists(masked):
                report(nr, "keyword-list", raw, start, end)
        for m in RE_FILLER.finditer(masked):
            report(nr, "filler", raw, m.start(), m.end())
        if not is_heading:
            for m in RE_TRANSITION_QUESTION.finditer(masked):
                report(nr, "transition-question", raw, m.start(), m.end())

        m = RE_INLINE_HEADER.match(masked)
        if m:
            report(nr, "inline-header", raw, m.start(), m.end())
        m = RE_BULLET_CHAR.match(masked)
        if m:
            report(nr, "bullet-char", raw, m.start(), m.end())

        for m in RE_BOLD.finditer(masked):
            bold_spans += 1
            bold_words += len(RE_WORD.findall(m.group(0)))
            if first_bold is None:
                first_bold = (nr, raw, m.start(), m.end())
        total_words += len(RE_WORD.findall(masked))

        for i, ch in enumerate(masked_unquoted):
            if ch == '"' and not (i > 0 and masked_unquoted[i - 1].isdigit()):
                straight.append((nr, raw, i))
            elif ch in "\u201c\u201d":
                curly.append((nr, raw, i))
            elif ch == "\u201e":
                german.append((nr, raw, i))
        for m in re.finditer(
            r"(?<![\w'\u2018\u2019])['\u2018](?![\d\s])[^'\u2019\n]*?\s[^'\u2019\n]*?[^\s'\u2019]['\u2019](?!\w)",
            masked_unquoted,
        ):
            single.append((nr, raw, m.start(), m.end()))

        for m in RE_VERB_EVASIVE.finditer(masked):
            report(nr, "verb-evasive", raw, m.start(), m.end())
        for m in RE_VERB_STIFF.finditer(masked):
            report(nr, "verb-stiff", raw, m.start(), m.end())

        for pattern, form, better in wordlist:
            for m in pattern.finditer(masked):
                if is_proper_name(raw, m.start(), m.end()):
                    continue
                report(
                    nr, "british", raw, m.start(), m.end(),
                    f"\"{m.group(0)}\": American usage is \"{better}\" (quotations and names stay unchanged)",
                )
        for row, pattern, plainer in vocabulary:
            for m in pattern.finditer(masked):
                vocabulary_hits.append((row, nr, raw, m.start(), m.end(), plainer))

        for m in RE_PLACEHOLDER.finditer(masked):
            report(nr, "placeholder", raw, m.start(), m.end())
        m = RE_EMOJI.match(masked)
        if m:
            report(nr, "emoji", raw, m.start(), m.end())
        if RE_DIVIDER.match(raw):
            report(nr, "divider", raw, 0, len(raw))

        heading = RE_HEADING.match(masked)
        if heading:
            title = heading.group(1)
            word = capitalized_function_word(title)
            if word:
                report(nr, "title-case", raw, 0, len(raw), f"\"{word}\" in a heading is lowercase in sentence case")
            elif all_content_words_capitalized(title):
                title_case_headings.append((nr, raw))

    if len(paragraph_starts) >= 2:
        for nr, raw, m in paragraph_starts:
            report(nr, "connector", raw, m.start(), m.end())

    if first_bold and bold_spans >= 3 and total_words and bold_words / total_words > 0.05:
        nr, raw, a, b = first_bold
        share = round(100 * bold_words / total_words)
        report(nr, "bold", raw, a, b, f"{bold_spans} bold passages, about {share} % of the words")

    if straight and curly:
        nr, raw, pos = min(straight[0], curly[0], key=lambda t: t[0])
        report(nr, "quotes", raw, pos, pos + 1, "straight and curly double quotes mixed, use one style per text")
    if german:
        nr, raw, pos = german[0]
        report(nr, "quotes", raw, pos, pos + 1, "German quotation mark, use English quotation marks")
    if single and not straight and not curly:
        nr, raw, a, b = single[0]
        report(nr, "quotes", raw, a, b, "single quotation marks as main quotes, American style uses double")

    rows = {hit[0] for hit in vocabulary_hits}
    blocks = max(1.0, total_words / VOCABULARY_WORDS_PER_BLOCK)
    if len(rows) >= VOCABULARY_MIN_ROWS and len(rows) >= VOCABULARY_MIN_ROWS * blocks:
        for _, nr, raw, a, b, plainer in vocabulary_hits:
            report(nr, "ai-vocabulary", raw, a, b,
                   f"{len(rows)} different words typical of machine-written text; "
                   f"\"{raw[a:b]}\": plainer is \"{plainer}\"")

    if len(title_case_headings) >= 2:
        for nr, raw in title_case_headings:
            report(nr, "title-case", raw, 0, len(raw),
                   f"{len(title_case_headings)} headings in title case, use sentence case")

    findings.sort(key=lambda f: (f.file, f.line))
    return findings


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Checks English text for patterns that read as machine-written.",
        usage="%(prog)s [options] FILE [FILE ...]\n       %(prog)s --rules [--json]",
    )
    # nargs="*" so --rules works without a file. Checking itself requires
    # at least one file, see below.
    parser.add_argument("files", nargs="*", metavar="FILE",
                        help="file (plain text or Markdown), or - for standard input")
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    parser.add_argument("--ignore-rule", action="append", default=[], metavar="RULE",
                        help="skip a rule, can be repeated")
    parser.add_argument("--rules", action="store_true", help="list all rules and exit")
    parser.add_argument("--wordlist", type=Path, default=DEFAULT_WORDLIST, help=argparse.SUPPRESS)
    parser.add_argument("--vocabulary", type=Path, default=DEFAULT_VOCABULARY, help=argparse.SUPPRESS)
    parser.add_argument("--artifacts", type=Path, default=DEFAULT_ARTIFACTS, help=argparse.SUPPRESS)
    # parse_intermixed_args allows files before and after options (a.md --json b.md).
    args = parser.parse_intermixed_args(argv)

    if args.rules:
        if args.files or args.ignore_rule:
            print("Error: --rules only lists the rules and checks no files. "
                  "Leave out --rules to check.", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(RULES, ensure_ascii=False, indent=2))
        else:
            for rule, text in RULES.items():
                print(f"{rule}: {text}")
        return 0

    if not args.files:
        print("Error: give at least one file, or - for standard input.", file=sys.stderr)
        return 2

    unknown = [r for r in args.ignore_rule if r not in RULES]
    if unknown:
        print(f"Unknown rule: {', '.join(unknown)}. List them with --rules.", file=sys.stderr)
        return 2

    try:
        wordlist = load_wordlist(args.wordlist)
        vocabulary = load_vocabulary(args.vocabulary)
        artifacts = load_artifacts(args.artifacts)
        everything: list[Finding] = []
        for file in args.files:
            if file == "-":
                text = sys.stdin.buffer.read().decode("utf-8")
                name = "<stdin>"
            else:
                path = Path(file)
                if not path.is_file():
                    raise CheckError(f"File not found: {file}")
                text = path.read_text(encoding="utf-8")
                name = file
            everything.extend(check_text(text, name, wordlist, vocabulary, artifacts, set(args.ignore_rule)))
    except (CheckError, UnicodeDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps([asdict(f) for f in everything], ensure_ascii=False, indent=2))
    elif everything:
        for f in everything:
            print(f"{f.file}:{f.line}: [{f.rule}] {f.hint}")
            print(f"    {f.excerpt}")
        print(f"\n{len(everything)} findings. Weigh each one, do not replace blindly.")
    else:
        print("No findings.")
    return 1 if everything else 0


if __name__ == "__main__":
    sys.exit(main())
