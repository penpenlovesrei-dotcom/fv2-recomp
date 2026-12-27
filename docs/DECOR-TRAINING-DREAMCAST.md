# Le décor d'entraînement de la Dreamcast (`TEST`, index 0)

Ce qui a été lu dans le programme Dreamcast et dans celui de la borne, et comment le portage s'en sert.

**État : compilé et vu à l'écran le 2026-12-27**, sur `fv2-yakuza-stable33` (`4628edf`), branche `decor-training-dreamcast`.
Un combat à un joueur scripté (`vf3run --rec`, `VF3_STAGE=0`, `VF3_SCENE=<donnees>`) passe les manches 1, 2 et 3 sur deux
adversaires : le décor est construit (« 40 modèles construits, 0 sans rôle, 40 attendus ») et le ring reste droit à chaque
manche. Puis joué dans `fv2.exe` : décor, musique de la piste 24, lasers adoucis, textures nettes au loin, parois qui cassent. Les images ont été comparées à la seule capture Dreamcast du décor (`sega-dreamcast/captures/Fighting_Vipers_2_1.png` du dossier de données) ;
`capture_test_arcade.png` n'est pas une référence : elle ne montre que l'écran SEGA du démarrage.

- Dreamcast : `1ST_READ.BIN`, SH-4, chargé en `0x8C010000`. Les adresses `0x8C…` sont les siennes.
- Borne : `fvipers2`, Japon, Révision A, PowerPC, image de la RAM après décompression. Les adresses `0x00…` sont les siennes.
- Angles : 65536 par tour sur les deux machines. Repère du monde : y vers le haut, unités identiques.

## 1. La question de la manche 2 : ni la caméra ni la scène ne s'inclinent

**Aux manches paires, seul le cylindre est couché (Rz(0x38E4) · Ry(angle), § 3). Le sol, les parois, les coins et les
combattants restent droits, et la caméra ne roule pas.** Établi dans `1ST_READ.BIN`, sans lancer le jeu.

### La parité de la manche n'est lue qu'à un endroit

- `0x8C1E6354` (la manche) est lu par 41 sites (chargement du littéral, puis lecture de l'octet, directe ou par
  déplacement). Un seul applique `and #1` : `0x8C048898`, dans la routine du décor `0x8C048878`. Les autres l'affichent
  (division par 10 vers `0x8C0C31A4`), l'incrémentent (`0x8C02EF24`), la remettent à 1 (`0x8C053A6C`), la comparent à 8 ou
  à 1, ou indexent avec elle une table d'octets (`0x8C0224C6` → `0x8C0CD128`, `0x8C049618` → le décor de la manche suivante,
  écrit en `0x8C1E67E6`).
- `0x8C110FD0` (la parité) a deux chargeurs en tout, `0x8C048884` (écriture) et `0x8C0488D4` (lecture), tous deux dans
  `0x8C048878`.

### La rotation du cylindre ne déborde pas sur les autres objets

La pile de matrices est en `0x8C3D38E0` : `0x8C0BAA90` (r4 = 0) empile la matrice courante, `0x8C0BAA40` (r4 = n) dépile
n niveaux, `0x8C0BAB20` empile puis appelle `0x8C0BB240` (charge la matrice de base). Dans `0x8C048878` :

| adresse | appel | profondeur |
|---|---|---|
| `0x8C0488D0` | `0x8C0BAB20` | +1 |
| `0x8C0488E6` … `0x8C048906` | Rz, Ry, T, S (manche paire) ou T (impaire) | |
| `0x8C04896A` … `0x8C048B18` | quinze fois : empile, T(0, 500·k, 0), dessine `[0x8C1C03EC + 0x14]`, dépile 1 | ±0 |
| `0x8C048B22` | `0x8C0BAA40`, r4 = 1 | −1 |

La pile ressort à la profondeur d'entrée : rien de ce qui est dessiné après n'hérite de Rz.

