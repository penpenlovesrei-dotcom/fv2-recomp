# « 1998.06.05 SPECIAL VERSION » : l'autre écran titre de Fighting Vipers 2

Le disque Dreamcast de Fighting Vipers 2 contient deux écrans titres. Le bleu est celui que le jeu affiche. Le
rouge porte la mention `1998.06.05 SPECIAL VERSION` et ne s'affiche jamais. Ce document dit ce qui a été lu dans
le programme Dreamcast à son sujet, ce que le même balayage a trouvé d'autre, et comment le port
l'affiche : c'est un écran caché, sans ligne de menu ni réglage.

Aucune image du disque ni de la ROM n'est dans le dépôt.

**Ce qui n'a pas été fait** : la ROM arcade n'a pas été fouillée et les deux versions `fvipers2` et `fvipers2o`
n'ont pas été comparées. Frédéric a demandé de sauter l'étape arcade. Rien ci-dessous ne dit donc si le logo rouge
est ou n'est pas dans la ROM Model 3.

## 1. Comment le programme Dreamcast dessine une image

Tout est lu dans `1ST_READ.BIN` (SH-4, chargé en `0x8C010000`) et `TEX_DAT.AFS` (115 entrées).

| objet | forme |
|---|---|
| fiche de ressource | 16 octets : indice dans TEX_DAT, pointeur des descripteurs de tuiles, pointeur des motifs, mot de fin |
| motif | 10 octets : descripteur, x, y, largeur, hauteur |
| `charge_ressource` | `0x8C02A23A`, écrit la ressource courante en `0x8C1C0A5C` |
| `dessine(rang, x, y)` | `0x8C029598`, R4 = rang du motif, R5 = x, R6 = y |

Le littéral `0x8C1C0A5C` n'a que deux utilisateurs : `charge_ressource` l'écrit, `dessine` le lit. Aucune table de
descripteurs ni de motifs n'est citée hors des fiches. Il y a donc un seul dessinateur, et un motif qu'aucun appel
ne lui passe n'est jamais dessiné.

## 2. L'écran rouge

C'est la ressource TEX 16, rangs 19 à 25 (25 est un doublon de 24) : six tuiles de 256 x 256, en 3 colonnes sur 2
lignes. Chaque tuile est stockée de bas en haut et se retourne individuellement. Aucun appel à `dessine` ne passe
ces rangs.

Les fonctions qui dessinent TEX 16, toutes lues, et leurs rangs :

| fonction | rangs |
|---|---|
| `0x8C019EF4` (liste des modes, table `0x8C0CCB10`) | 10, 11, 12, 13, 14, 15 |
| `0x8C01A328` | 0, 1, 2, 9, 94, 95 |
| `0x8C01CC28` | 79-82, 83, 84-89 |
| `0x8C0A6874` | 26-33, 90, et le texte 34-78 par `0x8C0214D0` |

Deux corrections à la première enquête, qui ne changent pas sa conclusion : `0x8C019EF4` et `0x8C01A328` y avaient
été oubliées, et dans `0x8C01CC28` les rangs 0 et 1 portent sur des textures dynamiques, pas sur TEX 16. De plus,
« RANDOM NETWORK » n'est pas un libellé : ce sont `RANDOM` (12) et `NETWORK VS` (91-93), deux motifs distincts.

## 3. La condition de déclenchement : il n'y en a pas

`0x8C020C24` appelle toujours la même adresse constante, `0x8C019CBC`, pour l'écran titre. Pas d'index, pas de
drapeau, pas de lecture de réglage ni d'horloge. Aucune chaîne de date n'est dans le programme : la date n'existe
que dans l'image. Sur Dreamcast, rien ne peut faire apparaître cet écran.

À titre de comparaison, le mode réseau retiré a laissé, lui, une branche morte (section 4). L'écran rouge n'a laissé
que ses images.

### D'où il vient

Quatre photos et une affiche, fournies par Frédéric, répondent à ce que le disque ne dit pas :

- une borne affiche l'écran rouge avec `1998.06.05 SPECIAL VERSION`, et par-dessus `INSERT COIN(S)`, `CREDIT(S) 0`
  et le logo SEGA avec son copyright ;
- la même borne montre Honey en infirmière, au choix du personnage et en combat contre Charlie ;
- une carte de jeu dans son boîtier porte une affiche collée, « FV2 vs GABBA » ;
- l'affiche annonce une soirée le **vendredi 5 juin 1998** au Candle Light Club de Daikanyama, à Tokyo, « presented
  by SEGA », avec IMAITOONS en invité et `GAME: FIGHTING VIPERS 2 [SEGA AM2]` au programme.

La date de l'écran est celle de la soirée, et un compte rendu de tournoi le confirme par écrit : c'est une **version à
part**, utilisée lors de l'événement FV2 du 5 juin 1998 et surnommée « GABBA version ». Ce n'est pas un mode caché du
jeu commercial. Le programme de cette carte n'a pas été lu.

