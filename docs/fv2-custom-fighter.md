# Fighting Vipers 2: a fighter of your own, on id 12

Sega left two Kuhns in the game. Id 13 is the hidden fighter; id 12 is the same character again, on a fourteenth
cell the roster patch closes (`src/machine/model3.cpp`, unlock_roster). `--custom-fighter` opens that cell and
makes id 12 a fighter of its own, from two files the player makes and puts beside `settings.ini`:

| file | what | made by | from |
|---|---|---|---|
| `fv2-custom-body.dat` | his body, its shadow, its textures, his name, his portrait and his ending's picture. Without it there is no custom fighter | `tools/fv2/mk_custom_body.py` | a 3D model (`.obj`) and seven PNG |
| `fv2-custom-fighter.dat` | his moves, commands and noises. Without it he moves as Kuhn does | `tools/fv2/mk_saturn_pack.py` | the player's own Fighting Vipers disc (Saturn, Japan, Rev A) |

The port has neither, and `.gitignore` keeps both out of it: the second always holds Sega's data, and so does the first
if its model comes from one of Sega's.

**Written from the ROM and the documents, not yet run.** The addresses and the two files were checked against the ROM
by scripts; the code had not been compiled, and no picture of the game had been taken with it, when this was written.


## Changing how he looks

Change a picture or the model, make the file again, start the game again. Nothing is compiled.

```
python tools/fv2/mk_custom_body.py body.obj <folder of the pictures> -o fv2-custom-body.dat
```

| picture | size | |
|---|---|---|
| `logo.png` | 64x64 | the emblem. A pixel shows or it doesn't: no half-tones |
| `reflet-argent.png` | 128x128 | what the chrome reflects |
| `reflet-vert.png` | 64x64 | what the green band reflects |
| `nom-selection.png` | 224x64 | his name on the select screen, and before a fight. 255 colours; a pixel shows or it doesn't |
| `nom-combat.png` | 80x16 | his name under his energy bar. 206 colours; the same |
| `portrait.png` | any, 1024x1024 at most | his face on the select screen, shown 9 wide for 13 high. It can be half-transparent |
| `image-fin.png` | 4 wide for 3 high, 2048x1536 at most | the last picture of the ending he wins. Without it, the ending is the game's |
| `bouche-ouverte.png` | 32x64 | his mouth open, laid on the front of the head (`MOUTH_AT`). Without it, he keeps it shut |

Two, four or eight times those sizes will do; the script makes them smaller, and the colours fewer. They come out in 32 steps each. In the model, an object is a part
(the script lists their names) and its material says which picture it takes: `silver`, `green`, `logo`. Only the logo's
texture coordinates count. The shadow is made from the model: a simple solid round each part. A save state made with an earlier file can keep the earlier textures.


## The two files in the board

Everything goes into places the game leaves empty, in memory only; the ROM on the disk isn't touched.

| where | what | which file |
|---|---|---|
| polygon RAM, word `0x060000` on | the polygons, 97,751 words of the 655,360 there | body |
| culling RAM, word `0x080000` on | a node for each part | body |
| part directory, ids `0x14B2` on | where those nodes are | body |
| CROM `0xFFD98000` | his names: three tile sets, their colours, three pictures' maps, eight letters | body |
| CROM `0xFFDA8000` | two 128x128 textures with their mipmaps, and their list | body |
| CROM `0xFFDD7248`, texture set 73 | that list, in the first set the game doesn't have | body |
| CROM `0xFFD41E00` to `0xFFD98000` | the motions and what each move does | moves |
| `0x003073A0` | his commands | moves |
| 167 numbers of `0x000B4368` and `0xFF980008` | moves nothing in the game leads to | moves |

Both files end the same way, big-endian: blocks for empty places, then changes as {where, what is there, what goes
there}. All of them are compared before any is written; if one isn't as the file says, nothing goes in, and it says so. The body's then has what is copied from the game (see the names), the portrait and the ending's picture.

What id 12 shared with Kuhn is copied, and his record pointed at the copies, so that nothing reaches Kuhn:

| record word | what | Sega's, both ids | id 12's copy | bytes |
|---|---|---|---|---|
| `+0x3C` | 64 bones | `0x000AF06C` | `0x00306000` | 3840 |
| `+0x40` | 121 moves | `0x000E9EEC` | `0x00306F00` | 244 |
| `+0x44` | 32 places a blow can hit | `0x00081B68` | `0x00307000` | 640 |
| `+0x74` | the costumes' colours | `0x0007FACC` | `0x00307280` | 16 |