### La caméra sait rouler, mais jamais selon la manche

- **Construction de la vue** : `0x8C014236` (structure `[0x8C1887C4]`) part de `0x8C0BB240`, puis applique
  `Rz(0x10000 − [+0x0E])` (`0x8C0BAED0`), `Rx(0x10000 − [+0x0A])` (`0x8C0BAC60`), `Ry(…[+0x0C])` (`0x8C0BAE10`). Les deux
  autres constructeurs, `0x8C0145D8` et le bloc de `0x8C0147F4`, font de même avec `+0x414` (roulis), `+0x410`, `+0x412`.
  **Le roulis est donc `+0x0E` / `+0x414` de `[0x8C1887C4]`.**
- **Le mode de la caméra** est l'octet `+0xE2` ; `0x8C0142B2` appelle la fonction de rang `[+0xE2]` dans la table
  `0x8C0E39E8` (une adresse par mode).
- **Tous les écrivains du roulis** (recherche des écritures `@(0xE, r)` sur un registre chargé depuis `[0x8C1887C4]`, et des
  usages du littéral 16 bits `0x0414`) :

| site | valeur | quand |
|---|---|---|
| `0x8C02560A` (`0x8C025618`, `0x8C02561A`) | 0 | remise à zéro, appelée par la plupart des modes |
| `0x8C025C38`, mode 16 (`0x8C025BB2`) | `0x1E00` (42,2°), constante | caméra de **fin de match** : le mode 16 est posé en `0x8C02F6CE` par `0x8C02F6AA`, appelé de `0x8C02F7DA` dans la séquence de fin de combat |
| `0x8C025904`, `0x8C025F84`, `0x8C026148` | `[table + 0x1A]` (et `+0x18`) | trajectoires lues dans des tables fixes (mode 29 : `0x8C025FC4`, chemin `[0x8C1E68E8]`, posé en `0x8C010228` / `0x8C01052E`) |

  Aucun de ces sites ne lit `0x8C1E6354` ni `0x8C110FD0`.

**Conséquence pour le portage** : aucune matrice sur le décor, aucun roulis de caméra. `decor_test.cpp` ne couche que le
cylindre.

### Ce qui avait été écrit avant, et pourquoi c'était faux

- Une mesure d'horizon sur « `Fighting Vipers 2.png` (manche 2) » : cette image est l'écran titre. Des dix PNG de
  `sega-dreamcast/captures`, un seul montre TEST (`_1`, manche inconnue) ; les autres sont d'autres décors.
- `cherche_roulis.py` n'a jamais pu tourner : il demande des sauvegardes Flycast `.state`, et il n'en reste aucune sur la
  machine, seulement leurs vignettes PNG. La conclusion ci-dessus ne lui doit rien.
- `0x8C1C039C`, `0x8C1C03A0` et `0x8C1C03A4`, que l'on prenait pour un angle de scène, sont la **direction de la lumière**,
  et `0x8C1C0398` son intensité.

## 2. Ce que la Dreamcast dessine

Les objets sont dans l'entrée 75 de `MDL_DAT.AFS`. Tous leurs nœuds ont une position et des angles nuls, et une échelle de 1.

| objet | groupes | rôle | matrice |
|---|---|---|---|
| 1 | 10, 8, 9 | sol | `M · S(s,1,s)` |
| 2 | 11 à 14 | paroi (les lasers), en z = −6 | `M · S(s,1,s) · Ry(0x4000·i)` |
| 3 | 4 à 7 | coin, en (−6,27, −6,27) | de même |
| 4 | 15 | cylindre | voir § 3 |
| 5, 6, 7, 8 | 0, 1, 2, 3 | morceaux d'une paroi | voir § 4 |
| 9 | aucun | ne dessine rien | |