Source : tournoi du 13 août 2000 joué sur cette version, salle Shinjuku Sportsland, compte rendu de la personne
responsable de FV2 dans la salle (ZZR), <http://www.spolan.com/ssl-3/event/2000-08-13/index2.htm>.

### Ce que cette version change, d'après ce compte rendu

| changement | détail |
|---|---|
| apparence et coups choisis séparément | par exemple le corps de Bahn avec les coups de Honey |
| B.M. jouable | en apparence ; le règlement interdit les coups de B.M. et de Kuhn, donc ils semblent sélectionnables |
| « hyper combo » | après avoir retiré soi-même son armure, les coups n'ont plus de temps de récupération pendant un moment |
| Honey en infirmière | rose et brune, ou blanche et blonde (photos 31 et 33) |
| détails graphiques | un visage humain peint sur la planche de Picky ; d'autres sont évoqués sans être listés |

Observé pendant les matchs :

- **Hyper combo** : le personnage rougeoie (photos 14 et 59). Rien ne se passe si c'est l'adversaire qui casse
  l'armure. L'état s'arrête plus tôt quand les coups ratent, et dure quand ils touchent ou sont gardés.
- **Suivent les coups choisis** : la garde, l'entrée en scène, la pose de victoire et l'accessoire (le vélo de Charlie, l'arme
  de Raxel portée sur le dos).
- **Suit l'apparence** : l'allonge. Honey avec les coups de Bahn rate un coude qui devrait toucher.

Le visage de la planche n'est pas nommé : l'auteur demande lui-même qui c'est. Sur le disque Dreamcast, les planches
de Picky (MDL 57 à 59) n'ont que des motifs dessinés, sans visage.

### Honey en infirmière

Le costume des photos n'est pas tel quel sur le disque Dreamcast. Ce qui y est, c'est un costume très proche : le
second costume de Honey, MDL 43 (rose, TEX 66) et MDL 44 (bleu, TEX 67).

| | borne de la soirée | disque Dreamcast, MDL 43 |
|---|---|---|
| coiffe | blanche, marque rouge | blanche, emblème rouge |
| tablier | blanc, **croix rouge** | blanc rosé, **emblème rouge de Fighting Vipers 2** |
| robe, ailes, nœuds bleus | présents | présents |

Aucune croix n'a été trouvée sur le disque. Le balayage couvre les textures de 76 entrées de `MDL_DAT.AFS` (les
autres n'ont pas de tableau de textures), avec un détecteur de forme essayé d'abord sur une croix témoin. Les 96
textures de MDL 43 et 44 ont été regardées une par une. Réserve : MDL 30, un décor de 15 textures, n'a pas été
décodé correctement, son entrée TEX n'étant pas identifiée avec certitude.

Que le costume du disque soit celui de la borne avec l'emblème mis à la place de la croix est l'hypothèse naturelle.
Rien de lu ne le prouve, ni dans quel ordre les deux ont été faits.

## 4. Les autres motifs chargés et jamais dessinés

Les 36 fiches texturées ont été balayées : interpréteur abstrait SH-4 qui suit les valeurs possibles de R4 jusqu'à
chaque appel, puis lecture à la main des appels qu'il ne savait pas suivre. Trois fiches de plus (`0x8C0E78D0`,
`E0`, `F0`) n'ont ni descripteur ni indice TEX : ce sont des textures dynamiques, dessinées.

| TEX | rangs | contenu |
|---|---|---|
| 16 | 19-25 | l'écran titre rouge |
| 16 | 16 | `INTERNET` |
| 16 | 91-93 | `NETWORK VS`, en trois morceaux |
| 57 | 28, 29, 30-39 | `挑戦者求む`, `連勝中!` et leurs chiffres |
| 57 | 73-77 | `CHAMPION`, `CHALLENGER`, `FREE PLAY`, `SURVIVAL MODE`, `PRESS START BUTTON` |
| 57 | 96 | bandeau magenta vide |
| 57 | 119 | `TIME OVER` (le jeu dessine le 120, `TIME IS UP`) |
| 57 | 204, 205, 206-215 | `WAITING for CHALLENGER`, `WINNING STREAK!` et leurs chiffres |
| 57 | 24, 25 | carrés à palette |
| 57 | 0, 1, 40, 41, 68-72 | vides |
| 81-85 | 102-107 | un fond bleu sombre en relief, « FIGHTING VIPERS 2 », six tuiles, présent cinq fois |
| 81-85 | 79 | `-` |
| 81-85 | 62-65, 81 | vides |
| 24-29 | 25, 26 | `%`, `#` |
| 101-105 | 49, 50, 51 | anciennes consignes anglaises, remplacées par 228-230 |
| 49 | 1 | `CLEAR TIME`, doublon du 7 |
| 35 | 21 | vide |

Les fiches 24-29, 81-85 et 101-105 sont des variantes par langue d'une même page (24-29 choisies sur `0x8C1E61EC`).
Les pages 36-48, 93, 96 et 97 sont entièrement dessinées.