His lists of parts have 24 words more for the shadow, a part for each slot. Kuhn's outline was there; now each of his own
parts has one, untextured, with the words Sega's shadows have.


## His name

It is a picture of the game's own, in tiles, wherever a fighter's name is. The tables that look it up by fighter have
two rows, one for each costume, and a place for id 12 in each:

| where it shows | table | id 12 had | now | tile set |
|---|---|---|---|---|
| select screen | `0x000B16E0` | `0xC1`, `0xC0` | picture `0x13` | `0x58`, the select screen's |
| before a fight | `0x000B10CE` | `0xD4`, `0xD5` | picture `0x14` | `0x44`, his: `0x000A12D8` names it |
| under the energy bar | `0x000B0F98` | `0xE5`, `0xF3` | picture `0x15` | `0x43`, the fight's |
| rankings, in letters | `0x002796B0` | KUHN | PEPSIMAN | |

Those three pictures belonged to a tile set nothing loads, and nothing loads set `0x44` either. Sets `0x58` and `0x43`
are loaded for everyone, so the list of sets is pointed at copies of them with his tiles after theirs: every other
name keeps its tiles, its numbers and its colours. The file doesn't hold what is Sega's in those copies: the port reads
it from the game's memory, once its sum is the one expected.


## His portrait

The game's row of eleven faces goes from one side of the picture to the other, and the cells past it have none. No face
is drawn for him, nor for Kumachan (2026-12-27: not wanted): their cells, left of the first, show only the fighter and
his name. The file still holds a portrait, which nothing draws.


## His ending

The game's ending shows no picture of the winner. It finishes with two pages of the staff, 128 frames each. When he is the
one who won, his picture comes in at the end of the second, over the whole 4:3 picture, and that page is held under it
240 frames more (`fv2_custom_ending_hold`): the game goes on by itself after. The frames held are counted in
`0x00580DA8`, a word the ending has no more use for by then, and `0x00580DA0`, when the page began, is moved with
them: both are in the board's memory, so a save state keeps them. An ending anyone else wins isn't touched.


## The chrome

The game reads his textures as it reads any fighter's: record halfwords `+0x66` and `+0x68` name set 73 for both
costumes, and the second player's go 256 lower on the sheet. What it can't do is make a surface reflect. Virtua
Fighter 3 rewrites Dural's texture coordinates each frame (`0x4A950` in Team Battle); here `r3d_scene.cpp` does that sum
(`reflected`) on the meshes it is about to draw, for polygons between the first and last word of this body. The board's
memories don't change, so save states and online play don't see it. The emblem is the one contoured texture (`w6` bit
31), and keeps its own coordinates.


## The moves

166 moves of the disc: all 82 of his own motions, and those he shares with the others. 73 places of the list every
fighter has are his (stances, guard, steps, walking, running, jumps, rolls, getting up, entrance, three winning poses).
Those begin with the twelve bytes Kuhn's move for the same use begins with, so the game treats them the same way.

| Saturn | here |
|---|---|
| number flags `0x4000`, `0x2000` | `0x8000` (the sides change), `0x4000` (the place is kept) |
| what follows: `0xFFFF`, the same again | `0x7FFF` |
| hand shape 0, a fist; 2, open | 1; 2. The hands are open in 12 moves |
| command 19: one of two moves, by how much the buttons are hit | command 24, `mash` |
| command 23, event 13, event 27 | command 21 (rising can be cut short), event 14 (turning), event 41 (jumping off a wall) |
| event 24, stopped by a wall | event 40, with this game's move for it |
| in reach from behind, standing or crouching | `if_throw 6`, `if_throw 7`, action `0xC80` |

The disc has second values (frames, damage) for six moves, commands 25, 27 and 28, for one setting of its own; the usual
ones are taken. The faces (event 16) become this game's: face 0 is the head with its mouth open (part `0x103`, the head and
`bouche-ouverte.png` on it), shown on his entrance and his win 709, as on the disc. For what the disc doesn't have he keeps this game's own moves, which are
everybody's: all but four of those 39 are the same ones for all sixteen fighters. They are guarding on the move, running
backwards, getting up from face down, breaking a fall, reaching for a throw, and being hit. Motion 576 is among his own but no
command of his leads to it; it is in the file and nothing calls it. Motions 135, 586 and 587 have no place in this
game's list and are left out.

Of the 84 moves his commands name, 83 come out of the game's own routine when the right keys are played to it. Thirteen want
more than a key, or keys the batteries don't play:

| move | how |
|---|---|
| 293, 294 | a high jump, up held some 16 frames, then D+K or K |
| 476 | DF+P from a crouch (down held first) |
| 155 | his back to the wall, DB+K |
| 705, 540 | P, K, then D+K; or P, K, K, K: each within a few frames of the last |
| 627, 628 | F+K+G, then D, DF, F and K; then B, DB, D, DF, F and K; then a whole circle from F and K. The disc reads the stick backwards from the press, so the newest of its steps comes first in its list |
| 575 | guard held, up, down, then K: in this game the stick up is a jump at once, but not while guarding |
| 337 | the same, the guard let go a frame before P+G, close to the other: a throw |
| 754 | B+K at the same time as the other's shoulder blow (B+P for most of this game's fighters), then B+K again while the two are locked |
| 78 | both in a high jump, close, B+P+K+G: a throw in the air |
| 101 | his back to the wall, a high jump back into it (UB held some 16 frames, then B), U+P: 298 springs him off the wall; U+P again within some 60 frames |

101 asks for Saturn's mark `0x1000` (here `if_noted 23`, bit `0x100`, which seven of this game's own fighters read in
most of their blows in the air). On the disc (program `AAFV.BIN`) the high jump with no button, case `0x300`, sets
`0x40000000` (here `0x40000`, Kuhn's case does the same) if the stick isn't held the way he jumped. Touching a wall high
enough with flight left, he then springs off it of himself (`0x0600E032`): he turns, gets `0x1000` (`0x0600E2E4`) for a
count of frames, and U+P is 101. This game never runs that case in a plain jump, its own fighters' neither: here the
spring is 298 started against the wall, and the mark comes with it.

462 doesn't come out, on the disc either. It is a punch in a short jump (Saturn's fourth place: in the air with the
short jump's mark in the kind, `0x06015754`), and lands at its frame 32. The disc's command 50 (`0x06015ED8`, its test at
`0x06016374`) starts a blow in the air only if the frames of flight left are at least the halfword at +6 of the blow's
command 3, this game's rule too. The disc's jump lasts 46 frames, 24 for the short one (`0x0600CE3A`); what adds frames
comes only after springing off a wall (`0x0600E538`), and that is armed in the high jump alone. None of his moves that
leap of their own (command 9) has the short jump's mark.


## The rules it keeps

- Off unless asked for. With the option off, nothing here writes anything.
- It writes data only. The select row's three instructions are `fv2_select_row`'s, and go in before the native code is
  made, as they do for the hidden fighters.
- Turned off, everything the game reads goes back to what it was.
- Revision A only, from the `fvipers2` set. The first release, which the Yakuza archive carries, plays as it did.
- Online, the version carries a mark made from both files' checksums (`-mod-xxxxxxxx`), in its base: two players meet only
  with the same files, and the pool, where every player's own settings meet, is another one.


## Using it

```
fv2.exe fvipers2.zip --custom-fighter        kept in settings.ini as custom_fighter = 1
fv2.exe fvipers2.zip --no-custom-fighter     off again
vf3run fvipers2.zip --custom-fighter --custom-body FILE --custom-moves FILE ...     without a window
```

`play-fv2-custom.cmd` does the first. In the menu, it is Versus > CUSTOM FIGHTER, under HIDDEN CHARACTERS. On the
select screen, press left once from the first cell.


## To be checked once built

1. Option off: `tools/scripts/fv2-fight.txt`, every picture and `--ram-at 3300` identical to a build without this.
2. `--custom-fighter --rec`: "the custom fighter is in" is printed once, and the recompiler stays on.
3. Kuhn chosen at cursor 12, with `VF3_FULL_ROSTER=1` and with `--custom-fighter`: identical.
4. Him chosen at cursor 14: the whole body, chrome, band and emblem, in the CPU's picture and the GPU's.
5. His name in its four places, his portrait dim and lit for each player, and the other fighters' names unchanged.
6. His shadow, standing and lying down.
7. An ending he wins, and one another fighter wins: his picture after the last page of the staff, and nothing new.
8. Him against himself: both have their textures, and each reflects by its own place.
9. A fight: walking, running, crouching, each jump, getting up each way, a win; the hands open in throws and closed
   otherwise; no gap at the joints.
10. A save state taken in the fight and loaded; the option turned off and on from the menu.
11. The first release, from `fv2.par`: no CUSTOM FIGHTER line under Versus, `--custom-fighter` without effect.


## What is not done

His name in the ending, where the game's table has Bahn's picture for id 12, and any sign of lost armour: he wears none, and it still counts.