**Échelle de l'arène.** `s` = demi-côté / 6 (`0x8C30DE60`), soit 5/6. La borne tient son demi-côté en `0x005813F8`
(flottant, 5,0) : le portage le lit. L'échelle ne touche ni le cylindre ni les morceaux.

**Parois et coins**, i de 0 à 3 :

| i | angle | paroi | bit du masque | coin i, entre les parois i et i+1 |
|---|---|---|---|---|
| 0 | `0x0000` | z = −D | 1 | (−, −) |
| 1 | `0x4000` | x = −D | 8 | (−, +) |
| 2 | `0x8000` | z = +D | 4 | (+, +) |
| 3 | `0xC000` | x = +D | 2 | (+, −) |

Une paroi cassée n'est plus dessinée. Un coin ne disparaît que si **ses deux** parois sont cassées.

**Ce qui est entre la caméra et le ring ne se dessine pas.** Comme sur les décors de la borne, dont la grille côté
caméra n'est pas estompée mais absente. La Dreamcast le calcule pour tous ses décors dans `0x8C049950`, qui remplit le
masque `[0x8C1E6630]` ; les dessins des parois (`0x8C049EC0`) et des coins (`0x8C049DC4`) le lisent. La caméra est en
`[0x8C0E428C] + 0x10` (x) et `+ 0x18` (z).

| quoi | test | tables |
|---|---|---|
| paroi i | `n · (p − caméra) > 0`, p = n · s · distance du décor | normales `0x8C0DCC48` : (0,−6), (−6,0), (0,6), (6,0) ; distance `0x8C0DCB24`, 1 pour TEST ; bit visible `0x8C0DCBB0` |
| coin i | `p · (p − caméra) > 0`, p = (±D, ±D) | `0x8C111054` × demi-côté ; bit `0x8C0DCBC4` |

Le même masque écarte ce qui sort de l'écran (les quatre points d'une face hors d'un même bord) ; le portage laisse ce
tri à son rendu. Les parois cassées y entrent aussi (`0x8C0DCC00`, lu par `0x8C0DCBEC`). La règle n'est posée qu'en
combat : `0x8C04A280` met `[0x8C111040]` à 0 pour `[0x8C1F56C8]` de 8 à 13, 22 et 23, et la lève pour quelques plans
de la caméra (sous-états 4, 5, 16 ; 6 à 8 avec le mode de caméra 3). **Le portage la pose toujours** : la caméra dans le
ring, elle ne retire rien. Il tire la caméra de la vue du combat (`−A⁻¹·t`).

Le convertisseur range les quarts dans l'autre sens : `i = (4 − q) % 4`.

**Textures : niveau 0 à toute distance.** Les sept textures de l'entrée sont en VQ **sans mipmaps** (6144 octets pour
une 128×128 : 2048 de livre de codes et 128·128/4 d'indices ; la forme mipmappée en demanderait 7509). Le PowerVR2
échantillonne donc toujours la texture pleine. Le convertisseur fabrique des niveaux réduits pour la planche Real3D ; le
portage ne les lit pas pour un maillage injecté (`Mesh::injected` → aucun niveau, dans `r3d_raster.cpp` comme dans
`r3d_gpu.cpp`). Sans cela, le décor qui défile devenait flou au loin.

