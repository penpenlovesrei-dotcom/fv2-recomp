"""Extrait la musique du decor d'entrainement (TEST) du disque Dreamcast, pour le portage.

La fiche de TEST porte en quatrieme place de sa liste de sons l'identifiant 0x001800F0 : genre 0xF0 (la musique),
indice 24, lu dans ADX_DAT.AFS (la partition 4, voir docs/DECOR-TRAINING-DREAMCAST.md). La borne n'a rien a cette
place. Ce script ecrit l'entree 24 telle quelle, en musique.adx, dans le dossier de la scene (VF3_SCENE), ou le
portage la lit (src/sound/adx.h).

Donnee du disque du joueur : jamais dans le depot, jamais publiee.

AFS : "AFS\\0", le nombre d'entrees, puis (offset, taille) en petit-boutien ; pas de table de noms.

Usage :
    py -3 tools/adx_decor_test.py <ADX_DAT.AFS> <dossier de la scene>
"""
import pathlib
import struct
import sys

INDICE = 24


def main(afs, dossier):
    d = pathlib.Path(afs).read_bytes()
    if d[:4] != b"AFS\x00":
        raise SystemExit("%s n'est pas une archive AFS" % afs)
    n = struct.unpack_from("<I", d, 4)[0]
    if n <= INDICE:
        raise SystemExit("l'archive n'a que %d entrees" % n)
    off, taille = struct.unpack_from("<II", d, 8 + INDICE * 8)
    adx = d[off:off + taille]
    if adx[:2] != b"\x80\x00":
        raise SystemExit("l'entree %d n'est pas un flux ADX" % INDICE)
    c = struct.unpack_from(">H", adx, 2)[0]
    if adx[c - 2:c + 4] != b"(c)CRI":
        raise SystemExit("l'entree %d n'a pas la marque (c)CRI" % INDICE)
    canaux, freq, total = adx[7], struct.unpack_from(">I", adx, 8)[0], struct.unpack_from(">I", adx, 12)[0]
    sortie = pathlib.Path(dossier) / "musique.adx"
    sortie.write_bytes(adx)
    print("%s : %d octets, %d canaux, %d Hz, %.1f s" % (sortie, len(adx), canaux, freq, total / freq))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
