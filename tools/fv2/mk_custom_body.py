#!/usr/bin/env python3
"""The custom fighter's body, shadow, textures, name and portrait, from a 3D model (.obj) and seven pictures (.png).

    python tools/fv2/mk_custom_body.py "<body.obj>" "<folder of the pictures>" [-o fv2-custom-body.dat]

Writes one file, which the port loads beside its settings.ini (docs/fv2-custom-fighter.md). Change a picture or the
model, run it again, start the game again: nothing is compiled.

The model stands with its arms down, one unit a metre and the ground at y -1.206: x to its own right, y up, its front
towards -z. An object for each part (PARTS below); three materials: silver and green, which reflect, and logo, the only
one whose texture coordinates count. The pictures: reflet-argent.png 128x128, reflet-vert.png and logo.png 64x64, or
two, four or eight times as large. The logo's transparent pixels stay transparent (no half-tones). nom-selection.png
224x64 is his name on the select screen and before a fight, nom-combat.png 80x16 the one under his energy bar: the same
rules. portrait.png is his face on the select screen, any size up to 1024x1024, shown 9 wide for 13 high.
image-fin.png is the last picture of the ending he wins, 4 wide for 3 high; without it the ending is the game's.
bouche-ouverte.png 32x64 (or two, four or eight times that) is his mouth open wide, Saturn's face 0 (event 16): its top
32x48 is laid on the front of his head, where MOUTH_AT says, a millimetre and a half above it; its transparent pixels
stay so. Without it he has the one face.

His shadow is made here too: a simple solid round each part, as the game's own fighters have.

No module outside the standard library.
"""
import argparse
import itertools
import math
import os
import struct
import sys
import zlib

# The skeleton: where each place's bone is in the standing model, and its axes
DOWN = ((0, -1, 0), (0, 0, -1), (1, 0, 0))      # a bone's x, y, z axes: along it, forwards, to the R side
UP = ((0, 1, 0), (0, 0, 1), (1, 0, 0))
H = math.sqrt(0.5)
# slot: (where the bone is, its axes)
FRAMES = {
    1: ((0, 0.123, 0), UP), 3: ((0, 0.464, 0.006), ((0, 0, -1), (-1, 0, 0), (0, 1, 0))),
    4: ((0.048, 0.382, -0.016), UP), 8: ((-0.048, 0.382, -0.016), UP),
    5: ((0.204, 0.375, 0.018), ((0, -1, 0), (H, 0, -H), (H, 0, H))),
    9: ((-0.204, 0.375, 0.018), ((0, -1, 0), (-H, 0, -H), (H, 0, -H))),
    6: ((0.204, 0.033, 0.018), DOWN), 10: ((-0.204, 0.033, 0.018), DOWN),
    7: ((0.211, -0.202, 0.016), DOWN), 11: ((-0.211, -0.202, 0.016), DOWN),
    12: ((0, 0, 0), UP), 13: ((0, 0, 0), DOWN),
    15: ((0.103, -0.137, -0.022), DOWN), 20: ((-0.103, -0.137, -0.022), DOWN),
    16: ((0.103, -0.583, -0.020), DOWN), 21: ((-0.103, -0.583, -0.020), DOWN),
    17: ((0.103, -1.027, -0.022), ((1, 0, 0), (0, 1, 0), (0, 0, 1))),
    22: ((-0.103, -1.027, -0.022), ((1, 0, 0), (0, 1, 0), (0, 0, 1))),
    18: ((0.103, -1.197, -0.170), ((1, 0, 0), (0, 1, 0), (0, 0, 1))),
    23: ((-0.103, -1.197, -0.170), ((1, 0, 0), (0, 1, 0), (0, 0, 1))),
}
# The model's objects: the place each hangs from, and 0x100 more for the open hands. The logo goes with the chest.
PARTS = {"chest": 1, "logo": 1, "head": 3, "waist": 12, "pelvis": 13,
         "shoulder R": 4, "upper arm R": 5, "forearm R": 6, "thigh R": 15, "shin R": 16, "foot R": 17, "toe R": 18,
         "shoulder L": 8, "upper arm L": 9, "forearm L": 10, "thigh L": 20, "shin L": 21, "foot L": 22, "toe L": 23,
         "fist R": 7, "fist L": 11, "open hand R": 0x107, "open hand L": 0x10B}
