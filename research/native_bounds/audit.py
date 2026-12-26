"""Check emitted proof data against both ELF files and an independent source interpreter."""
from pathlib import Path
import hashlib
import json
import operator
import subprocess
import sys

def command(*args):
    return subprocess.check_output(args, text=True)

def elf(path):
    # Translate link-time symbol addresses to file offsets in the .text section.
    sections = command('objdump','-h',path).splitlines()
    section, = [line.split() for line in sections if line.split()[1:2] == ['.text']]
    symbols = {}
    for line in command('nm','-n',path).splitlines():
        cols = line.split()
        if len(cols) == 3 and cols[1] == 'T':
            symbols[cols[2]] = int(cols[0],16) - int(section[3],16) + int(section[5],16)
    data = path.read_bytes()
    assert symbols['begin_step'] == symbols['advance_bit']
    assert symbols['begin_output'] == symbols['decision']
    return [list(data[symbols['begin_'+tag]:symbols['end_'+tag]]) for tag in ('step','output')]

def compute(ops,x,bit):
    table = dict(addl=operator.add, imull=operator.mul, andl=operator.and_,
                 xorl=operator.xor, shrl=operator.rshift)
    for line in ops:
        op, operands = line.split()
        a, dest = operands.split(',')
        assert dest == '%eax'
        k = bit if a == '%esi' else int(a.removeprefix('$'))
        x = table[op](x,k) % 2**32
    return x

def audit(i,ops):
    base = Path('out') / str(i)
    record = base.with_suffix('.json').read_bytes()
    obj = json.loads(record)
    p = obj['image']
    assert p == elf(Path(str(base)+'g++')) == elf(Path(str(base)+'clang++'))
    m = obj['rounds'][-1]
    r = obj['link']
    lean = Path('out/Cases.lean').read_text().split('namespace Case'+str(i)+'\n')[1].split('end Case')[0]
    def flat(a):
        return str(a).lower().replace(' ','')
    def pairs(xs):
        return flat(list(map(tuple,xs)))
    assert 'def p : Image := ⟨'+flat(p[0])+','+flat(p[1])+'⟩\n' in lean
    assert 'def m : Model := ⟨'+pairs(m['T'])+','+flat(list(map(bool,m['F'])))+'⟩\n' in lean
    assert 'def r : Link := '+pairs(r)+'\n' in lean
    # Source-level reachable product, without using the byte decoder.
    stack = [(0,0)]
    seen = set()
    while stack:
        x,q = stack.pop()
        if (x,q) in seen:
            continue
        seen.add((x,q))
        assert bool(compute(ops[1],x,0)) == m['F'][q]
        for bit in range(2):
            stack.append((compute(ops[0],x,bit),m['T'][q][bit]))
    assert sorted(seen) == sorted(map(tuple,r))
    assert len({x for x,q in seen}) == obj['bound']
    # Reachability and distinct continuation signatures force the learned size.
    def step(q,w):
        for a in w:
            q=m['T'][q][int(a)]
        return q
    assert [step(0,w) for w in m['R']] == list(range(len(m['T'])))
    assert len({tuple(m['F'][step(q,z)] for z in m['W']) for q in range(len(m['T']))}) == len(m['T'])
    return hashlib.sha256(record).hexdigest()

panel = json.loads(Path(sys.argv[1]).read_text())
digests = [audit(i,ops) for i,ops in enumerate(panel)]
if len(sys.argv)>2:
    assert digests == Path(sys.argv[2]).read_text().splitlines()
print('ELF, certificate, source product, separation and records PASS',len(panel))
