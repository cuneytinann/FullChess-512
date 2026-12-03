#!/usr/bin/env python3
"""One command to check every version after a change to the source.

    python3 tools/check.py            # quick: about a minute; run it after every edit
    python3 tools/check.py full       # everything, perft to depth 4: about 25 minutes on 2 cores
    python3 tools/check.py quick --only fullchess,fullchess-light   # some versions only
    python3 tools/check.py --save-sizes                        # accept current sizes as baseline

Steps:
  1. build.sh rebuilds every version; the size of each one is compared with tools/sizes.txt
     (the last accepted sizes), so a change shows at once how many bytes it won or lost.
  2. Every version is tested, as a boot sector (where it fits) and as a DOS .COM, against
     python-chess:
       perft      the program's own move generator on the 6 standard perft positions
                  (+ Position 4 mirrored): depth 3 (quick) / 4 (full)
       targeted   castling in every condition, en passant, promotions, mate, stalemate,
                  the 50-move rule (two-player versions)
       random     random games with illegal attempts mixed in (fuzz.py / botfuzz.py)
       keys       wrong, missing and stray keys; recovery with Enter (inputfuzz.py)
       promotion  every key code as the promotion key (promokeys.py / botpromo.py)
  3. A table of results; exit status 0 only if everything passed.
Needs: nasm, python3, pip install unicorn chess"""
import os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIZES = os.path.join(HERE, 'sizes.txt')


def variants():
    """(name, source, flags, boot .bin path or None, .com path) from the lines of build.sh."""
    out = []
    for line in open(os.path.join(ROOT, 'build.sh')):
        m = re.match(r'^b\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+\.asm)\s*(.*)$', line.strip())
        if m:
            binp, d, dos, src, flags = m.groups()
            out.append((os.path.basename(binp), src, flags.split(), binp + '.bin', f'{d}/{dos}.com'))
    return out


def build():
    r = subprocess.run(['bash', os.path.join(ROOT, 'build.sh')], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr); sys.exit('build failed')
    sizes = {}
    for line in r.stdout.splitlines():
        m = re.match(r'^(\S+)\.bin\s+boot\s+(\S+)\s+\S+\s+(\d+)', line)
        if m:
            sizes[os.path.basename(m.group(1))] = (m.group(2), m.group(3))
    return sizes


def jump_warnings():
    """NASM silently turns an out-of-range conditional jump into 'jcc +3 / jmp near' (5 bytes)
    when the cpu is below 386. That costs 3 bytes and is easy to miss: report it."""
    import tempfile
    out = []
    with tempfile.TemporaryDirectory() as d:
        for name, src, flags, binp, com in variants():
            for extra in ([], ['-Dboot']):
                lst = os.path.join(d, 'x.lst')
                r = subprocess.run(['nasm', '-f', 'bin', *extra, *flags, os.path.join(ROOT, 'src', src),
                                    '-o', os.path.join(d, 'x.bin'), '-l', lst], capture_output=True)
                if r.returncode:
                    continue                                   # does not fit: nothing to check
                for line in open(lst, errors='replace'):
                    if re.search(r'\s7[0-9A-F]03E9[0-9A-F]{4}\s', line):
                        out.append(f'{name}{" (boot)" if extra else " (.COM)"}: line {line.split()[0]}: '
                                   f'short jump out of range, NASM made it 5 bytes')
    return out


def size_table(sizes, save):
    old = {}
    if os.path.exists(SIZES):
        for line in open(SIZES):
            p = line.split()
            if len(p) == 3 and not line.startswith('#'):
                old[p[0]] = (p[1], p[2])
    def fmt(new, was):
        if was is None or new == was: return f'{new:>13}'
        try: return f'{new:>8} ({int(new) - int(was):+d})'
        except ValueError: return f'{new:>8} (was {was})'
    print(f'{"version":16} {"boot code":>13} {"free":>5} {"DOS .COM":>13}')
    for name, (boot, com) in sizes.items():
        o = old.get(name, (None, None))
        free = str(510 - int(boot)) if boot.isdigit() else '-'
        print(f'{name:16} {fmt(boot, o[0])} {free:>5} {fmt(com, o[1])}')
    if save:
        with open(SIZES, 'w') as f:
            f.write('# version  boot-code-bytes  dos-com-bytes   (written by check.py --save-sizes)\n')
            for name, (boot, com) in sizes.items():
                f.write(f'{name} {boot} {com}\n')
        print('sizes saved to tools/sizes.txt')


