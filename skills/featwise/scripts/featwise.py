#!/usr/bin/env python3
"""Featwise: a module map for AI agents. Needs only Python 3.9+ and git.

  init               install docs/ai/ and the rules in AGENTS.md (safe to repeat)
  find WORDS|PATH    matching module and the modules connected to it
  affected [REF]     modules touched by changes since REF (default HEAD)
  check              verify the map: links, file coverage, connections, rule size
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit

EXTENSIONS = ('.php', '.js', '.mjs', '.cjs', '.ts', '.jsx', '.tsx', '.vue', '.svelte', '.css', '.scss',
              '.py', '.rb', '.go', '.rs', '.java', '.kt', '.swift', '.dart', '.cs', '.sql')
IGNORE = ['vendor/**', 'node_modules/**', 'public/**', 'dist/**', 'build/**', 'storage/**', 'docs/**',
          'bootstrap/cache/**', '.*/**']
# Antigravity truncates rule files above 24,000 bytes.
RULE_LIMIT = 24_000
START, END = '<!-- featwise:start -->', '<!-- featwise:end -->'
# Headings the tool reads, in English or Indonesian.
TERMS = r'(?:Terms|Istilah)'
FILES, CONNECTED = ('Files', 'Cakupan file'), ('Connected modules', 'Terhubung ke modul')
STOPWORDS = set('yang dan atau untuk dari pada dengan ini itu ada tidak bisa saat jika agar karena sudah belum '
                'saya mau tolong buat buatkan tambah ubah hapus perbaiki fitur halaman bug error '
                'the and for with from this that not can cannot when does doesn work add fix make change update remove '
                'delete create new page feature'.split())

RULES = START + '''
## Featwise: understand the goal, check connected modules, record changes

The project map is at [docs/ai/README.md](docs/ai/README.md). Source code stays the authority: if the map disagrees with it, follow the source and fix the map.

**Before changing code**

1. Run `python3 docs/ai/featwise.py find "<words from the user's request, or a file path>"`. Read the main module page, then the relevant parts of the connected modules.
2. Tell the user briefly: the goal of the request, the main module, and the other modules it could affect. Ask only when two readings would lead to different results.
3. Search the whole repo, including tests and other modules, for every use of the function, column, status, or text you will change. The map can be out of date.

**After changing code**

4. Run `python3 docs/ai/featwise.py affected`. Open the source of each module under "Also check" and make sure it is still right, including other roles, reports, and exports.
5. Update the docs in the same task:

   | Change | Docs |
   |---|---|
   | Text, styling, formatting, comments, tests only | None |
   | Bug fix with no new route, page, column, status, permission, or file | One log entry |
   | Adding, changing, or removing a route, page, column, relation, status, permission, validation, or file | Module page (including its connections), flow, and one log entry |

   Log: `docs/ai/log/YYYY-MM.md`, newest entry first, titled `## YYYY-MM-DD — module: change`, then one line each for what changed, why, and what is left.
6. Run `python3 docs/ai/featwise.py check`, then the tests of the main and connected modules. If you cannot run tests, read the ones that use the changed code and update them where behavior changed on purpose.
7. In the final report, name the other modules you checked and the result. Separate what you tested from what you only read.

Keep the docs in the language they already use, and answer in the user's language. Never write secrets or user data in the docs. Search the log and large indexes with grep instead of reading them whole.
''' + END

INDEX = '''# Project map

<!-- Fill in: project goal, stack, and architecture in a few lines. -->

## Modules

| Module | Words users say |
|---|---|

## Main flows

| Flow | Contents |
|---|---|

## Not mapped or not verified yet

'''


def fail(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def git(root, *arguments):
    return subprocess.run(['git', '-C', str(root), *arguments], capture_output=True, text=True, encoding='utf-8')


def read(path):
    return path.read_text(encoding='utf-8')


def matches(pattern, path):
    parts = re.split(r'(\*\*|\*)', pattern)
    regex = ''.join({'**': '.*', '*': '[^/]*'}.get(part, re.escape(part)) for part in parts)
    return re.fullmatch(regex, path) is not None


def section(text, titles):
    names = '|'.join(map(re.escape, titles))
    found = re.search(rf'^## (?:{names})[ \t]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    return found.group(1) if found else ''


def words(text):
    return {word for word in re.findall(r'\w{3,}', text.lower()) if word not in STOPWORDS}


class Page:
    def __init__(self, path, docs):
        self.path = path
        self.name = path.relative_to(docs).as_posix()
        self.text = read(path)
        self.is_module = path.parent == docs / 'modules' and path.stem.lower() != 'readme'
        self.is_flow = path.parent == docs / 'flows' and path.stem.lower() != 'readme'
        self.coverage = re.findall(r'^- `([^`]+)`', section(self.text, FILES), re.M)

    def links(self, text=None):
        """Local links as (target text, path) pairs. Examples inside code are skipped."""
        text = re.sub(r'```.*?```|`[^`\n]*`', '', self.text if text is None else text, flags=re.S)
        for target in re.findall(r'\[[^\]\n]+\]\(([^)\s]+)\)', text):
            parts = urlsplit(target.strip('<>'))
            if not parts.scheme and not parts.netloc and parts.path:
                yield target, (self.path.parent / unquote(parts.path)).resolve()

    def connections(self):
        """(module path, reason) pairs from the connected modules section."""
        for line in re.findall(r'^- .+', section(self.text, CONNECTED), re.M):
            reason = re.sub(r'^- \[[^\]]+\]\([^)]+\)[\s:,.–—-]*', '', line).strip()
            for _, target in self.links(line):
                yield target, reason
                break

    def score(self, wanted):
        terms = re.search(rf'^{TERMS}:.*(?:\n(?!\n|#).+)*', self.text, re.M)
        heading = re.search(r'^# .+', self.text, re.M)
        strong = words(' '.join([self.path.stem.replace('_', ' ').replace('-', ' '),
                                 heading.group(0) if heading else '', terms.group(0) if terms else '']))
        return 5 * len(wanted & strong) + len(wanted & words(self.text))


class Project:
    def __init__(self, root):
        self.root, self.docs = root, root / 'docs/ai'
        config = self.docs / 'featwise.json'
        try:
            self.ignore = IGNORE + (json.loads(read(config)).get('ignore', []) if config.is_file() else [])
        except (json.JSONDecodeError, AttributeError) as error:
            fail(f'docs/ai/featwise.json is not valid: {error}')
        self.pages = [Page(path, self.docs) for path in sorted(self.docs.rglob('*.md'))]
        self.modules = {page.path: page for page in self.pages if page.is_module}
        self.flows = [page for page in self.pages if page.is_flow]

    def is_source(self, path):
        return path.endswith(EXTENSIONS) and not any(matches(pattern, path) for pattern in self.ignore)

    def source_files(self):
        listed = git(self.root, 'ls-files', '-z', '--cached', '--others', '--exclude-standard').stdout.split('\0')
        return sorted({path for path in listed if self.is_source(path) and (self.root / path).is_file()})

    def changed_files(self, ref):
        if git(self.root, 'rev-parse', '--verify', '--quiet', ref + '^{commit}').returncode:
            if ref == 'HEAD':
                return self.source_files()
            fail(f'No such commit or branch: {ref}')
        # --no-renames: a moved file shows up at both its old and new location.
        changed = git(self.root, 'diff', '--name-only', '--no-renames', '-z', ref, '--').stdout.split('\0')
        added = git(self.root, 'ls-files', '--others', '--exclude-standard', '-z').stdout.split('\0')
        return sorted({path for path in changed + added if self.is_source(path)})

    def owners(self, path):
        return [page for page in self.pages if any(matches(pattern, path) for pattern in page.coverage)]

    def connected(self, mains):
        """Modules connected from or to `mains`, with the reasons."""
        found, main_paths = {}, {page.path for page in mains}
        for page in self.modules.values():
            for target, reason in page.connections():
                if page.path in main_paths and target in self.modules and target not in main_paths:
                    found.setdefault(target, []).append(reason)
                elif target in main_paths and page.path not in main_paths:
                    found.setdefault(page.path, []).append(reason)
        return [(self.modules[path], list(dict.fromkeys(filter(None, reasons)))) for path, reasons in sorted(found.items())]

    def print_shared(self, path, owners):
        """Shared or unmapped file: its page and the modules that mention its path or class name."""
        name = path.rsplit('/', 1)[-1].split('.')[0]
        mention = re.escape(path) + (rf'|\b{re.escape(name)}\b' if re.search(r'[a-z][A-Z]', name) else '')
        pages = ', '.join(f'docs/ai/{page.name}' for page in owners)
        modules = [f'docs/ai/{page.name}' for page in self.modules.values() if re.search(mention, page.text)]
        print(f'{path}: not owned by one module, ' + (f'mapped in {pages}' if pages else 'not mapped yet'))
        if modules:
            print('Modules that mention it: ' + ', '.join(modules))

    def print_related(self, mains, title):
        related = self.connected(mains)
        if related:
            print(f'\n{title}')
            for page, reasons in related:
                print(f'- docs/ai/{page.name}: {"; ".join(reasons)}')
        paths = {page.path for page in mains}
        flows = [flow for flow in self.flows if any(target in paths for _, target in flow.links())]
        if flows:
            print('\nFlows through these modules:')
            print('\n'.join(f'- docs/ai/{flow.name}' for flow in flows))


def command_init(root):
    docs = root / 'docs/ai'
    for folder in ('modules', 'flows', 'log'):
        (docs / folder).mkdir(parents=True, exist_ok=True)
    tool = docs / 'featwise.py'
    if tool.resolve() != Path(__file__).resolve():
        shutil.copyfile(__file__, tool)
    today = date.today()
    for path, text in ((docs / 'README.md', INDEX), (docs / f'log/{today:%Y-%m}.md', f'# Log {today:%Y-%m}\n')):
        if not path.exists():
            path.write_text(text, encoding='utf-8')
            print(f'Created: {path.relative_to(root).as_posix()}')
    agents = root / 'AGENTS.md'
    text = read(agents) if agents.is_file() else ''
    if START in text and END in text:
        text = text[:text.index(START)] + RULES + text[text.index(END) + len(END):]
    else:
        text = (text.rstrip('\n') + '\n\n' if text.strip() else '') + RULES + '\n'
    agents.write_text(text, encoding='utf-8')
    print('Installed: docs/ai/featwise.py and the Featwise rules in AGENTS.md')
    for name in ('CLAUDE.md', 'GEMINI.md'):
        path = root / name
        if path.is_file() and not re.search(r'^@(\./)?AGENTS\.md\s*$', read(path), re.M):
            print(f'Warning: {name} does not import @AGENTS.md, so the Featwise rules may never be read.')
    for path in ('AGENTS.md', 'docs/ai/README.md'):
        if git(root, 'check-ignore', '-q', path).returncode == 0:
            print(f'Warning: {path} is in .gitignore, so it only works on this computer.')
    print('Next: write the module pages, then run `python3 docs/ai/featwise.py check`.')
    return 0


def command_find(project, query):
    text = ' '.join(query)
    paths = [part[2:] if part.startswith('./') else part for part in text.split() if '/' in part]
    owners = {path: project.owners(path) for path in paths}
    mains = [page for page in project.modules.values() if any(page in pages for pages in owners.values())]
    # Files no module owns: point to their page instead of guessing a module from the file name.
    shared = [path for path in paths if not any(page.is_module for page in owners[path])
              and (owners[path] or (project.root / path).is_file())]
    for path in shared:
        project.print_shared(path, owners[path])
    others = []
    if shared and not mains:
        text = ' '.join(part for part in text.split() if part.removeprefix('./') not in shared)
        if not words(text):
            print('\nMany modules may use this file: search the whole source for its callers.')
            return 0
    if not mains:
        wanted = words(text)
        ranked = sorted(((page.score(wanted), page) for page in project.modules.values()),
                        key=lambda pair: (-pair[0], pair[1].name))
        ranked = [(score, page) for score, page in ranked if score]
        mains = [page for _, page in ranked[:1]]
        others = [page for score, page in ranked[1:4] if score * 2 >= ranked[0][0]]
    if not mains:
        print('No matching module. Search the source directly, then add the terms or the module to the map.')
        return 0
    for page in mains:
        print(f'Main module: docs/ai/{page.name}')
    if others:
        print('Possibly also: ' + ', '.join(f'docs/ai/{page.name}' for page in others))
    project.print_related(mains, 'Connected modules that could be affected:')
    print('\nThe map can be out of date: also search the whole source for uses of what you will change.')
    return 0


def command_affected(project, ref):
    changed = project.changed_files(ref)
    if not changed:
        print('No source files changed.')
        return 0
    touched, unmapped = {}, []
    for path in changed:
        owners = project.owners(path)
        for page in owners:
            touched.setdefault(page.path, (page, []))[1].append(path)
        if not owners:
            unmapped.append(path)
    if touched:
        print('Pages whose files changed:')
        for page, paths in touched.values():
            print(f'- docs/ai/{page.name}')
            print('\n'.join(f'  {path}' for path in paths))
    if unmapped:
        print('\nNot covered by any module:')
        print('\n'.join(f'  {path}' for path in unmapped))
    project.print_related([page for page, _ in touched.values() if page.is_module],
                          'Also check (connected to the changed modules):')
    return 0


def command_check(project):
    root, files, errors = project.root, project.source_files(), []
    if not project.modules:
        errors.append('No module pages in docs/ai/modules/ yet.')
    agents = root / 'AGENTS.md'
    if not agents.is_file() or START not in read(agents):
        errors.append('The Featwise rules are missing from AGENTS.md; run init.')
    for page in project.pages + ([Page(agents, root)] if agents.is_file() else []):
        errors += [f'{page.name}: broken link: {target}' for target, path in page.links() if not path.exists()]
    for page in project.pages:
        errors += [f'{page.name}: pattern matches no file: {pattern}' for pattern in page.coverage
                   if not any(matches(pattern, path) for path in files)]
    for page in project.modules.values():
        if not page.coverage:
            errors.append(f'{page.name}: "{FILES[0]}" section is empty')
        if not re.search(r'^- .+', section(page.text, CONNECTED), re.M):
            errors.append(f'{page.name}: "{CONNECTED[0]}" section is empty')
        errors += [f'{page.name}: connection to {target.stem} has no reason'
                   for target, reason in page.connections() if not reason]
    unmapped = [path for path in files if not project.owners(path)]
    if project.modules:
        errors += [f'Not covered by any module: {path}' for path in unmapped]
    for name in ('AGENTS.md', 'CLAUDE.md', 'GEMINI.md'):
        path = root / name
        if path.is_file() and path.stat().st_size > RULE_LIMIT:
            errors.append(f'{name}: {path.stat().st_size} bytes, over the {RULE_LIMIT} limit')
    if errors:
        print('\n'.join(errors))
    links = sum(1 for page in project.modules.values() for _ in page.connections())
    print(f'{"INCOMPLETE" if errors else "Featwise active"}: {len(project.modules)} modules, {len(project.flows)} flows, '
          f'{links} module connections, {len(files) - len(unmapped)} source files mapped, {len(unmapped)} missed.')
    return 1 if errors else 0


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', type=Path, help='repository root (default: from the working directory)')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('init')
    commands.add_parser('check')
    commands.add_parser('find').add_argument('query', nargs='+')
    commands.add_parser('affected').add_argument('ref', nargs='?', default='HEAD')
    options = parser.parse_args()
    found = git(options.root or Path.cwd(), 'rev-parse', '--show-toplevel')
    if found.returncode:
        fail('This folder is not a git repository.')
    root = Path(found.stdout.strip()).resolve()
    if options.command == 'init':
        return command_init(root)
    project = Project(root)
    if options.command == 'find':
        return command_find(project, options.query)
    if options.command == 'affected':
        return command_affected(project, options.ref)
    return command_check(project)


if __name__ == '__main__':
    sys.exit(main())
