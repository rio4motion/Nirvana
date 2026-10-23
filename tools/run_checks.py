"""Run Nirvana's automated checks in order and print one pass/fail summary.

    .venv\\Scripts\\python.exe -X utf8 tools\\run_checks.py            # six Python-side checks
    .venv\\Scripts\\python.exe -X utf8 tools\\run_checks.py --browser  # then the six Edge suites

Checks run one at a time; browser suites share the system clipboard and must never
overlap. Every check runs even after an earlier failure. Full output is saved under
.tools/checks/<timestamp>/. The exit code is 0 only when every check passed.
This runner only calls the existing tools; it does not change project files.
"""
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import argparse, json, os, re, shutil, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[1]
LOG_ROOT = ROOT / '.tools' / 'checks'
PYTHON = [sys.executable, '-X', 'utf8']
TIMEOUT = 1800
BROWSER_SUITES = ['clarity', 'm3', 'stabilization', 'sprint', 'calls', 'overnight']
# Count lines printed by the browser suites, e.g. "Editor browser checks: 43 passed"
# or "Overnight Edge browser: 33 checks passed". PASS lines are per-assertion.
# The clarity and m3 suites both rerun the original editor suite first, so totals
# count each label once.
BROWSER_COUNT = re.compile(r'^(?!PASS )(.*?)\b(\d+) (?:checks )?passed')


@dataclass
class Check:
    name: str
    command: list
    summary: list = field(default_factory=list)  # regexes selecting summary lines
    note: object = None                          # optional callable adding a fact after a pass
    browser: bool = False
    timeout: float = TIMEOUT


@dataclass
class Result:
    check: Check
    passed: bool
    seconds: float
    summary: list
    log: Path
    returncode: object


def catalog_entries():
    data = json.loads((ROOT / 'nirvana' / 'data' / 'instructions.json').read_text(encoding='utf-8'))
    return f'{len(data["instructions"])} catalog entries'


def build_checks(browser=False):
    tool = lambda name, *args: PYTHON + [str(ROOT / 'tools' / name), *args]
    checks = [
        Check('python-tests', PYTHON + ['-m', 'unittest', 'discover', '-s', 'tests'],
              [r'^Ran \d+ tests? in', r'^(OK|FAILED)\b']),
        Check('luau-fixtures', tool('verify_luau.py'), [r'^Official Luau syntax:', r'FAIL']),
        Check('coverage-probes', tool('verify_coverage.py'), [r'^Coverage probes:']),
        Check('catalog-sync', tool('build_catalog.py', '--check'), [r'catalog'], catalog_entries),
        Check('bilingual-examples', tool('build_sprint_examples.py', '--check'), [r'parity|match']),
        Check('guide-programs', tool('verify_sprint_docs.py'), [r'^Documentation:']),
    ]
    if browser:
        node = shutil.which('node') or 'node'
        checks += [Check(f'edge-{suite}', [node, str(ROOT / 'tools' / f'verify_editor_{suite}.cjs')],
                         [BROWSER_COUNT.pattern], browser=True, timeout=600)
                   for suite in BROWSER_SUITES]
    return checks


def summarize(check, output):
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    chosen = [line for line in lines if any(re.search(p, line) for p in check.summary)]
    return chosen or lines[-1:]


def run_check(check, log_dir):
    # Output goes straight to the log file, not a pipe: a pipe held open by a
    # grandchild (editor server, Edge) could block after a timeout on Windows.
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    log = log_dir / f'{check.name}.log'
    raw = log_dir / f'{check.name}.output'
    start = time.perf_counter()
    problem = ''
    with raw.open('wb') as sink:
        try:
            process = subprocess.Popen(check.command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                                       stdout=sink, stderr=subprocess.STDOUT)
        except OSError as error:
            process, problem = None, f'Could not start {check.command[0]}: {error}'
        if process:
            try:
                process.wait(timeout=check.timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                problem = f'Timed out after {check.timeout} seconds.'
    returncode = process.returncode if process and not problem else None
    seconds = time.perf_counter() - start
    output = raw.read_bytes().decode('utf-8', 'replace') + (f'\n{problem}\n' if problem else '')
    raw.unlink()
    passed = returncode == 0
    summary = summarize(check, output)
    if not passed:
        summary = summary[-3:] + ([f'exit code {returncode}'] if returncode is not None else [])
    elif check.note:
        summary = summary + [check.note()]
    log.write_text(f'command: {subprocess.list2cmdline(check.command)}\ncwd: {ROOT}\n'
                   f'exit code: {returncode}\nseconds: {seconds:.1f}\n\n{output}', encoding='utf-8')
    return Result(check, passed, seconds, summary, log, returncode)


def run_checks(checks, log_dir, out=None):
    out = out or sys.stdout
    log_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for number, check in enumerate(checks, 1):
        print(f'[{number}/{len(checks)}] {check.name} ...', file=out, flush=True)
        result = run_check(check, log_dir)
        print(f'      {"PASS" if result.passed else "FAIL"}  {result.seconds:.1f}s  '
              + ' | '.join(result.summary), file=out, flush=True)
        results.append(result)
    return results


def report(results, log_dir, out=None):
    out = out or sys.stdout
    width = max(len(r.check.name) for r in results)
    lines = ['', 'Summary']
    lines += [f'  {"PASS" if r.passed else "FAIL"}  {r.check.name:<{width}}  {r.seconds:7.1f}s  '
              + ' | '.join(r.summary) for r in results]
    browser = [r for r in results if r.check.browser]
    if browser:
        counts = {m[1].strip(): int(m[2]) for r in browser for line in r.summary
                  if (m := BROWSER_COUNT.match(line))}
        lines.append(f'  Distinct Edge checks: {sum(counts.values())} from {len(counts)} suite results '
                     f'in {len(browser)} scripts (a suite rerun by several scripts counts once)')
    failed = [r for r in results if not r.passed]
    lines.append(f'{len(results) - len(failed)} of {len(results)} checks passed'
                 + (f'; failed: {", ".join(r.check.name for r in failed)}' if failed else '') + '.')
    lines.append(f'Logs: {log_dir}')
    lines.append('These are automated checks; they do not verify behavior in Roblox Studio.')
    text = '\n'.join(lines)
    print(text, file=out, flush=True)
    (log_dir / 'summary.txt').write_text(text.lstrip() + '\n', encoding='utf-8')
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--browser', action='store_true',
                        help='also run the six Edge editor suites, one at a time (uses the clipboard)')
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(errors='replace')
    log_dir = LOG_ROOT / datetime.now().strftime('%Y%m%d-%H%M%S')
    results = run_checks(build_checks(args.browser), log_dir)
    return report(results, log_dir)


if __name__ == '__main__':
    sys.exit(main())