def jobs_for(name, src, flags, binp, com, full):
    """Test commands for one version: list of (label, argv, env)."""
    py = sys.executable
    t = lambda tool: os.path.join(HERE, tool)
    cpu = 'cpu' in src
    ply = next((int(f.split('=')[1]) for f in flags if f.startswith('-DPLY=')), 2)
    out = []
    for kind, path in (('boot', binp), ('dos', com)):
        if not os.path.exists(os.path.join(ROOT, path)):
            continue                                   # does not fit in the boot sector
        prog = os.path.join(ROOT, path)
        boot = ['--boot'] if kind == 'boot' else []
        env = {'BOARDSRC': 'screen', 'PROMOMAP': 'letters'}
        if kind == 'boot': env['BOOTREGS'] = 'hostile'
        if '-DFLIP' in flags: env['FLIP'] = '1'
        if '-DFIFTY' in flags: env['FIFTY'] = '100'
        if '-DLIGHT' in flags or cpu: env['LIGHT'] = '1'
        if cpu: env.update({'ALPHA': 'br', 'SPIN': '1', 'BOT': '1'})
        lab = f'{name}.{"bin" if kind == "boot" else "com"}'
        pflags = flags + (['-Dboot'] if kind == 'boot' else [])
        depth = '4' if full and (not cpu or ply <= 2) else '3'
        out.append((lab, 'perft', [py, t('perft.py'), os.path.join(ROOT, 'src', src), *pflags, '--depth', depth,
                                   '--verify', '2', '--quiet', '--same-as', prog], env))
        n = lambda q, f: str(f if full else q)
        if cpu:
            # the 3- and 4-ply computers think for a long time: in quick mode only perft for them
            slow = {'MAXINSN': '6000000000' if ply == 3 else '40000000000'} if ply >= 3 else {}
            if ply <= 2 or full:
                g = n(3, 30 if ply <= 2 else 6 if ply == 3 else 4)
                out.append((lab, 'random', [py, t('botfuzz.py'), prog, g, '217', *boot], {**env, **slow}))
            if full and ply <= 2:
                out.append((lab, 'random/mate', [py, t('botfuzz.py'), prog, '20', '219', *boot], {**env, 'MATEPREF': '1'}))
            if ply <= 2 or (full and ply == 3):
                out.append((lab, 'promotion', [py, t('botpromo.py'), prog, *boot], {**env, **slow}))
            if ply <= 2:
                out.append((lab, 'keys', [py, t('inputfuzz.py'), prog, n(3, 12), '31', *boot], env))
        else:
            out.append((lab, 'targeted', [py, t('targeted.py'), prog, *boot], env))
            out.append((lab, 'random', [py, t('fuzz.py'), prog, n(4, 40), '213', '--bias', *boot], env))
            if '-DFIFTY' in flags and full:
                out.append((lab, 'random/quiet', [py, t('fuzz.py'), prog, '40', '207', *boot], {**env, 'QUIET': '0.98'}))
            out.append((lab, 'keys', [py, t('inputfuzz.py'), prog, n(4, 20), '29', *boot], env))
            out.append((lab, 'promotion', [py, t('promokeys.py'), prog, *boot], env))
    return out


def run_job(job):
    lab, test, argv, env = job
    t = time.time()
    r = subprocess.run(argv, capture_output=True, text=True, env={**os.environ, **env}, cwd=HERE)
    last = (r.stdout.strip().splitlines() or [''])[-1]
    return lab, test, r.returncode == 0, last, time.time() - t, r.stdout + r.stderr


def main(argv):
    full = 'full' in argv
    save = '--save-sizes' in argv
    only = None
    if '--only' in argv:
        only = set(argv[argv.index('--only') + 1].split(','))
    jobs_n = os.cpu_count() or 2
    if '--jobs' in argv:
        jobs_n = int(argv[argv.index('--jobs') + 1])
    t0 = time.time()
    sizes = build()
    size_table(sizes, save)
    for w in jump_warnings():
        print('WARNING', w)
    if save and not ('quick' in argv or full):
        return 0
    jobs = []
    for v in variants():
        if only and v[0] not in only:
            continue
        jobs += jobs_for(*v, full)
    print(f'\n{len(jobs)} tests, {"full" if full else "quick"}, {jobs_n} at a time ...', flush=True)
    results = []
    with ThreadPoolExecutor(jobs_n) as ex:
        for res in ex.map(run_job, sorted(jobs, key=lambda j: j[1] != 'perft')):
            results.append(res)
            lab, test, ok, last, dt, _ = res
            if not ok:
                print(f'FAIL {lab:16} {test:12} {last}', flush=True)
    bad = [r for r in results if not r[2]]
    print(f'\n{"version":16} {"test":12} result')
    for lab, test, ok, last, dt, _ in sorted(results):
        print(f'{lab:16} {test:12} {"ok  " if ok else "FAIL"} {dt:5.0f} s  {last[:90]}')
    for lab, test, ok, last, dt, log in bad:
        print(f'\n--- {lab} {test} ---\n{log[-3000:]}')
    print(f'\n{len(results) - len(bad)} of {len(results)} tests passed  [{time.time() - t0:.0f} s]')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
