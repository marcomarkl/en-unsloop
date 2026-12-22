# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

This repository is a plugin with a single skill (`en-unsloop`) in the open SKILL.md format. The skill holds writing rules for English text that is passed on: American English, no em dashes, tone and format matched to purpose and audience, no patterns that read as machine-written. It is meant to run in the Claude app, in Cowork, in Claude Code, in Codex and in ChatGPT without depending on any one vendor. There is no build step.

Its German sister plugin is at-unsloop (Austrian German). Both share the same architecture; the language-bound parts (word lists, patterns, formats, examples) were written anew for English, not translated.

## Commands

The skill lives in `plugins/en-unsloop/skills/en-unsloop/`, abbreviated as `$S` below. In the Claude desktop app, `claude` is not on the PATH; the second line finds the binary that ships with the app.

```bash
S=plugins/en-unsloop/skills/en-unsloop
CLAUDE=$(ls -d "$HOME/Library/Application Support/Claude/claude-code"/*/*/claude.app/Contents/MacOS/claude | tail -1)
python3 -m unittest discover tests                          # all tests
python3 -m unittest tests.test_check.Ranges.test_years      # a single test
python3 $S/scripts/check.py README.md CLAUDE.md $S/SKILL.md $S/references/*.md   # self-check, must print "No findings."
python3 $S/scripts/check.py - < text.txt                    # check any text
python3 $S/scripts/check.py --rules                         # rule names for --ignore-rule
"$CLAUDE" plugin validate .                                 # marketplace for Claude Code
"$CLAUDE" plugin validate plugins/en-unsloop                # plugin manifest for Claude Code
```

Exit codes of the script: 0 without findings, 1 with findings, 2 on errors (missing or unreadable table, wrong columns, unknown rule, no file, a `check:off` without matching `check:on`).

The tests also run under the system Python 3.9 (`/usr/bin/python3 -m unittest discover tests`); the script must stay compatible with it.

## Structure that only shows across several files

Two ecosystems share the same skill folder, each with its own manifest and marketplace. The ChatGPT desktop app reads the Codex marketplace, and ChatGPT workspaces can import the plugin directly from GitHub. In ChatGPT in the browser, individual users upload only the skill folder as a ZIP file.

- Claude (Claude app, Cowork and Claude Code): `.claude-plugin/marketplace.json` in the root and `plugins/en-unsloop/.claude-plugin/plugin.json`. Installed through the Claude account, the plugin applies on every surface. Installed with `claude plugin install`, it stays local.
- Codex and the ChatGPT desktop app: `.agents/plugins/marketplace.json` in the root and `plugins/en-unsloop/plugin.json` in the Agent Plugins format (schema `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`, `additionalProperties: false`; only `$schema`, `name`, `version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords`, `extensions` are allowed).

Both plugin manifests carry the same details. Whoever changes the version or description changes both. Both find the skill through the convention `skills/<name>/SKILL.md`, so neither needs a `skills` field. The marketplaces point to the plugin with `./plugins/en-unsloop`.

`SKILL.md` is loaded every time the skill triggers, the files in `references/` only when needed. Details, lists and examples therefore belong in `references/`, not in `SKILL.md`. `README.md` is for people and this file is for Claude Code; the skill loads neither.

The Markdown tables in `references/` are also the data of the check script; there is no second copy in the code:

- `references/american.md`: the script reads the first table with the columns `Instead | Better | Check`. Only rows with `yes` are reported. Forms in "Instead" are separated by `/`.
- `references/ai-vocabulary.md`: the first table with the columns `Word | Plainer`. Forms are separated by `/`.
- `references/artifacts.md`: the first table with the columns `Pattern | Source`. The patterns are literal substrings; backticks are removed.

The script adds no endings to table entries. Every inflected form is written out, so that American words such as "programmer" or the plural "analyses" are not caught by a British stem. Renaming columns breaks the script (exit 2).

The tables stand between the marker lines `<!-- check:off -->` and `<!-- check:on -->`, so the self-check does not report their own entries. A marker counts only as a comment line of its own. A mention in running text or inline code, as in this paragraph, switches nothing off. A `check:off` without a later `check:on` is an error with exit 2. The script finds `references/` relative to its own location (`scripts/` and `references/` sit next to each other in the skill folder), not relative to the working directory.

