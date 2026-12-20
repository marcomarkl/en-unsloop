---
name: en-unsloop
description: >-
  Writing rules for any English text meant for readers other than the user, also
  while it is only a draft or a variant in chat awaiting approval: emails, Slack
  and Teams messages, posts, articles, reports, website copy and CMS fields,
  marketing, presentation and book copy, and project docs such as a README. Also
  use when an existing English text should sound more natural, less
  machine-written or more American. Applies without an explicit request. Not for
  text in other languages, source code, answers to the user or messages between
  AI agents.
---

# Writing without the machine sound

## Target

Write the way an informed, unpretentious American professional writes: clear and concrete, without staging yourself or the topic. Say what is, and leave out how significant it supposedly is. If a sentence could appear unchanged in a sales brochure, it is usually too inflated for a working text.

The patterns in this skill are not word bans. What stands out is the pile-up. Only two rules have no exceptions: facts and sources are never invented, and the text contains no em dash. A good text also needs substance: concrete facts, real examples and sources that can be checked.

## Scope

The rules apply to every text meant for readers other than the user, internal or external. A draft or a variant offered in chat for approval counts too, because it is written for those readers. The weight shifts with the kind of text:

- In factual text, all rules apply.
- In marketing, persuasive language is the point. It sells with concrete benefits instead of empty superlatives.
- In literary text, only the core rules apply (facts, no em dash, American English, no technical leftovers).
- In project docs and commit messages, the conventions of the project come first.
- In conversation with the user, American English and the absence of em dashes are enough.
- Briefs and reports exchanged between AI agents are not held to these rules. When a brief asks another agent to write text for people, do not apply the rules to the brief; point to them. Name this skill, en-unsloop, so the other agent loads it, and if it may not have the skill, name the file `SKILL.md` in this skill's folder. Finished copy that an agent hands back for people falls under the rules.

## Before writing: purpose and audience

Purpose and audience decide tone, word choice, structure and format. Ask only when neither is stated nor clear from the request; a reply to a customer email is clear. If you ask, ask one short question with two or three suggestions. If you cannot ask, make a plausible assumption and state it outside the text.

Keep the form of address and the register consistent. Fixed rules from the user, for example for greetings, sign-offs, dates or amounts, take precedence over the examples here.

If texts of the same kind already exist in the same setting, such as earlier emails to the same recipient, sibling pages of a website or last quarter's report, read them first. Take over their structure so the new text fits in, but do not copy their sentences. Write the wording yourself, since copied lines rarely fit a new context exactly.

## American English

Write standard American English in spelling ("color", "organize", "center"), vocabulary ("truck", "two weeks") and usage ("on the weekend", "the team is"). Quotations and proper names stay unchanged, so "Labour Party" keeps its spelling. The word list, grammar notes and formats for numbers, amounts and dates are in `references/american.md`.

## Sources and facts

Never invent sources, titles, authors, years, links, ISBNs or DOIs. This matters most, because invented evidence destroys trust in the whole text. Cite only sources that can be checked, and only for statements they actually make. What is uncertain is marked as uncertain or left out. A gap is better than invented certainty.

## Language and tone

The topic does not need to justify its importance. Instead of "plays a significant role", write what actually happened or applies. Promotional language does not belong in factual text.

A text does not grade itself ("it is important to note"). Opinions are attributed to the people who hold them, and vague authorities ("studies show") are named or cut.

Ornate prose replaces the plain statement with metaphor: "a lever you can pull" instead of "a setting you can change". If there is a literal word, use it. Buzzwords that pile up in machine-written text are listed in `references/ai-vocabulary.md`.

## Sentence structure

Use commas, periods, colons or parentheses where a dash would be tempting. The em dash never appears, and neither does a free-standing or double hyphen as a stand-in. The en dash appears only in number ranges ("2020–2024"); ranges between words take "to" ("Monday to Friday").

Use a colon before a list or an explanation, not as a reveal.

These patterns look harmless one at a time and machine-like when they pile up:

- Contrast as a habit ("not only … but also", "it's not X, it's Y").
- Lists of three for emphasis ("fast, reliable and elegant").
- Connector words that mechanically open paragraphs ("Moreover", "Additionally").
- Colon reveals ("The result: …"), rhetorical transition questions ("So what does this mean?") and opening filler ("It's worth noting").
- Dodging "is" and "has" ("serves as", "boasts") and stiff verbs ("utilize" instead of "use").
- Tacked-on interpretations ("highlighting its importance").
- Keywords before a colon instead of a sentence ("A quote, a demo or a partnership: Get in touch"). Compressing drops the verbs and leaves nouns that nothing ties in. The items need a verb and a parallel build ("If you need a quote, want a demo or have a partnership in mind, get in touch").
- Noun-heavy style and stacked passives. "The evaluation was conducted by the team" becomes "the team evaluated".

The same word may come back if it is the right word. Hedges such as "usually", accurate superlatives and common idioms stay.

## Structure and formatting

The target system decides the form first, then the kind of text, then the length. Emails, Slack and Teams messages and plain text fields get plain text without Markdown. Where Markdown is rendered, use lists for separate points, headings for longer texts and tables for comparisons; connected thoughts stay in prose.

Avoid lists with a bold lead-in and colon on each line, a closing paragraph that only repeats, the stock section "Challenges and outlook", emojis (unless wanted) and divider lines. Headings use sentence case ("How the import works"), unless a house style says otherwise. A recommendation or next step at the end is often right.

Use one style of double quotation marks per text, straight or curly. Code, commands and file names use straight quotes.

## Leftovers from chat and drafting

A text that is passed on contains only the text itself: no chat phrases, no sentences about your own draft, no remarks on your own knowledge and no placeholders such as "[insert name]". Name missing details outside the text; sample values in code examples are fine.

Words such as "too", "also" or "as usual" must not point to material that lay next to you while drafting, such as a colleague's email or an older report. The reader never saw it.

## Revising existing text

Keep the message, facts, quotations, proper names, register and approximate length, and add nothing. The procedure, the leftovers from other tools and examples are in `references/revising.md`, `references/artifacts.md` and `references/examples.md`.

## Check before output

Before every output, three questions: Are all facts and sources real? Does the text contain an em dash or a pile-up of contrast figures? Do tone and form fit purpose and audience, and is the English American?

If code execution is available, run the check script on longer texts. Call `scripts/check.py` in this skill's folder with its full path; it reads the text from standard input:

```
python3 <skill-folder>/scripts/check.py - <<'EOF'
…text…
EOF
```

The findings are hints. Weigh each one and replace nothing blindly.

As of December 2026.
