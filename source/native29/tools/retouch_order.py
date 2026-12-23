"""Build the Native29 retouch library from the exact .1410 input."""
import argparse
import hashlib
from pathlib import Path
import struct

ORIGINAL = '61cd61e96ab77bade72e8202df8962975b1d3de17ce4e89d316dfeb762b95a14'
ORDERED = 'ea2e7e9014b297d4c6d8a30b6385d38d82801b041944d82d91af644e1961c1b3'


def require(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('unexpected retouch library')
    return data


START, END = 0x151a0, 0x15200
POST = (0x12370, 0x123c0, 0x12ab0)
HIST = (0x12370, 0x12310, 0x12ab0)
WORD = struct.Struct('<I')


def branch_target(pc, word):
    if word >> 26 in (5, 37):                    # b, bl
        n, field = 26, word
    elif word & 0xff000000 == 0x54000000 or word & 0x7e000000 == 0x34000000:
        n, field = 19, word >> 5                 # b.cond, cbz/cbnz
    elif word & 0x7e000000 == 0x36000000:        # tbz/tbnz
        n, field = 14, word >> 5
    else:
        return None
    sign = 1 << (n-1)
    return pc + 4 * (((field & (2*sign-1)) ^ sign) - sign)


def move(block, origin, dest, calls):
    if (len(block) % 4 or origin % 4 or dest % 4 or
            len({v >> 12 for v in (origin, origin+len(block)-1, dest, dest+len(block)-1)}) != 1):
        raise ValueError('block alignment or ADRP page changed')
    out = bytearray()
    targets = []
    for word, in WORD.iter_unpack(block):
        target = branch_target(origin+len(out), word)
        if target is not None:
            delta = target-dest-len(out)
            if word >> 26 != 37 or not -(1 << 27) <= delta < (1 << 27):
                raise ValueError('unexpected local control flow')
            targets.append(target)
            word = 0x94000000 | (delta//4 & 0x3ffffff)
        out.extend(WORD.pack(word))
    if tuple(targets) != calls:
        raise ValueError('unexpected call sequence')
    return bytes(out)


def exchange(data, *, restore=False):
    src, dst = (ORDERED, ORIGINAL) if restore else (ORIGINAL, ORDERED)
    require(data, src)
    for pc in range(0x13120, 0x54b88, 4):  # full .text
        target = branch_target(pc, WORD.unpack_from(data, pc)[0])
        if target is not None and START < target < END:
            raise ValueError('entry into the middle of a timed block')
    split, first, second = (0x151cc, HIST, POST) if restore else (0x151d4, POST, HIST)
    front = move(data[split:END], split, START, second)
    back = move(data[START:split], START, START+len(front), first)
    return require(data[:START]+front+back+data[END:], dst)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    original = args.source.read_bytes()
    ordered = exchange(original)
    if exchange(ordered, restore=True) != original:
        raise ValueError('reverse check failed')
    with args.output.open('xb') as f:
        f.write(ordered)