# material: its picture, how wide, and where it is on the texture sheet (x in 32 texels, y 0, page 1)
MATERIALS = {"silver": ("reflet-argent.png", 128, 8), "logo": ("logo.png", 64, 12), "green": ("reflet-vert.png", 64, 14)}
# The head with the mouth open wide, the face FV2 numbers 1, hangs from the head's slot with 0x100 more, as an open hand
# does from its fist's. The mouth's picture: wide, high, where on the sheet (x and y in 32 texels: under the logo).
MOUTH, MOUTH_SIZE, MOUTH_SHOWN = "bouche-ouverte.png", (32, 64, 12, 2), 0.75
# where its top 32x48 goes on the face, seen from the front: x from his right to his left, y from the top down (as
# Saturn has it on his head)
MOUTH_AT = ((0.023, -0.023), (0.522, 0.446))
FACE = 0x100

# His shadow: a part for each part, 0x200 more, the open hands' left out. Its colour and the rest as Kuhn's has them.
SHADOW, SHADOW_COLOUR = 0x200, 0x01101000

# His names, in tiles of 8x8 as the game has everyone's. Three tile sets are led to copies of ours, in a place that is
# zeros in the ROM: the select screen's own (0x58) and the fight's (0x43), with his tiles after theirs, and one that
# nothing loads (0x44). What is Sega's in them isn't in the file: the port copies it over from the game's memory, once
# its sum is right.
NAMES_AT, NAMES_END = 0xFFD98000, 0xFFDA8000
OWN_SETS, FIRST_OWN = 0x001A0828, 0x42                   # {its tiles, its colours} for each set
SELECT, FIGHT, UNUSED = 0x58, 0x43, 0x44
WAS = {SELECT: (0x0026D50C, 0x0026D308), FIGHT: (0x0014C56C, 0x0014C368), UNUSED: (0x0014F8F8, 0x0014F6F4)}
COPIED = {SELECT: ((2513, 0x3363B065), (129, 0x06190487)), FIGHT: ((3169, 0xEFDC462F), (129, 0x49804169))}   # words, sum
FREE_TILE, FREE_COLOURS = 200, range(18, 224)            # in the fight's
PICTURES = 0xFFDE0004                                    # {its map, its set} for each picture
PICTURE_NUMBERS = (0x13, 0x14, 0x15)                     # three of a set that nothing loads
PICTURES_WERE = ((0xFFDE0A48, 4), (0xFFDE0BCC, 4), (0xFFDE0D50, 4))
# where id 12's name is looked up, one after the other fighter's in the same word
NAME_TABLES = ((0x000B16F8, 0x00C100D4, 0x001300D4), (0x000B1718, 0x00C000D5, 0x001300D5),     # the select screen
               (0x000B10E4, 0x00D200D4, 0x00D20014), (0x000B1104, 0x00D300D5, 0x00D30014),     # before a fight
               (0x000A12F0, 0x00370037, 0x00440037), (0x000A1310, 0x00380038, 0x00440038),     # (the set for that)
               (0x000B0FB0, 0x00E500E5, 0x001500E5), (0x000B0FD0, 0x00F300F3, 0x001500F3))     # under the energy bar
RANKING_NAME = (0x002796E0, 0x000B1768)                  # in the attract mode's rankings
NAME_IN_TEXT = b"PEPSIMAN"

# The game's own way to give a fighter his textures: a set of them, by number. 73 is the first free one.
TEXTURE_SETS, TEXTURE_LISTS, SET, BANK = 0xFFDD7000, 0xFFDD7400, 73, 2
TEXTURES_AT = 0xFFDA8000                                 # (zeros in the ROM; the moves of mk_saturn_pack.py end before)
PLACES = (0x00F4B048, 0x00F4B04C)                        # 128x128, 16-bit, with mipmaps: page 1, x 256 and 384, y 0
RECORD_TEXTURES = 0x0007F850                             # id 12's record: the sets of his two costumes, and 255 for no more
KUHN_TEXTURES = (0x04B00020, 0x001F00FF)
TILE = {8: (1, 0, 5, 4, 9, 8, 13, 12, 3, 2, 7, 6, 11, 10, 15, 14, 17, 16, 21, 20, 25, 24, 29, 28, 19, 18, 23, 22, 27, 26, 31, 30,
            33, 32, 37, 36, 41, 40, 45, 44, 35, 34, 39, 38, 43, 42, 47, 46, 49, 48, 53, 52, 57, 56, 61, 60, 51, 50, 55, 54, 59, 58, 63, 62),
        4: (1, 0, 5, 4, 3, 2, 7, 6, 9, 8, 13, 12, 11, 10, 15, 14), 2: (1, 0, 3, 2)}


