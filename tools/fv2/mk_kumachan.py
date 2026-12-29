#!/usr/bin/env python3
"""Kumachan, all of him, in one file: his body, textures, names and pictures from a folder you can change, his moves
and the places he can be hit from YOUR Fighting Vipers disc (Saturn, Japan, Rev A).

    python tools/fv2/mk_kumachan.py "<folder>" "<Fighting Vipers (Track 01).bin>" "<fvipers2.zip>" [-o fv2-kumachan.dat]

Writes one file, which the port loads beside its settings.ini (docs/fv2-kumachan.md). Change a picture or the model,
run it again, start the game again: nothing is compiled. Neither image is changed, and nothing of Sega's is in this
script; the file it writes DOES hold Sega's data. It is for the owner of both games: don't pass it on, don't commit it.

The folder: ours.obj, the body, one unit a metre, the ground at y -1.161, x to his own right, y up, his front towards
-z. It is one rigid thing, as on Saturn. Its objects only say what casts one piece of shadow together, and the one
called logo lies on the rest; three materials: ours and ours-2faces (seen from both sides), which take ours.png, and
logo, which takes logo.png. ours.png 256x256 is every texture but that one, in the rectangles of TILES below: a face
has to keep to one of them. logo.png 256x256: its transparent pixels stay so.
panda.obj is the second costume, which is another body, as on Saturn: Pandachan and the ball. It stands as ours.obj
does; its materials are panda and panda-2faces, which take panda.png, 128x128. Without panda.obj the second costume is
the same body in the textures of ours-2.png, and without that one too, the first again.
nom-selection.png 224x64 is his name on the select screen and before a fight, nom-combat.png 80x16 the one under his
energy bar. portrait.png is his face on the select screen, 9 wide for 13 high, image-fin.png the last picture of the
ending he wins, 4 wide for 3 high; without it the ending is the game's.
His face when a blow hurts, eyes shut tight as on Saturn: ours-yeux-plisses.png 64x64 is the head's texture, the one at
128,0 of ours.png, with those eyes; panda-yeux-plisses.png 128x128 is panda.png with Pandachan's (only its two eyes,
at 0,37 and 38,0, 46x28 each, count). Without them he keeps his face.

No module outside the standard library.
"""
import argparse
import collections
import itertools
import math
import os
import struct
import sys
import zlib

import mk_custom_body as body
import mk_saturn_pack as pack

ID, KUHN = 15, 12

# ---- places the game leaves empty ----
NODES_AT, POLYGONS_AT = 0x00090000, 0x000C0000           # culling RAM, polygon RAM, in words (the custom fighter's end before)
PART, DIRECTORY = 0x1600, 0x003003CC                     # his two parts' numbers, and where each part's node is written
READY = (DIRECTORY + 4 * 0x14B1, 0x0007978E)             # the game's last part: there once the game has loaded them all
ROOMS = [(0xFFBA5F20, 0xFFC00000), (0xFF8DB110, 0xFF94E000), (0xFFA26B60, 0xFFA80000)]   # runs of zeros in the CROM

# ---- what is changed: his own places in the game's tables, all of sixteen fighters ----
RECORDS, RECORD, RECORD_WORDS = 0x0007F9CC, 0x0007F954, 30
LIST_WORDS, SLOTS, SHADOWS, WAIST = 69, 24, 45, 12       # (a list of models: the body's, the joints', the shadow's; Saturn's torso)
ARMOUR = 0x000862A4                                      # the pieces that fly off, by fighter
# DEL SOL's second costume wears the head of record 15, which stays as it is for him: these two instructions fetched
# it by way of the table, and now name it (player_set_head)
HEAD_OF_15 = ((0x00044298, 0x3D200008, 0x3C600008), (0x0004429C, 0x8069FA08, 0x3863F954))
MOVES_END, N_MOVES = pack.Board.MOVES + 4 * pack.Board.N_MOTIONS, pack.Board.N_MOTIONS
MOTION_COUNT, MOTION_NAMES = 0xFF980000, 0xFF980004
SETS = (74, 75)                                          # his two costumes' textures, by number: free ones
SHEET_X = 256                                            # where they go on the sheet, 512 wide, 256 high, on page 1

# ---- his names: one page of tiles for both, which two small routines load after the last of the game's own ----
SET, PICTURES, PICTURE_NUMBERS = 4, body.PICTURES, (0x16, 0x5D)      # a set, and two pictures of sets, that nothing loads
PLACE_OF_SET = 0x003131CC + 2 * SET
PLACES = {0x26: 0x28, 0x2E: 0x27}                        # the last set's place -> his: the select screen's, the fight's
UNUSED_CODE, UNUSED_END = 0x0003C90C, 0x0003CA90         # load_tiles_select, which nothing calls
LOAD_TILES, LOAD_COLOURS, COPY_TILES, COPY_COLOURS = 0x000206B8, 0x0002074C, 0x00020884, 0x000208D4
CALLS = ((0x0003CC00, LOAD_TILES), (0x0003C7C8, LOAD_TILES), (0x0003CD84, LOAD_COLOURS), (0x0003C8F8, LOAD_COLOURS))
NAME_TABLES = ((0x000B16E0, 0), (0x000B1700, 0), (0x000B10CE, 0), (0x000B10EE, 0),   # [16]: select, before a fight,
               (0x000B0F98, 1), (0x000B0FB8, 1))                                     # under the energy bar
