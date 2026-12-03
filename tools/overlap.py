#!/usr/bin/env python3
"""Machine-code overlap between two programs, addresses ignored.

Reads two NASM listings (each with the matching binary next to it: x.lst + x.bin), keeps the
instructions (data lines such as db/dw/times are skipped), takes their real bytes from the
binary and disassembles each one with ndisasm. Branch targets become REL, and numbers that point
into the program's own image become ADR, so code that only differs in addresses still matches.
Prints the runs of at least N identical instructions (default 4) with the bytes they cover in
the first program, and the longest run of identical raw bytes.

Usage:
  nasm -f bin -Dboot -DLIGHT src/fullchess.asm -o a.bin -l a.lst
  nasm -f bin other.asm -o b.bin -l b.lst
  python3 tools/overlap.py a.lst 0x7c00 512 b.lst 0x7c00 512 [N]
  (org and image size of each program: boot sector 0x7c00, .COM 0x100 and the file size)

Used on 3 December 2026 against every Toledo Atomchess build (boot, HACK, COM, Reloaded); the
results are in docs/DEVLOG.tr.md. Needs nasm/ndisasm.
"""
import re
import subprocess
import sys

DATA = {'db', 'dw', 'dd', 'times', 'resb', 'resw', 'align', 'incbin'}
BRANCH = re.compile(r'^(j\w+|call|loop\w*|jcxz)\b')


def parse(lst):
    """[offset, bytes, source] for every instruction line of a NASM listing."""
    out, prev = [], None
    for line in open(lst, errors='replace'):
        line = line.rstrip('\n')
        m = re.match(r'^\s*\d+\s+([0-9A-F]{8})\s+([0-9A-F\[\]()]+)(-?)\s*(.*)$', line)
        if not m:
            m2 = re.match(r'^\s*\d+\s+([0-9A-F\[\]()]+)(-?)\s*$', line)
            if m2 and prev is not None:                    # continuation of a long line
                prev[1].extend(bytes.fromhex(re.sub(r'[\[\]()]', '', m2.group(1))))
            continue
        if 'rep>' in line:                                 # <rep n> padding
            prev = None
            continue
        src = re.sub(r'^<\d+>\s*', '', m.group(4))
        src = re.sub(r';.*', '', src).strip()
        body = re.sub(r'^[\w.$]+:\s*', '', src)            # drop a label
        tok = body.split()[0].lower() if body.split() else ''
        if tok in DATA or (src and src.split()[0].lower() in DATA):
            prev = None
            continue
        try:
            b = bytearray(bytes.fromhex(re.sub(r'[\[\]()]', '', m.group(2))))
        except ValueError:
            prev = None
            continue
        prev = [int(m.group(1), 16), b, body]
        out.append(prev)
    return out


def real_bytes(ins, binpath, org):
    """Relocated operands appear section-relative in the listing: take the bytes from the binary."""
    data = open(binpath, 'rb').read()
    for i in ins:
        off = i[0]
        i[1] = bytearray(data[off:off + len(i[1])])
        i[0] = off + org
    return ins


def norm(ins, org, size):
    addr, b, _ = ins
    r = subprocess.run(['ndisasm', '-b', '16', '-o', str(addr), '-'], input=bytes(b),
                       capture_output=True)
    lines = [l for l in r.stdout.decode().strip().split('\n') if l.strip()]
    txt = ' | '.join(re.sub(r'^\S+\s+\S+\s+', '', l).strip() for l in lines)
    if BRANCH.match(txt):
        return BRANCH.match(txt).group(1) + ' REL'
    return re.sub(r'0x[0-9a-fA-F]+',
                  lambda mm: 'ADR' if org <= int(mm.group(0), 16) < org + size else mm.group(0), txt)


def main():
    if len(sys.argv) < 7:
        sys.exit(__doc__)
    a_lst, a_org, a_size, b_lst, b_org, b_size = sys.argv[1:7]
    n = int(sys.argv[7]) if len(sys.argv) > 7 else 4
    a_org, a_size, b_org, b_size = (int(x, 0) for x in (a_org, a_size, b_org, b_size))
    A = real_bytes(parse(a_lst), a_lst[:-4] + '.bin', a_org)
    B = real_bytes(parse(b_lst), b_lst[:-4] + '.bin', b_org)
    An = [norm(i, a_org, a_size) for i in A]
    Bn = [norm(i, b_org, b_size) for i in B]
    L = [[0] * (len(Bn) + 2) for _ in range(len(An) + 2)]
    for i in range(1, len(An) + 1):
        for j in range(1, len(Bn) + 1):
            if An[i - 1] == Bn[j - 1]:
                L[i][j] = L[i - 1][j - 1] + 1
    covered, runs = [False] * len(An), []
    for i in range(1, len(An) + 1):
        for j in range(1, len(Bn) + 1):
            k = L[i][j]
            if k >= n and L[i + 1][j + 1] != k + 1:        # maximal run ends here
                runs.append((i - k, j - k, k))
                for t in range(i - k, i):
                    covered[t] = True
    cov = sum(len(A[t][1]) for t in range(len(A)) if covered[t])
    code = sum(len(x[1]) for x in A)
    ab = b''.join(bytes(x[1]) for x in A)
    bb = b''.join(bytes(x[1]) for x in B)
    best, prev = (0, 0), [0] * (len(bb) + 1)
    for i in range(1, len(ab) + 1):
        row = [0] * (len(bb) + 1)
        for j in range(1, len(bb) + 1):
            if ab[i - 1] == bb[j - 1]:
                row[j] = prev[j - 1] + 1
                if row[j] > best[0]:
                    best = (row[j], i)
        prev = row
    print(f'instructions: {len(A)} ({code} B of code) / {len(B)}; '
          f'runs of {n}+ identical instructions: {len(runs)}, {cov} B')
    print(f'longest identical byte run: {best[0]} B: {ab[best[1] - best[0]:best[1]].hex(" ")}')
    for i, j, k in sorted(set(runs), key=lambda r: -r[2]):
        nb = sum(len(A[t][1]) for t in range(i, i + k))
        print(f'  {k} instructions, {nb} B at {A[i][0]:#06x} / {B[j][0]:#06x}: ' + ' / '.join(An[i:i + k]))


if __name__ == '__main__':
    main()
