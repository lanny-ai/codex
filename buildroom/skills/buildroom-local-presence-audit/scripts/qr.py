#!/usr/bin/env python3
"""A QR code as an SVG picture, for a printed page that leads to the live one.

  qr.py "https://pages.example.com/abc123/" > code.svg

Byte mode, error correction level M, sizes 1 to 10 (up to 213 characters), which covers any page address this tool
makes. Standard library only: nothing is fetched and nothing is sent anywhere.
"""
import sys

# per version: (error-correction codewords per block, [(blocks, data codewords per block), ...])
BLOCKS = {1: (10, [(1, 16)]), 2: (16, [(1, 28)]), 3: (26, [(1, 44)]), 4: (18, [(2, 32)]), 5: (24, [(2, 43)]), 6: (16, [(4, 27)]),
          7: (18, [(4, 31)]), 8: (22, [(2, 38), (2, 39)]), 9: (22, [(3, 36), (2, 37)]), 10: (26, [(4, 43), (1, 44)])}
ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}
REMAINDER = {1: 0, 2: 7, 3: 7, 4: 7, 5: 7, 6: 7, 7: 0, 8: 0, 9: 0, 10: 0}

EXP, LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    EXP[_i], LOG[_x] = _x, _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def rs(data, n):
    """n Reed-Solomon error-correction codewords for one block."""
    gen = [1]
    for i in range(n):
        nxt = [0] * (len(gen) + 1)
        for j, g in enumerate(gen):
            nxt[j] ^= g
            nxt[j + 1] ^= EXP[(LOG[g] + i) % 255] if g else 0
        gen = nxt
    rem = [0] * n
    for d in data:
        f = d ^ rem[0]
        rem = rem[1:] + [0]
        if f:
            for j in range(n):
                if gen[j + 1]:
                    rem[j] ^= EXP[(LOG[gen[j + 1]] + LOG[f]) % 255]
    return rem


def codewords(text):
    raw = text.encode("utf-8")
    for v in range(1, 11):
        ec, groups = BLOCKS[v]
        cap = sum(n * k for n, k in groups)
        if len(raw) + (2 if v < 10 else 3) <= cap:
            break
    else:
        raise ValueError("that is too long for a QR code this tool can draw (213 characters at most)")
    bits = [0, 1, 0, 0] + [(len(raw) >> i) & 1 for i in range((8 if v < 10 else 16) - 1, -1, -1)]
    for b in raw:
        bits += [(b >> i) & 1 for i in range(7, -1, -1)]
    bits += [0] * min(4, cap * 8 - len(bits))
    bits += [0] * (-len(bits) % 8)
    data = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = (0xEC, 0x11)
    data += [pad[i % 2] for i in range(cap - len(data))]
    blocks, at = [], 0
    for n, k in groups:
        for _ in range(n):
            blocks.append(data[at:at + k])
            at += k
    ecs = [rs(b, ec) for b in blocks]
    out = []
    for i in range(max(len(b) for b in blocks)):
        out += [b[i] for b in blocks if i < len(b)]
    for i in range(ec):
        out += [e[i] for e in ecs]
    return v, out


