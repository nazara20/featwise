"""Uji perilaku petakode.py di repository git sementara."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/petakode/scripts/petakode.py'

JADWAL = '''# Jadwal

Istilah: surat tugas, SPT, kegiatan

## Cakupan file

- `app/Jadwal*.php`

## Terhubung ke modul

- [Presensi](PRESENSI.md): jam jadwal menentukan kapan tombol absen terbuka
'''
PRESENSI = '''# Presensi

Istilah: absen, absen pulang

## Cakupan file

- `app/Presensi.php`
- `views/presensi/**`

## Terhubung ke modul

- Tidak ada: hanya menerima data dari modul lain
'''


class PetakodeTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.git('init', '-q')
        self.write('app/Jadwal.php', '<?php // jadwal')
        self.write('app/Presensi.php', '<?php // presensi')
        self.write('views/presensi/form/pulang.blade.php', 'pulang')

    def git(self, *arguments):
        subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=uji', '-c', 'user.email=uji@example.test',
                        *arguments], check=True, capture_output=True)

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')

    def read(self, path):
        return (self.root / path).read_text(encoding='utf-8')

    def run_tool(self, *arguments):
        result = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root), *arguments],
                                capture_output=True, text=True, encoding='utf-8')
        return result.returncode, result.stdout + result.stderr

    def map_project(self):
        self.run_tool('init')
        self.write('docs/ai/modules/JADWAL.md', JADWAL)
        self.write('docs/ai/modules/PRESENSI.md', PRESENSI)
        self.write('docs/ai/README.md', '# Indeks\n\n[Jadwal](modules/JADWAL.md) [Presensi](modules/PRESENSI.md)\n')

    # init
    def test_init_installs_tool_index_log_and_rules(self):
        code, output = self.run_tool('init')
        self.assertEqual(code, 0, output)
        self.assertTrue((self.root / 'docs/ai/petakode.py').is_file())
        self.assertTrue((self.root / 'docs/ai/README.md').is_file())
        self.assertIn('<!-- petakode:start -->', self.read('AGENTS.md'))

    def test_init_keeps_existing_rules_and_index_and_is_repeatable(self):
        self.write('AGENTS.md', '# Aturan saya\n\nJangan sentuh X.\n')
        self.write('docs/ai/README.md', '# Indeks lama\n')
        self.run_tool('init')
        first = self.read('AGENTS.md')
        self.run_tool('init')
        self.assertEqual(self.read('AGENTS.md'), first)
        self.assertIn('Jangan sentuh X.', first)
        self.assertEqual(first.count('<!-- petakode:start -->'), 1)
        self.assertEqual(self.read('docs/ai/README.md'), '# Indeks lama\n')

    def test_init_replaces_only_its_own_block(self):
        self.write('AGENTS.md', 'atas\n\n<!-- petakode:start -->\naturan-kuno\n<!-- petakode:end -->\n\nbawah\n')
        self.run_tool('init')
        text = self.read('AGENTS.md')
        self.assertNotIn('aturan-kuno', text)
        self.assertTrue(text.startswith('atas\n') and text.endswith('bawah\n'))

    def test_init_warns_when_claude_or_gemini_file_does_not_import_rules(self):
        self.write('CLAUDE.md', '# Aturan Claude\n')
        self.write('GEMINI.md', '@AGENTS.md\n')
        _, output = self.run_tool('init')
        self.assertIn('CLAUDE.md belum memuat @AGENTS.md', output)
        self.assertNotIn('GEMINI.md belum', output)
        self.assertEqual(self.read('CLAUDE.md'), '# Aturan Claude\n')

    # check
    def test_check_passes_and_prints_proof(self):
        self.map_project()
        code, output = self.run_tool('check')
        self.assertEqual(code, 0, output)
        self.assertIn('2 modul', output)
        self.assertIn('3 file source terpetakan', output)

    def test_check_fails_before_anything_is_mapped(self):
        self.run_tool('init')
        code, output = self.run_tool('check')
        self.assertEqual(code, 1)
        self.assertIn('Belum ada halaman modul', output)

    def test_check_reports_unmapped_file_and_stale_pattern(self):
        self.map_project()
        self.write('app/Baru.php', '<?php')
        (self.root / 'app/Jadwal.php').unlink()
        code, output = self.run_tool('check')
        self.assertEqual(code, 1)
        self.assertIn('Belum masuk cakupan modul mana pun: app/Baru.php', output)
        self.assertIn('modules/JADWAL.md: pola tidak cocok dengan file mana pun: app/Jadwal*.php', output)

    def test_check_requires_connection_section(self):
        self.map_project()
        self.write('docs/ai/modules/PRESENSI.md', PRESENSI.split('## Terhubung')[0])
        code, output = self.run_tool('check')
        self.assertEqual(code, 1)
        self.assertIn('modules/PRESENSI.md: bagian "Terhubung ke modul" kosong', output)

    def test_check_reports_broken_link_and_connection_without_reason(self):
        self.map_project()
        self.write('docs/ai/modules/PRESENSI.md', PRESENSI.replace(
            '- Tidak ada: hanya menerima data dari modul lain', '- [Jadwal](JADWAL.md)\n- [Hilang](HILANG.md): x'))
        code, output = self.run_tool('check')
        self.assertEqual(code, 1)
        self.assertIn('modules/PRESENSI.md: tautan rusak: HILANG.md', output)
        self.assertIn('modules/PRESENSI.md: hubungan ke JADWAL belum diberi alasan', output)

    def test_connection_reason_may_end_with_parenthesis(self):
        self.map_project()
        self.write('docs/ai/modules/JADWAL.md', JADWAL.replace('absen terbuka', 'absen terbuka (WITA)'))
        code, output = self.run_tool('check')
        self.assertEqual(code, 0, output)

    def test_check_reports_rule_file_over_limit(self):
        self.map_project()
        self.write('AGENTS.md', self.read('AGENTS.md') + 'a' * 24_000)
        code, output = self.run_tool('check')
        self.assertEqual(code, 1)
        self.assertIn('AGENTS.md', output)
        self.assertIn('24000', output)

    def test_config_ignore_excludes_files(self):
        self.map_project()
        self.write('legacy/Tua.php', '<?php')
        self.write('docs/ai/petakode.json', '{"ignore": ["legacy/**"]}')
        code, output = self.run_tool('check')
        self.assertEqual(code, 0, output)

    # find
    def test_find_by_user_words_shows_module_and_both_directions(self):
        self.map_project()
        _, output = self.run_tool('find', 'tombol absen pulang tidak muncul')
        self.assertTrue(output.index('PRESENSI') < output.index('JADWAL'), output)
        self.assertIn('jam jadwal menentukan kapan tombol absen terbuka', output)

    def test_find_by_path(self):
        self.map_project()
        _, output = self.run_tool('find', 'views/presensi/form/pulang.blade.php')
        self.assertIn('Modul utama: docs/ai/modules/PRESENSI.md', output)

    def map_shared_code(self):
        self.map_project()
        self.write('app/FilterBersama.php', '<?php // filter absen')
        self.write('docs/ai/ARSITEKTUR.md', '# Arsitektur\n\n## Cakupan file\n\n- `app/FilterBersama.php`\n')

    def test_find_shared_file_points_to_its_page_without_guessing_a_module(self):
        self.map_shared_code()
        _, output = self.run_tool('find', 'app/FilterBersama.php')
        self.assertIn('docs/ai/ARSITEKTUR.md', output)
        self.assertNotIn('Modul utama', output)

    def test_find_shared_file_lists_modules_that_mention_it(self):
        self.map_shared_code()
        self.write('docs/ai/modules/JADWAL.md', JADWAL + '\nDaftar disaring `FilterBersama`.\n')
        _, output = self.run_tool('find', 'app/FilterBersama.php')
        self.assertIn('Modul yang menyebutnya: docs/ai/modules/JADWAL.md', output)

    def test_find_shared_file_with_user_words_still_shows_module(self):
        self.map_shared_code()
        _, output = self.run_tool('find', 'absen pulang gagal di app/FilterBersama.php')
        self.assertIn('docs/ai/ARSITEKTUR.md', output)
        self.assertIn('Modul utama: docs/ai/modules/PRESENSI.md', output)

    def test_find_unmapped_file_says_so(self):
        self.map_project()
        self.write('app/Baru.php', '<?php // absen')
        _, output = self.run_tool('find', 'app/Baru.php')
        self.assertIn('belum dipetakan', output)
        self.assertNotIn('Modul utama', output)

    def test_find_words_with_slash_are_not_a_path(self):
        self.map_project()
        _, output = self.run_tool('find', 'absen masuk/pulang')
        self.assertIn('Modul utama: docs/ai/modules/PRESENSI.md', output)

    def test_find_without_match_tells_agent_to_search_source(self):
        self.map_project()
        code, output = self.run_tool('find', 'zzzz')
        self.assertEqual(code, 0)
        self.assertIn('Tidak ada modul yang cocok', output)

    # affected
    def test_affected_lists_changed_module_and_connected_module(self):
        self.map_project()
        self.git('add', '-A')
        self.git('commit', '-qm', 'awal')
        self.write('app/Jadwal.php', '<?php // berubah')
        _, output = self.run_tool('affected')
        self.assertIn('docs/ai/modules/JADWAL.md', output)
        self.assertIn('  app/Jadwal.php', output)
        self.assertIn('Periksa juga', output)
        self.assertIn('docs/ai/modules/PRESENSI.md', output)

    def test_affected_reports_moved_file_at_both_places(self):
        self.map_project()
        self.git('add', '-A')
        self.git('commit', '-qm', 'awal')
        self.git('mv', 'app/Jadwal.php', 'app/Pindah.php')
        _, output = self.run_tool('affected')
        self.assertIn('  app/Jadwal.php', output)
        self.assertIn('Belum masuk cakupan modul mana pun', output)
        self.assertIn('  app/Pindah.php', output)

    def test_affected_works_before_first_commit(self):
        self.map_project()
        code, output = self.run_tool('affected')
        self.assertEqual(code, 0, output)
        self.assertIn('docs/ai/modules/JADWAL.md', output)


if __name__ == '__main__':
    unittest.main()