RANKING_NAMES = 0x002796B0                               # in the attract mode's rankings, in letters
BIG_COLOURS = 200                                        # of the 255 of the page; the small name has the rest

# ---- the textures: where each is in ours.png, which is where it is on the sheet; logo.png is beside them ----
TILES = ((0, 0, 64, 128), (64, 0, 64, 128), (128, 0, 64, 64), (192, 0, 64, 64), (128, 64, 64, 64), (192, 64, 32, 64),
         (224, 64, 32, 64), (0, 128, 64, 32))
LOGO = (256, 0, 256, 256)
PANDA = (128, 128, 128, 128)                             # panda.png's place on the sheet, which ours.png leaves free
SPOTS = ((96, 224), (224, 224))                          # 32x32 of white in each costume's, for its shadow
# The face that the blows' event 16 asks for (FV2's 1, Saturn's 2): another body, the same but for the eyes, which
# player_set_head puts in instead of the head (HEAD_SLOT below). Its textures, where ours.png has nothing: the head's,
# and the two eyes of Pandachan, cut out of panda.png with their borders and put one under the other.
HEAD_TILE, SQUINT = (128, 0, 64, 64), (64, 128, 64, 64)
PANDA_EYES, PANDA_SQUINT = ((0, 37, 46, 28), (38, 0, 46, 28)), (0, 160, 64, 64)
MATERIALS = {"ours.obj": ("ours", "ours-2faces", "logo"), "panda.obj": ("panda", "panda-2faces")}

# Saturn has one table for every fighter: the place each ball is on the bone, along it and aside, and its radius
# (program 0x06009018 and 0x06009374). FV2's own number for the same bone, for its x and z in FV2's:
HIT = ((0, 0.118, 0.13, 0.148), (1, 0.118, -0.13, 0.148), (2, None, None, 0.13),
       (4, 0.19, 0, 0.105), (5, 0.0, 0, 0.1), (6, 0.16, 0, 0.095), (7, 0.09, 0, 0.12),
       (9, 0.19, 0, 0.105), (10, 0.0, 0, 0.1), (11, 0.16, 0, 0.095), (12, 0.09, 0, 0.12),
       (13, 0.0, 0, 0.16), (15, 0.16, 0, 0.14), (16, 0.41, 0, 0.13), (17, 0.24, 0, 0.11), (20, None, None, 0.11),
       (22, 0.16, 0, 0.14), (23, 0.41, 0, 0.13), (24, 0.24, 0, 0.11), (27, None, None, 0.11))
# Blows' sounds only he has among those converted: his weight on the ground
SOUNDS = {0x26: 0x08}
# And Saturn's own, which FV2 has nothing like: a big fall at the end of the throws he takes, and the three of his rush
# (A0 11 6, D and E, together); played by the port from his file, A0 7E n (src/host/custom_voices.h)
OWN_SOUNDS, RATE = (0x02, 0x06, 0x0D, 0x0E), 11025
# His faces: Saturn's (event 16) -> FV2's. 2 is the eyes shut tight of the blows he takes, which is FV2's 1 here
FACES = {0: 0, 1: 0, 2: 1}
# player_set_head: where it puts the head of the face (models[3]) -- his, the whole body (models[12]), and the way back
SET_HEAD, SET_HEAD_WAS, SET_HEAD_BACK = 0x000442DC, 0x900E60B4, 0x000442E0
# The shine on him: header word 0 (bit 7 on, bits 26-31 how much) and the shininess in word 6 (bits 5-6). Pepsiman's
# chrome has all of it, 0 wide; a bear's fur, none: with it he came out white where the light falls (KUMA_SHINE=game|chrome
# to compare)
SHINE = {"off": (0, 0), "game": (0xFC000080, 0x20), "chrome": (0xFC000080, 0)}[os.environ.get("KUMA_SHINE", "off")]
CHARA = 0xB8                                             # (the fighter's byte that says who he is)


class Saturn(pack.Saturn):
    WHO = 10

    def __init__(self, path):
        f = pack.disc_files(path, ("AAFV.BIN", "MOT_KUM.BIN", "MOT_COM.BIN", "WKUMA.BIN", "SE_GAME.BIN"))
        self.a, self.script, self.effects = f["AAFV.BIN"], f["WKUMA.BIN"], f["SE_GAME.BIN"]
        self.where, self.his = {}, set()
        for table, data in ((self.COMMON, f["MOT_COM.BIN"]), (self.w(self.LISTS + 4 * self.WHO), f["MOT_KUM.BIN"])):
            at = 0
            while self.h(table):
                self.where[self.h(table)] = (data, at)
                if data is f["MOT_KUM.BIN"]:
                    self.his.add(self.h(table))
                at = (at + self.h(table + 2) + 3) & ~3
                table += 4
            if at != len(data):
                sys.exit("the motions aren't where they should be: another release of the disc than Rev A?")


class Board(pack.Board):
    ROLES = 0x000E9578                                   # the list of moves record 15 has, BAHN's