**Brouillard : aucun.** Tous les mots TSP de l'entrée ont leurs bits 22-23 à 2, « sans brouillard ». L'ancien portage en
mettait un (`0x101010`, densité 0,05, réglée à l'œil) ; il est retiré.

## 3. Le cylindre : `0x8C048878` (fiche du décor, +0x18)

Dans l'ordre du code :

1. `[0x8C110FD0] = [0x8C1E6354] & 1` : la parité de la manche. Équivalent borne : `0x00581456`.
2. Hors pause, `r` = hasard entre 0 et 1 (`0x8C0B8640`), ramené à 0 s'il est sous 0,5, puis passé à `0x8C048822`, qui
   parcourt l'objet 2 et ses enfants et appelle `0x8C0BD170` sur chaque modèle. **C'est le scintillement des lasers.**
   `0x8C0BD170` range `r` en `+0x44` du modèle (son alpha) et, s'il est sous 1, le passe en translucide : bit
   `0x02000000` du mot `+0x18`, mélange `0x80000000 | 0x14000000 | 0xC0 | 0x00100000` dans le mot `+0x20`. À 0, les
   lasers sont donc **invisibles** cette image-là, une image sur deux en moyenne. Le portage adoucit (§ 6).
3. La matrice :
   - manche paire : `M · Rz(0x38E4) · Ry([0x8C288528]) · T(0, +h, 0) · S(0,5, 1, 0,5)` ;
   - manche impaire : `M · T(0, −h, 0)`.
4. Quinze dessins de l'objet 4, décalés de `T(0, 500·k, 0)`, k de −7 à 7, chacun modulé par une couleur.
5. Hors pause : angle += 46 ; h += 1, et au-delà de 500 il repasse à 0.

`0x38E4` = 80,00°. 46 unités = 0,2527°, soit un tour en 1425 images. Pause : bit `0x04000000` de `[0x8C1F56FC]` sur
Dreamcast, de `[0x00591D14]` sur la borne.

| y | vers le haut (r, v, b) | vers le bas (r, v, b) |
|---|---|---|
| 0, ±500, ±1000 | 1, 1, 1 | 1, 1, 1 |
| ±1500 | 0,9 0,9 1 | 0,9 1 0,9 |
| ±2000 | 0,7 0,7 0,9 | 0,7 0,9 0,7 |
| ±2500 | 0,5 0,5 0,8 | 0,5 0,8 0,5 |
| ±3000 | 0,2 0,2 0,7 | 0,2 0,7 0,2 |
| ±3500 | 0,1 0,1 0,5 | 0,1 0,5 0,1 |

Les fonctions de matrice post-multiplient toutes :

| fonction | effet |
|---|---|
| `0x8C0BAED0` | Rz : colonnes 0 = (cos, sin, 0), 1 = (−sin, cos, 0) |
| `0x8C0BAE10` | Ry : colonnes 0 = (cos, 0, −sin), 2 = (sin, 0, cos) |
| `0x8C0BB1F0` | translation |
| `0x8C0BB100` | échelle |

**Ce que les analyses précédentes n'avaient pas** : l'échelle (0,5, 1, 0,5) des manches paires, les copies au-delà de
±2500, leurs couleurs, et le scintillement des lasers.

## 3 bis. La musique : piste 24 de `ADX_DAT.AFS`

La fiche Dreamcast de TEST porte en quatrième place de sa liste de sons `0x001800F0` : genre `0xF0` (la musique,
aiguillée par `0x8C047C9E` vers `0x8C0479E8`, qui lit la partition 4, `ADX_DAT.AFS`), indice 24. La borne a `0` à cette
place : **elle ne joue rien sur TEST**.

L'entrée 24 (26 entrées dans l'archive, offset `0x5F74800`, 11 968 512 octets) est un ADX standard :

| champ | valeur |
|---|---|
| encodage, trame, bits, canaux | 3, 18 octets, 4, 2 |
| fréquence, échantillons | 44 100 Hz, 10 636 654 (241,2 s) |
| passe-haut | 500 Hz |
| version | 3, boucle active |
| boucle | échantillon 2 111 360 (octet 2 375 680) à 10 435 112 |
| données | à 400 (`(c)CRI` en 394) |

