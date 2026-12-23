#!/usr/bin/env python3
"""Petakode: peta modul untuk AI agent. Hanya butuh Python 3.9+ dan git.

  init              pasang docs/ai/ dan aturan di AGENTS.md (aman diulang)
  find KATA|PATH    modul yang cocok beserta modul yang terhubung
  affected [REF]    modul yang terkena perubahan sejak REF (default HEAD)
  check             periksa peta: tautan, cakupan file, hubungan, ukuran aturan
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
# Antigravity memotong file aturan di atas 24.000 byte.
RULE_LIMIT = 24_000
START, END = '<!-- petakode:start -->', '<!-- petakode:end -->'
STOPWORDS = set('yang dan atau untuk dari pada dengan ini itu ada tidak bisa saat jika agar karena sudah belum '
                'saya mau tolong buat buatkan tambah ubah hapus perbaiki fitur halaman bug error '
                'the and for with from this that add fix page'.split())

RULES = START + '''
## Petakode: pahami tujuan, cek modul terkait, catat perubahan

Peta project ada di [docs/ai/README.md](docs/ai/README.md). Source tetap acuan utama; jika peta berbeda dari source, ikuti source dan perbaiki petanya.

**Sebelum mengubah kode**

1. Jalankan `python3 docs/ai/petakode.py find "<kata dari permintaan pengguna atau path file>"`. Baca halaman modul utama, lalu bagian yang relevan dari modul terhubung.
2. Tulis singkat ke pengguna: tujuan permintaan, modul utama, dan modul lain yang bisa terdampak. Tanya hanya jika ada dua arti yang hasilnya berbeda.
3. Cari semua pemakai fungsi, kolom, status, atau teks yang akan diubah di seluruh repo, termasuk di tes dan modul lain. Peta bisa ketinggalan.

**Setelah mengubah kode**

4. Jalankan `python3 docs/ai/petakode.py affected`. Buka source tiap modul di bawah "Periksa juga" dan pastikan masih benar, termasuk role lain, laporan, dan ekspor.
5. Perbarui docs dalam tugas yang sama:

   | Perubahan | Docs |
   |---|---|
   | Teks, styling, format, komentar, hanya tes | Tidak perlu |
   | Bug fix tanpa route, halaman, kolom, status, izin, atau file baru | Satu entri log |
   | Menambah, mengubah, atau menghapus route, halaman, kolom, relasi, status, izin, validasi, atau file | Halaman modul (termasuk "Terhubung ke modul"), alur, dan satu entri log |

   Log: `docs/ai/log/YYYY-MM.md`, entri terbaru di atas, judul `## YYYY-MM-DD — modul: perubahan`, lalu satu baris `- Diubah:`, `- Alasan:`, `- Sisa:`.
6. Jalankan `python3 docs/ai/petakode.py check`, lalu tes modul utama dan modul terhubung. Jika tes tidak bisa dijalankan, baca tes yang memakai kode yang diubah dan sesuaikan bila perilakunya memang berubah.
7. Di laporan akhir, sebutkan modul lain yang diperiksa dan hasilnya. Bedakan yang diuji dari yang hanya dibaca.

Jangan menulis rahasia atau data pengguna di docs. Log dan indeks besar dicari dengan grep, tidak dibaca utuh.
''' + END

INDEX = '''# Peta project

<!-- Isi: tujuan project, stack, dan pola arsitektur dalam beberapa baris. -->

## Modul

| Modul | Istilah pengguna |
|---|---|

## Alur utama

| Alur | Isi |
|---|---|

## Belum terpetakan atau belum diverifikasi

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


def section(text, title):
    found = re.search(rf'^## {re.escape(title)}[ \t]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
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
        self.coverage = re.findall(r'^- `([^`]+)`', section(self.text, 'Cakupan file'), re.M)

    def links(self, text=None):
        """Tautan lokal sebagai pasangan (teks target, path). Contoh di dalam kode dilewati."""
        text = re.sub(r'```.*?```|`[^`\n]*`', '', self.text if text is None else text, flags=re.S)
        for target in re.findall(r'\[[^\]\n]+\]\(([^)\s]+)\)', text):
            parts = urlsplit(target.strip('<>'))
            if not parts.scheme and not parts.netloc and parts.path:
                yield target, (self.path.parent / unquote(parts.path)).resolve()

    def connections(self):
        """Pasangan (path modul, alasan) dari bagian "Terhubung ke modul"."""
        for line in re.findall(r'^- .+', section(self.text, 'Terhubung ke modul'), re.M):
            reason = re.sub(r'^- \[[^\]]+\]\([^)]+\)[\s:,.–—-]*', '', line).strip()
            for _, target in self.links(line):
                yield target, reason
                break

    def score(self, wanted):
        terms = re.search(r'^Istilah:.*(?:\n(?!\n|#).+)*', self.text, re.M)
        heading = re.search(r'^# .+', self.text, re.M)
        strong = words(' '.join([self.path.stem.replace('_', ' ').replace('-', ' '),
                                 heading.group(0) if heading else '', terms.group(0) if terms else '']))
        return 5 * len(wanted & strong) + len(wanted & words(self.text))


class Project:
    def __init__(self, root):
        self.root, self.docs = root, root / 'docs/ai'
        config = self.docs / 'petakode.json'
        try:
            self.ignore = IGNORE + (json.loads(read(config)).get('ignore', []) if config.is_file() else [])
        except (json.JSONDecodeError, AttributeError) as error:
            fail(f'docs/ai/petakode.json tidak valid: {error}')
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
            fail(f'Commit atau branch tidak ditemukan: {ref}')
        # --no-renames: file yang dipindah muncul di lokasi lama dan baru.
        changed = git(self.root, 'diff', '--name-only', '--no-renames', '-z', ref, '--').stdout.split('\0')
        added = git(self.root, 'ls-files', '--others', '--exclude-standard', '-z').stdout.split('\0')
        return sorted({path for path in changed + added if self.is_source(path)})

    def owners(self, path):
        return [page for page in self.pages if any(matches(pattern, path) for pattern in page.coverage)]

    def connected(self, mains):
        """Modul yang terhubung dari atau ke `mains`, beserta alasannya."""
        found, main_paths = {}, {page.path for page in mains}
        for page in self.modules.values():
            for target, reason in page.connections():
                if page.path in main_paths and target in self.modules and target not in main_paths:
                    found.setdefault(target, []).append(reason)
                elif target in main_paths and page.path not in main_paths:
                    found.setdefault(page.path, []).append(reason)
        return [(self.modules[path], list(dict.fromkeys(filter(None, reasons)))) for path, reasons in sorted(found.items())]

    def print_shared(self, path, owners):
        """File bersama atau belum dipetakan: halamannya dan modul yang menyebut path atau nama class-nya."""
        name = path.rsplit('/', 1)[-1].split('.')[0]
        mention = re.escape(path) + (rf'|\b{re.escape(name)}\b' if re.search(r'[a-z][A-Z]', name) else '')
        pages = ', '.join(f'docs/ai/{page.name}' for page in owners)
        modules = [f'docs/ai/{page.name}' for page in self.modules.values() if re.search(mention, page.text)]
        print(f'{path}: bukan milik satu modul, ' + (f'dipetakan di {pages}' if pages else 'belum dipetakan'))
        if modules:
            print('Modul yang menyebutnya: ' + ', '.join(modules))

    def print_related(self, mains, title):
        related = self.connected(mains)
        if related:
            print(f'\n{title}')
            for page, reasons in related:
                print(f'- docs/ai/{page.name}: {"; ".join(reasons)}')
        paths = {page.path for page in mains}
        flows = [flow for flow in self.flows if any(target in paths for _, target in flow.links())]
        if flows:
            print('\nAlur yang melewati modul ini:')
            print('\n'.join(f'- docs/ai/{flow.name}' for flow in flows))


def command_init(root):
    docs = root / 'docs/ai'
    for folder in ('modules', 'flows', 'log'):
        (docs / folder).mkdir(parents=True, exist_ok=True)
    tool = docs / 'petakode.py'
    if tool.resolve() != Path(__file__).resolve():
        shutil.copyfile(__file__, tool)
    today = date.today()
    for path, text in ((docs / 'README.md', INDEX), (docs / f'log/{today:%Y-%m}.md', f'# Log {today:%Y-%m}\n')):
        if not path.exists():
            path.write_text(text, encoding='utf-8')
            print(f'Dibuat: {path.relative_to(root).as_posix()}')
    agents = root / 'AGENTS.md'
    text = read(agents) if agents.is_file() else ''
    if START in text and END in text:
        text = text[:text.index(START)] + RULES + text[text.index(END) + len(END):]
    else:
        text = (text.rstrip('\n') + '\n\n' if text.strip() else '') + RULES + '\n'
    agents.write_text(text, encoding='utf-8')
    print('Terpasang: docs/ai/petakode.py dan aturan Petakode di AGENTS.md')
    for name in ('CLAUDE.md', 'GEMINI.md'):
        path = root / name
        if path.is_file() and not re.search(r'^@(\./)?AGENTS\.md\s*$', read(path), re.M):
            print(f'Perhatian: {name} belum memuat @AGENTS.md, jadi aturan Petakode bisa tidak terbaca.')
    for path in ('AGENTS.md', 'docs/ai/README.md'):
        if git(root, 'check-ignore', '-q', path).returncode == 0:
            print(f'Perhatian: {path} masuk .gitignore, jadi hanya berlaku di komputer ini.')
    print('Berikutnya: isi halaman modul, lalu jalankan `python3 docs/ai/petakode.py check`.')
    return 0


def command_find(project, query):
    text = ' '.join(query)
    paths = [part[2:] if part.startswith('./') else part for part in text.split() if '/' in part]
    owners = {path: project.owners(path) for path in paths}
    mains = [page for page in project.modules.values() if any(page in pages for pages in owners.values())]
    # File yang tidak dimiliki modul: tunjukkan halamannya, jangan menebak modul dari nama filenya.
    shared = [path for path in paths if not any(page.is_module for page in owners[path])
              and (owners[path] or (project.root / path).is_file())]
    for path in shared:
        project.print_shared(path, owners[path])
    others = []
    if shared and not mains:
        text = ' '.join(part for part in text.split() if part.removeprefix('./') not in shared)
        if not words(text):
            print('\nFile ini bisa dipakai banyak modul: cari pemakainya di seluruh source.')
            return 0
    if not mains:
        wanted = words(text)
        ranked = sorted(((page.score(wanted), page) for page in project.modules.values()),
                        key=lambda pair: (-pair[0], pair[1].name))
        ranked = [(score, page) for score, page in ranked if score]
        mains = [page for _, page in ranked[:1]]
        others = [page for score, page in ranked[1:4] if score * 2 >= ranked[0][0]]
    if not mains:
        print('Tidak ada modul yang cocok. Cari langsung di source, lalu tambahkan istilah atau modulnya ke peta.')
        return 0
    for page in mains:
        print(f'Modul utama: docs/ai/{page.name}')
    if others:
        print('Mungkin juga: ' + ', '.join(f'docs/ai/{page.name}' for page in others))
    project.print_related(mains, 'Modul terhubung yang bisa terdampak:')
    print('\nPeta bisa ketinggalan: cari juga pemakai simbol yang akan diubah di seluruh source.')
    return 0


def command_affected(project, ref):
    changed = project.changed_files(ref)
    if not changed:
        print('Tidak ada file source yang berubah.')
        return 0
    touched, unmapped = {}, []
    for path in changed:
        owners = project.owners(path)
        for page in owners:
            touched.setdefault(page.path, (page, []))[1].append(path)
        if not owners:
            unmapped.append(path)
    if touched:
        print('Halaman yang file-nya berubah:')
        for page, paths in touched.values():
            print(f'- docs/ai/{page.name}')
            print('\n'.join(f'  {path}' for path in paths))
    if unmapped:
        print('\nBelum masuk cakupan modul mana pun:')
        print('\n'.join(f'  {path}' for path in unmapped))
    project.print_related([page for page, _ in touched.values() if page.is_module],
                          'Periksa juga (terhubung dengan modul yang berubah):')
    return 0


def command_check(project):
    root, files, errors = project.root, project.source_files(), []
    if not project.modules:
        errors.append('Belum ada halaman modul di docs/ai/modules/.')
    agents = root / 'AGENTS.md'
    if not agents.is_file() or START not in read(agents):
        errors.append('Aturan Petakode belum ada di AGENTS.md; jalankan init.')
    for page in project.pages + ([Page(agents, root)] if agents.is_file() else []):
        errors += [f'{page.name}: tautan rusak: {target}' for target, path in page.links() if not path.exists()]
    for page in project.pages:
        errors += [f'{page.name}: pola tidak cocok dengan file mana pun: {pattern}' for pattern in page.coverage
                   if not any(matches(pattern, path) for path in files)]
    for page in project.modules.values():
        if not page.coverage:
            errors.append(f'{page.name}: bagian "Cakupan file" kosong')
        if not re.search(r'^- .+', section(page.text, 'Terhubung ke modul'), re.M):
            errors.append(f'{page.name}: bagian "Terhubung ke modul" kosong')
        errors += [f'{page.name}: hubungan ke {target.stem} belum diberi alasan'
                   for target, reason in page.connections() if not reason]
    unmapped = [path for path in files if not project.owners(path)]
    if project.modules:
        errors += [f'Belum masuk cakupan modul mana pun: {path}' for path in unmapped]
    for name in ('AGENTS.md', 'CLAUDE.md', 'GEMINI.md'):
        path = root / name
        if path.is_file() and path.stat().st_size > RULE_LIMIT:
            errors.append(f'{name}: {path.stat().st_size} byte, melewati batas {RULE_LIMIT}')
    if errors:
        print('\n'.join(errors))
    links = sum(1 for page in project.modules.values() for _ in page.connections())
    print(f'{"BELUM LENGKAP" if errors else "Petakode aktif"}: {len(project.modules)} modul, {len(project.flows)} alur, '
          f'{links} hubungan antarmodul, {len(files) - len(unmapped)} file source terpetakan, {len(unmapped)} terlewat.')
    return 1 if errors else 0


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', type=Path, help='root repository (default: dari folder kerja)')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('init')
    commands.add_parser('check')
    commands.add_parser('find').add_argument('query', nargs='+')
    commands.add_parser('affected').add_argument('ref', nargs='?', default='HEAD')
    options = parser.parse_args()
    found = git(options.root or Path.cwd(), 'rev-parse', '--show-toplevel')
    if found.returncode:
        fail('Folder ini bukan repository git.')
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