class Rooms:
    """What goes in the empty places of the CROM."""

    def __init__(self, fv2):
        self.fv2, self.blocks = fv2, [(at, end, bytearray()) for at, end in ROOMS]
        for at, end in ROOMS:
            if any(fv2.b(at, end - at)): sys.exit("%08X isn't empty in this ROM" % at)

    def put(self, data):
        for at, end, block in self.blocks:
            if at + len(block) + len(data) + 8 <= end:
                block.extend(bytes(-len(block) % 4))
                where = at + len(block)
                block.extend(data)
                return where
        sys.exit("it doesn't fit")

    def words(self, *w): return self.put(struct.pack(">%dI" % len(w), *(x & 0xFFFFFFFF for x in w)))


# ---- the body ---------------------------------------------------------------------------------------------------------------


def read_obj(path):
    """[(object, material, [(place, normal, (u, v))])]"""
    places, normals, uvs, faces, now, material = [], [], [], [], "", None
    known = MATERIALS[os.path.basename(path)]
    for number, line in enumerate(open(path, encoding="utf-8"), 1):
        w = line.split()
        if not w: continue
        if w[0] == "v": places.append([float(x) for x in w[1:4]])
        elif w[0] == "vn": normals.append(body.unit([float(x) for x in w[1:4]]))
        elif w[0] == "vt": uvs.append((float(w[1]), 1 - float(w[2])))
        elif w[0] in ("o", "g"): now = " ".join(w[1:])
        elif w[0] == "usemtl":
            material = w[1].split(".")[0]
            if material not in known:
                sys.exit("%s, line %d: no material is called %s; they are %s" % (path, number, w[1], " and ".join(known)))
        elif w[0] == "f":
            corners = []
            for c in w[1:]:
                i = [int(x) if x else 0 for x in (c + "//").split("/")[:3]]
                at = lambda l, k: l[k - 1 if k > 0 else k] if k else None
                corners.append((at(places, i[0]), at(normals, i[2]), at(uvs, i[1])))
            if material is None or any(c[1] is None or c[2] is None for c in corners):
                sys.exit("%s, line %d: a face needs a material, normals and texture coordinates" % (path, number))
            for k in range(1, len(corners) - 1) if len(corners) > 4 else (0,):
                faces.append((now, material, corners if len(corners) <= 4 else [corners[0], corners[k], corners[k + 1]], number))
    if not faces: sys.exit("%s: no face in it" % path)
    return [(o, m, outwards(c), number) for o, m, c, number in faces]


def face_normal(p):
    return body.cross(body.sub(p[2], p[0]), body.sub(p[3], p[1])) if len(p) == 4 else body.cross(body.sub(p[1], p[0]), body.sub(p[2], p[0]))


def outwards(corners):
    """The board hides a face by the way it looks, which is worked out from the order of its corners: that order is made
    to agree with their normals, which say where the outside is whatever the model was made with."""
    n = face_normal([v for v, _, _ in corners])
    return corners if sum(body.dot(n, m) for _, m, _ in corners) >= 0 else corners[::-1]


signed = lambda x, bits: round(x) & (1 << bits) - 1


def polygons(faces, path, both, tiles=TILES):
    """The body as the board's words, seven a polygon and four a corner, and its radius.

    FV2 has one body for a fighter's two costumes. Both of his are in it, each on squares of the sheet of its own, and
    every polygon is cut out by its texture, as the logo is: a costume's textures are transparent where the other body's
    are, so that one doesn't show. The edge of a texture then meets the other side of it, hence the quarter of a texel."""
    at, axes = body.FRAMES[WAIST]
    turned = body.dot(body.cross(axes[0], axes[1]), axes[2]) < 0
    local = lambda v: [body.dot(v, a) for a in axes]
    done, texels, way = [], collections.Counter(), collections.Counter()
    for _, m, c, number in faces:
        size = 128 if m.startswith("panda") else 256
        uv = [(t[0] * size, t[1] * size) for _, _, t in c]
        if m == "logo": tile = LOGO
        elif size == 128: tile = PANDA
        else:
            u, v = (sum(t[k] for t in uv) / len(uv) for k in (0, 1))
            tile = next((r for r in tiles if r[0] <= u < r[0] + r[2] and r[1] <= v < r[1] + r[3]), None)
            if tile is None or any(not (-0.6 <= t[0] - tile[0] <= tile[2] + 0.6 and -0.6 <= t[1] - tile[1] <= tile[3] + 0.6) for t in uv):
                sys.exit("%s, line %d: this face goes over the edge of its texture's rectangle in ours.png" % (path, number))
            uv = [(min(max(t[0] - tile[0], 0), tile[2]), min(max(t[1] - tile[1], 0), tile[3])) for t in uv]
        if both: uv = [tuple(min(max(t[k], 0.25), tile[2 + k] - 0.25) for k in (0, 1)) for t in uv]
        for a, b, ta, tb in zip(c, c[1:] + c[:1], uv, uv[1:] + uv[:1]):
            way[tile] += math.dist(a[0], b[0])
            texels[tile] += math.dist(ta, tb)
        done.append((m, tile, [(p, n, t) for (p, n, _), t in zip(c, uv)]))
    # (the level of detail as mk_custom_body.py has it; the logo last, since it lies on the rest)
    detail = {t: round(16384 * min(0.04, max(0.002, 3.24 * way[t] / max(texels[t], 1e-6)))) for t in way}
    done.sort(key=lambda f: (f[0] == "logo", f[1], f[0]))
    words, radius = [], 0
    for k, (m, (x, y, w, h), c) in enumerate(done):
        p = [(local(body.sub(v, at)), local(n), t) for v, n, t in (c[::-1] if turned else c)]
        n = body.unit(body.cross(body.sub(p[2][0], p[0][0]), body.sub(p[-1][0], p[1][0])) if len(p) == 4 else
                      body.cross(body.sub(p[1][0], p[0][0]), body.sub(p[2][0], p[0][0])))
        x, y, size = (x + SHEET_X) // 32, y // 32, lambda s: s.bit_length() - 6
        words += [SHINE[0] | (0x40 if len(p) == 4 else 0),
                  signed(n[0] * 4194303, 24) << 8 | 0x0B | (0x10 if m.endswith("-2faces") else 0) | (4 if k == len(done) - 1 else 0),
                  signed(n[1] * 4194303, 24) << 8,
                  signed(n[2] * 4194303, 24) << 8 | 0xC0 | size(w) << 3 | size(h),
                  0xFFFFFF00 | 0x40 | x >> 1,
                  detail[(x * 32 - SHEET_X, y * 32, w, h)] << 8 | (x & 1) << 7 | y,
                  0x04808400 | SHINE[1] | (0x80000000 if both or m == "logo" else 0)]
        for v, n, t in p:
            radius = max(radius, body.length(v))
            words += [signed(v[i] * 2048, 24) << 8 | signed(n[i] * 127, 8) for i in range(3)]
            words.append(signed(t[0] * 8, 16) << 16 | signed(t[1] * 8, 16))
    return words, body.small_float(radius * 1.01)


