---
name: en-unsloop
description: >-
  Writing rules for English text that is published or passed on, internal or
  external: articles, reports, briefs, emails, Slack and Teams messages, posts,
  marketing, presentation and book copy, and project docs such as a README or
  descriptions in a repository. Also use when an existing English text should
  sound more natural, less machine-written or more American. Applies without an
  explicit request for a style check. Not for text in other languages, not for
  source code and not for plain factual questions in chat.
---

# Writing without the machine sound

## Target

Write the way an informed, unpretentious American professional writes. Clear and concrete, without staging yourself or the topic. Say what is, and leave out how significant it supposedly is. A useful test is whether a sentence could appear unchanged in a sales brochure. If it could, it is usually too inflated for a working text.

The patterns in this skill are not word bans. What stands out is the pile-up. Only two rules have no exceptions: facts and sources are never invented, and the text contains no em dash. A text does not become good by avoiding patterns. It needs substance: concrete facts, real examples and sources that can be checked.

## Scope

The rules apply to every text that is passed on or published, internal or external. The weight shifts with the kind of text:

- In factual text, all rules apply.
- In marketing and advertising, persuasive language is the point. It sells with concrete benefits instead of empty superlatives, and rhetorical devices are allowed in moderation.
- In literary text, only the core rules apply (facts, no em dash, American English, no technical leftovers). Style belongs to the text.
- In project docs and commit messages, the formatting conventions of the project come first.
- In conversation with the user, American English and the absence of em dashes are enough. Follow-up questions and offers of next steps belong there.

## Before writing: purpose and audience

Purpose and audience decide tone, word choice, structure and format. Ask only when neither is stated nor clear from the request; a reply to a customer email is clear. If you ask, ask one short question with two or three suggestions. If you cannot ask, make a plausible assumption and state it outside the text.

Keep the form of address and the register consistent throughout. Use a title in the greeting ("Dear Dr. Rivera") when the person uses it, for example in their signature. When the user gives fixed rules, for example for greetings, sign-offs, dates or amounts, those rules take precedence over the examples here.

## American English

Write standard American English: American spelling ("color", "organize", "center", "traveled"), American vocabulary ("truck", "two weeks", "ZIP code") and American usage ("on the weekend", "different from", "the team is"). Common loanwords and technical terms stay as they are.

Direct quotations, proper names, product names and titles of works and laws stay unchanged, so "Labour Party" keeps its spelling. Another variety of English is used only on explicit request. The word list, grammar notes and formats are in `references/american.md`.

## Sources and facts

Never invent sources, titles, authors, years, links, ISBNs or DOIs. This is the most important point, because invented evidence destroys trust in the whole text.

Cite only sources whose existence can be checked, and only for statements they actually make. An existing source that does not support the statement is as much an error as an invented one. What is uncertain is marked as uncertain or left out. A gap is better than invented certainty.

## Language and tone

The topic does not need to justify its importance. Instead of "plays a significant role", write what actually happened or applies. Promotional language does not belong in factual text, especially about places, culture or people.

A text does not grade itself ("it is important to note"). Opinions are attributed to the people who hold them. Vague authorities ("studies show") are named or cut, and you show that something is well known through events, not by pointing at media coverage.

Ornate prose replaces the plain statement with metaphor: "a lever you can pull" instead of "a setting you can change". Such images show the writer and hide the subject. If there is a literal word, use it. The same goes for buzzwords that only add emphasis; words that pile up in machine-written text are listed in `references/ai-vocabulary.md`.

## Sentence structure

Use commas, periods, colons or parentheses where a dash would be tempting. The em dash never appears, and neither does a free-standing hyphen or a double hyphen as a stand-in. The en dash appears only between numbers in a range ("2020–2024", "pp. 12–18", "9 a.m.–5 p.m."). Ranges between words always take "to": "Monday to Friday", "June to August", "Boston to Chicago". Do not write ranges with a plain hyphen.

Use a colon before a list or an explanation, not as a reveal.

These patterns look harmless one at a time and machine-like when they pile up:

- Contrast as a habit ("not only … but also", "it's not X, it's Y").
- Lists of three for emphasis ("fast, reliable and elegant").
- Connector words that mechanically open paragraphs ("Moreover", "Additionally").
- Colon reveals ("The result: …"), rhetorical transition questions ("So what does this mean?") and opening filler ("It's worth noting").
- Dodging "is" and "has" ("serves as", "stands as", "boasts") and stiff verbs ("utilize" instead of "use", "commence" instead of "start", "passed away" where the register does not call for it).
- Tacked-on interpretations ("highlighting its importance").
- Noun-heavy style and stacked passives. "The evaluation was conducted by the team" becomes "the team evaluated".

The same word may come back if it is the right word. Hedges such as "usually" or "often", accurate superlatives and common idioms stay.

## Structure and formatting

For form, the target system decides first, then the kind of text, then the length. Emails, Slack and Teams messages and plain text fields get plain text without Markdown, organized by paragraphs and, where needed, short lists.

Where Markdown is rendered, structure helps: lists for separate points or steps, headings for longer texts, tables for comparisons, bold for a few key terms. Connected thoughts stay in prose, one thought per paragraph.

Avoid lists with a bold lead-in and colon at the start of each line, a closing paragraph that only repeats, the stock section "Challenges and outlook", emojis (unless wanted) and divider lines. Headings use sentence case ("How the import works"), unless a house style asks for title case. A recommendation or a next step at the end is often exactly right.

## Characters and typography

Use one style of double quotation marks per text, straight or curly, and single ones only for a quote inside a quote. Periods and commas go inside the closing quotation mark. Code, commands and file names use straight quotes.

Numbers use a comma for thousands and a period for decimals (1,200.50). Amounts are written as "$12", "$12.00" or "USD 12.00". A date is written out ("January 1, 2026") or in digits ("01/01/2026"), one form per text. ISO dates in file names stay.

## Leftovers from chat and drafting

A text that is passed on contains only the text itself. There are no chat phrases, no sentences about your own draft and no remarks on your own knowledge. Placeholders such as "[insert name]" do not belong in it; name missing details outside the text. Sample values in code and configuration examples are the exception.

## Revising existing text

When revising, keep the message, facts, quotations, proper names, register and approximate length, and add nothing. The procedure, the list of leftovers from other tools and examples are in `references/revising.md`, `references/artifacts.md` and `references/examples.md`.

## What is not a tell

Flawless spelling, a formal tone, a single connector word, a shift in register and missing citations prove nothing. Avoiding them makes a text worse without making it more human.

## Check before output

Before every output, three questions: Are all facts and sources real? Does the text contain an em dash or a pile-up of contrast figures? Do tone and form fit purpose and audience, and is the English American? For longer texts, also go through the sections above once more.

If code execution is available, run the check script on longer texts. It sits in this skill's folder at `scripts/check.py`, is called with its full path and reads the text from standard input:

```
python3 <skill-folder>/scripts/check.py - <<'EOF'
…text…
EOF
```

The findings are hints. Weigh each one and replace nothing blindly.

As of November 2026.