Le portage la lit dans `<VF3_SCENE>/musique.adx` (`tools/adx_decor_test.py <ADX_DAT.AFS> <dossier>` l'en extrait ;
`ADX_DAT.AFS` se sort du `.cdi` par `cdi.py` des notes de recherche). `src/sound/adx.{h,cpp}` la décode entière au
démarrage, jusqu'à la fin de boucle, avec le prédicteur de CRI (coefficients tirés du passe-haut et de la fréquence, en
4.12 ; échelle de trame prise telle quelle, historique avant écrêtage, comme le décodeur du portage de Street Fighter III).
`main.cpp` la mêle à la sortie de la carte son dans `snd_run` tant que la fiche chargée est TEST **et** que la tâche de la
borne vaut `0x2A` (combat), depuis le début à chaque combat, avec un fondu de 0,2 s à l'arrêt. Elle suit le volume
musique du portage.

**Niveau** (`STAGE_MUSIC_LEVEL` = 0,305) : par sonie (BS.1770, à portes), six musiques de décor de la banque du paquet
Yakuza à `BANK_LEVEL`, c'est-à-dire au niveau de la carte, font −21,8 LUFS en moyenne ; la piste 24 entière, décodée,
−11,5 LUFS. Ses 20 premières secondes sont une introduction calme : mesurée sur elles seules, elle ressortait 2,8 fois trop
forte.

**Donnée du disque du joueur** : `musique.adx` n'est ni dans le dépôt ni publié.

## 4. La destruction du ring

La borne a déjà toute la simulation, identique à celle de la Dreamcast (mêmes constantes, mêmes délais). Il lui manque les
modèles, et quatre champs de la fiche de TEST.

| rôle | borne | Dreamcast |
|---|---|---|
| fiche de tâche 8 | `0x001150C0` | |
| initialisation, mise à jour, dessin | `0x00027904`, `0x00027A60`, `0x00028420` | |
| paroi qui casse | `0x00027B70`, `0x00027C04` | `0x8C0A8378`, `0x8C0A83E2` |
| pose des 32 morceaux | `0x00027D2C` | `0x8C0A84A0` |
| physique | `0x000280AC` | `0x8C0A8728` |
| dessin d'un jeu | `0x000284F4` | `0x8C0A8C60` |

**L'état lu à chaque image** (borne) :

| adresse | contenu |
|---|---|
| `[0x00075124] + 0xC0` | masque des parois cassées : 1, 2, 4, 8 |
| `0x005818D9` | nombre de parois cassées ; peut dépasser 2, il n'y a que deux jeux |
| `0x005817FC`, `0x005818C8` | angle de la première et de la deuxième paroi (16 bits) |
| `[0x00581A04]` | les entrées : 0x10 octets, état en +0xC, objet en +0xE ; second jeu à +0x210 |
| `0x00581A1C`, `0x0058589C` | les corps des deux jeux, pas de 0x1B4 ; matrice en +0xD4 : trois colonnes, puis la translation |

Un morceau se dessine avec `M · Ry(angle de la paroi) · corps`, sauf si son état vaut 2. L'entrée 32 est le nuage de
poussière, que la borne dessine elle-même.

**Portes du dessin** (`0x00028420`) : `[0x0058FDA6]` = 0, `[0x0058FDA3]` = 0, et soit `[0x0058FD4C] & 0x000C0000`, soit
`[0x0058FD4C] & 0x03000000` avec `[0x0058FD50] & 0x84007000` = 0 et `[0x0058FD4C] & 0x00200000` = 0.

**Les objets des 32 morceaux** (Dreamcast, liste `0x8C113FF2`) : rang 0 → 5 ; 4, 26, 28 → 8 ; 10, 18 → 7 ; 12, 22 → 6 ;
les autres → 9, rien. Huit morceaux visibles.

### Ce qui manquait à la fiche de TEST (`0x0007516C`)

| champ | borne | posé | source |
|---|---|---|---|
| +0x20, liste de tâches | `0x001155CE`, vide | `0x001155A2` | les 21 tâches communes, celles de TOWER ; même liste que TEST sur Dreamcast |
| +0x34, profondeur de chute | 0 | 99,99 | fiche Dreamcast |
| +0x38 | 2,70 | 2,80 | fiche Dreamcast |
| liste des morceaux `0x00079D58`, 32 mots | remplissage | identifiant 5298, indice de boîte 0 | l'indice 0 est celui de la Dreamcast ; 5298 : voir plus bas |
| bloc `0x000761B0` +0x18, boîte de contact | 0,01 0,02 0,03 … | 24 mots de `0x8C114128` | bloc Dreamcast |