def squinting(faces, panda, squint):
    """The same faces, but those of the eyes, which take the textures of the face with the eyes shut tight."""
    head, eyes = squint
    out = []
    for o, m, c, number in faces:
        u, v = (sum(t[k] for _, _, t in c) / len(c) * 256 for k in (0, 1))
        x, y, w, h = HEAD_TILE
        if head and m != "logo" and x <= u < x + w and y <= v < y + h:
            dx, dy = (SQUINT[0] - x) / 256, (SQUINT[1] - y) / 256
            c = [(p, n, (t[0] + dx, t[1] + dy)) for p, n, t in c]
        out.append((o, m, c, number))
    for o, m, c, number in panda:
        u, v = (sum(t[k] for _, _, t in c) / len(c) * 128 for k in (0, 1))
        k = next((k for k, (x, y, w, h) in enumerate(PANDA_EYES) if x <= u < x + w and y <= v < y + h), None)
        if eyes and k is not None:
            x, y = PANDA_EYES[k][:2]
            to = lambda t: ((PANDA_SQUINT[0] + t[0] * 128 - x) / 256, (PANDA_SQUINT[1] + 28 * k + t[1] * 128 - y) / 256)
            m, c = m.replace("panda", "ours"), [(p, n, to(t)) for p, n, t in c]
        out.append((o, m, c, number))
    return out


def shadow(faces, square=None):
    """What casts his shadow: the solid round each of the objects. With a square of the sheet, it is there when that one is."""
    words, radius, n = [], 0, 0
    for name in sorted({f[0] for f in faces if f[1] != "logo"}):
        w, r, k = body.shadow([(m, c) for o, m, c, _ in faces if o == name], WAIST)
        at = 0
        while at < len(w):                               # (each solid says it is the last: only the last one is)
            w[at + 1] &= ~4
            if square:                                   # (cut out by a texture, a white one, the shadow's own colour being kept)
                x, y = (square[0] + SHEET_X) // 32, square[1] // 32
                w[at + 3] |= 0xC0
                w[at + 4] |= 0x40 | x >> 1
                w[at + 5] |= (x & 1) << 7 | y
                w[at + 6] |= 0x80000400
                for i in range(3): w[at + 10 + 4 * i] = 16 * 8 << 16 | 16 * 8
            last, at = at, at + 7 + 12
        words, radius, n = words + w, max(radius, r), n + k
        end = len(words) - (len(w) - last)
    words[end + 1] |= 4
    return words, radius, n


# ---- the textures, the names -----------------------------------------------------------------------------------------------


def square(folder, name):
    size = 128 if name == "panda.png" else 256
    rows = [list(r) for r in body.picture_of(folder, name, size, size)]
    if name != "logo.png" and any(p[3] < 128 for r in rows for p in r):
        sys.exit("%s: only the logo can have transparent pixels" % name)
    return rows


def squint_pictures(folder, both):
    """The textures of the face with the eyes shut tight: (the head's, Pandachan's eyes), each None if it isn't there."""
    out = []
    for name, size in (("ours-yeux-plisses.png", 64), ("panda-yeux-plisses.png", 128)):
        path = os.path.join(folder, name)
        if not os.path.isfile(path) or name.startswith("panda") and not both:
            out.append(None)
            continue
        w, h, rows = body.read_png(path)
        if (w, h) != (size, size): sys.exit("%s is %dx%d: it has to be %dx%d" % (path, w, h, size, size))
        if any(p[3] < 128 for r in rows for p in r): sys.exit("%s: no transparent pixels" % path)
        out.append([list(r) for r in rows])
    return out


