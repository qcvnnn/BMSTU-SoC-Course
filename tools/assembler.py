"""Two-pass assembler for the educational H32 Harvard ISA (no dependencies)."""
import argparse
import re
from pathlib import Path

OPS = dict(NOP=0, LI=1, LUI=2, ADD=3, SUB=4, AND=5, OR=6, XOR=7,
           NOT=8, SHL=9, SHR=10, LOAD=11, STORE=12, JMP=13, BEQ=14,
           BNE=15, BLTU=16, ADDI=17, SPEED_ACCEL=18, HALT=255)

def assemble(source):
    symbols, rows, pc = {}, [], 0
    for line_no, raw in enumerate(source.splitlines(), 1):
        line = raw.split(';')[0].strip()
        if not line:
            continue
        if ':' in line:
            label, line = line.split(':', 1)
            label = label.strip()
            if not re.fullmatch(r'[A-Za-z_]\w*', label) or label in symbols:
                raise ValueError(f'line {line_no}: invalid/duplicate label {label}')
            symbols[label] = pc
            line = line.strip()
        if line:
            rows.append((pc, line_no, line))
            pc += 1
    def reg(s):
        if not re.fullmatch(r'[Rr][0-7]', s):
            raise ValueError(f'invalid register {s}')
        return int(s[1:])
    def number(s):
        return symbols[s] if s in symbols else int(s, 0)
    words = []
    for pc, line_no, line in rows:
        try:
            p = line.replace(',', ' ').split()
            op, a = p[0].upper(), p[1:]
            if op == '.WORD':
                if len(a) != 1 or not 0 <= number(a[0]) <= 0xffffffff:
                    raise ValueError('word out of range')
                words.append(number(a[0])); continue
            if op not in OPS:
                raise ValueError(f'unknown instruction {op}')
            d = s = t = imm = 0
            count = 0 if op in ('NOP', 'HALT') else 1 if op == 'JMP' else 3 if op in ('ADD','SUB','AND','OR','XOR','ADDI','LOAD','STORE','BEQ','BNE','BLTU','SHL','SHR') else 2
            if len(a) != count:
                raise ValueError(f'{op} expects {count} operands')
            if op in ('LI','LUI'):
                d, imm = reg(a[0]), number(a[1])
            elif op in ('NOT','SPEED_ACCEL'):
                d, s = reg(a[0]), reg(a[1])
            elif op in ('ADD','SUB','AND','OR','XOR'):
                d, s, t = map(reg, a)
            elif op == 'JMP':
                imm = number(a[0])
            elif count == 3:
                d, s, imm = reg(a[0]), reg(a[1]), number(a[2])
            if op in ('ADDI','LOAD','STORE'):
                if not -32768 <= imm <= 32767:
                    raise ValueError('signed immediate out of range')
            elif not 0 <= imm <= 65535:
                raise ValueError('unsigned immediate out of range')
            if op in ('SHL','SHR') and imm > 31:
                raise ValueError('shift out of range')
            words.append((OPS[op]<<24)|(d<<20)|(s<<16)|(t<<12)|(imm & 65535))
        except (ValueError, KeyError) as e:
            raise ValueError(f'line {line_no}: {e}') from e
    return words

def write_hex(words, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(''.join(f'{w:08x}\n' for w in words), encoding='ascii')

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('source'); p.add_argument('output')
    args = p.parse_args()
    write_hex(assemble(Path(args.source).read_text(encoding='utf-8-sig')), args.output)
