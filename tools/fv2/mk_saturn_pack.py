#!/usr/bin/env python3
"""The custom fighter's moves, commands and noises, converted from YOUR Fighting Vipers disc (Saturn, Japan, Rev A).

    python tools/fv2/mk_saturn_pack.py "<Fighting Vipers (Track 01).bin>" "<fvipers2.zip>" [-o fv2-custom-fighter.dat]

Reads the two images and writes one file, which the port loads beside its settings.ini (docs/fv2-custom-fighter.md).
Neither image is changed, and nothing of Sega's is in this script: what it converts is read from the two images each
time. The file it writes DOES hold Sega's data. It is for the owner of both games: don't pass it on, don't commit it.

No module outside the standard library.
"""
import argparse
import collections
import struct
import sys
import zipfile
import zlib

# ---- the Saturn disc ----------------------------------------------------------------------------------------------


def disc_files(path, names):
    """Track 1, MODE1/2352: 16 bytes of header then 2048 of data a sector, ISO 9660."""
    f = open(path, "rb")

    def read(lba, size):
        out = bytearray()
        for i in range((size + 2047) // 2048):
            f.seek((lba + i) * 2352 + 16)
            out += f.read(2048)
        return bytes(out[:size])
    root = read(16, 2048)
    if root[1:6] != b"CD001":
        sys.exit("%s: not a MODE1/2352 track with an ISO 9660 disc in it" % path)
    root = root[156:190]
    d = read(*struct.unpack("<I", root[2:6]), *struct.unpack("<I", root[10:14]))
    found, o = {}, 0
    while o < len(d):
        n = d[o]
        if n == 0:                                       # (the end of a sector)
            o = (o // 2048 + 1) * 2048
            continue
        name = d[o + 33:o + 33 + d[o + 32]].decode("latin1").split(";")[0]
        if name in names:
            found[name] = read(*struct.unpack_from("<I", d, o + 2), *struct.unpack_from("<I", d, o + 10))
        o += n
    for n in names:
        if n not in found:
            sys.exit("%s: no %s on it: it isn't Fighting Vipers" % (path, n))
    return found


class Saturn:
    PROGRAM = 0x06004000
    LISTS, COMMON, INFO = 0x0607F124, 0x0607F168, 0x06067B78
    MOVES, N_MOVES = 0x0606DAD8, 767
    CRIES = 0x0606D088                                   # by number of the cry (from 1), then by fighter
    WHO = 9
    ROLES, POSES, ENTRANCE = 0x06067464, 0x0605E70E, 0x0605E7AE   # his list of moves (+20 a fighter), and his poses
    # (each command's and each event's size, read in the program's own handlers)
    COMMANDS = {1: 4, 2: 8, 3: 16, 4: 12, 5: 8, 6: 8, 7: 4, 9: 16, 10: 8, 12: 4, 14: 16, 17: 8, 18: 8, 19: 8, 20: 4,
                21: 8, 22: 4, 23: 4, 24: 16, 25: 8, 26: 16, 27: 12, 28: 8, 29: 8, 30: 4, 31: 4}
    EVENTS = {3: 8, 4: 8, 10: 12, 11: 8, 14: 8, 18: 8, 19: 12, 20: 12, 21: 12, 22: 12, 23: 12, 24: 12, 28: 8}

    def __init__(self, path):
        f = disc_files(path, ("AAFV.BIN", "MOT_PEP.BIN", "MOT_COM.BIN", "WPEP.BIN", "CPEPSI.BIN"))
        self.a, self.script, self.noises = f["AAFV.BIN"], f["WPEP.BIN"], f["CPEPSI.BIN"]
        self.where, self.his = {}, set()
        for table, data in ((self.COMMON, f["MOT_COM.BIN"]), (self.w(self.LISTS + 4 * self.WHO), f["MOT_PEP.BIN"])):
            at = 0
            while self.h(table):
                self.where[self.h(table)] = (data, at)
                if data is f["MOT_PEP.BIN"]:
                    self.his.add(self.h(table))
                at = (at + self.h(table + 2) + 3) & ~3
                table += 4
            if at != len(data):
                sys.exit("the motions aren't where they should be: another release of the disc than Rev A?")

    def h(self, a): return struct.unpack_from(">H", self.a, a - self.PROGRAM)[0]
    def w(self, a): return struct.unpack_from(">I", self.a, a - self.PROGRAM)[0]

    def motion(self, m):
        """Its frames, and its 57 curves: None, or [(frame, in, out, value)] with slopes a frame."""
        data, at = self.where[m]
        n, times, values, _ = struct.unpack_from(">4H", self.a, self.INFO - self.PROGRAM + 8 * (m - 1))
        t, v, c, curves = at + times, at + values, at + 15, []
        wide = n >= 255

        def value():
            nonlocal v
            v += 2
            return struct.unpack_from(">h", data, v - 2)[0]
        for i in range(57):
            code = data[at + i // 4] >> 2 * (i % 4) & 3
            if code == 0:
                curves.append(None)
                continue
            if code == 1:
                x = value()
                curves.append([(0, 0, 0, x), (n - 1, 0, 0, x)])
                continue
            k = data[c]
            c += 1
            T = [0] + list(struct.unpack_from(">%d%s" % (k, "H" if wide else "B"), data, t)) + [n - 1]
            t += k * (2 if wide else 1)
            if code == 3:
                x, out = value(), value()
                keys = [(0, 0, out, x)]
                for j in range(k):
                    i_, x, o_ = value(), value(), value()
                    keys.append((T[j + 1], i_, o_, x))
                i_, x = value(), value()
                keys.append((n - 1, i_, 0, x))
            else:                                        # straight from one to the next: the slopes that say so
                X = [value() for _ in T]
                s = [(b - a) / max(1, tb - ta) for a, b, ta, tb in zip(X, X[1:], T, T[1:])]
                keys = [(T[j], s[j - 1] if j else 0, s[j] if j < len(s) else 0, X[j]) for j in range(len(X))]
            curves.append(keys)
        return n, curves

    def move(self, m):
        p = self.w(self.MOVES + 4 * (m - 1)) - self.PROGRAM
        a, m = self.a, dict(status=self.w(p + self.PROGRAM), more=self.h(p + 4 + self.PROGRAM), first=self.a[p + 6], last=self.a[p + 7],
                            commands=[], events=[])
        p += 8
        while a[p] not in (0, 8):
            m["commands"].append(a[p:p + self.COMMANDS[a[p]]])
            p += self.COMMANDS[a[p]]
        if a[p] == 8:
            p += 4
            while a[p + 2]:
                n = self.EVENTS.get(a[p + 2], 4)
                m["events"].append(a[p:p + n])
                p += n
        return m

    def samples(self):
        """His noises: signed 8-bit, one channel, the end of a table of (place, bytes, place)."""
        out, d, o = [], self.noises, 4
        while struct.unpack_from(">I", d, o)[0] >> 31 and (not out or o < first):
            at, size = struct.unpack_from(">2I", d, o)
            at, size = at & 0xFFFFFF, size & 0xFFFFFF
            first = at if not out else first
            out.append(d[at:at + size])
            o += 12
        return out


def saturn_effects(se, numbers):
    """Saturn's own sounds, from SE_GAME.BIN (at 0x4000 of the sound memory): the samples A0 11 n plays, in the order
    of numbers. A0 <song> <track>: song 0x11 is the sounds of the game (0x12 on, each fighter's cries), and its track n
    one note of the first program, whose key is the layer that names the sample, by bank and number; bank 0 is this
    file's. Signed 8-bit, as his cries."""
    H = lambda o: struct.unpack_from(">H", se, o)[0]
    W = lambda o: struct.unpack_from(">I", se, o)[0]
    SONGS, LAYERS, SAMPLES, AT = 0x1C0C, 0x1484, 0x2300, 0x4000
    if len(se) != 284676 or W(0) != AT + SAMPLES or W(SAMPLES) != 63 or H(LAYERS - 2) != 158:
        sys.exit("SE_GAME.BIN isn't what it should be: another release of the disc than Rev A?")
    song = SONGS + H(SONGS + 4)
    out = []
    for n in numbers:
        track = se[SONGS + H(song + 2 + 2 * n):][:8]
        if n > H(song) or track[:2] != b"\xC0\xDF" or track[5:8] != b"\xFF\x2F\x00":
            sys.exit("SE_GAME.BIN: sound %02X isn't one note" % n)
        layer = se[LAYERS + 12 * (track[2] + (128 if track[4] & 1 else 0)):][:2]
        if layer[0] != 0: sys.exit("SE_GAME.BIN: sound %02X is another file's" % n)
        at, size = W(SAMPLES + 4 + 12 * layer[1]) & 0xFFFFFF, W(SAMPLES + 8 + 12 * layer[1])
        out.append(se[at - AT:at - AT + size])
    return out


# ---- Fighting Vipers 2's board --------------------------------------------------------------------------------------


class Board:
    ROM = 0xFF800000                                     # the fixed CROM
    MOTIONS, N_MOTIONS = 0xFF980008, 3003                # {length, bones, counts, times, kinds, values}
    MOVES = 0x000B4368
    SCRIPTS = 0x00110CA8
    CRIES, CRIES_ASIA = 0x000ED480, 0x000ED9C0           # [21][16], by number and by fighter
    CHOSEN = (0x000EE000, 0x000EE040, 0x000EE080)        # [16]: what he says when chosen
    ROLES, ROLES_COPY = 0x000E9EEC, 0x00306F00           # Kuhn's list of moves, and the custom fighter's copy
    WHO = 12
    # Two places the game leaves empty: the end of the part directory in RAM, and a run of zeros in the CROM
    SCRIPT_AT, SCRIPT_END = 0x003073A0, 0x0030A00C
    DATA_AT, DATA_END = 0xFFD41E00, 0xFFD98000       # (the custom fighter's textures come after)
    COMMANDS = {1: 4, 2: 8, 3: 24, 4: 20, 5: 8, 6: 8, 7: 4, 9: 16, 10: 8, 11: 12, 12: 4, 14: 16, 15: 4, 17: 8, 18: 12,
                19: 16, 20: 8, 21: 4, 22: 4, 23: 8, 24: 12, 25: 8, 26: 4, 27: 12, 28: 4}

    def __init__(self, path):
        z = zipfile.ZipFile(path)
        by_end = {n.rsplit(".", 1)[-1]: n for n in z.namelist()}
        try:
            parts = [z.read(by_end[k]) for k in ("20", "19", "18", "17")]
        except KeyError:
            sys.exit("%s: not Fighting Vipers 2 (Japan, Revision A)" % path)
        fixed = bytearray(len(parts[0]) * 4)
        for k, p in enumerate(parts):
            fixed[k * 2::8], fixed[k * 2 + 1::8] = p[1::2], p[0::2]
        self.rom, self.base = bytes(fixed), 0x100000000 - len(fixed)
        self.ram = zlib.decompressobj(31).decompress(self.rom)
        # (the set's own banked CROM shows below the fixed one, and the motions' table can be in either)
        if self.base > self.ROM:
            banked = [z.read(by_end[k]) for k in ("16", "15", "14", "13")]
            low = bytearray(len(banked[0]) * 4)
            for k, p in enumerate(banked):
                low[k * 2::8], low[k * 2 + 1::8] = p[1::2], p[0::2]
            self.rom = bytes(low[:self.base - self.ROM]) + self.rom
            self.base = self.ROM
        if self.w(self.MOTIONS - 8) != self.N_MOTIONS or self.w(self.SCRIPTS + 4 * self.WHO) != 0x000F0C44:
            sys.exit("%s: not Fighting Vipers 2 (Japan, Revision A)" % path)

    def b(self, a, n):
        d, at = (self.ram, a) if a < 0x800000 else (self.rom, a - self.base)
        return d[at:at + n]

    def h(self, a): return struct.unpack(">H", self.b(a, 2))[0]
    def w(self, a): return struct.unpack(">I", self.b(a, 4))[0]


# Numbers nothing in the game leads to: not a table, not a command, not another move, not a number written in the
# program. Those named as one half of a throw or as a variant of another move come last, and then those met only as
# the number of a hand's model, never of a move.
FREE = [
    464, 467, 522, 593, 597, 617, 651, 713, 731, 732, 801, 818, 834, 861, 903, 906, 911, 918, 921, 932, 939,
    957, 965, 966, 969, 981, 1001, 1010, 1019, 1022, 1034, 1038, 1041, 1068, 1103, 1106, 1107, 1109, 1113,
    1115, 1116, 1149, 1154, 1155, 1173, 1179, 1190, 1236, 1302, 1349, 1350, 1406, 1407, 1415, 1428, 1433, 1434,
    1446, 1497, 1502, 1503, 1514, 1517, 1518, 1524, 1527, 1533, 1545, 1551, 1553, 1554, 1562, 1563, 1565, 1581,
    1586, 1611, 1631, 1677, 1691, 1715, 1812, 1836, 1838, 1931, 2046, 2061, 2067, 2069, 2253, 2256, 2265, 2270,
    2283, 2301, 2303, 2315, 2321, 2339, 2348, 2381, 2397, 2417, 2418, 2421, 2423, 2427, 2457, 2463, 2489, 2514,
    2549, 2550, 2552, 2553, 2631, 2642, 2670, 2771, 2775, 2777, 2783, 2787, 2936, 2939, 410, 1118, 1119, 1191,
    1235, 1674, 1689, 2307, 2316, 2322, 2349, 2517, 2519, 2520, 2522, 2523, 2525, 2526, 2529, 2531, 2532, 2534,
    2535, 2537, 2538, 2540, 2541, 2544, 2559, 2564, 2565, 2598, 2937, 2940,
    674, 711, 881, 1053, 1062, 1067, 1124, 1125, 1128, 1130, 1131, 1133, 1143, 1185, 1253, 1370, 1385,
]

# ---- the moves every fighter has -------------------------------------------------------------------------------------

# FV2's list of them (MoveList: 121 numbers a fighter) <- Saturn's (62), by place. What isn't here has no counterpart
# on Saturn and stays Kuhn's: guarding on the move, the walking steps, running backwards, lying face down and getting up
# from there, breaking a fall, reaching for a throw.
ROLES = {0: 0, 1: 1, 2: 2, 3: 3, 4: 5, 5: 7, 6: 8, 7: 10, 8: 4, 9: 6, 10: 9, 11: 11,           # stances, and between them
         12: 13, 13: 14, 14: 16, 16: 19, 17: 17, 18: 18, 19: 20, 20: 21, 21: 21, 22: 12, 26: 15,   # guard
         28: 22, 30: 24, 31: 26, 32: 27, 33: 23, 34: 25, 35: 29, 36: 30,                       # steps, turning
         37: 31, 38: 33, 39: 34, 40: 36, 41: 37, 42: 38, 43: 39, 44: 40, 45: 41, 46: 42, 47: 43, 51: 44,   # walk, run
         52: 45, 53: 48, 54: 48, 55: 46, 56: 47, 57: 49,                                       # jumps, roll, lying
         59: 50, 60: 51, 63: 56, 64: 57, 67: 58, 68: 59, 71: 52, 72: 53, 75: 54, 76: 55,       # getting up
         79: 60, 80: 61, 81: 60, 82: 61, 110: 0}
GUARDS = {15: 108, 23: 196, 111: 108}                    # (held guards: Saturn reaches them by "what follows" alone)
OPEN_POSES, WIN_POSES = (103, 104, 105), (106, 107, 108)
UNUSED = (576,)                                          # among his own motions, and no command of his leads there

# ---- motions ----------------------------------------------------------------------------------------------------------

# Saturn's curves by three -> FV2's bone and the first of its three curves (0: place, 3: angle). Angles come z, y, x.
PLACES = ((0, 1), (3, 4), (6, 9), (9, 30), (12, 15), (15, 58), (18, 49))
ANGLES = ((21, 1), (24, 2), (27, 7), (30, 27), (33, 32), (36, 12), (39, 17), (42, 42), (45, 55), (48, 59), (51, 46), (54, 50))
ALWAYS = {1, 2, 4, 7, 9, 12, 15, 27, 30, 42, 46, 49, 50, 55, 58, 59}   # (32 and 17, the hands, only when they move)
FULL_TURN = 2 * 3.141592653589793 / 1024


def convert_motion(n, curves):
    """The six arrays of FV2's MotionData, each of bytes."""
    bones = collections.defaultdict(dict)
    for first, bone in PLACES:
        for k in range(3):
            bones[bone][k] = (curves[first + k], 1 / 1024)
    for first, bone in ANGLES:
        if bone in ALWAYS or any(curves[first + k] for k in range(3)):
            for k in range(3):
                bones[bone][5 - k] = (curves[first + k], FULL_TURN)
    B, C, T, K, V, total = b"", b"", b"", b"", b"", 0
    for bone in sorted(bones):
        B += struct.pack(">2H", bone, sum(0x100 >> j for j in bones[bone]))
        for j in sorted(bones[bone]):
            keys, unit = bones[bone][j]
            keys = sorted(keys or [(0, 0, 0, 0), (n - 1, 0, 0, 0)], key=lambda k: k[0])   # (one of Saturn's has two swapped)
            C += struct.pack(">H", len(keys) - 2)
            T += b"".join(struct.pack(">H", k[0]) for k in keys[1:-1])
            kinds = []
            for _, i, o, v in keys:
                i, o, v = i * 30 * unit, o * 30 * unit, v * unit   # (a second is thirty frames)
                kind = (v != 0) if i == o == 0 else 2 if i == o else 3
                kinds.append(int(kind))
                V += struct.pack(">%df" % kind, *((), (v,), (o, v), (i, o, v))[kind])
            total += len(keys)
            kinds += [0] * (-len(kinds) % 4)
            K += bytes(a << 6 | b << 4 | c << 2 | d for a, b, c, d in zip(*[iter(kinds)] * 4))
    return [struct.pack(">H", n), B + b"\xFF\xFF", C, T, K, V], total


# ---- what a move does ----------------------------------------------------------------------------------------------------

WALL, FV2_WALL = b"\x02\xD9", 158                      # falling back from a wall: 729 on Saturn, the same for everyone in both
reverse = lambda v: int("{:032b}".format(v)[::-1], 2)
fixed = lambda w: struct.unpack(">i", w)[0] / 65536
KICKS = (9, 10, 14, 15)                                  # the limbs whose plain blow, 0 on Saturn, FV2 numbers 7
# the blows' own sounds, by the byte after A0 11, as FV2's (A0 2E) for the same kind of blow
SOUNDS = {0x03: 0x15, 0x12: 0x06, 0x14: 0x07, 0x15: 0x07, 0x16: 0x06, 0x17: 0x06, 0x18: 0x18, 0x1A: 0x29, 0x24: 0x15}
# Those FV2 has nothing like: the byte after A0 11 -> the command the port answers with one of the fighter's own samples
# (A0 7F n for this fighter's, A0 7E n for the added one's: src/host/custom_voices.h)
OWN_SOUNDS = {}
# His faces: Saturn's number (event 16) -> FV2's, whose 1 is the head his file has for it (fv2_custom_fighter.cpp).
# Pepsiman's 0 is the mouth open wide; his 1, all his moves begin with, and 2, the blows' he takes, are the same face.
FACES = {0: 1, 1: 0, 2: 0}


def status(v):
    """Saturn's word read from the other end; two bits have moved: running's, and 0x800000, the shoulder blows all
    fighters have (546-556, 748, 749), whose follow-ups ask whether the other is in one too, the two blows met
    (Kumachan's 548 then 751): FV2's are 0x2 (its own fighters' 892, 914, 1367... and their if_foe 30), and under
    0x100 a fighter of FV2's who meets one of Kumachan's had nothing to follow it with."""
    return reverse(v & ~0x08800000) | (8 if v & 0x08000000 else 0) | (2 if v & 0x800000 else 0)


def follows(c, at):
    """The number of the move that follows: Saturn's 0xFFFF, the same again, is 0x7FFF."""
    n = struct.unpack_from(">H", c, at)[0]
    return 0x7FFF if n == 0xFFFF else n


def convert_move(m, number, dropped, frames, head=None):
    """head: the twelve bytes Kuhn's move for the same use begins with."""
    s = struct.Struct
    out = head or struct.pack(">I2HI", status(m["status"]), m["first"], m["last"], reverse(m["more"]))
    H = lambda c, o: struct.unpack_from(">H", c, o)[0]
    for c in m["commands"]:
        k = c[0]
        if k in (1, 22):                                 # what follows; what follows if the throw takes
            n = follows(c, 2)
            out += c[:2] + s(">H").pack(n if 0x7FFB <= n <= 0x7FFF else number(n))
        elif k == 19:                                    # what follows, and another for one who hits the buttons enough
            out += b"\x01\0" + s(">H").pack(number(H(c, 2)))
            out += b"\x18\0\0\0" + s(">4H").pack(frames - 1, frames + 1, number(H(c, 4)), H(c, 6))
        elif k == 23:                                    # the frame from which one who gets up can do something else
            out += b"\x15" + c[1:]
        elif k in (2, 7, 12):
            out += c
        elif k == 3:                                     # jump
            # (Saturn's frame held in the air 0 is none: FV2 holds there, before the take-off, and the fighter
            # hung in the air for good -- Pepsiman's jumping punch. The frame before the landing instead.)
            off, hold, land = H(c, 2) or 1, H(c, 4), H(c, 6)
            if not hold and land:
                hold = max(off, land - 1)
            out += c[:2] + s(">5H3f").pack(0, off, hold, land, 0, fixed(c[8:12]), 0.0, 1.0)
        elif k == 4:                                     # attack
            unit, damage, how, at = c[1], c[2], c[3] >> 4, H(c, 6)
            flags = (0 if how & 1 else 0x8000) | (0x4000 if how & 8 else 0) | (0x2000 if how & 4 else 0)
            out += bytes((4, unit, c[3] & 15 or (7 if unit in KICKS else 0), damage))
            out += s(">2HI").pack(flags, H(c, 4), reverse(at & 0xFF00) | at & 0xFF)
            out += bytes((0, 0, c[11], c[10], 0, 0, 0, 0))
        elif k == 5:                                     # throw
            out += bytes((5, c[1], c[6], c[7])) + s(">2H").pack(number(H(c, 2)), H(c, 4))
        elif k == 6:                                     # when he is on the ground again
            out += s(">BB3H").pack(6, 0, H(c, 2), H(c, 4), 0)
        elif k == 9:                                     # leap
            out += bytes((9, 0, c[1], 0)) + s(">3f").pack(*(fixed(c[o:o + 4]) for o in (4, 8, 12)))
        elif k == 10:                                    # one of two moves at a frame
            out += bytes((10, 0, 0, c[1])) + s(">2H").pack(H(c, 2), number(H(c, 4)))
        elif k == 14:                                    # damage by distance
            out += bytes((14, 0, c[1], c[2])) + s(">3f").pack(*(fixed(c[o:o + 4]) for o in (4, 8, 12)))
        else:                                            # (25, 27, 28: other frames, blow or throw, for one setting of the disc's own)
            dropped["command %d" % k] += 1
    if not m["events"]:
        return out + b"\0" * 4
    out += b"\x08\0\0\0"
    for e in m["events"]:
        at, k, n = e[:2], e[2], e[3]
        event = lambda kind, n, rest=b"": at + bytes((kind, n)) + rest
        if k in (5, 6) and n == 27:
            n = 28
        if k in (1, 2, 5, 6, 8, 25, 26):
            out += event(k, n)
        elif k == 9:                                     # his cry: Saturn counts them from 1
            out += event(9, n - 1)
        elif k == 4:
            if e[4] == 0xA0 and e[5] == 0x11 and e[6] in SOUNDS:
                out += event(4, 0, s(">I").pack(0x00A02E00 | SOUNDS[e[6]]))
            elif e[4] == 0xA0 and e[5] == 0x11 and e[6] in OWN_SOUNDS:
                out += event(4, 0, s(">I").pack(OWN_SOUNDS[e[6]]))
            else:
                dropped["sound %s" % e[4:8].hex()] += 1
        elif k == 13:
            out += event(14, n)                          # whether he keeps turning towards the foe
        elif k == 14:                                    # the camera shakes
            out += event(15, 0, s(">f").pack(fixed(e[4:8])))
        elif k == 17:
            out += event(18, n)
        elif k == 18:                                    # the shape of a hand: Saturn's fist is 0, FV2's 1; open is 2 in both
            out += event(17, 0, bytes((n, e[4] or 1)) + e[6:8] + b"\0" * 4)
        elif k == 24 and e[4:6] == WALL:                 # whether running into a wall stops him, and the damage then
            out += event(40, n, s(">H").pack(FV2_WALL) + e[6:12])
        elif k == 27:                                    # whether he can jump off a wall
            out += event(41, n)
        elif k == 28:                                    # the trail behind a limb
            out += event(35, e[4] if n else 0, s(">2H").pack(3 if n else 0, e[5] << 8))
        elif k in (34, 35):
            out += event(k - 9, n)
        elif k == 16:                                    # the face
            out += event(16, FACES.get(n, 0))
        else:
            dropped["event %d" % k] += 1
    return out + b"\0" * 4


# ---- stick and buttons ------------------------------------------------------------------------------------------------------

FRAME = 0x1A2E                                           # (the fighter's field: the move's first free frame)
REACH_ACTION = 0x2F00                                    # (the hands out for a throw, before the throw itself)
WALL_JUMP = 0x2300                                       # (FV2 has no such action)


class Script:
    """FV2's command language (run_command_script), with labels."""

    def __init__(self, at): self.at, self.code, self.labels, self.refs = at, bytearray(), {}, []

    def op(self, code, b=0, h=0, *words):
        self.code += struct.pack(">BBH", code, b, h & 0xFFFF)
        for w in words:
            if isinstance(w, float):
                self.code += struct.pack(">f", w)
            elif isinstance(w, int):
                self.code += struct.pack(">I", w)
            else:
                self.refs.append((len(self.code), w))
                self.code += b"\0\0\0\0"

    def label(self, name): self.labels[name] = self.at + len(self.code)

    def bytes(self):
        for at, name in self.refs:
            struct.pack_into(">I", self.code, at, self.labels[name])
        return bytes(self.code)


S_SIZE = {o: 4 for o in range(65)}
for _o in (5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 19, 20, 21, 26, 27, 28, 33, 34, 35, 39, 41, 42, 50, 54, 55, 56, 57, 58, 59, 60, 63, 64):
    S_SIZE[_o] = 8
S_SIZE[40] = 16
S_JUMP = {13: (4,), 14: (4,), 15: (4,), 17: (4,), 21: (4,), 39: (4,), 56: (4,), 63: (4,), 64: (4,), 40: (4, 8, 12)}
S_END = (5, 6, 16, 17, 37, 40, 50, 56, 64)
bit = lambda mask: 31 - (mask.bit_length() - 1)


def saturn_cases(data):
    w = lambda o: struct.unpack_from(">I", data, o)[0]
    cases, o = {}, 0
    while data[o] == 14:
        cases[w(o) & 0xFFFF] = w(o + 4)
        o += 8
    return cases


CHAINED = []                                             # (the throws that go on from another: tests)


def convert_script(data, fv2, number, reach, dropped):
    """Saturn's own commands first, and then what FV2 has and Saturn didn't, on Kuhn's: the guard shift, the taunt,
    the steps, breaking a fall and getting out of a throw."""
    w = lambda o: struct.unpack_from(">I", data, o)[0]
    kuhn, p = {}, fv2.w(fv2.SCRIPTS + 4 * fv2.WHO)
    while fv2.ram[p] == 0x16:
        kuhn[fv2.w(p + 4)] = fv2.w(p + 8)
        p += 12
    guard_shift = 0x000F1CDC                             # (in his guard with both buttons, past taking the armour off)
    if fv2.ram[guard_shift] != 0x0B:
        sys.exit("Kuhn's commands aren't where they should be")
    cases = saturn_cases(data)
    # Where Saturn's guard with both buttons ends: with nothing, or with a move of his own, and FV2's is then with the
    # stick held back
    guard_none = cases[0] - 4
    guard_own = cases[0] - 8 if data[guard_none] != 16 else None
    if guard_own is not None and (data[guard_own] != 5 or w(guard_own + 4) >> 12):
        sys.exit("his commands on the disc aren't what they should be")
    place = lambda v: (v >> 8) << 16 | v & 0xFF
    ours = {place(v): t for v, t in cases.items() if v not in (0, 0x300, 0x505, 0x607)}
    for v in (1, 2, 3, 5, 6, 7):                         # (FV2's sixth place: as standing)
        ours[0x60000 | v] = cases[v]
    s = Script(fv2.SCRIPT_AT)
    for v in sorted(set(ours) | set(kuhn)):
        if v in ours:
            s.op(0x16, 0, 0, v, "case %x" % v)
        else:
            s.op(0x16, 0, 0, v, kuhn[v])
    s.op(0)
    # a door before each: in the air only with a jump's one blow left; in a throw's reach, the grapple first
    for v, t in ours.items():
        s.label("case %x" % v)
        if v >> 16 == 3:
            s.op(0x5A, 11)
        if v & 0xFFFF == 5 and v >> 16 in (0, 6):
            s.op(0x0D, 0, 0, "own %x" % v)
            s.op(0x55, 22)
            s.op(0x14, 0, 0, kuhn[5])
            s.label("own %x" % v)
        s.op(0x14, 0, 0, "%x" % t)
    s.op(0)

    # what is reached
    seen, todo = {}, list(ours.values())
    while todo:
        o = todo.pop()
        while o not in seen:
            seen[o] = data[o]
            todo += [w(o + j) for j in S_JUMP.get(data[o], ())]
            if data[o] in S_END:
                break
            o += S_SIZE[data[o]]
    # What is read only once a throw has begun: after "then" (13) on a throw, and not from his commands themselves
    def reached(starts, then):
        out, todo = set(), list(starts)
        while todo:
            o = todo.pop()
            while o not in out:
                out.add(o)
                todo += [w(o + j) for j in S_JUMP.get(data[o], ()) if then or data[o] != 13]
                if data[o] in S_END:
                    break
                o += S_SIZE[data[o]]
        return out
    after_throw = [w(o + 4) for o in seen if data[o] == 13 and data[o + 8] in (5, 50) and w(o + 12) >> 16 == 0x1000]
    chained = reached(after_throw, True) - reached(ours.values(), False)
    throws = set()
    table, to = {0: 0x08, 1: 0x04}, lambda o: "%x" % o
    for o in sorted(seen):
        k, b, h, v = data[o], data[o + 1], w(o) & 0xFFFF, w(o + 4) if o + 8 <= len(data) else 0
        s.label("%x" % o)
        throw, throws = throws, set()
        if k in table: s.op(table[k], 0, h)
        elif k == 2: s.op(0x06, bit(h))
        elif k == 43: s.op(0x07, bit(h))
        elif k == 3: s.op(0x05, b, h)
        elif k == 4: s.op(0x0A, b)
        elif k == 13: s.op(0x0E, 0, 0, to(v))
        elif k == 14: s.op(0x16, 0, 0, place(h), to(v))
        elif k == 15: s.op(0x0B, 0, 0, to(v))
        elif k == 39: s.op(0x0D, 0, 0, to(v))
        elif k == 17: s.op(0x14, 0, 0, to(v))
        elif k in (63, 64): s.op(0x14, 0, 0, to(v))          # (a branch for one setting of Saturn's own: not taken)
        elif k == 56: s.op(0x01, 0, 0, to(v))
        elif k == 16: s.op(0x14, 0, 0, guard_shift) if o == guard_none else s.op(0)
        elif k == 18: s.op(0x0F, 0, 0, FRAME << 16 | b)
        elif k == 29: s.op(0x2F, 0, 0, b << 16 | FRAME)
        elif k == 22: s.op(0x15, 0, 0, place(h))
        elif k == 26: s.op(0x30, 0, 0, v / 65536)
        elif k == 27: s.op(0x31, 0, 0, v / 65536)
        elif k == 40: s.op(0x21, 0, 0, to(v), to(w(o + 8)), to(w(o + 12)))
        elif k == 7: s.op(0x26, {1: 0, 0x20: 7}[v])
        elif k == 8: s.op(0x24, {0x10: 8}[v])
        elif k == 11: s.op(0x25, {0x10000000: 30}[v])
        elif k == 9: s.op(0x28, {0x08000000: 28, 4: 2}[v])
        elif k == 42: s.op(0x2A, {0x800000: 30}[v])
        elif k == 28: s.op(0x2E, bit(v))
        elif k == 58: s.op(0x58, {0x1000: 23, 0x40000: 20}[v])
        elif k == 59: s.op(0x5A, {0x10000: 22}[v])
        elif k == 54:
            # From behind one who stands (8) or crouches (0x10); near a wall (0x100, the foe 0x200); soon after a blow
            # that lets a throw follow (0x400); both in the air (0x10000). In front of one who stands (2) or crouches
            # (4): FV2's own reach finds out
            throws = throw | {v}
            if v not in (2, 4):
                s.op(0x55, {8: 6, 0x10: 7, 0x100: 24, 0x200: 25, 0x400: 20, 0x10000: 16}[v])
        elif k == 60:                                        # a throw can follow for so many frames once this blow hits
            s.op(0x5C, 0, 0, h, v >> 16)
        elif k in (5, 50):
            for back in (0x200, 0x210) if o == guard_own else ():
                s.op(0x0B, 0, 0, "guard %x" % back)
                s.op(0x04, 0, back)
                s.op(0x14, 0, 0, guard_shift)
                s.label("guard %x" % back)
            action, low = v >> 16, v & 0xFFFF
            n = low & 0xFFF
            move = number(n) if action != WALL_JUMP and n != 345 else 0
            if action == 0x1000 and throw & {8, 0x10}:
                s.op(0x02, 0, 0, 0xC80 << 16 | move)
            elif action == 0x1000 and o in chained:
                # the next of a string of throws, on one held already: FV2's reach would find no one to take, so it
                # starts as it is
                CHAINED.append(n)
                s.op(0x02, 0, 0, 0xC00 << 16 | move)
            elif action in (0x1000, 0x2B00):
                wall = action == 0x2B00 or 0x200 in throw
                s.op(0x68, 0, 0, REACH_ACTION << 16 | reach, (0x1E01 if action == 0x2B00 else 0xC00) << 16 | move,
                     8 if wall else 0x40000000 if 4 in throw else 0x80000000)
            elif action >> 8 == 9:                       # a jump, or a blow in one
                where = int("{:08b}".format(action & 0xFF)[::-1], 2) << 24
                s.op(0x33 if k == 50 else 0x69, 0, 0, 0x700 << 16 | (0x4000 if low & 0x2000 else 0) | move, where)
                if k == 50:
                    s.op(0)
            elif action in (0x2500, 0x2E00):             # a throw in the air, and falling on one who lies there
                s.op(0x02, 0, 0, (0x2200 if action == 0x2500 else 0x2100) << 16 | 0x4000 | move)
            elif action == 0x3000:                       # a blow that becomes a throw where it hits
                s.op(0x02, 0, 0, 0x2000 << 16 | move)
            elif action >> 8 == 0x2F:                    # the same on one who lies there
                s.op(0x02, 0, 0, (0x2300 | (action & 0xFF) << 4) << 16 | move)
            elif action == 0x2D00:
                s.op(0x02, 0, 0, 0x1F00 << 16 | move)
            elif action == 0:
                s.op(0x02, 0, 0, move) if n != 345 else s.op(0)   # (345, reaching for nobody: FV2's own does it)
            else:
                dropped["action %04x" % action] += 1
                s.op(0)
        else:
            sys.exit("a command of Saturn's this doesn't know: %d at %x" % (k, o))
    return s.bytes()


# ---- all of it --------------------------------------------------------------------------------------------------------------


def moves_needed(sat):
    """Every move his commands lead to, those that follow, and what they do to the one they throw."""
    data, w = sat.script, lambda o: struct.unpack_from(">I", sat.script, o)[0]
    seen, todo, first = set(), [t for v, t in saturn_cases(data).items() if v not in (0, 0x300, 0x505, 0x607)], set()
    while todo:
        o = todo.pop()
        while o not in seen:
            seen.add(o)
            k = data[o]
            if k in (5, 50) and w(o + 4) >> 16 != WALL_JUMP and w(o + 4) & 0xFFF != 345:
                first.add(w(o + 4) & 0xFFF)
            todo += [w(o + j) for j in S_JUMP.get(k, ())]
            if k in S_END:
                break
            o += S_SIZE[k]
    return with_those_after(sat, first - {0})


def with_those_after(sat, first):
    """Those moves, and all that their commands lead to."""
    need, todo = set(), sorted(first)
    while todo:
        m = todo.pop()
        if m in need or not 0 < m <= sat.N_MOVES:
            continue
        need.add(m)
        for c in sat.move(m)["commands"]:
            for at in {1: (2,), 5: (2,), 10: (4,), 19: (2, 4), 22: (2,)}.get(c[0], ()):
                n = follows(c, at)
                if not 0x7FFB <= n <= 0x7FFF:
                    todo.append(n & 0x1FFF)
    return need


def common_moves(sat, fv2):
    """FV2's place in the list -> (Saturn's number with its flags, the head of Kuhn's move there)."""
    his = sat.w(sat.ROLES + 20 * sat.WHO)
    out = {f: sat.h(his + 2 * s) for f, s in ROLES.items()}
    out.update(GUARDS)
    out.update((f, sat.h(sat.ENTRANCE + 2 * sat.WHO)) for f in OPEN_POSES)
    out.update((f, sat.h(sat.POSES + 8 * sat.WHO + 2 * i)) for i, f in enumerate(WIN_POSES))
    heads = {}
    for f in out:
        kuhn = fv2.h(fv2.ROLES + 2 * f) & 0x1FFF
        heads[f] = fv2.b(fv2.w(fv2.MOVES + 4 * (kuhn - 1)), 12)
        if f in WIN_POSES:                               # (his own are plain poses, held at the end)
            heads[f] = struct.pack(">I2HI", 0x00400000, 127, 127, 0)
        # A head that says jump (0x80000) on a move of his that has no jump: his own instead. BAHN's list, which
        # Kumachan's record has, rolls back with a short jump where Kuhn's has a roll; Saturn's is a roll, and under a
        # jump's head the game took him for in the air, where he stayed for good.
        m = sat.move(out[f] & 0x1FFF)
        if heads[f][1] & 0x08 and not any(c[0] == 3 for c in m["commands"]):
            heads[f] = struct.pack(">I2HI", status(m["status"]), m["first"], m["last"], reverse(m["more"]))
    return {f: (m, heads[f]) for f, m in sorted(out.items())}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("disc", help="track 1 of the Saturn disc, MODE1/2352 (.bin)")
    ap.add_argument("rom", help="fvipers2.zip")
    ap.add_argument("-o", "--out", default="fv2-custom-fighter.dat")
    a = ap.parse_args()
    sat, fv2 = Saturn(a.disc), Board(a.rom)

    fighting, common = moves_needed(sat), common_moves(sat, fv2)
    need = with_those_after(sat, fighting | {m & 0x1FFF for m, _ in common.values()} | set(UNUSED))
    # (his blows first, so that they keep their numbers; one move under two heads takes two)
    copies, places = [(m, None) for m in sorted(fighting)], {}
    for f, (m, head) in common.items():
        k = (m & 0x1FFF, None if m & 0x1FFF in fighting else head)
        places[f] = k
        if k not in copies:
            copies.append(k)
    copies += [(m, None) for m in sorted(need) if m not in {c[0] for c in copies}]
    if len(copies) > len(FREE):
        sys.exit("more moves than free numbers: %d for %d" % (len(copies), len(FREE)))
    numbers, ids = dict(zip(copies, FREE)), {}
    for (m, _), n in numbers.items():
        ids.setdefault(m, n)
    dropped = collections.Counter()
    # (the number's flags: the sides change, 0x4000 on Saturn and 0x8000 here; the place is kept, 0x2000 and 0x4000)
    flags = lambda n: (n & 0x6000) << 1
    number = lambda n: flags(n) | ids[n & 0x1FFF]

    # the reach before a throw is the game's own: the move Kuhn's command for one begins with
    p = fv2.w(fv2.SCRIPTS + 4 * fv2.WHO)
    while fv2.ram[p] != 0x68 or fv2.w(p + 12) != 0x80000000:
        p += 4
    reach = fv2.h(p + 6)

    data, changes = bytearray(), []                      # what goes in the empty places; what a word becomes

    def store(b):
        data.extend(b"\0" * (-len(data) % 4))
        at = fv2.DATA_AT + len(data)
        data.extend(b)
        return at
    most = 0
    stored = {}
    for (m, head), n in numbers.items():
        frames, curves = sat.motion(m)
        if m not in stored:
            arrays, keys = convert_motion(frames, curves)
            most = max(most, keys)
            stored[m] = [store(b) for b in arrays]
        for k, at in enumerate(stored[m]):
            changes.append((fv2.MOTIONS + 24 * (n - 1) + 4 * k, at))
        changes.append((fv2.MOVES + 4 * (n - 1), store(convert_move(sat.move(m), number, dropped, frames, head))))
    data.extend(b"\0" * (-len(data) % 4))
    script = convert_script(sat.script, fv2, number, reach, dropped)
    if fv2.DATA_AT + len(data) > fv2.DATA_END or fv2.SCRIPT_AT + len(script) > fv2.SCRIPT_END:
        sys.exit("it doesn't fit")
    if any(fv2.b(fv2.DATA_AT, len(data))):
        sys.exit("the place for the motions isn't empty in this ROM")
    changes.append((fv2.SCRIPTS + 4 * fv2.WHO, fv2.SCRIPT_AT))

    # the moves every fighter has: the custom fighter's copy of Kuhn's list, two numbers a word
    listed = [fv2.h(fv2.ROLES + 2 * f) for f in range(122)]
    for f, k in places.items():
        listed[f] = flags(common[f][0]) | numbers[k]
    roles = [(fv2.ROLES_COPY + 2 * f, fv2.w(fv2.ROLES + 2 * f), listed[f] << 16 | listed[f + 1]) for f in range(0, 122, 2)
             if fv2.w(fv2.ROLES + 2 * f) != listed[f] << 16 | listed[f + 1]]

    # his cries: a command no bank of the sound board answers (A0 7F n), which the port plays from the samples below
    samples = sat.samples()
    cry = lambda n: 0x00A07F00 | n
    for k in range(21):
        code = sat.w(sat.w(sat.CRIES + 4 * (k + 1)) + 4 * sat.WHO) if k < 17 else 0
        n = code >> 8 & 0xFF if code >> 16 == 0xA021 else 3 if 8 <= k <= 12 else None   # (FV2 has five of a winner, Saturn three)
        if n is not None and n < len(samples):
            for table in (fv2.CRIES, fv2.CRIES_ASIA):
                changes.append((table + (k * 16 + fv2.WHO) * 4, cry(n)))
    for table in fv2.CHOSEN:
        changes.append((table + fv2.WHO * 4, cry(len(samples) - 1)))

    # The file, big-endian: blocks {where, words} for the empty places, {where, what is there, what goes there}, samples
    out = b"FV2CUST1" + struct.pack(">4I", 2, len(changes) + len(roles), len(samples), 11025)
    for at, b in ((fv2.DATA_AT, bytes(data)), (fv2.SCRIPT_AT, script)):
        out += struct.pack(">2I", at, len(b) // 4) + b
    for at, new in changes:
        out += struct.pack(">3I", at, fv2.w(at), new)
    for r in roles:
        out += struct.pack(">3I", *r)
    for b in samples:
        out += struct.pack(">I", len(b)) + b
    out += struct.pack(">I", zlib.crc32(out))
    with open(a.out, "wb") as f:
        f.write(out)
    print("%s: %d bytes" % (a.out, len(out)))
    print("  %d moves (%d of his %d own, %d of every fighter's), %d numbers of %d, %d bytes of %d; the most keys in one: %d" % (
        len(need), len(sat.his & need), len(sat.his), len(places), len(numbers), len(FREE), len(data), fv2.DATA_END - fv2.DATA_AT, most))
    print("  commands %d bytes, samples %s" % (len(script), ", ".join(str(len(b)) for b in samples)))
    if dropped:
        print("  without a counterpart, left out: " + ", ".join("%s (%d)" % x for x in sorted(dropped.items())))


if __name__ == "__main__":
    main()