def add(a, b): return [p + q for p, q in zip(a, b)]
def sub(a, b): return [p - q for p, q in zip(a, b)]
def dot(a, b): return sum(p * q for p, q in zip(a, b))
def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def length(a): return math.sqrt(dot(a, a))
def unit(a): return [p / (length(a) or 1) for p in a]


# ---- the pictures -----------------------------------------------------------------------------------------------------


def read_png(path):
    """(width, height, rows of (r, g, b, a)): 8 bits a channel, or a palette; not interlaced."""
    d = open(path, "rb").read()
    if d[:8] != b"\x89PNG\r\n\x1a\n":
        sys.exit("%s: not a PNG" % path)
    o, data, palette, clear = 8, b"", None, b""
    while o < len(d):
        n, kind = struct.unpack_from(">I4s", d, o)
        body = d[o + 8:o + 8 + n]
        o += 12 + n
        if kind == b"IHDR": w, h, bits, colour, _, _, laced = struct.unpack(">2I5B", body)
        elif kind == b"PLTE": palette = [tuple(body[i:i + 3]) for i in range(0, n, 3)]
        elif kind == b"tRNS": clear = body
        elif kind == b"IDAT": data += body
    if laced or (bits != 8 and (colour != 3 or bits not in (1, 2, 4))):
        sys.exit("%s: save it as an ordinary PNG, 8 bits a channel and not interlaced" % path)
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    data, stride, step = zlib.decompress(data), (w * channels * bits + 7) // 8, max(1, channels * bits // 8)
    rows, before = [], bytes(stride)
    for y in range(h):
        kind, line = data[y * (stride + 1)], bytearray(data[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        if kind == 2: line = bytearray([a + b & 255 for a, b in zip(line, before)])
        elif kind:                                       # (a channel at a time: what is on the left is its last value)
            for k in range(step):
                a = c = 0
                values = []
                for v, b in zip(line[k::step], before[k::step]):
                    if kind == 1: a = v + a & 255
                    elif kind == 3: a = v + (a + b >> 1) & 255
                    else:
                        pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - c - c)
                        a = v + (a if pa <= pb and pa <= pc else b if pb <= pc else c) & 255
                        c = b
                    values.append(a)
                line[k::step] = bytes(values)
        before, row = bytes(line), []
        if colour == 6 or colour == 2 and not clear:
            rows.append(list(zip(line[0::channels], line[1::channels], line[2::channels],
                                 line[3::4] if colour == 6 else itertools.repeat(255))))
            continue
        for x in range(w):
            if colour == 3:
                v = line[x * bits // 8] >> (8 - bits - x * bits % 8) & (1 << bits) - 1
                row.append(palette[v] + (clear[v] if v < len(clear) else 255,))
                continue
            p = tuple(line[x * channels:(x + 1) * channels])
            if colour in (0, 4): p = p[:1] * 3 + p[1:]
            row.append(p if len(p) == 4 else p + (0 if clear and p == struct.unpack(">6B", clear if colour == 2 else clear * 3)[1::2] else 255,))
        rows.append(row)
    return w, h, rows


def halved(rows, by=2):
    """Each square of by x by pixels made one: the mean of those that show, if half of them do."""
    out = []
    for y in range(0, len(rows), by):
        line = []
        for x in range(0, len(rows[0]), by):
            seen = [p for r in rows[y:y + by] for p in r[x:x + by] if p[3] >= 128]
            line.append(tuple(sum(p[k] for p in seen) / len(seen) for k in range(3)) + (255,) if 2 * len(seen) >= by * by else (0, 0, 0, 0))
        out.append(line)
    return out


def picture_of(folder, name, width, height):
    """A picture of that size, or two, four or eight times it."""
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        sys.exit("%s: not there" % path)
    w, h, rows = read_png(path)
    if w % width or w // width not in (1, 2, 4, 8) or h * width != w * height:
        sys.exit("%s is %dx%d: it has to be %dx%d, or two, four or eight times that" % (path, w, h, width, height))
    return halved(rows, w // width) if w > width else rows


def fewer_colours(rows, most):
    """The colours of a picture (15 bits), at most that many, and which one each pixel has: -1 for a transparent one."""
    grid = [[tuple(round(c * 31 / 255) for c in p[:3]) if p[3] >= 128 else None for p in r] for r in rows]
    count = {}
    for r in grid:
        for c in r:
            if c is not None: count[c] = count.get(c, 0) + 1
    boxes = [sorted(count)] if count else []
    while len(boxes) < most:                             # the box with the most spread, cut where half its pixels are
        spread = lambda b: max(max(c[k] for c in b) - min(c[k] for c in b) for k in range(3)) * math.sqrt(sum(count[c] for c in b))
        box = max((b for b in boxes if len(b) > 1), key=spread, default=None)
        if box is None: break
        k = max(range(3), key=lambda k: max(c[k] for c in box) - min(c[k] for c in box))
        box.sort(key=lambda c: (c[k], c))
        half, seen, cut = sum(count[c] for c in box) / 2, 0, 1
        for i, c in enumerate(box[:-1]):
            seen += count[c]
            cut = i + 1
            if seen >= half: break
        boxes.append(box[cut:])
        del box[cut:]
    colours, which = [], {None: -1}
    for i, b in enumerate(boxes):
        n = sum(count[c] for c in b)
        colours.append(tuple(round(sum(c[k] * count[c] for c in b) / n) for k in range(3)))
        which.update((c, i) for c in b)
    return colours, [[which[c] for c in r] for r in grid]


def picture(folder, material):
    name, size, _ = MATERIALS[material]
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        sys.exit("%s: not there" % path)
    w, h, rows = read_png(path)
    if w != h or w % size or w // size not in (1, 2, 4, 8):
        sys.exit("%s is %dx%d: it has to be %dx%d, or two, four or eight times that" % (path, w, h, size, size))
    if material != "logo" and any(p[3] < 128 for r in rows for p in r):
        sys.exit("%s: only the logo can have transparent pixels" % path)
    return halved(rows, w // size) if w > size else rows


def packed(rows):
    """A 128x128 texture and its mipmaps as the board takes them: 5 bits a colour, the top one for transparent, in tiles."""
    out = [struct.pack(">I", 0)]                         # (0: not compressed)
    while len(rows) >= 2:
        n = len(rows)
        t = min(8, n)
        for y in range(0, n, t):
            for x in range(0, n, t):
                tile = [0] * (t * t)
                for i, at in enumerate(TILE[t]):
                    r, g, b, a = rows[y + i // t][x + i % t]
                    tile[at] = round(r * 31 / 255) << 10 | round(g * 31 / 255) << 5 | round(b * 31 / 255) if a >= 128 else 0x8000
                out.append(struct.pack("<%dH" % len(tile), *tile))
        rows = halved(rows)
    return b"".join(out) + bytes(8)


# ---- his names ----------------------------------------------------------------------------------------------------------


def tiles(rows, colour):
    """8x8 tiles, a byte a pixel."""
    return b"".join(bytes(colour(rows[y + i // 8][x + i % 8]) for i in range(64))
                    for y in range(0, len(rows), 8) for x in range(0, len(rows[0]), 8))


def names(folder):
    """(the block at NAMES_AT, what changes to use it, what is copied into it first)"""
    big, small = picture_of(folder, "nom-selection.png", 224, 64), picture_of(folder, "nom-combat.png", 80, 16)
    big_colours, big = fewer_colours(big, 255)
    small_colours, small = fewer_colours(small, len(FREE_COLOURS))
    as_word = lambda c: c[2] << 10 | c[1] << 5 | c[0]
    palette = [0xFFFF] + [as_word(c) for c in big_colours] + [0] * (255 - len(big_colours))
    big = tiles(big, lambda i: i + 1)
    small = tiles(small, lambda i: FREE_COLOURS[i] if i >= 0 else 0)
    block, copies = bytearray(), []

    def put(data):
        at = NAMES_AT + len(block)
        block.extend(data + bytes(-len(data) % 4))
        return at

    def after(number, own_tiles, first, own_colours):
        """A set of the game's with tiles after its own, and the colours after or among its own."""
        (n, total), (m, colour_total) = COPIED[number]
        t = put(bytes(n * 4) + struct.pack(">2H", len(own_tiles) // 64, first) + own_tiles + bytes(4))
        c = put(own_colours)
        copies.extend([(WAS[number][0], t, n, total), (WAS[number][1], c, m, colour_total)])
        return t, c

    sets = {SELECT: after(SELECT, big, 256, bytes(514) + struct.pack(">257H", 1, *palette) + bytes(2)),
            FIGHT: after(FIGHT, small, FREE_TILE,
                         bytes(2 + 2 * FREE_COLOURS[0]) + b"".join(struct.pack(">H", as_word(c)) for c in small_colours)
                         + bytes(514 - 2 * FREE_COLOURS[0] - 2 * len(small_colours))),
            UNUSED: (put(struct.pack(">2H", len(big) // 64, 0) + big + bytes(4)), put(struct.pack(">257H", 1, *palette) + bytes(2)))}
    pictures = [(put(struct.pack(">%dH" % (2 + w * h), w, h, *range(first, first + w * h))), number)
                for w, h, first, number in ((28, 8, 256, SELECT), (28, 8, 0, UNUSED), (10, 2, FREE_TILE, FIGHT))]
    text = put(NAME_IN_TEXT + b"\0")
    if NAMES_AT + len(block) > NAMES_END: sys.exit("the names take too much room")

    changes = []
    for number, places in sets.items():
        changes += [(OWN_SETS + 8 * (number - FIRST_OWN) + 4 * i, WAS[number][i], places[i]) for i in (0, 1)]
    for n, was, now in zip(PICTURE_NUMBERS, PICTURES_WERE, pictures):
        changes += [(PICTURES + 8 * n + 4 * i, was[i], now[i]) for i in (0, 1)]
    return bytes(block), changes + list(NAME_TABLES) + [RANKING_NAME + (text,)], copies


# ---- the model ----------------------------------------------------------------------------------------------------------


def read_obj(path):
    """{object: [(material, [(place, normal, (u, v))])]}"""
    places, normals, uvs, parts, now, material = [], [], [], {}, None, None
    for number, line in enumerate(open(path, encoding="utf-8"), 1):
        w = line.split()
        if not w: continue
        if w[0] == "v": places.append([float(x) for x in w[1:4]])
        elif w[0] == "vn": normals.append(unit([float(x) for x in w[1:4]]))
        elif w[0] == "vt": uvs.append((float(w[1]), 1 - float(w[2])))
        elif w[0] in ("o", "g"):
            name = " ".join(w[1:]).replace("_", " ")
            now = next((p for p in sorted(PARTS, key=len, reverse=True) if name == p or name.startswith(p + ".")), None)
            if now is None:
                sys.exit("%s, line %d: no part is called %s; they are %s" % (path, number, name, ", ".join(PARTS)))
        elif w[0] == "usemtl":
            material = w[1].split(".")[0]
            if material not in MATERIALS:
                sys.exit("%s, line %d: no material is called %s; they are %s" % (path, number, w[1], ", ".join(MATERIALS)))
        elif w[0] == "f":
            corners = []
            for c in w[1:]:
                i = [int(x) if x else 0 for x in (c + "//").split("/")[:3]]
                at = lambda l, k: l[k - 1 if k > 0 else k] if k else None
                corners.append((at(places, i[0]), at(normals, i[2]), at(uvs, i[1]) or (0, 0)))
            if now is None or material is None or any(c[1] is None for c in corners):
                sys.exit("%s, line %d: a face needs a part, a material and normals" % (path, number))
            for k in range(1, len(corners) - 1) if len(corners) > 4 else (0,):
                parts.setdefault(now, []).append((material, corners if len(corners) <= 4 else [corners[0], corners[k], corners[k + 1]]))
    missing = [p for p in PARTS if p not in parts and p != "logo"]
    if missing:
        sys.exit("%s: no %s in it" % (path, ", ".join(missing)))
    return parts


def small_float(r):
    """The culling node's own small float: six bits of exponent, ten of fraction (r3d_scene.cpp), rounded up."""
    e = math.floor(math.log2(r))
    m = math.ceil((r / 2.0 ** e - 1) * 1024)
    if m == 1024:
        e, m = e + 1, 0
    return ((e if e >= 0 else e + 64) & 63) << 10 | m


MAPPED = ("logo", "mouth")                               # (the materials whose texture coordinates count)


def texture(m):
    """A material's texture: wide, high, x and y on the sheet in 32 texels."""
    return MOUTH_SIZE if m == "mouth" else (MATERIALS[m][1], MATERIALS[m][1], MATERIALS[m][2], 0)


def clipped(corners, axis, level, keep):
    """The part of a face on one side of x or y = level."""
    out = []
    for a, b in zip(corners, corners[1:] + corners[:1]):
        sa, sb = keep(a[0][axis] - level), keep(b[0][axis] - level)
        if sa: out.append(a)
        if sa != sb:
            t = (level - a[0][axis]) / (b[0][axis] - a[0][axis])
            out.append(tuple([p + (q - p) * t for p, q in zip(a[k], b[k])] for k in range(2)))
    return out


def mouth_faces(head):
    """His mouth open wide: the head's faces under MOUTH_AT, cut to it, a little above the head, and mapped from the front."""
    (x0, x1), (y0, y1) = MOUTH_AT
    out = []
    for m, c in head:
        n = unit([sum(q[1][k] for q in c) for k in range(3)])
        if n[2] > -0.2: continue                         # (the front only)
        c = [(p, q) for p, q, _ in c]
        for axis, level, keep in ((0, x1, lambda d: d >= 0), (0, x0, lambda d: d <= 0), (1, y1, lambda d: d >= 0), (1, y0, lambda d: d <= 0)):
            c = clipped(c, axis, level, keep) if c else c
        if len(c) < 3: continue
        mapped = [([v[k] + 0.0015 * n[k] for k in range(3)], unit(q),
                   ((x0 - v[0]) / (x0 - x1), (y0 - v[1]) / (y0 - y1) * MOUTH_SHOWN)) for v, q in c]
        for k in range(1, len(mapped) - 1):
            out.append(("mouth", [mapped[0], mapped[k], mapped[k + 1]]))
    return out


def polygons(faces, slot):
    """The part as the board's words, seven a polygon and four a corner, and its radius."""
    at, axes = FRAMES[slot & 0xFF]
    turned = dot(cross(axes[0], axes[1]), axes[2]) < 0
    local = lambda v: [dot(v, a) for a in axes]
    # The level of detail: the game's own fighters have 0.0405 at some 80 texels to a metre; as many more, as much sooner
    # the next level. A reflection has half the picture's width for each radian the surface turns.
    turn, way = {}, {}
    for m, c in faces:
        for a, b in zip(c, c[1:] + c[:1]):
            size = texture(m)[0]
            turn[m] = turn.get(m, 0) + (math.dist(a[2], b[2]) * size if m in MAPPED else math.dist(a[1], b[1]) * size / 2)
            way[m] = way.get(m, 0) + math.dist(a[0], b[0])
    detail = {m: round(16384 * min(0.04, max(0.002, 3.24 * way[m] / max(turn[m], 1e-6)))) for m in turn}
    # (the logo last: it lies on the rest; the longest list first, which the port takes for the model's own texture)
    order = sorted({m for m, _ in faces}, key=lambda m: (m in MAPPED, -sum(f[0] == m for f in faces)))
    faces = [f for m in order for f in faces if f[0] == m]
    words, radius = [], 0
    signed = lambda x, bits: round(x) & (1 << bits) - 1
    for k, (m, c) in enumerate(faces):
        p = [(local(sub(v, at)), local(n), t) for v, n, t in (c[::-1] if turned else c)]
        n = unit(cross(sub(p[2][0], p[0][0]), sub(p[-1][0], p[1][0])) if len(p) == 4 else cross(sub(p[1][0], p[0][0]), sub(p[2][0], p[0][0])))
        w, h, x, y = texture(m)
        words += [0xFC000080 | (0x40 if len(p) == 4 else 0),
                  signed(n[0] * 4194303, 24) << 8 | 0x0B | (4 if k == len(faces) - 1 else 0),
                  signed(n[1] * 4194303, 24) << 8,
                  signed(n[2] * 4194303, 24) << 8 | 0xC0 | (w.bit_length() - 6) << 3 | h.bit_length() - 6,
                  0xFFFFFF00 | 0x40 | x >> 1,
                  detail[m] << 8 | (x & 1) << 7 | y,
                  0x04808400 | (0x80000000 if m in MAPPED else 0)]
        for v, n, t in p:
            radius = max(radius, length(v))
            words += [signed(v[i] * 2048, 24) << 8 | signed(n[i] * 127, 8) for i in range(3)]
            words.append(0 if m not in MAPPED else signed(min(1, max(0, t[0])) * w * 8, 16) << 16 | signed(min(1, max(0, t[1])) * h * 8, 16))
    return words, small_float(radius * 1.01)


def shadow(faces, slot):
    """What the part's shadow is cast by: the solid round the corners that stand out most, in 26 directions."""
    at, axes = FRAMES[slot]
    corners = {tuple(round(dot(sub(v, at), a) * 2048) / 2048 for a in axes) for _, c in faces for v, _, _ in c}
    ways = [w for w in itertools.product((-1, 0, 1), repeat=3) if any(w)]
    corners = sorted(corners)
    far = sorted({max(corners, key=lambda p: dot(p, w)) for w in ways})
    solid, done = [], set()
    for a, b, c in itertools.combinations(far, 3):
        n = cross(sub(b, a), sub(c, a))
        if length(n) < 1e-7: continue
        n = unit(n)
        level, above, below, flat = dot(n, a), False, False, []
        for p in far:
            side = n[0] * p[0] + n[1] * p[1] + n[2] * p[2] - level
            above, below = above or side >= 1e-6, below or side <= -1e-6
            if above and below: break
            if abs(side) < 1e-6: flat.append(p)
        if above and below or tuple(flat) in done: continue
        done.add(tuple(flat))
        if above: n = [-x for x in n]
        # (all the corners of that side, in order round its middle)
        middle = [sum(p[k] for p in flat) / len(flat) for k in range(3)]
        u = unit(sub(flat[0], middle))
        w = cross(n, u)
        flat.sort(key=lambda p: math.atan2(dot(sub(p, middle), w), dot(sub(p, middle), u)))
        solid += [(n, (flat[0], flat[k], flat[k + 1])) for k in range(1, len(flat) - 1)]
    signed = lambda x, bits: round(x) & (1 << bits) - 1
    words = []
    for k, (n, p) in enumerate(solid):
        words += [0, signed(n[0] * 4194303, 24) << 8 | 0x19 | (4 if k == len(solid) - 1 else 0), signed(n[1] * 4194303, 24) << 8,
                  signed(n[2] * 4194303, 24) << 8, SHADOW_COLOUR, 0x0F00, 0x00818000]
        for v in p:
            words += [signed(v[i] * 2048, 24) << 8 | signed(n[i] * 127, 8) for i in range(3)] + [0]
    return words, small_float(max(map(length, far)) * 1.01), len(solid)


# ---- all of it --------------------------------------------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("model", help="the body, an .obj")
    ap.add_argument("pictures", help="the folder with %s, nom-selection.png, nom-combat.png, portrait.png and image-fin.png" % ", ".join(m[0] for m in MATERIALS.values()))
    ap.add_argument("-o", "--out", default="fv2-custom-body.dat")
    a = ap.parse_args()

    objects, parts, words = read_obj(a.model), [], []
    by_slot = {}
    for name, faces in objects.items():
        by_slot.setdefault(PARTS[name], []).extend(faces)
    mouth = None
    if os.path.isfile(os.path.join(a.pictures, MOUTH)):
        mouth = picture_of(a.pictures, MOUTH, *MOUTH_SIZE[:2])
        lips = mouth_faces(by_slot[PARTS["head"]])
        if not lips: sys.exit("%s: no face of the head's front is where MOUTH_AT says" % a.model)
        by_slot[FACE | PARTS["head"]] = by_slot[PARTS["head"]] + lips
    for slot in sorted(by_slot):
        w, radius = polygons(by_slot[slot], slot)
        parts.append((slot, len(words), radius << 16 | radius))
        words += w
    cast = 0
    for slot in sorted(s for s in by_slot if s < 0x100):
        w, radius, n = shadow(by_slot[slot], slot)
        parts.append((SHADOW | slot, len(words), radius << 16 | radius))
        words += w
        cast += n

    silver, logo, green = (picture(a.pictures, m) for m in ("silver", "logo", "green"))
    nothing = [(0, 0, 0, 255)] * 128                     # (under the two small ones: not used)
    second = [l + g for l, g in zip(logo, green)] + [nothing] * 64
    if mouth:
        x, y = MOUTH_SIZE[2] * 32 - 384, MOUTH_SIZE[3] * 32
        for k, r in enumerate(mouth): second[y + k] = second[y + k][:x] + list(r) + second[y + k][x + len(r):]
    data, listed = b"", b""
    for place, rows in zip(PLACES, (silver, second)):
        b = packed(rows)
        listed += struct.pack(">3I", TEXTURES_AT + len(data), place, (len(b) - 12) * 2 + 12)
        data += b
    start = (TEXTURES_AT + len(data) - TEXTURE_LISTS >> 2) & 0xFFFFFFFF
    data += listed + b"\xFF" * 4
    changes = [(TEXTURE_SETS + SET * 8, 0, start), (TEXTURE_SETS + SET * 8 + 4, 0, BANK),
               (RECORD_TEXTURES, KUHN_TEXTURES[0], KUHN_TEXTURES[0] & 0xFFFF0000 | SET),
               (RECORD_TEXTURES + 4, KUHN_TEXTURES[1], SET << 16 | KUHN_TEXTURES[1] & 0xFFFF)]

    block, more, copies = names(a.pictures)
    changes += more
    face = os.path.join(a.pictures, "portrait.png")
    if not os.path.isfile(face): sys.exit("%s: not there" % face)
    w, h, face = read_png(face)
    if max(w, h) > 1024: sys.exit("the portrait is %dx%d: 1024x1024 at most" % (w, h))

    last = os.path.join(a.pictures, "image-fin.png")
    lw, lh, last = read_png(last) if os.path.isfile(last) else (0, 0, [])
    if lw * 3 != lh * 4 or lw > 2048:
        sys.exit("image-fin.png is %dx%d: it has to be 4 wide for 3 high (640x480, 1280x960...), 2048x1536 at most" % (lw, lh))

    # The file, big-endian: the parts {place, first word, radius}, the polygons, then as in the moves' file:
    # {where, words} for the empty places, {where, what is there, what goes there}; and last {from where, to where, how
    # many words, their sum}, what is copied from the game into those places, then the portrait and the ending's picture, a word a pixel
    out = b"FV2BODY3" + struct.pack(">2I", len(parts), len(words))
    out += b"".join(struct.pack(">3I", *p) for p in parts) + struct.pack(">%dI" % len(words), *words)
    out += struct.pack(">6I", 2, len(changes), 0, 0, TEXTURES_AT, len(data) // 4) + data
    out += struct.pack(">2I", NAMES_AT, len(block) // 4) + block
    out += b"".join(struct.pack(">3I", *c) for c in changes)
    out += struct.pack(">I", len(copies)) + b"".join(struct.pack(">4I", *c) for c in copies)
    for width, height, rows in ((w, h, face), (lw, lh, last)):
        out += struct.pack(">2I", width, height) + b"".join(bytes(itertools.chain.from_iterable(p[::-1] for p in r)) for r in rows)
    out += struct.pack(">I", zlib.crc32(out))
    with open(a.out, "wb") as f:
        f.write(out)
    print("%s: %d bytes: %d parts, %d faces and %d of shadow, %d words of polygons, names %d bytes, portrait %dx%d, ending %dx%d"
          % (a.out, len(out), len(parts), sum(map(len, objects.values())), cast, len(words), len(block), w, h, lw, lh))


if __name__ == "__main__":
    main()