`check.py` checks line by line on a masked copy of each line, keeping positions. Masked are inline code, URLs, file names, quotations and blockquote markers. Quotations in straight double quotes are searched only after inline code is masked, and a line with an odd number of straight double quotes gets no quotation masking (inch marks such as 6" would otherwise shift the pairing). Code blocks, `check:off` regions and the front matter delimiters are skipped entirely. Two checks differ:

- Artifacts are checked with URLs visible, because tracking parameters sit in links.
- The quotation mark check keeps quotations visible, because it would find nothing otherwise.

Ranges are checked before dashes, so a hyphen does not count twice. New rules need an entry in `RULES`, otherwise `--ignore-rule` does not work.

Rules that need a judgment call:

- Em dash and horizontal bar are always reported, as are a double hyphen between words and a free-standing hyphen used as a dash. The en dash is allowed only in number ranges: on the left a digit, a percent sign, a decade such as 1990s or a time of day (a.m., p.m., am, pm, AM, PM); on the right a digit or a dollar sign. Between two digits the script cannot tell a range from a calculation or a score, so it lets the en dash pass there.
- `ai-vocabulary` reports only when at least three different table rows occur in one file, and in files over 1,000 words at least three different rows per 1,000 words (`VOCABULARY_MIN_ROWS`, `VOCABULARY_WORDS_PER_BLOCK`). Words with a common literal sense are listed only as the figurative phrase.
- `title-case` has two parts. A heading with a capitalized function word after the first word is always reported. Headings where every content word is capitalized are reported only when a file has at least two of them, because a single heading with product names ("Installing on Claude Code") looks the same. Acronyms and words with an inner capital (GitHub) do not count. Write headings so that at most one per file consists only of capitalized content words.
- `keyword-list` reports nouns joined by "or", or by commas and "and", in front of a colon when at least three words follow. English nouns are not capitalized, so the script cannot see a missing verb directly. It treats a segment as verbless when it contains no pronoun, auxiliary, contraction, "to" before a verb or past form without an article, and it skips segments whose items open with a preposition, a number word or an interjection, items with a capital letter (names), gerund lists, list items, headings, tables and bold labels. Before loosening these exclusions, run human-written text through the script; the first version found nothing in about 1.36 million words of READMEs, man pages, US government pages and Project Gutenberg books.
- `british` skips a listed form that is capitalized in mid-sentence, or at the start of a sentence when the next word is capitalized too. That keeps "Labour Party" and "World Food Programme".

## Rules for changes

All Markdown files follow the skill's own rules, and the self-check must stay clean. Deliberately flawed examples stand only in `check:off` blocks, as in `references/examples.md`. The Markdown files use straight double quotes, one paragraph per line without hard breaks, and put a lone hyphen used as a character in inline code.

In Python files and in this file, en dash, em dash and horizontal bar appear only as escapes (backslash, u, then 2013, 2014 or 2015), never as characters. The writing tools have repeatedly turned such escapes into real characters, and the self-check does not notice that inside inline code. The test `OwnFiles.test_no_dash_characters` reads `check.py`, `tests/test_check.py` and this file and fails on any of the three code points. After writing, run it, and if needed convert back with a short script. `grep -P` is no help here, because the BSD grep of macOS does not know the option.

The tests load `check.py` through `importlib` and register the module in `sys.modules` before running it. Without that entry, the `dataclass` fails together with `from __future__ import annotations`.

Requirements for `SKILL.md`:

- The front matter holds only `name` and `description`. The description stays under 600 characters, names only triggers and excludes text in other languages, so the skill does not compete with at-unsloop on German requests.
- The text stays at around 1,300 words (measured with `wc -w` including front matter). That figure comes from a blind comparison of the German sister skill, where a version with 1,886 words was not better; for English it is a carried-over starting point, not a measured one.
- It names no vendor or model.
- It does not refer to the skill it was derived from.
- Only two rules are absolute: no invented facts and no em dash. Everything else is phrased as a tendency with a reason.

Changes to behavior can only be shown with real output. What has worked: give the model `SKILL.md` and a few typical requests (customer email, post without a stated audience, Slack message, revision with leftovers and a quotation, README section), once with and once without the skill, run the output through `check.py`, and let a separate judge who knows neither skill nor script pick the more natural version of each pair. Before changing thresholds or patterns, run a few human-written American texts through the script to see the false alarm rate.

The ZIP for the upload in ChatGPT in the browser contains only the skill folder; the command is in the README.
