# Featwise

**English** | [Bahasa Indonesia](README.id.md)

A skill that helps AI coding agents find the right module, check the modules connected to it, and record what changed.

AI agents often fix only the file named in the prompt, and then a report, an export, or another role breaks. Featwise keeps a module map in your repository and installs rules that make the agent open that map before and after it changes code.

<a href="https://cdn.jsdelivr.net/gh/nazara20/featwise@main/docs/videos/featwise-en.mp4"><img src="docs/images/video-en.png" width="680" alt="Play the Featwise video: a module map of your project for AI agents"></a>

Watch how it works (42 seconds, with sound). The animation is an illustration based on the example project below.

## How to use it

You need Node.js 22.20+ to install it, and Python 3.9+ and git to run its tool. Steps 1 and 2 are done once per project.

### 1. Install

Open a terminal in your project folder and run:

```sh
npx skills add nazara20/featwise -a claude-code -a codex -y
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/1-install-dark.png">
  <img src="docs/images/1-install-light.png" width="680" alt="Terminal after installing: Installation complete, Installed 1 skill, featwise available to Codex and Claude Code">
</picture>

Antigravity, OpenCode, and GitHub Copilot use the same folder as Codex (`.agents/skills`), so you do not need to add them.

Without `-a` and `-y`, the installer asks questions first. In its agent list, **Claude Code is not selected**: press Space on its row before Enter.

### 2. Map the project

Start a new chat with your AI agent and write:

> Map this project with featwise.

If the agent asks for permission to run `featwise.py`, allow it. Without that, the rules are not installed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/2-map-dark.png">
  <img src="docs/images/2-map-light.png" width="680" alt="Chat: the user asks to map the project, and the agent reports Featwise active with 4 modules, 0 flows, 5 module connections, 8 source files mapped, 0 missed">
</picture>

It worked if you see `Featwise active` and `0 missed`. You can check it yourself at any time:

```sh
python3 docs/ai/featwise.py check
```

Commit the result so the map is available on other computers.

### 3. Ask for changes as usual

You do not need to mention Featwise again. In this example the request is only about orders, and the agent also fixes payments and reports:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/3-change-dark.png">
  <img src="docs/images/3-change-light.png" width="680" alt="Chat: the user asks for a cancelled status on orders, and the agent changes Orders, Payments, and Reports, then updates the docs and tests">
</picture>

If the agent's report does not mention other modules, ask: "Did you check the other modules?"

The text in the images comes from real runs with Claude Sonnet on an 8-file example project. "…" marks where text was cut. This is one example; the comparison is in [Test results](#test-results).

## What it adds to your project

| File | Contents |
|---|---|
| `docs/ai/README.md` | Index of modules and the words users say |
| `docs/ai/modules/` | Business rules, code locations, and connected modules |
| `docs/ai/flows/` | Flows that cross several modules |
| `docs/ai/log/` | Change log, one file per month |
| `docs/ai/featwise.py` | Search and check tool, no dependencies |
| `AGENTS.md` | The Featwise rules block; your other rules stay as they are |

The map is written in the language your project already uses.

## Commands

| Command | Purpose |
|---|---|
| `find "cannot clock out"` | The matching module and the modules it could affect |
| `affected` | Modules whose files changed and other modules to check |
| `check` | Broken links, unmapped files, and connections without a reason |

Prefix them with `python3 docs/ai/featwise.py`. The rules in `AGENTS.md` tell the agent to run them.

## Supported agents

Codex, OpenCode, GitHub Copilot, and Antigravity read `AGENTS.md`. Claude Code reads it directly when there is no `CLAUDE.md`; if there is one, add the line `@AGENTS.md` to it.

## Test results

Tested on 23 December 2026 with Claude Sonnet on two Laravel applications (attendance and invoicing). Each run was a new chat that built one feature, 7 runs per condition. The agent could not run tests; they were run afterwards.

| | Without | With |
|---|---|---|
| Module pages and log updated without being asked | 0 of 7 | 7 of 7 |
| Report names other modules that were checked | 0 of 7 | 6 of 7 |
| All related tests pass | 6 of 7 | 5 of 7 |
| Average cost | $0.52 | $0.54 |
| Average tool calls | 39 | 47 |

These runs used the Indonesian version, when the skill was still called Petakode, and four of the seven used rules from before the last revision. The English version has only been tried on the example project above. The runs without the skill had no map to update, so the first row shows that the rules are followed, not a difference in ability.

What this shows: changes were always recorded, and checks of other modules were almost always reported. What it does **not** show: token savings or more correct code. The sample is small, and agents other than Claude Code have not been tested on tasks.

## Development

```sh
tests/run.sh
```

## License

[MIT](LICENSE), except the videos in `docs/videos`: their voice was made with [ElevenLabs](https://elevenlabs.io) and is for non-commercial use only.