def matrix(text):
    """The code as rows of True (dark) and False (light)."""
    v, cw = codewords(text)
    n = 17 + 4 * v
    m = [[None] * n for _ in range(n)]          # None: not yet set; a tuple marks a fixed (function) module
    fixed = [[False] * n for _ in range(n)]

    def put(r, c, dark):
        if 0 <= r < n and 0 <= c < n:
            m[r][c], fixed[r][c] = bool(dark), True

    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):                      # finder patterns and their separators
        for r in range(-1, 8):
            for c in range(-1, 8):
                inside = 0 <= r <= 6 and 0 <= c <= 6
                put(r0 + r, c0 + c, inside and (r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4)))
    for i in range(8, n - 8):                                            # timing patterns
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for r0 in ALIGN[v]:                                                  # alignment patterns
        for c0 in ALIGN[v]:
            if (r0, c0) in ((6, 6), (6, n - 7), (n - 7, 6)):          # the three that would sit on a finder pattern
                continue
            for r in range(-2, 3):
                for c in range(-2, 3):
                    put(r0 + r, c0 + c, max(abs(r), abs(c)) != 1)
    put(n - 8, 8, True)                                                  # the dark module
    for i in range(9):                                                   # reserve the format areas
        for r, c in ((8, i), (i, 8)):
            if not fixed[r][c]:
                put(r, c, False)
    for i in range(8):
        for r, c in ((8, n - 1 - i), (n - 1 - i, 8)):
            if not fixed[r][c]:
                put(r, c, False)
    if v >= 7:                                                           # version information
        rem = v
        for _ in range(12):
            rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
        info = (v << 12) | rem
        for i in range(18):
            bit = (info >> i) & 1
            put(i // 3, n - 11 + i % 3, bit)
            put(n - 11 + i % 3, i // 3, bit)

    bits = [(b >> i) & 1 for b in cw for i in range(7, -1, -1)] + [0] * REMAINDER[v]
    k, up, c = 0, True, n - 1
    while c > 0:                                                         # the zigzag, two columns at a time, skipping the timing column
        if c == 6:
            c -= 1
        for r in (range(n - 1, -1, -1) if up else range(n)):
            for cc in (c, c - 1):
                if not fixed[r][cc]:
                    m[r][cc] = bool(bits[k]) if k < len(bits) else False
                    k += 1
        up, c = not up, c - 2

    masks = (lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0, lambda r, c: (r + c) % 3 == 0,
             lambda r, c: (r // 2 + c // 3) % 2 == 0, lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
             lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0, lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0)

    def finish(k):
        g = [[(m[r][c] != masks[k](r, c)) if not fixed[r][c] else m[r][c] for c in range(n)] for r in range(n)]
        data = (0b00 << 3) | k                                           # level M, then the mask
        rem = data
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        fmt = ((data << 10) | rem) ^ 0x5412
        bit = lambda i: bool((fmt >> i) & 1)
        for i in range(6):
            g[i][8] = bit(i)
        g[7][8], g[8][8], g[8][7] = bit(6), bit(7), bit(8)
        for i in range(9, 15):
            g[8][14 - i] = bit(i)
        for i in range(8):
            g[8][n - 1 - i] = bit(i)
        for i in range(8, 15):
            g[n - 15 + i][8] = bit(i)
        g[n - 8][8] = True
        return g

    def penalty(g):
        p = 0
        for lines in (g, [list(col) for col in zip(*g)]):
            for line in lines:
                run = 1
                for i in range(1, n):
                    if line[i] == line[i - 1]:
                        run += 1
                    else:
                        p += run - 2 if run >= 5 else 0
                        run = 1
                p += run - 2 if run >= 5 else 0
                s = "".join("1" if x else "0" for x in line)
                p += 40 * (s.count("10111010000") + s.count("00001011101"))
        for r in range(n - 1):
            for c in range(n - 1):
                if g[r][c] == g[r][c + 1] == g[r + 1][c] == g[r + 1][c + 1]:
                    p += 3
        dark = sum(sum(row) for row in g) * 100 // (n * n)
        return p + 10 * (abs(dark - 50) // 5)

    return min((finish(k) for k in range(8)), key=penalty)


def svg(text, size=160, dark="#000000", light="#ffffff"):
    g = matrix(text)
    n = len(g) + 8                                                       # four quiet modules on every side
    path = "".join(f"M{c + 4},{r + 4}h1v1h-1z" for r, row in enumerate(g) for c, on in enumerate(row) if on)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" width="{size}" height="{size}" shape-rendering="crispEdges" role="img" aria-label="QR code">'
            f'<rect width="{n}" height="{n}" fill="{light}"/><path d="{path}" fill="{dark}"/></svg>')


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        print(svg(sys.argv[1]))
    except ValueError as e:
        sys.exit(str(e))