Sans la première ligne, le masque monte mais rien ne le lit : **rien ne casse**.

Avec une profondeur de 99,99, les morceaux tombent sans rebondir ni sonner : le son de rebond demande moins de 90.

**Ce que la borne dessine des morceaux : rien.** L'identifiant 5298 est le premier après la fin de la table des modèles
(`0x003003CC`) : adresse nulle dans les six images de RAM relevées, et zéro polygone dans la table des comptes en ROM. La
routine `0x6B3C` écrit alors un nœud sans enfant. C'est `decor_test.cpp` qui dessine les huit morceaux ; la physique, le
son et la poussière restent ceux de la borne. Aucun code n'est patché pour cela.

Quatorze fiches partagent cette liste, mais aucune n'a la tâche 8 (la destruction), sauf TEST une fois remplie.

## 5. Forcer le décor

L'octet `0x0058FD9F` porte l'index, et `[0x0058FD90]` pointe la fiche chargée (`0x0007516C + 0x70·n`). Réécrire l'octet à
chaque image désynchronise le décor. Il y a deux chemins :

**Le TRAINING du portage** (fv2_versus.h) passe par le tirage. Quand `VF3_SCENE` donne un décor, il tient l'index 0 au lieu
de MARBLE ARENA, par `Model3::fv2_hold_stage` : la table de 27 octets que le tirage consulte, donc des données seulement. Le
tirage accepte l'index 0 comme les autres. Sans `VF3_SCENE`, rien ne change.

**Le TRAINING choisi pendant une partie** ne passe pas par le tirage : le joueur 2 entre dans la partie du joueur 1
(INTRUDE), et ce combat prend le décor du parcours du joueur 1 (le barrage, constaté). Pour toute la durée d'un tel
entraînement sur TEST, le portage tient donc l'index 0 dans le code, comme `VF3_STAGE` ci-dessous
(`hold_training_stage`, main.cpp), et remet les instructions de Sega quand il se termine (`force_stage(0, true)`). Les
parties suivantes retrouvent leurs décors.

**`VF3_STAGE=<n>`** tient n'importe quel décor, y compris dans une partie à un joueur, qui ne passe pas par le tirage. Il
patche les lectures, dans les deux versions du jeu :

| Révision A | première version | instruction | contexte |
|---|---|---|---|
| `0x0007111C`, `0x00071120` | `0x00070DF4`, `0x00070DF8` | `stwu`, `mflr` → `li r3,n`, `blr` | le tirage |
| `0x00072CD0` | `0x000729A8` | `lbz r0,4(r11)` | la fiche de combat |
| `0x00072FD8`, `0x000732EC` | `0x00072CB0`, `0x00072FC4` | `lbz r0,0x27(…)` | |
| `0x0000D2A0`, `0x0000D54C` | `0x0000D1B8`, `0x0000D464` | `lbz r3,…` | |
| `0x000716B4`, `0x00071748` | `0x0007138C`, `0x00071420` | `mr r0,r30`, `lbz r0,0x1460(r9)` | le début d'un combat |

Patcher du code oblige à refaire le code natif une fois, comme pour les combattants cachés.

