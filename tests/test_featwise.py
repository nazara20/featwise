"""Behavior tests for featwise.py in a temporary git repository."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/featwise/scripts/featwise.py'

SCHEDULE = '''# Schedule

Terms: assignment letter, shift, activity

## Files

- `app/Schedule*.php`

## Connected modules

- [Attendance](ATTENDANCE.md): shift hours decide when the check-in button opens
'''
ATTENDANCE = '''# Attendance

Terms: check in, check out, clock out

## Files

- `app/Attendance.php`
- `views/attendance/**`

## Connected modules

- None: it only receives data from other modules
'''


class FeatwiseTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.git('init', '-q')
        self.write('app/Schedule.php', '<?php // schedule')
        self.write('app/Attendance.php', '<?php // attendance')
        self.write('views/attendance/form/out.blade.php', 'out')

    def git(self, *arguments):
        subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=test', '-c', 'user.email=test@example.test',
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
        self.write('docs/ai/modules/SCHEDULE.md', SCHEDULE)
        self.write('docs/ai/modules/ATTENDANCE.md', ATTENDANCE)
        self.write('docs/ai/README.md', '# Index\n\n[Schedule](modules/SCHEDULE.md) [Attendance](modules/ATTENDANCE.md)\n')

    # init
    def test_init_installs_tool_index_log_and_rules(self):
        code, output = self.run_tool('init')
        self.assertEqual(code, 0, output)
        self.assertTrue((self.root / 'docs/ai/featwise.py').is_file())
        self.assertTrue((self.root / 'docs/ai/README.md').is_file())
        self.assertIn('<!-- featwise:start -->', self.read('AGENTS.md'))

    def test_init_keeps_existing_rules_and_index_and_is_repeatable(self):
        self.write('AGENTS.md', '# My rules\n\nDo not touch X.\n')
        self.write('docs/ai/README.md', '# Old index\n')
        self.run_tool('init')
        first = self.read('AGENTS.md')
        self.run_tool('init')
        self.assertEqual(self.read('AGENTS.md'), first)
        self.assertIn('Do not touch X.', first)
        self.assertEqual(first.count('<!-- featwise:start -->'), 1)
        self.assertEqual(self.read('docs/ai/README.md'), '# Old index\n')

    def test_init_replaces_only_its_own_block(self):
        self.write('AGENTS.md', 'top\n\n<!-- featwise:start -->\nold-rules\n<!-- featwise:end -->\n\nbottom\n')
        self.run_tool('init')
        text = self.read('AGENTS.md')
        self.assertNotIn('old-rules', text)
        self.assertTrue(text.startswith('top\n') and text.endswith('bottom\n'))

    def test_init_warns_when_claude_or_gemini_file_does_not_import_rules(self):
        self.write('CLAUDE.md', '# Claude rules\n')
        self.write('GEMINI.md', '@AGENTS.md\n')
        _, output = self.run_tool('init')
        self.assertIn('CLAUDE.md does not import @AGENTS.md', output)
        self.assertNotIn('GEMINI.md does not', output)
        self.assertEqual(self.read('CLAUDE.md'), '# Claude rules\n')

    # check
    def test_check_passes_and_prints_proof(self):
        self.map_project()
        code, output = self.run_tool('check')
        self.assertEqual(code, 0, output)
        self.assertIn('2 modules', output)
        self.assertIn('3 source files mapped', output)

    def test_check_fails_before_anything_is_mapped(self):
        self.run_tool('init')
        code, output = self.run_tool('check')
        self.assertEqual(code, 1)
        self.assertIn('No module pages', output)

    def test_check_reports_unmapped_file_and_stale_pattern(self):
        self.map_project()
        self.write('app/New.php', '<?php')
        (self.root / 'app/Schedule.php').unlink()
        code, output = self.run_tool('check')
        self.assertEqual(code, 1)
        self.assertIn('Not covered by any module: app/New.php', output)
        self.assertIn('modules/SCHEDULE.md: pattern matches no file: app/Schedule*.php', output)

    def test_check_requires_connection_section(self):
        self.map_project()
        self.write('docs/ai/modules/ATTENDANCE.md', ATTENDANCE.split('## Connected')[0])
        code, output = self.run_tool('check')
        self.assertEqual(code, 1)
        self.assertIn('modules/ATTENDANCE.md: "Connected modules" section is empty', output)

    def test_check_reports_broken_link_and_connection_without_reason(self):
        self.map_project()
        self.write('docs/ai/modules/ATTENDANCE.md', ATTENDANCE.replace(
            '- None: it only receives data from other modules', '- [Schedule](SCHEDULE.md)\n- [Missing](MISSING.md): x'))
        code, output = self.run_tool('check')
        self.assertEqual(code, 1)
        self.assertIn('modules/ATTENDANCE.md: broken link: MISSING.md', output)
        self.assertIn('modules/ATTENDANCE.md: connection to SCHEDULE has no reason', output)

    def test_connection_reason_may_end_with_parenthesis(self):
        self.map_project()
        self.write('docs/ai/modules/SCHEDULE.md', SCHEDULE.replace('button opens', 'button opens (UTC)'))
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
        self.write('legacy/Old.php', '<?php')
        self.write('docs/ai/featwise.json', '{"ignore": ["legacy/**"]}')
        code, output = self.run_tool('check')
        self.assertEqual(code, 0, output)

    # find
    def test_find_by_user_words_shows_module_and_both_directions(self):
        self.map_project()
        _, output = self.run_tool('find', 'clock out button does not show')
        self.assertTrue(output.index('ATTENDANCE') < output.index('SCHEDULE'), output)
        self.assertIn('shift hours decide when the check-in button opens', output)

    def test_find_by_path(self):
        self.map_project()
        _, output = self.run_tool('find', 'views/attendance/form/out.blade.php')
        self.assertIn('Main module: docs/ai/modules/ATTENDANCE.md', output)

    def map_shared_code(self):
        self.map_project()
        self.write('app/SharedFilter.php', '<?php // check in filter')
        self.write('docs/ai/ARCHITECTURE.md', '# Architecture\n\n## Files\n\n- `app/SharedFilter.php`\n')

    def test_find_shared_file_points_to_its_page_without_guessing_a_module(self):
        self.map_shared_code()
        _, output = self.run_tool('find', 'app/SharedFilter.php')
        self.assertIn('docs/ai/ARCHITECTURE.md', output)
        self.assertNotIn('Main module', output)

    def test_find_shared_file_lists_modules_that_mention_it(self):
        self.map_shared_code()
        self.write('docs/ai/modules/SCHEDULE.md', SCHEDULE + '\nThe list uses `SharedFilter`.\n')
        _, output = self.run_tool('find', 'app/SharedFilter.php')
        self.assertIn('Modules that mention it: docs/ai/modules/SCHEDULE.md', output)

    def test_find_shared_file_with_user_words_still_shows_module(self):
        self.map_shared_code()
        _, output = self.run_tool('find', 'clock out fails in app/SharedFilter.php')
        self.assertIn('docs/ai/ARCHITECTURE.md', output)
        self.assertIn('Main module: docs/ai/modules/ATTENDANCE.md', output)

    def test_find_unmapped_file_says_so(self):
        self.map_project()
        self.write('app/New.php', '<?php // check in')
        _, output = self.run_tool('find', 'app/New.php')
        self.assertIn('not mapped yet', output)
        self.assertNotIn('Main module', output)

    def test_find_words_with_slash_are_not_a_path(self):
        self.map_project()
        _, output = self.run_tool('find', 'clock in/out')
        self.assertIn('Main module: docs/ai/modules/ATTENDANCE.md', output)

    def test_find_without_match_tells_agent_to_search_source(self):
        self.map_project()
        code, output = self.run_tool('find', 'zzzz')
        self.assertEqual(code, 0)
        self.assertIn('No matching module', output)

    def test_indonesian_headings_are_still_read(self):
        self.map_project()
        for name, text in (('SCHEDULE', SCHEDULE), ('ATTENDANCE', ATTENDANCE)):
            text = text.replace('Terms:', 'Istilah:').replace('## Files', '## Cakupan file')
            self.write(f'docs/ai/modules/{name}.md', text.replace('## Connected modules', '## Terhubung ke modul'))
        code, output = self.run_tool('check')
        self.assertEqual(code, 0, output)
        self.assertIn('1 module connections', output)
        _, output = self.run_tool('find', 'clock out')
        self.assertIn('Main module: docs/ai/modules/ATTENDANCE.md', output)

    # affected
    def test_affected_lists_changed_module_and_connected_module(self):
        self.map_project()
        self.git('add', '-A')
        self.git('commit', '-qm', 'first')
        self.write('app/Schedule.php', '<?php // changed')
        _, output = self.run_tool('affected')
        self.assertIn('docs/ai/modules/SCHEDULE.md', output)
        self.assertIn('  app/Schedule.php', output)
        self.assertIn('Also check', output)
        self.assertIn('docs/ai/modules/ATTENDANCE.md', output)

    def test_affected_reports_moved_file_at_both_places(self):
        self.map_project()
        self.git('add', '-A')
        self.git('commit', '-qm', 'first')
        self.git('mv', 'app/Schedule.php', 'app/Moved.php')
        _, output = self.run_tool('affected')
        self.assertIn('  app/Schedule.php', output)
        self.assertIn('Not covered by any module', output)
        self.assertIn('  app/Moved.php', output)

    def test_affected_works_before_first_commit(self):
        self.map_project()
        code, output = self.run_tool('affected')
        self.assertEqual(code, 0, output)
        self.assertIn('docs/ai/modules/SCHEDULE.md', output)


if __name__ == '__main__':
    unittest.main()
