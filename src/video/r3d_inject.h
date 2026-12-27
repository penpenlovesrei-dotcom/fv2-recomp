// LE DECOR D'ENTRAINEMENT DE LA DREAMCAST, LU SUR DISQUE (VF3_SCENE=<dossier>).
//
// La borne connait le decor TEST (index 0 : nom, camera, arene, fiche) mais n'a pas sa geometrie. La Dreamcast,
// elle, l'a : une entree de MDL_DAT.AFS, convertie au format du Real3D par vers_real3d.py. Ce fichier ne fait que
// lire le resultat ; c'est decor_test.cpp qui le compose avec l'image du jeu. La memoire de la borne n'est pas
// touchee : le jeu reecrit la sienne a chaque image, une scene qu'on y poserait ne vivrait pas.
//
// Le dossier contient, et rien de tout cela n'est dans le depot (ce sont des donnees de jeu) :
//
//     polygones.bin      les listes de polygones, au mot 0x60000 de la RAM polygones
//     noeuds.bin         le noeud racine et sa chaine, au mot 0x80000 du culling bas
//     culling_haut.bin   le viewport et ses tables, au mot 0x8000 du culling haut
//     planche.bin        une page de 2048 x 1024 texels de 16 bits
//     roles.txt          ce qu'est chaque modele : `<adresse hexa> <role> <indice>` (tools/roles_decor_test.py)
//     objets.txt         l'objet de chacun des 32 morceaux d'une paroi : `<rang> <identifiant> <matrice>`
//     corps.txt          la boite de contact d'un morceau, 24 mots hexa (tools/roles_decor_test.py)
//
// Les six premiers sont necessaires ; sans corps.txt les morceaux gardent la boite de remplissage de la borne.
#pragma once
#include <cstdint>
#include <unordered_map>
#include <vector>

namespace video {

struct Injected
{
	// Ce que l'arbre d'objets de la Dreamcast fait de chaque modele. L'indice est celui de la boucle qui le
	// dessine : 0 a 3 pour une paroi ou un coin, l'identifiant d'objet (5 a 8) pour un morceau.
	enum Kind : uint8_t { FLOOR, WALL, CORNER, CYLINDER, PIECE };
	struct Role { Kind kind; int index; };
	static constexpr int PIECES = 32;               // les morceaux d'une paroi qui casse
	static constexpr int BOX = 24;                  // huit sommets de trois flottants

	std::vector<uint32_t> poly, cull_lo, cull_hi;   // aux tailles de la borne, nos morceaux a leur place
	std::vector<uint16_t> tex;                      // une page
	std::unordered_map<uint32_t, Role> roles;       // par adresse de modele (Model::addr)
	int objects[PIECES] = {};                       // l'identifiant d'objet de chaque morceau (9 : ne dessine rien)
	std::vector<uint32_t> box;                      // BOX mots, ou vide
	uint32_t viewport_addr = 0x808000;
};

// Le dossier que VF3_SCENE nomme, lu une fois ; nul s'il n'est pas donne ou s'il est incomplet, et rien ne change alors.
const Injected *injected_scene();
// Sa boite de contact, ou nul
const uint32_t *injected_box();

// Une ligne dans <dossier>/injection.log et sur stderr : la fenetre est liee au sous-systeme graphique, ou stderr
// ne va nulle part.
void injected_note(const char *fmt, ...);

} // namespace video
