"""Tests for scripts/check.py. Run with: python3 -m unittest discover tests"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "plugins" / "en-unsloop" / "skills" / "en-unsloop"
SCRIPT = SKILL / "scripts" / "check.py"
EXAMPLES = SKILL / "references" / "examples.md"

_spec = importlib.util.spec_from_file_location("check", SCRIPT)
check = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
sys.modules["check"] = check
_spec.loader.exec_module(check)

WORDLIST = check.load_wordlist(check.DEFAULT_WORDLIST)
VOCABULARY = check.load_vocabulary(check.DEFAULT_VOCABULARY)
ARTIFACTS = check.load_artifacts(check.DEFAULT_ARTIFACTS)

EN = chr(0x2013)  # en dash
EM = chr(0x2014)  # em dash
BAR = chr(0x2015)  # horizontal bar
APO = chr(0x2019)  # typographic apostrophe
LQ = chr(0x201C)  # left double quotation mark
RQ = chr(0x201D)  # right double quotation mark
DE = chr(0x201E)  # German opening quotation mark


def rules(text: str) -> set[str]:
    return {f.rule for f in check.check_text(text, "test", WORDLIST, VOCABULARY, ARTIFACTS)}


class Dashes(unittest.TestCase):
    def test_em_dash_and_bar(self):
        self.assertIn("em-dash", rules(f"That is good {EM} very good."))
        self.assertIn("em-dash", rules(f"That is good{EM}very good."))
        self.assertIn("em-dash", rules(f"That is good {BAR} very good."))

    def test_double_hyphen(self):
        self.assertIn("em-dash", rules("It works--mostly."))
        self.assertIn("em-dash", rules("It works -- mostly."))

    def test_free_hyphen(self):
        self.assertIn("em-dash", rules("The route Boston - Chicago is long."))

    def test_without_dash(self):
        self.assertEqual(rules("That is good, very good."), set())

    def test_markdown_list_is_no_dash(self):
        self.assertEqual(rules("- Point one\n- Point two"), set())

    def test_list_in_blockquote(self):
        self.assertEqual(rules("> - Point one\n> - Point two"), set())
        self.assertIn("inline-header", rules("> - **Status:** All good."))

    def test_hyphen_in_word(self):
        self.assertEqual(rules("The e-mail came by a follow-up message."), set())

    def test_en_dash_allowed_in_number_ranges(self):
        for text in (
            f"It ran 2020{EN}2024.",
            f"See pp. 12{EN}18.",
            f"Prices are $10{EN}$20.",
            f"Growth was 10%{EN}15%.",
            f"Open 9 a.m.{EN}5 p.m. daily.",
            f"Open 9 AM{EN}5 PM daily.",
            f"Music of the 1990s{EN}2000s.",
        ):
            with self.subTest(text=text):
                self.assertEqual(rules(text), set())

    def test_en_dash_outside_number_ranges(self):
        self.assertIn("en-dash", rules(f"Open Monday{EN}Friday."))
        self.assertIn("en-dash", rules(f"The New York{EN}Chicago flight."))
        self.assertIn("en-dash", rules(f"It was {EN}5 degrees."))


class Ranges(unittest.TestCase):
    def test_years(self):
        self.assertEqual(rules("From 2020-2024 the project ran."), {"range"})

    def test_other_ranges(self):
        for text in (
            "Open 9-11 a.m. daily.",
            "Open 9 AM-5 PM daily.",
            "See pp. 12-18.",
            "It takes 2-3 days.",
            "Prices are $10-$20.",
            "Open Monday-Friday.",
        ):
            with self.subTest(text=text):
                self.assertIn("range", rules(text))

    def test_no_range(self):
        for text in (
            "As of 2026-11-25 in the file.",
            "Call 555-0100 today.",
            "They won 3-2 last night.",
            "From 2020 to 2024 the project ran.",
        ):
            with self.subTest(text=text):
                self.assertEqual(rules(text), set())


class SentencePatterns(unittest.TestCase):
    def test_contrast(self):
        self.assertIn("contrast", rules("It is not only fast but also cheap."))
        self.assertIn("contrast", rules("It's not a bug. It's a feature."))
        self.assertIn("contrast", rules(f"It{APO}s not a bug. It{APO}s a feature."))
        self.assertEqual(rules("It's not perfect, but it works."), set())
        self.assertEqual(rules("It is fast and cheap."), set())

    def test_contrast_only_once(self):
        found = check.check_text("It is not only fast but also cheap.", "test", WORDLIST, VOCABULARY, ARTIFACTS)
        self.assertEqual(len([f for f in found if f.rule == "contrast"]), 1)

    def test_connectors(self):
        self.assertIn("connector", rules("Moreover, this holds.\n\nFurthermore, that holds."))
        self.assertIn("connector", rules("> Moreover, this holds.\n>\n> Furthermore, that holds."))
        self.assertNotIn("connector", rules("Moreover, this holds.\n\nThat holds too."))
        self.assertEqual(rules("In addition to the fee, we charge tax.\n\nIn addition to that, we bill monthly."), set())

    def test_spelled_out_forms(self):
        self.assertIn("colon-reveal", rules("Here's the thing: it works."))
        self.assertIn("colon-reveal", rules(f"Here{APO}s the thing: it works."))
        self.assertIn("colon-reveal", rules("Here is the thing: it works."))
        self.assertIn("transition-question", rules("What's next? We ship."))
        self.assertIn("transition-question", rules("What is next? We ship."))
        self.assertIn("filler", rules("Let us take a closer look at the data."))
        self.assertIn("filler", rules("It is worth noting that it works."))
        self.assertIn("contrast", rules("It is not a bug. It is a feature."))

    def test_colon_reveal(self):
        self.assertIn("colon-reveal", rules("We tested it. The result: all good."))
        self.assertEqual(rules("The results of the test are good."), set())

    def test_keyword_list(self):
        self.assertIn("keyword-list", rules(
            "Press inquiry, partnership or an invitation to an event: Feel free to write to me now."))
        self.assertIn("keyword-list", rules("Thanks for visiting. Billing question or a refund: Contact our support team."))
        self.assertIn("keyword-list", rules("> A quote, a demo or a partnership: Get in touch with us."))
        self.assertIn("keyword-list", rules("Returns, exchanges or a damaged order: our team will sort it out."))

    def test_keyword_list_with_verb(self):
        self.assertEqual(rules("If you need a quote, want a demo or have a partnership in mind, get in touch."), set())
        self.assertEqual(rules("Want to talk about press or invite us to an event: Write to me."), set())
        self.assertEqual(rules("Planning, building and running: we handle all of it."), set())
        self.assertEqual(rules("We have three wishes: peace, time and money."), set())

    def test_keyword_list_exceptions(self):
        self.assertEqual(rules("Cost and schedule: details follow next week."), set())
        self.assertEqual(rules("Write the way an informed, unpretentious professional writes: clear and concrete."), set())
        self.assertEqual(rules("Monday, Tuesday or Wednesday: open."), set())
        self.assertEqual(rules("Update, December 3: the store opens at noon."), set())
        self.assertEqual(rules("Anna, Ben: please review the draft today."), set())
        self.assertEqual(rules("Hi Anna, quick question: can you send the file?"), set())
        self.assertEqual(rules("Okay, team: here is the plan for Monday."), set())
        self.assertEqual(rules("Before every output, three questions: Are all facts real?"), set())
        self.assertEqual(rules("The Artemis II crew, from left: two astronauts and a pilot."), set())
        self.assertEqual(rules("- Costs, dates or process: details follow next week."), set())
        self.assertEqual(rules("## Costs, dates or process: what applies"), set())

    def test_filler_and_question(self):
        self.assertIn("filler", rules("It's worth noting that it works."))
        self.assertIn("filler", rules(f"The plan is fine, and it{APO}s worth noting the cost."))
        self.assertIn("filler", rules("Certainly! The report follows."))
        self.assertIn("transition-question", rules("What does this mean? We save time."))
        self.assertEqual(rules("## Why does this matter?\n\nWe save time."), set())

    def test_verbs(self):
        self.assertIn("verb-evasive", rules("The house serves as a museum."))
        self.assertIn("verb-stiff", rules("We utilized three tools."))
        self.assertEqual(rules("The house is a museum. She wrote three books."), set())
        self.assertEqual(rules("You can pass functions as arguments."), set())


class Form(unittest.TestCase):
    def test_inline_header(self):
        self.assertIn("inline-header", rules("- **Flexibility:** The system adapts."))
        self.assertEqual(rules("- The system adapts."), set())

    def test_bold(self):
        self.assertIn("bold", rules("**One** and **two** and **three** are bold."))
        self.assertEqual(rules("A **key** term in a longer sentence with many other words."), set())

    def test_emoji_and_divider(self):
        self.assertIn("emoji", rules("\U0001F680 Launch"))
        self.assertIn("divider", rules("Text\n\n---\n\nText"))

    def test_front_matter_is_no_divider(self):
        self.assertEqual(rules("---\nname: test\n---\n\nText."), set())

    def test_bullet_char(self):
        self.assertIn("bullet-char", rules("\u2022 Point one"))

    def test_placeholder(self):
        self.assertIn("placeholder", rules("Dear [insert name],"))
        self.assertEqual(rules("See [Name](https://example.com)."), set())


class TitleCase(unittest.TestCase):
    def test_capitalized_function_word(self):
        self.assertIn("title-case", rules("## The Most Important Benefits At A Glance"))
        self.assertEqual(rules("## The most important benefits at a glance"), set())

    def test_single_heading_with_names(self):
        self.assertEqual(rules("## Installing on Claude Code"), set())
        self.assertEqual(rules("## British and American English"), set())

    def test_two_title_case_headings(self):
        self.assertIn("title-case", rules("## Installing on Claude Code\n\n## Working with Pull Requests"))


class Quotes(unittest.TestCase):
    def test_british_word_in_quotes_stays(self):
        self.assertEqual(rules('The report says "colour matters" here.'), set())
        self.assertEqual(rules(f"The report says {LQ}colour matters{RQ} here."), set())

    def test_inch_mark_does_not_hide_em_dash(self):
        self.assertIn("em-dash", rules(f'Use a 6" ruler {EM} it "works" well.'))

    def test_apostrophes_are_no_quotes(self):
        for text in ("The users' settings are saved.", "Music from the '90s is back.", "We like rock 'n' roll."):
            with self.subTest(text=text):
                self.assertEqual(rules(text), set())

    def test_inch_mark_is_no_mixture(self):
        self.assertEqual(rules(f"A 27\" monitor, called {LQ}wide{RQ} by staff."), set())

    def test_mixture(self):
        self.assertIn("quotes", rules(f'He said "yes" and then {LQ}no{RQ}.'))

    def test_german_and_single_quotes(self):
        self.assertIn("quotes", rules(f"He said {DE}yes{LQ} today."))
        self.assertIn("quotes", rules("He said 'this is fine' today."))

    def test_inline_code_with_quotes(self):
        self.assertEqual(rules('He said "fine". The command is `echo "x`.'), set())

    def test_code_block(self):
        self.assertEqual(rules(f'```\nThat is good {EM} very "good"\n```'), set())


class British(unittest.TestCase):
    def test_british_forms(self):
        for text in ("The colour is red.", "It was organised well.", "We are organising it.", "Colour is important."):
            with self.subTest(text=text):
                self.assertIn("british", rules(text))

    def test_american_forms(self):
        for text in (
            "We advise you to wait an hour.",
            "The programmer programmed it. The analyses show it.",
            "She voted for the Labour Party last year.",
            "Labour Party members met on Monday.",
        ):
            with self.subTest(text=text):
                self.assertEqual(rules(text), set())


class Vocabulary(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(rules("We delve into a vibrant topic."), set())
        self.assertIn("ai-vocabulary", rules("We delve into a vibrant topic with a pivotal result."))

    def test_same_word_counts_once(self):
        self.assertEqual(rules("We delve, then delve again, then delved more."), set())

    def test_literal_senses_do_not_count(self):
        self.assertEqual(rules("We delve into a vibrant topic. Navigate to Settings and use landscape mode."), set())

    def test_long_text(self):
        filler = "The team met and talked about the plan for next year. " * 100
        three = filler + "We delve into a vibrant topic with a pivotal result."
        self.assertNotIn("ai-vocabulary", rules(three))
        six = three + " It was intricate, seamless and meticulous work."
        self.assertIn("ai-vocabulary", rules(six))

    def test_no_word_in_vocabulary_and_verb_stiff(self):
        for _, pattern, _ in VOCABULARY:
            with self.subTest(pattern=pattern.pattern):
                form = pattern.pattern
                self.assertIsNone(check.RE_VERB_STIFF.search(form.replace("\\", "")))


class Markers(unittest.TestCase):
    def test_check_off(self):
        text = f"<!-- check:off -->\nThe colour {EM} sure.\n<!-- check:on -->\nThe color."
        self.assertEqual(rules(text), set())

    def test_mention_does_not_switch_off(self):
        self.assertIn("em-dash", rules(f"The marker `<!-- check:off -->` is explained here.\nGood {EM} bad."))


class Artifacts(unittest.TestCase):
    def test_artifact(self):
        self.assertIn("artifact", rules("Source at https://x.com/?utm_source=chatgpt.com"))
        self.assertIn("artifact", rules("Many use this [cite: 1] already."))

    def test_quoted_artifact(self):
        self.assertEqual(rules('The citation marker "[cite: 1]" is removed.'), set())


class OwnFiles(unittest.TestCase):
    def test_no_dash_characters(self):
        for path in (SCRIPT, Path(__file__), REPO / "CLAUDE.md"):
            with self.subTest(path=path.name):
                if not path.is_file():
                    self.skipTest(f"{path.name} does not exist yet")
                text = path.read_text(encoding="utf-8")
                found = [hex(ord(c)) for c in text if ord(c) in (0x2013, 0x2014, 0x2015)]
                self.assertEqual(found, [])


# Rules each before version in references/examples.md must trigger.
EXPECTED = {
    "Customer email in plain text": {"em-dash", "contrast", "filler", "range"},
    "Internal Slack message": {"emoji", "inline-header", "verb-evasive"},
    "Contact paragraph with a keyword list": {"keyword-list"},
    "Article paragraph with inflated significance": {"em-dash", "ai-vocabulary", "verb-evasive"},
    "Report paragraph in nominal style": {"connector", "verb-stiff"},
    "Marketing post": {"emoji", "contrast", "em-dash", "colon-reveal", "ai-vocabulary"},
}


class Examples(unittest.TestCase):
    def before_versions(self) -> dict[str, str]:
        versions: dict[str, list[str]] = {}
        heading = None
        inside = False
        for line in EXAMPLES.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                heading = line[3:].strip()
            elif line.strip() == "<!-- check:off -->":
                inside = True
            elif line.strip() == "<!-- check:on -->":
                inside = False
            elif inside and heading:
                versions.setdefault(heading, []).append(line)
        return {k: "\n".join(v) for k, v in versions.items()}

    def test_before_versions_are_caught(self):
        if not EXAMPLES.is_file():
            self.skipTest("examples.md does not exist yet")
        versions = self.before_versions()
        self.assertEqual(set(versions), set(EXPECTED))
        for heading, expected in EXPECTED.items():
            with self.subTest(heading=heading):
                self.assertLessEqual(expected, rules(versions[heading]))


class CommandLine(unittest.TestCase):
    def run_script(self, *args: str, stdin: str = "", cwd: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            input=stdin.encode("utf-8"), capture_output=True, cwd=cwd,
        )

    def test_without_findings(self):
        self.assertEqual(self.run_script("-", stdin="A plain sentence.").returncode, 0)

    def test_with_findings(self):
        self.assertEqual(self.run_script("-", stdin=f"Good {EM} very good.").returncode, 1)

    def test_missing_wordlist(self):
        self.assertEqual(self.run_script("--wordlist", "/does/not/exist.md", "-", stdin="Text.").returncode, 2)

    def test_wrong_columns(self):
        with tempfile.TemporaryDirectory() as folder:
            wrong = Path(folder) / "wrong.md"
            wrong.write_text("| A | B | C |\n|---|---|---|\n| x | y | z |\n", encoding="utf-8")
            for option in ("--wordlist", "--vocabulary", "--artifacts"):
                with self.subTest(option=option):
                    self.assertEqual(self.run_script(option, str(wrong), "-", stdin="Text.").returncode, 2)

    def test_unclosed_check_off(self):
        result = self.run_script("-", stdin="<!-- check:off -->\nText.")
        self.assertEqual(result.returncode, 2)
        self.assertIn("check:on", result.stderr.decode("utf-8"))

    def test_other_working_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_script("-", stdin="The colour.", cwd=folder)
        self.assertEqual(result.returncode, 1)
        self.assertIn("british", result.stdout.decode("utf-8"))

    def test_rules_without_file(self):
        result = self.run_script("--rules")
        self.assertEqual(result.returncode, 0)
        self.assertIn("em-dash:", result.stdout.decode("utf-8"))

    def test_check_without_file(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 2)
        self.assertIn("at least one file", result.stderr.decode("utf-8"))

    def test_main_without_file_returns_two(self):
        self.assertEqual(check.main([]), 2)

    def test_rules_as_json(self):
        result = self.run_script("--rules", "--json")
        self.assertEqual(result.returncode, 0)
        self.assertIn("em-dash", json.loads(result.stdout.decode("utf-8")))

    def test_rules_with_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "text.md"
            file.write_text(f"Good {EM} very good.", encoding="utf-8")
            result = self.run_script("--rules", str(file))
        self.assertEqual(result.returncode, 2)
        self.assertIn("--rules", result.stderr.decode("utf-8"))

    def test_rules_with_ignore_rule_is_rejected(self):
        self.assertEqual(self.run_script("--rules", "--ignore-rule", "nosuchrule").returncode, 2)

    def test_files_before_and_after_option(self):
        with tempfile.TemporaryDirectory() as folder:
            a = Path(folder) / "a.md"
            b = Path(folder) / "b.md"
            a.write_text("A sentence.", encoding="utf-8")
            b.write_text("The colour.", encoding="utf-8")
            result = self.run_script(str(a), "--json", str(b))
        self.assertEqual(result.returncode, 1)
        found = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual({f["file"] for f in found}, {str(b)})

    def test_help_shows_file_as_required(self):
        text = self.run_script("-h").stdout.decode("utf-8")
        self.assertIn("FILE [FILE ...]", text)
        self.assertNotIn("[FILE ...]]", text)

    def test_unknown_rule(self):
        self.assertEqual(self.run_script("--ignore-rule", "nosuchrule", "-", stdin="x").returncode, 2)


if __name__ == "__main__":
    unittest.main()
