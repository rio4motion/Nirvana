"""The unified check runner reports failures correctly, using stub checks only.

These tests never call the real checks: tools/run_checks.py runs this suite, so a
real run from here would recurse. Stubs are tiny Python commands in a temp folder.
"""
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('run_checks', ROOT / 'tools' / 'run_checks.py')
run_checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_checks)


def stub(name, code, **options):
    return run_checks.Check(name, [sys.executable, '-c', code], **options)


class CheckRunnerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.logs = Path(folder.name)

    def run_stubs(self, checks):
        out = io.StringIO()
        results = run_checks.run_checks(checks, self.logs, out)
        code = run_checks.report(results, self.logs, out)
        return results, code, out.getvalue()

    def test_all_passing_checks_exit_zero(self):
        results, code, text = self.run_stubs([stub('first', 'print("Ran 2 tests in 0.1s")', summary=[r'^Ran ']),
                                              stub('second', 'print("all good")')])
        self.assertEqual(code, 0)
        self.assertTrue(all(r.passed for r in results))
        self.assertEqual(results[0].summary, ['Ran 2 tests in 0.1s'])
        self.assertEqual(results[1].summary, ['all good'])  # falls back to the last line
        self.assertIn('2 of 2 checks passed.', text)

    def test_failure_gives_nonzero_exit_and_later_checks_still_run(self):
        results, code, text = self.run_stubs([
            stub('broken', 'import sys; print("FAILED (failures=1)"); sys.exit(3)', summary=[r'^FAILED']),
            stub('after', 'print("still ran")')])
        self.assertNotEqual(code, 0)
        self.assertEqual([r.passed for r in results], [False, True])
        self.assertEqual(results[0].returncode, 3)
        self.assertEqual(results[0].summary, ['FAILED (failures=1)', 'exit code 3'])
        self.assertIn('FAIL  broken', text)
        self.assertIn('1 of 2 checks passed; failed: broken.', text)

    def test_missing_program_is_reported_as_failure(self):
        missing = run_checks.Check('missing', [str(self.logs / 'no-such-program.exe')])
        results, code, _ = self.run_stubs([missing])
        self.assertNotEqual(code, 0)
        self.assertFalse(results[0].passed)
        self.assertIsNone(results[0].returncode)
        self.assertIn('Could not start', results[0].summary[-1])

    def test_timeout_is_reported_as_failure(self):
        slow = stub('slow', 'import time; print("started", flush=True); time.sleep(30)', timeout=1)
        results, code, _ = self.run_stubs([slow])
        self.assertNotEqual(code, 0)
        self.assertLess(results[0].seconds, 20)
        self.assertIn('Timed out after 1 seconds.', results[0].summary[-1])
        self.assertIn('started', results[0].log.read_text(encoding='utf-8'))

    def test_logs_keep_full_output_and_summary(self):
        results, _, _ = self.run_stubs([stub('chatty', 'print("line one"); print("ţ line two")')])
        log = results[0].log.read_text(encoding='utf-8')
        self.assertIn('exit code: 0', log)
        self.assertIn('line one', log)
        self.assertIn('ţ line two', log)  # Romanian text survives
        self.assertIn('1 of 1 checks passed.', (self.logs / 'summary.txt').read_text(encoding='utf-8'))
        self.assertEqual(sorted(p.name for p in self.logs.iterdir()), ['chatty.log', 'summary.txt'])

    def test_checks_run_one_at_a_time(self):
        marks = self.logs / 'marks.txt'
        code = ('import sys, time; f = open(sys.argv[1], "a"); f.write("start\\n"); f.flush(); '
                'time.sleep(0.3); f.write("end\\n"); f.close()')
        checks = [run_checks.Check(f'edge-{n}', [sys.executable, '-c', code, str(marks)], browser=True)
                  for n in range(3)]
        self.run_stubs(checks)
        self.assertEqual(marks.read_text().split(), ['start', 'end'] * 3)

    def test_browser_counts_total_distinct_suites_once(self):
        clarity = stub('edge-clarity', 'print("PASS 5 things"); print("Editor browser checks: 43 passed, 0 failed.");'
                       'print("Clarity Edge browser: 13 checks passed. No Studio execution.")',
                       summary=[run_checks.BROWSER_COUNT.pattern], browser=True)
        m3 = stub('edge-m3', 'print("Editor browser checks: 43 passed, 0 failed.");'
                  'print("M3 Edge browser: 16 checks passed.")',
                  summary=[run_checks.BROWSER_COUNT.pattern], browser=True)
        overnight = stub('edge-overnight', 'print("Overnight Edge browser: 33 checks passed.")',
                         summary=[run_checks.BROWSER_COUNT.pattern], browser=True)
        results, _, text = self.run_stubs([clarity, m3, overnight])
        self.assertEqual(len(results[0].summary), 2)  # PASS lines are not counts
        # The original 43-check suite runs inside both clarity and m3; count it once.
        self.assertIn('Distinct Edge checks: 105 from 4 suite results in 3 scripts', text)

    def test_check_list_order_and_browser_option(self):
        names = [c.name for c in run_checks.build_checks()]
        self.assertEqual(names, ['python-tests', 'luau-fixtures', 'coverage-probes', 'catalog-sync',
                                 'bilingual-examples', 'guide-programs'])
        with_browser = run_checks.build_checks(browser=True)
        self.assertEqual([c.name for c in with_browser][:6], names)
        self.assertEqual([c.name for c in with_browser][6:],
                         ['edge-clarity', 'edge-m3', 'edge-stabilization', 'edge-sprint', 'edge-calls',
                          'edge-overnight'])
        self.assertTrue(all(c.command[:3] == [sys.executable, '-X', 'utf8'] for c in with_browser[:6]))

    def test_main_returns_nonzero_when_a_check_fails(self):
        failing = [stub('ok', 'print("fine")'), stub('bad', 'raise SystemExit(1)')]
        with mock.patch.object(run_checks, 'build_checks', return_value=failing), \
             mock.patch.object(run_checks, 'LOG_ROOT', self.logs), \
             mock.patch('sys.stdout', new_callable=io.StringIO):
            self.assertEqual(run_checks.main([]), 1)
        with mock.patch.object(run_checks, 'build_checks', return_value=failing[:1]), \
             mock.patch.object(run_checks, 'LOG_ROOT', self.logs / 'second'), \
             mock.patch('sys.stdout', new_callable=io.StringIO):
            self.assertEqual(run_checks.main([]), 0)


if __name__ == '__main__':
    unittest.main()
