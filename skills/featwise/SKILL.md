---
name: featwise
description: Creates and maintains a project map in docs/ai/ so AI agents find the right module, understand the goal of a request, check connected modules, and record changes. Use when the user asks to map a codebase, create or update docs/ai, build a project knowledge base or docs for AI agents, install Featwise, or complains that the AI does not understand the project or only fixes one module. Juga untuk permintaan berbahasa Indonesia seperti "petakan project ini" atau "AI hanya memperbaiki satu modul".
---

# Featwise

The result is three things in the user's repository: a map in `docs/ai/`, the tool `docs/ai/featwise.py`, and working rules in `AGENTS.md`. Those rules act in every chat, including in agents that do not have this skill installed.

Write the map in the language the project already uses for its docs and UI, and talk to the user in their language.

## 1. Look at the project

Check `git status`, the instruction files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`), and `docs/ai/`. Then pick one:

- **No map yet:** do sections 2 to 6.
- **An older map without Featwise:** do section 2, then complete the existing pages. Do not rewrite content that is still correct.
- **Featwise already installed:** run `python3 docs/ai/featwise.py check`, then `affected <last commit that touched docs/ai>`, and fix only the pages it names.
- **The user only wants a review:** run `check` and compare a few pages with the source. Report without changing files.

## 2. Install

Run from the root of the user's repository, with the path to this skill's folder:

```sh
python3 <skill-folder>/scripts/featwise.py init
```

The command is safe to repeat and does not overwrite existing rules or indexes. Follow up on its messages:

- **`CLAUDE.md` or `GEMINI.md` does not import `@AGENTS.md`:** add the line `@AGENTS.md` at the top. Claude Code does not read `AGENTS.md` when a `CLAUDE.md` exists. If the file is a copy of `AGENTS.md`, move any unique rules over and leave only that line, because copies go stale and contradict each other. Do not create either file if it does not exist.
- **`AGENTS.md` already has an older docs policy:** merge it so there are not two policies.
- **A file is in `.gitignore`:** tell the user the map only works on this computer.

## 3. Identify modules from the source

Start from routes, menus, and manifests, not from guessing at folder names. A module is an area users recognize, such as "Attendance" or "Invoices", not a technical layer such as "Controllers". Small projects usually need 3–6 modules, medium ones 6–12.

Shared code such as layouts, helpers, and configuration goes into its own module, for example `FOUNDATION`. List files that need no mapping in `docs/ai/featwise.json`: `{"ignore": ["legacy/**"]}`.

Do not read `.env`, credentials, database dumps, or user data. Do not run migrations, seeders, or commands that change data.

## 4. Write the pages

Read [references/pages.md](references/pages.md) for the format of module pages, flows, the index, and the log. Two parts decide whether the map is useful:

- **`Terms:`** holds the words users say, such as menu names, buttons, statuses, and everyday names. `find` uses it to translate a request into a module.
- **`## Connected modules`** holds the modules affected when this one changes, with a concrete reason. Find them by searching the whole repo for uses of this module's models, tables, statuses, services, and components. A reason like "they are related" does not help; write what breaks and where.

Write each connection on one side only. The tool shows it from both directions.

Write only what you have seen in the source. Mark anything uncertain as not verified. Do not document what a single search would reveal; prefer business rules, connections, and pitfalls that file names do not show. Keep each page under 12 KB.

## 5. Test the map

1. `python3 docs/ai/featwise.py check` must pass.
2. Run `find` with 3 sentences the way a user would write them, for different features. If the module is wrong, fix `Terms:`.
3. Take an old commit that touched several files and compare `find <one of its paths>` with the other files in that commit. If another module does not show up, a connection is missing.

## 6. Report

Show the result line of `check` as it is, as proof of installation, along with the `find` examples you tried, the parts not verified, and the files changed. Do not commit or push unless asked. Do not promise token savings, because the result depends on the project and the task.