**`NETWORK VS` a encore son code.** `0x8C019EF4` garde un cas `index == 7` (`0x8C019FE4`-`0x8C01A012`) qui pose les
rangs 91, 92 et 93 aux décalages 0, +96 et +176. Il est inatteignable : la boucle s'arrête à 6 et la table n'a que
six lignes.

## 5. L'écran caché du port

Le titre commercial de Sega reste celui du jeu, sauf dans deux cas :

- **le 5 juin de chaque année**, d'après la date de la machine, relue à chaque arrivée sur l'écran titre ;
- **par un code à l'écran titre** : Bas, Haut, Droite, Punch, Gauche, au joueur 1 ou au joueur 2.

Le code vaut jusqu'à la fermeture du programme ; refait, il rend le titre de Sega. Rien n'est écrit dans
`settings.ini`. Seuls comptent les appuis, un à un : une autre direction ou un autre bouton au milieu, ou deux appuis
exactement en même temps, et tout est à refaire. Pièce et Start sont ignorés. Quitter l'écran titre efface un code
inachevé. Le code n'est pas écouté pendant un match en ligne.

La date et la séquence sont en tête de `src/video/fv2_special_title.cpp` (`MONTH`, `DAY`, `CODE`) ;
`Game::special_tick` (`src/host/main.cpp`) les applique.

L'image est lue dans `assets/fv2/special_version.png`, à côté du programme. Elle vient du disque Dreamcast, donc
elle n'est pas dans le dépôt : c'est au joueur de la fournir. Si elle manque, le journal le dit et le titre de Sega
reste.

Le titre arcade, relevé dans la RAM et les registres du générateur de tuiles (`vf3run --ram-at 1255`) :

| couche | contenu |
|---|---|
| 0 | `INSERT COIN(S)`, `CREDIT(S)`, le logo SEGA et son copyright, rien d'autre |
| 2 | l'image du titre, opaque d'un bord à l'autre |
| 1 et 3 | vides |

Le port remplace donc tout ce que la couche 0 ne couvre pas (`src/video/fv2_special_title.cpp`). Les textes restent
ceux du jeu, comme sur la photo de la borne. Le dessin se fait dans l'image envoyée à l'écran, jamais dans la carte :
ni sauvegarde d'état ni rollback ne peuvent en différer. Il n'a lieu que dans le sous-état 5 (`FV2_TITLE_DSP`), atteint à l'image 1194 de l'attract.

**État, le 30/12/2026, sur `fv2-yakuza-stable35` (`ee59f2c`)** : compilé, et essayé sans fenêtre (attract du jeu,
`VF3_HIDDEN=1`, `VF3_SCRIPT`, fenêtre capturée par `VF3_KEYS`, un seul jeu à la fois) :

| essai | résultat |
|---|---|
| sans le code, titre à 1247, 1250, 1267 et 1270 | 0 pixel différent du jeu de `ee59f2c`, mêmes instants |
| Bas, Haut, Droite, Punch, Gauche à 1205-1233 | l'écran rouge à 1247 et 1267, FREE PLAY, le logo SEGA et son copyright gardés ; le journal dit « the code entered, on » puis « read, 640 x 480 » |
| le code une seconde fois (1252-1268) | « the code entered, off » ; à 1287, 0 pixel différent du titre de Sega au même instant |
| la suite de l'attract, avec le code tapé deux fois | 0 pixel différent à 1500, 1800, 2200 et 2600 : le jeu ne réagit pas à ces touches |
| `fv2_special_day`, liée telle que compilée, sur huit dates | vrai le 5 juin de 0 h 00 à 23 h 59 (1998, 2027, 2028), faux le 4 et le 6 juin, le 5 mai et le 30 décembre |

Pas encore vu : l'arrivée et le départ du titre image par image, l'écran avec un crédit inséré, le code tapé avec une
vraie manette, et le 5 juin avec la vraie horloge de la machine.

## 6. Ce qui reste ouvert

- **La ROM arcade.** Le logo rouge y est-il ? `fvipers2` et `fvipers2o` diffèrent-ils sur le titre ? Pas cherché.
- **Le programme de la carte de la soirée.** Aucun dump connu ici, donc rien à lire.
  Les changements de la section 3 viennent d'un témoignage et de photos, pas du code.
- **TEX 57, rangs 28, 29, 30 et 38.** Une fonction, `0x8C0518B4`, mêle deux pages (TEX 81 rang r, TEX 57 rang r + 229)
  et l'interpréteur ne sépare pas les deux. Ils sont donnés non dessinés parce que ces rangs ne sortent que de ce mélange.
- **TEX 101, rangs 49-51.** Le mode « code direct » (octet `0x04`) de l'afficheur de texte `0x8C0215F6` peut en
  théorie passer n'importe quel rang. Aucun texte rencontré ne le fait pour ceux-là, mais tous n'ont pas été lus.
- **Le diaporama des fins (TEX 36-46)** n'a été lu qu'en partie : `0x8C021B94`, `0x8C021D20`, tables `0x8C0E41C0`,
  `0x8C0E41EC`, `0x8C0CD004`.