**La première version** (`fvipers2o`, l'archive de Yakuza Kiwami 2). Son programme a été extrait de `fv2.par` et comparé mot
à mot. La fiche de TEST y est en `0x00074E44`, son bloc en `0x00075E88`, la liste des morceaux en `0x00079A30` : 0x328 plus
bas. Le décalage n'est **pas** constant dans le code : −0xE8 vers `0x0000D2A0`, −0xE0 dans la tâche 8. Chaque site a donc été
retrouvé par les instructions qui l'entourent, une seule place à chaque fois. La RAM de travail est la même : chaque adresse lue ici a le
même nombre de références dans les deux programmes.

**En ligne** : `VF3_STAGE` est ignoré dès que le jeu en ligne est ouvert, et un match repart d'une RAM effacée
(`power_on`), donc du programme d'origine des deux côtés.

## 6. Le code

| fichier | rôle |
|---|---|
| `src/video/r3d_inject.{h,cpp}` | nouveau : lit le dossier de `VF3_SCENE` |
| `src/video/decor_test.cpp` | nouveau : compose le décor avec l'image du jeu |
| `src/video/r3d_scene.{h,cpp}` | un appel après la scène du jeu, et le drapeau `Mesh::injected` |
| `src/video/r3d_raster.{h,cpp}`, `src/gpu/r3d_gpu.{h,cpp}` | la planche du décor : une page de plus, après celles du pack HD. **Aucun shader touché** |
| `src/machine/model3.{h,cpp}` | `force_stage` (le code), `fv2_fill_test_stage` (la fiche), `fv2_test_stage`, `fv2_broken_walls`, `step_test_stage` |
| `src/host/fv2_versus.h` | TRAINING se joue sur TEST quand le décor est là (`training_on_test`) |
| `src/host/main.cpp`, `tools/vf3run.cpp` | `VF3_STAGE` ; dans `main.cpp`, la musique du décor mêlée dans `snd_run`, et `hold_training_stage` |
| `src/sound/adx.{h,cpp}` | nouveau : décodeur ADX et lecture en boucle (§ 3 bis) |
| `tools/adx_decor_test.py` | nouveau : extrait la piste 24 de `ADX_DAT.AFS` en `musique.adx` |
| `tools/roles_decor_test.py` | nouveau : écrit `roles.txt` et `corps.txt`, et vérifie chaque rôle contre la géométrie |

Choix qui ne viennent pas d'un binaire :

- **Lumière** : soleil 1, ambiante 0. L'ombrage est peint dans la donnée ; la lumière du jeu le délavait.
- **Présence à l'écran** : le décor n'est ajouté que si la fiche chargée est TEST **et** que la borne dessine son sol de
  remplissage (carré de 12 unités, modèle `0x860542`), ou que le mode est 6 ou 7. Ce sol est retiré.
- **Caméra** : la matrice racine du viewport qui porte le plus de modèles.
- **Lasers** : le hasard est propre au portage (celui du jeu n'est pas consommé). Le tirage de la Dreamcast,
  `r < 0,5 ? 0 : r`, clignotait sur un écran de PC ; le portage le ramène entre 0,65 (là où la Dreamcast éteint) et 1
  (`0,65 + (r − 0,5) · 0,7`), et s'en approche de 15 % par image (`step_test_stage`).
- **Niveau de la musique** : mesuré, pas lu (§ 3 bis).
- **Parois au premier plan** : la règle de la Dreamcast, posée en tout temps et non seulement en combat (§ 2).

Le journal est `injection.log`, dans le dossier de la scène. Il note chaque changement : manche, parois, morceaux.

## 7. Ce qui n'est pas fait

- **Le menu d'entraînement de la Dreamcast** est porté depuis : sa page de pause (CPU RANK, ARMOR RECOVERY, DEAD, SET UP…)
  est décrite dans `MANNEQUIN-TRAINING-DREAMCAST.md`. Seule la liste des coups (COMMAND) manque. La ligne TRAINING du menu
  Échap mène au décor, depuis l'attract comme en cours de partie. `2-MODE TRAINING.cmd` (dossier de données) charge le décor sans le forcer ailleurs.
- **La première version** n'a été vérifiée que dans son programme, comme la Révision A : jamais lancée avec ce décor.
- Les ombres des combattants et la poussière restent celles de la borne.
