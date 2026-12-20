# en-unsloop

A plugin with writing rules for English text meant for other readers, from the first draft in chat to the published version. It produces American English without em dashes, matches tone and format to purpose and audience, and avoids the patterns that give machine-written text away.

The plugin contains a single skill in the open SKILL.md format. As a plugin it runs in the Claude app, in Cowork, in Claude Code, in Codex and in the ChatGPT desktop app. In ChatGPT in the browser, the skill is uploaded as a ZIP file.

Its German sister plugin is [at-unsloop](https://github.com/marcomarkl/at-unsloop), which writes Austrian German. Both can be installed side by side, because each one applies only to text in its own language.

This file is meant for people. The model loads only `SKILL.md` and, when needed, the files in `references/`.

## Structure

| Path | Contents |
|---|---|
| `.claude-plugin/marketplace.json` | marketplace for the Claude app, Cowork and Claude Code |
| `.agents/plugins/marketplace.json` | marketplace for Codex and the ChatGPT desktop app |
| `plugins/en-unsloop/.claude-plugin/plugin.json` | plugin manifest for Claude |
| `plugins/en-unsloop/plugin.json` | plugin manifest in the Agent Plugins format for Codex and ChatGPT |
| `plugins/en-unsloop/skills/en-unsloop/` | the skill itself |
| `tests/` | tests for the check script |

The skill folder contains:

| File | Contents |
|---|---|
| `SKILL.md` | core rules, loaded every time the skill is triggered |
| `references/revising.md` | procedure for revising existing text |
| `references/examples.md` | before and after pairs for revisions |
| `references/american.md` | word list, grammar and formats, also a data source of the check script |
| `references/ai-vocabulary.md` | words that pile up in machine-written text, also a data source of the check script |
| `references/artifacts.md` | leftovers from other chatbots that are removed during revision |
| `scripts/check.py` | check script, Python standard library only |

## Installation

### Claude app, Cowork and Claude Code (recommended)

Through your Claude account, the plugin is available everywhere: in chat, in Cowork and in Claude Code.

1. In the Claude app, open the "Customize" menu and choose the "Plugins" tab.
2. Under "Personal plugins", click "+" and choose "Add marketplace".
3. Enter `marcomarkl/en-unsloop` and install the plugin en-unsloop.

Claude Code picks up plugins from the account when a session starts, as long as it is signed in with the same account.

### Claude Code only, without an account

To use en-unsloop in Claude Code on a single computer, install it there directly. In a Claude Code session, one line is enough:

```
/plugin install en-unsloop --marketplace marcomarkl/en-unsloop
```

Older versions of Claude Code need two steps:

```
/plugin marketplace add marcomarkl/en-unsloop
/plugin install en-unsloop@en-unsloop
```

This installation stays on the computer and does not appear in the Claude account. If en-unsloop is already installed through the account, skip it, otherwise Claude Code loads the skill twice.

### Codex and the ChatGPT desktop app

Add the marketplace in the Codex CLI:

```bash
codex plugin marketplace add marcomarkl/en-unsloop
```

After that, en-unsloop is available for installation in the Codex plugin directory. After a restart, the ChatGPT desktop app shows the marketplace as a separate source in its plugin directory, in work mode and in Codex inside the app. Install the plugin from there.

### ChatGPT workspaces

In Business, Enterprise and Edu, an admin can import the plugin directly from the GitHub repository `marcomarkl/en-unsloop` into the workspace and keep it up to date. Members then install it themselves.

### ChatGPT in the browser

OpenAI does not describe whether plugins from your own marketplace can be installed in the browser. Uploading the skill from the plugin as a ZIP file works. After cloning, package it like this:

```bash
git clone https://github.com/marcomarkl/en-unsloop.git
cd en-unsloop/plugins/en-unsloop/skills && zip -r en-unsloop.zip en-unsloop -x '*/__pycache__/*'
```

In ChatGPT, open "Plugins" in the sidebar, then the "Plugin Directory" and its "Skills" tab. Use "Create" and "Upload from your computer" to upload the ZIP file. ChatGPT checks the skill first; after that it is usually available right away. If the interface shows a switch to enable it, turn it on.

According to OpenAI, skills are available in the Business, Enterprise, Healthcare and Edu plans. In workspaces, an admin has to allow skill uploads. The check script runs only when code execution is enabled. Without it, the skill still works, and the model checks by hand.

If other style skills with their own rules for English text are installed, it is better to disable them. Otherwise two sets of rules apply to the same text, and the model has to mediate between them.

## Check script

The script reports patterns such as em dashes, ranges with a hyphen, contrast figures, colon reveals, keyword lists without a verb in front of a colon, British spellings, piled-up vocabulary typical of machine-written text, mixed quotation marks, lists with bold lead-ins and leftovers from other tools. Findings are hints, not verdicts.

```bash
python3 plugins/en-unsloop/skills/en-unsloop/scripts/check.py text.md
python3 plugins/en-unsloop/skills/en-unsloop/scripts/check.py - < text.txt
python3 plugins/en-unsloop/skills/en-unsloop/scripts/check.py --json text.md
python3 plugins/en-unsloop/skills/en-unsloop/scripts/check.py --rules
```

Use `--ignore-rule NAME` to switch off a rule; it can be repeated. The exit code is 0 without findings, 1 with findings and 2 on errors, for example when a word list is missing.

New words go into the tables in `references/american.md` and `references/ai-vocabulary.md`. In the first one, only rows with "yes" in the "Check" column are reported. Every inflected form is listed, because the script adds no endings.

## Development

```bash
python3 -m unittest discover tests
claude plugin validate .
claude plugin validate plugins/en-unsloop
```

As a self-check, the script also runs over its own files. It must find nothing:

```bash
python3 plugins/en-unsloop/skills/en-unsloop/scripts/check.py README.md CLAUDE.md plugins/en-unsloop/skills/en-unsloop/SKILL.md plugins/en-unsloop/skills/en-unsloop/references/*.md
```

## License

MIT, see `LICENSE`.

## Last updated

December 2026.
