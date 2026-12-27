#!/usr/bin/env python3
"""Ecrit roles.txt et corps.txt pour le decor d'entrainement (src/video/r3d_inject.h).

    py -3 tools/roles_decor_test.py <dossier de la conversion> <1ST_READ.BIN> [--verifier]

roles.txt dit ce qu'est chacun des quarante modeles de la conversion. L'ordre est celui de vers_real3d.py, groupe
par groupe et quart par quart ; le role de chaque groupe vient de l'arbre d'objets de l'entree 75 de MDL_DAT.AFS :

    objet 1  sol                    groupes 10, 8, 9
    objet 2  paroi (les lasers)     groupes 11 a 14      dessine quatre fois, tourne de 0x4000 * i
    objet 3  coin                   groupes 4 a 7        de meme
    objet 4  cylindre               groupe 15
    objets 5 a 8  morceaux          groupes 0 a 3

Le quart q du convertisseur envoie (x, z) sur (-z, x) : c'est la boucle du jeu parcourue a l'envers, i = (4 - q) % 4.
Rien n'est ecrit si la boite d'un modele ne dit pas la meme chose que son role.

corps.txt est la boite de contact d'un morceau de paroi, recopiee du bloc 0x8C114110 + 0x18 (24 mots).

Les deux fichiers sont tires de donnees du jeu : ils ne se committent pas et ne se publient pas.
"""
import struct
import sys
from pathlib import Path

POLY, BAS, HAUT = 0x60000, 0x80000, 0x8000          # les bases de vers_real3d.py
CHARGE, BLOC = 0x8C010000, 0x8C114110               # le programme Dreamcast, le bloc +0x24 de la fiche de TEST
PARTAGES = [0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 4]


def mots(chemin, base):
    d = chemin.read_bytes()
    m = struct.unpack("<%dI" % (len(d) // 4), d)
    return lambda a: m[a - base] if 0 <= a - base < len(m) else 0


def modeles(dossier):
    """Les adresses des modeles, dans l'ordre de la chaine de noeuds."""
    bas, haut = mots(dossier / "noeuds.bin", BAS), mots(dossier / "culling_haut.bin", HAUT)
    lire = lambda a: haut(a & 0x3FFFF) if a >= 0x800000 else bas(a)
    vus = []

    def chaine(a):
        while True:
            enfant, frere, w0 = lire(a + 7) & 0x7FFFFFF, lire(a + 8) & 0x1FFFFFF, lire(a)
            if (enfant >> 24) & 5 == 1:
                vus.append(enfant & 0xFFFFFF)
            elif (enfant >> 24) & 5 == 0 and enfant & 0xFFFFFF:
                chaine(enfant & 0xFFFFFF)
            if w0 & 7 == 6 or frere & 0x1000000 or not frere:
                return
            a = frere

    chaine(lire(0x808000 + 2) & 0xFFFFFF)
    return vus


def boite(poly, a):
    """La boite d'un modele, et l'ensemble de ses pages de texture."""
    lo, hi, pages = [1e9] * 3, [-1e9] * 3, set()
    while poly(a + 6):
        h = [poly(a + i) for i in range(7)]
        if h[6] & 0x400:
            pages.add(h[4] >> 6 & 1)
        propres = (4 if h[0] & 0x40 else 3) - PARTAGES[h[0] & 15]
        for s in range(propres):
            for k in range(3):
                v = struct.unpack("<i", struct.pack("<I", poly(a + 7 + s * 4 + k)))[0]
                v = (v >> 8) / 2048.0
                lo[k], hi[k] = min(lo[k], v), max(hi[k], v)
        if h[1] & 4:
            break
        a += 7 + propres * 4
    return lo, hi, pages


def roles():
    r = [("morceau", i) for i in (5, 6, 7, 8)]
    quarts = [(4 - q) % 4 for q in range(4)]
    r += [("coin", i) for _ in range(4) for i in quarts]
    r += [("sol", 0)] * 3
    r += [("paroi", i) for _ in range(4) for i in quarts]
    return r + [("cylindre", 0)]


# de quel cote est la paroi i, et dans quel quart est le coin i, qui la separe de la suivante
COTE = [(None, -1), (-1, None), (None, 1), (1, None)]
QUART = [(-1, -1), (-1, 1), (1, 1), (1, -1)]


def d_accord(role, i, lo, hi):
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    if role == "paroi":
        c, epais = (cz, hi[2] - lo[2]) if COTE[i][0] is None else (cx, hi[0] - lo[0])
        return epais < 1 and abs(abs(c) - 6) < 0.6 and c * (COTE[i][0] or COTE[i][1]) > 0
    if role == "coin":
        return cx * QUART[i][0] > 4 and cz * QUART[i][1] > 4
    if role == "cylindre":
        return abs(hi[1] - 500) < 1 and abs(lo[1] + 500) < 1
    if role == "sol":
        return hi[1] < 0.5 and abs(cx) < 1 and abs(cz) < 1
    return True


def main(args):
    verifier = "--verifier" in args
    args = [a for a in args if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    dossier, programme = Path(args[0]), Path(args[1])
    poly = mots(dossier / "polygones.bin", POLY)
    vus, attendus = modeles(dossier), roles()
    if len(vus) != len(attendus):
        sys.exit("%d modeles dans la conversion, %d attendus" % (len(vus), len(attendus)))
    # (la chaine peut etre posee dans un sens ou dans l'autre ; les adresses, elles, montent avec l'ordre)
    lignes, faux = [], 0
    for a, (role, i) in zip(sorted(vus), attendus):
        lo, hi, pages = boite(poly, a)
        bon = d_accord(role, i, lo, hi) and pages <= {0}
        faux += not bon
        if verifier or not bon:
            print("%06x %-8s %d  %s  pages %s  %s" % (a, role, i, "  ".join("%8.2f..%-8.2f" % p for p in zip(lo, hi)),
                                                    sorted(pages), "" if bon else "<-- NE CORRESPOND PAS"))
        lignes.append("%06x %s %d" % (a, role, i))
    if faux:
        sys.exit("%d role(s) contredits par la geometrie : rien n'est ecrit" % faux)
    exe = programme.read_bytes()
    boite_contact = struct.unpack_from("<24I", exe, BLOC + 0x18 - CHARGE)
    if struct.unpack_from("<f", exe, BLOC + 0x14 - CHARGE)[0] != 20.0:
        sys.exit("%s : ce n'est pas le bloc de TEST a 0x%08X" % (programme, BLOC))
    (dossier / "roles.txt").write_text(
        "# <adresse du modele> <role> <indice> -- tools/roles_decor_test.py\n" + "\n".join(lignes) + "\n")
    (dossier / "corps.txt").write_text(
        "# la boite de contact d'un morceau de paroi, 24 mots de 0x%08X\n" % (BLOC + 0x18)
        + "\n".join("%08x" % w for w in boite_contact) + "\n")
    print("roles.txt : %d modeles ; corps.txt : 24 mots" % len(lignes))


if __name__ == "__main__":
    main(sys.argv[1:])