def paste(rows, picture, x, y, w, h, at_x, at_y):
    for k in range(h): rows[at_y + k][at_x:at_x + w] = picture[y + k][x:x + w]


def textures(folder, rooms, changes, fv2, both, squint):
    """The two costumes' sets: eight squares of 128x128 each. With one body, the four of the logo are the same ones; with
    two, the other body's squares are all one, where nothing shows. The faces with the eyes shut tight are in places
    of ours.png that nothing else takes: each costume's where it shows, and nothing where the other's is."""
    where = lambda x, y: 0x00F4B000 | y // 32 << 7 | x // 32
    cut = lambda rows, x, y: [r[x:x + 128] for r in rows[y:y + 128]]
    head, eyes = squint
    seen_through = (0, 0, 0, 0)

    def with_faces(rows):
        if head: paste(rows, head, 0, 0, 64, 64, SQUINT[0], SQUINT[1])
        if both:
            x, y, w, h = PANDA_SQUINT
            for r in rows[y:y + h]: r[x:x + w] = [seen_through] * w
        return rows

    def stored(rows, x0):
        out = []
        for y, x in itertools.product((0, 128), (0, 128)):
            b = body.packed(cut(rows, x, y))
            out.append(struct.pack(">3I", rooms.put(b), where(SHEET_X + x0 + x, y), (len(b) - 12) * 2 + 12))
        return b"".join(out)
    logo = stored(square(folder, "logo.png"), LOGO[0])
    if both:
        def whitened(name, x, y):
            rows = square(folder, name)
            for r in rows[y:y + 32]: r[x:x + 32] = [(255, 255, 255, 255)] * 32
            return rows
        clear = [[(0, 0, 0, 0)] * 128] * 128
        entry = lambda at, size, x, y: struct.pack(">3I", at, where(SHEET_X + x, y), size)
        nothing, panda = body.packed(clear), body.packed(whitened("panda.png", *(SPOTS[1][k] - PANDA[k] for k in (0, 1))))
        size, hidden, shown = (len(nothing) - 12) * 2 + 12, rooms.put(nothing), rooms.put(panda)
        squares = list(itertools.product((0, 128), (0, 128, 256, 384)))
        # (Pandachan's eyes, on the square of ours.png they are in, which shows nothing else of hers)
        own = {PANDA[:2]: shown}
        if eyes:
            rows = [[seen_through] * 128 for _ in range(128)]
            for k, (x, y, w, h) in enumerate(PANDA_EYES):
                paste(rows, eyes, x, y, w, h, PANDA_SQUINT[0] % 128, PANDA_SQUINT[1] % 128 + 28 * k)
            own[(PANDA_SQUINT[0] // 128 * 128, PANDA_SQUINT[1] // 128 * 128)] = rooms.put(body.packed(rows))
        costumes = [stored(with_faces(whitened("ours.png", *SPOTS[0])), 0)[:36] + entry(hidden, size, *PANDA[:2]) + logo,
                    b"".join(entry(own.get((x, y), hidden), size, x, y) for y, x in squares)]
    else:
        second = os.path.isfile(os.path.join(folder, "ours-2.png"))
        costumes = [stored(with_faces(square(folder, name)), 0) + logo for name in ("ours.png", "ours-2.png" if second else "ours.png")]
    for number, costume in zip(SETS, costumes):
        listed = rooms.put(costume + b"\xFF" * 4)
        for k, new in ((0, (listed - body.TEXTURE_LISTS >> 2) & 0xFFFFFFFF), (4, body.BANK)):
            changes[body.TEXTURE_SETS + 8 * number + k] = new
            if fv2.w(body.TEXTURE_SETS + 8 * number + k): sys.exit("texture set %d isn't free" % number)


def branch(at, to): return 0x48000001 | to - at & 0x03FFFFFC


def names(folder, rooms, changes, half):
    big, small = body.picture_of(folder, "nom-selection.png", 224, 64), body.picture_of(folder, "nom-combat.png", 80, 16)
    big_colours, big = body.fewer_colours(big, BIG_COLOURS)
    small_colours, small = body.fewer_colours(small, 255 - BIG_COLOURS)
    as_word = lambda c: c[2] << 10 | c[1] << 5 | c[0]
    palette = [0xFFFF] + [as_word(c) for c in big_colours] + [0] * (BIG_COLOURS - len(big_colours)) + [as_word(c) for c in small_colours]
    palette += [0] * (256 - len(palette))
    data = body.tiles(big, lambda i: i + 1) + body.tiles(small, lambda i: i + 1 + BIG_COLOURS if i >= 0 else 0)
    tiles = rooms.put(struct.pack(">2H", len(data) // 64, 0) + data + bytes(4))
    colours = rooms.put(struct.pack(">257H", 1, *palette) + bytes(2))
    for number, (w, h, first) in zip(PICTURE_NUMBERS, ((28, 8, 0), (10, 2, 224))):
        changes[PICTURES + 8 * number] = rooms.put(struct.pack(">%dH" % (2 + w * h), w, h, *range(first, first + w * h)))
        changes[PICTURES + 8 * number + 4] = SET
    for table, which in NAME_TABLES:
        half(table + 2 * ID, PICTURE_NUMBERS[which])
    changes[RANKING_NAMES + 4 * ID] = rooms.put(b"KUMACHAN\0\0\0\0")   # (in letters: KUMA before)

    # Two routines, each called for the last set of a screen: that set first, as the game does, and then his page
    code = []
    (a, to_a), (b, to_b) = PLACES.items()
    starts = {}
    for load, copy, what in ((LOAD_TILES, COPY_TILES, tiles), (LOAD_COLOURS, COPY_COLOURS, colours)):
        starts[load] = UNUSED_CODE + 4 * len(code)
        here = lambda: UNUSED_CODE + 4 * len(code)
        code += [0x9421FFF0, 0x7C0802A6, 0x90010004, 0x90810008]                     # stwu r1,-16(r1); mflr r0; stw r0,4(r1); stw r4,8(r1)
        code.append(branch(here(), load))
        code += [0x80010008, 0x38800000 | to_a << 4, 0x2C000000 | a, 0x41820008,     # lwz r0,8(r1); li r4,his; cmpwi r0,place; beq +8
                 0x38800000 | to_b << 4,                                             # li r4,the other
                 0x3CC00000 | PLACE_OF_SET >> 16, 0x60C60000 | PLACE_OF_SET & 0xFFFF, 0xB0860000,   # lis r6; ori r6,r6; sth r4,0(r6)
                 0x3C600000 | what >> 16, 0x60630000 | what & 0xFFFF]                # lis r3; ori r3,r3
        code.append(branch(here(), copy))
        code += [0x80010004, 0x7C0803A6, 0x38210010, 0x4E800020]                     # lwz r0,4(r1); mtlr r0; addi r1,r1,16; blr
    if UNUSED_CODE + 4 * len(code) > UNUSED_END: sys.exit("the routines take too much room")
    for k, w in enumerate(code): changes[UNUSED_CODE + 4 * k] = w
    for at, load in CALLS: changes[at] = branch(at, starts[load])
    return CALLS, UNUSED_CODE + 4 * len(code)


def faces_routine(fv2, changes, at):
    """player_set_head puts the model of the face shown in models[3], the head; his, in models[12], where his body
    hangs, since all of him is one. A routine after the names' takes its store: with the face, which body."""
    if fv2.w(SET_HEAD) != SET_HEAD_WAS: sys.exit("player_set_head isn't what it should be")
    jump = lambda a, to: 0x48000000 | to - a & 0x03FFFFFC
    code = [0x896E0000 | CHARA,                         # lbz r11,0xB8(r14)  (who he is)
            0x2F8B0000 | ID,                            # cmpwi cr7,r11,15  (cr0 is what the caller tests next)
            0x409E000C,                                 # bne cr7,+12
            0x900E60A8 + 4 * WAIST,                     # stw r0,models[12](r14)
            jump(at + 16, SET_HEAD_BACK),
            SET_HEAD_WAS,                               # stw r0,models[3](r14), as it was
            jump(at + 24, SET_HEAD_BACK)]
    if at + 4 * len(code) > UNUSED_END: sys.exit("the routines take too much room")
    for k, w in enumerate(code): changes[at + 4 * k] = w
    changes[SET_HEAD] = jump(SET_HEAD, at)




# ---- the moves ---------------------------------------------------------------------------------------------------------------


def moves(sat, fv2, rooms, changes):
    """His moves, under numbers after the game's last, and all that needs them. Returns his list of moves."""
    pack.SOUNDS.update(SOUNDS)
    pack.FACES = FACES
    pack.OWN_SOUNDS = {n: 0x00A07E00 | k for k, n in enumerate(OWN_SOUNDS)}
    fighting, common = pack.moves_needed(sat), pack.common_moves(sat, fv2)
    need = pack.with_those_after(sat, fighting | {m & 0x1FFF for m, _ in common.values()})
    copies, places = [(m, None) for m in sorted(fighting)], {}
    for f, (m, head) in common.items():
        k = (m & 0x1FFF, None if m & 0x1FFF in fighting else head)
        places[f] = k
        if k not in copies: copies.append(k)
    copies += [(m, None) for m in sorted(need) if m not in {c[0] for c in copies}]
    numbers, ids = {k: N_MOVES + 1 + i for i, k in enumerate(copies)}, {}
    for (m, _), n in numbers.items(): ids.setdefault(m, n)
    flags = lambda n: (n & 0x6000) << 1
    number = lambda n: flags(n) | ids[n & 0x1FFF]
    dropped, n_new = collections.Counter(), len(numbers)

    # The addresses of the moves are a table that ends where the first moves' own data begins, which nothing else
    # points to: those go elsewhere, and the table goes on over them
    table_end = MOVES_END + 4 * n_new
    where = sorted({fv2.w(fv2.MOVES + 4 * i) for i in range(N_MOVES)} - {0})
    if where[0] != MOVES_END: sys.exit("the moves aren't where they should be")
    for i in range(N_MOVES):
        p = fv2.w(fv2.MOVES + 4 * i)
        if p and p < table_end:
            changes[fv2.MOVES + 4 * i] = rooms.put(fv2.b(p, where[where.index(p) + 1] - p))
    # The motions' table ends where the list of their names begins, for the game's own debug windows: likewise
    listed = fv2.w(MOTION_NAMES)
    if listed != fv2.MOTIONS + 24 * N_MOVES: sys.exit("the motions' names aren't where they should be")
    name = rooms.put(b"KUMACHAN\0\0\0\0")
    changes[MOTION_NAMES] = rooms.put(fv2.b(listed, 4 * N_MOVES) + struct.pack(">I", name) * n_new)
    changes[MOTION_COUNT] = N_MOVES + n_new

    stored, most = {}, 0
    for (m, head), n in numbers.items():
        frames, curves = sat.motion(m)
        if m not in stored:
            arrays, keys = pack.convert_motion(frames, curves)
            most, stored[m] = max(most, keys), [rooms.put(b) for b in arrays]
        for k, at in enumerate(stored[m]): changes[fv2.MOTIONS + 24 * (n - 1) + 4 * k] = at
        changes[fv2.MOVES + 4 * (n - 1)] = rooms.put(pack.convert_move(sat.move(m), number, dropped, frames, head))

    # The reach before a throw is the game's own, and what Saturn didn't have is on KUHN's commands
    p = fv2.w(fv2.SCRIPTS + 4 * KUHN)
    while fv2.ram[p] != 0x68 or fv2.w(p + 12) != 0x80000000: p += 4
    reach, size = fv2.h(p + 6), len(pack.convert_script(sat.script, fv2, number, 0, collections.Counter()))
    fv2.SCRIPT_AT = rooms.put(bytes(size))
    script = pack.convert_script(sat.script, fv2, number, reach, dropped)
    for at, end, block in rooms.blocks:
        if at <= fv2.SCRIPT_AT < end: block[fv2.SCRIPT_AT - at:fv2.SCRIPT_AT - at + size] = script
    changes[fv2.SCRIPTS + 4 * ID] = fv2.SCRIPT_AT

    roles = [fv2.h(fv2.ROLES + 2 * f) for f in range(122)]
    for f, k in places.items(): roles[f] = flags(common[f][0]) | numbers[k]
    print("  %d moves (%d of his %d own, %d of every fighter's): numbers %d to %d; commands %d bytes; the most keys in one: %d"
          % (len(need), len(sat.his & need), len(sat.his), len(places), N_MOVES + 1, N_MOVES + n_new, size, most))
    if dropped: print("  without a counterpart, left out: " + ", ".join("%s (%d)" % x for x in sorted(dropped.items())))
    return roles


# ---- his record ----------------------------------------------------------------------------------------------------------------


def record(fv2, rooms, changes, roles, squint_body):
    w = [fv2.w(RECORD + 4 * k) for k in range(RECORD_WORDS)]
    if fv2.w(RECORDS + 4 * ID) != RECORD or w[16] != fv2.ROLES or w[17] != 0x00125298:
        sys.exit("record 15 isn't what it should be")
    nothing = 0xFFFFFFFF
    models = [fv2.w(w[0])] + [nothing] * (LIST_WORDS - 1)
    models[WAIST], models[SHADOWS + WAIST] = PART, PART + 1
    models = rooms.words(*models)
    none = rooms.words(*[nothing] * 8)                   # (sixteen halfwords: no head, no hand, whatever its shape)
    pair = rooms.words(none, none)
    either = rooms.words(pair, pair)
    places = [list(struct.unpack(">4f2H", fv2.b(w[17] + 20 * k, 20))) for k in range(32)]
    for k, x, z, radius in HIT:
        if x is not None: places[k][0], places[k][2] = x, z
        places[k][3] = radius
    w[:12] = [models] * 4 + [models + 4 * SHADOWS] * 8
    w[13], w[14] = either, either                        # (the hands by side and armour; the heads by armour, then the same three levels)
    if squint_body:                                      # (his whole body for each face: the one with the eyes shut for 1)
        faces = [PART] * 16
        faces[1] = squint_body
        faces = rooms.words(*(a << 16 | b for a, b in zip(faces[::2], faces[1::2])))
        pair = rooms.words(faces, faces)
        w[14] = rooms.words(pair, pair)
    w[16] = rooms.put(struct.pack(">122H", *roles))
    w[17] = rooms.put(b"".join(struct.pack(">4f2H", *p) for p in places))
    w[25], w[26] = w[25] & 0xFFFFFF00 | SETS[0], SETS[1] << 16 | w[26] & 0xFFFF
    changes[RECORDS + 4 * ID] = rooms.words(*w)
    changes[ARMOUR + 4 * ID] = rooms.words(*[0] * 24)
    for at, was, now in HEAD_OF_15:
        if fv2.w(at) != was: sys.exit("player_set_head isn't what it should be")
        changes[at] = now


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder", help="ours.obj and its pictures")
    ap.add_argument("disc", help="track 1 of the Saturn disc, MODE1/2352 (.bin)")
    ap.add_argument("rom", help="fvipers2.zip")
    ap.add_argument("-o", "--out", default="fv2-kumachan.dat")
    a = ap.parse_args()
    sat, fv2 = Saturn(a.disc), Board(a.rom)
    rooms, changes, sites = Rooms(fv2), {}, {}

    def half(at, value):
        word = at & ~3
        old = changes.get(word, fv2.w(word))
        changes[word] = old & 0xFFFF0000 | value if at & 2 else value << 16 | old & 0xFFFF

    model, other = os.path.join(a.folder, "ours.obj"), os.path.join(a.folder, "panda.obj")
    both = os.path.isfile(other)
    squint = squint_pictures(a.folder, both)
    roles = moves(sat, fv2, rooms, changes)
    record(fv2, rooms, changes, roles, PART + 2 if any(squint) else None)
    calls, free = names(a.folder, rooms, changes, half)
    for at, load in calls:
        if fv2.w(at) != branch(at, load): sys.exit("the tiles aren't loaded where they should be")
    if any(squint): faces_routine(fv2, changes, free)
    textures(a.folder, rooms, changes, fv2, both, squint)
    faces, panda = read_obj(model), read_obj(other) if both else []
    if both and any(PANDA[0] <= t[0] * 256 - 1 and PANDA[1] <= t[1] * 256 - 1 for _, m, c, _ in faces if m != "logo" for _, _, t in c):
        sys.exit("%s: the last quarter of ours.png is Pandachan's" % model)
    if any(t[0] * 128 > 96 and t[1] * 128 > 96 for _, _, c, _ in panda for _, _, t in c):
        sys.exit("%s: the last 32x32 of panda.png are the shadow's" % other)
    words, radius = polygons(faces + panda, model, both)
    cast, shade, n_cast = shadow(faces, SPOTS[0] if both else None)
    if both:
        his, r, n = shadow(panda, SPOTS[1])
        cast[[k for k in range(1, len(cast), 19)][-1]] &= ~4                          # (not the last polygon any more)
        cast, shade, n_cast = cast + his, max(shade, r), n_cast + n
    first = [0, len(words)]
    words += cast
    radii = [radius, shade]
    if any(squint):                                      # (the body with the eyes shut tight, part PART + 2)
        other_words, r = polygons(squinting(faces, panda, squint), model, both, TILES + (SQUINT, PANDA_SQUINT))
        first.append(len(words))
        words += other_words
        radii.append(r)
    nodes = []
    for k, r in enumerate(radii):
        nodes += [0x80000012, 0, 0, 0x20000000, 0, 0, 0, 0x01000000 | POLYGONS_AT + first[k], 0x01000000, r << 16 | r]

    pictures = []
    for name, shape in (("portrait.png", None), ("image-fin.png", (4, 3))):
        path = os.path.join(a.folder, name)
        if shape is None and not os.path.isfile(path): sys.exit("%s: not there" % path)
        w, h, rows = body.read_png(path) if os.path.isfile(path) else (0, 0, [])
        if max(w, h) > (2048 if shape else 1024) or shape and w * shape[1] != h * shape[0]:
            sys.exit("%s is %dx%d: %s" % (path, w, h, "it has to be 4 wide for 3 high, 2048x1536 at most" if shape else "1024x1024 at most"))
        pictures.append(struct.pack(">2I", w, h) + b"".join(bytes(itertools.chain.from_iterable(p[::-1] for p in r)) for r in rows))

    # The file, big-endian: who he is; {where, what is there} once the game is ready; {which memory: 0 the processor's, 1 the culling RAM, 2 the polygon RAM; where; how many words;
    # the words}, all in places that are empty; {where, what is there, what goes there}; the two pictures; and his
    # sounds, how many and their rate, then {bytes, the bytes up to a word}
    blocks = [(0, at, bytes(b) + bytes(-len(b) % 4)) for at, _, b in rooms.blocks if b]
    blocks.append((0, DIRECTORY + 4 * PART, struct.pack(">%dI" % len(radii), *(NODES_AT + 10 * k for k in range(len(radii))))))
    blocks += [(1, NODES_AT, struct.pack(">%dI" % len(nodes), *nodes)), (2, POLYGONS_AT, struct.pack(">%dI" % len(words), *words))]
    listed = [(at, fv2.w(at), new) for at, new in sorted(changes.items()) if fv2.w(at) != new]
    out = b"FV2ADD02" + struct.pack(">5I", ID, *READY, len(blocks), len(listed))
    out += b"".join(struct.pack(">3I", s, at, len(b) // 4) + b for s, at, b in blocks)
    out += b"".join(struct.pack(">3I", *c) for c in listed) + b"".join(pictures)
    sounds = pack.saturn_effects(sat.effects, OWN_SOUNDS)
    out += struct.pack(">2I", len(sounds), RATE) + b"".join(struct.pack(">I", len(b)) + b + bytes(-len(b) % 4) for b in sounds)
    out += struct.pack(">I", zlib.crc32(out))
    with open(a.out, "wb") as f: f.write(out)
    print("  body %d faces, shadow %d, %d words%s; %s of the CROM; %d words changed; sounds %s" % (
        len(faces) + len(panda), n_cast, len(words), ", with the eyes shut tight" if any(squint) else "",
        " + ".join("%d bytes of %d" % (len(b), end - at) for at, end, b in rooms.blocks), len(listed), ", ".join(str(len(b)) for b in sounds)))
    print("%s: %d bytes" % (a.out, len(out)))


if __name__ == "__main__":
    main()
