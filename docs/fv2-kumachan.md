# Fighting Vipers 2: Kumachan, on id 15

The game has room for sixteen fighters. The last, id 15, is called KUMA in its tables and has a record, Bahn's moves and
nothing else: no body of its own, and nothing leads to it. `--kumachan` puts the bear of the first game there, as he was on
Saturn: one rigid body that turns and jumps, with his own blows, throws and places to be hit. It works with the custom
fighter of `docs/fv2-custom-fighter.md` or without him. It is the last id the game has.

All of him is in one file, `fv2-kumachan.dat`, which the player makes and puts beside `settings.ini`. Without it he isn't
there. It holds Sega's data: the port hasn't got it, and `.gitignore` keeps it out.

**Written from the ROM and the documents, not yet run.** The file was read back and drawn by scripts, and the game's own
routines that read a command and load a name were run on it in a small PowerPC interpreter; the code had not been
compiled, and no picture of the game had been taken with it, when this was written.


## Making the file, and changing how he looks

```
python tools/fv2/mk_kumachan.py <folder> "<Fighting Vipers (Track 01).bin>" fvipers2.zip -o fv2-kumachan.dat
```

The disc is the player's own (Saturn, Japan, Rev A), the ROM his own set. The folder:

| file | size | |
|---|---|---|
| `ours.obj` | | the body: three materials, `ours`, `ours-2faces` (seen from both sides) and `logo` |
| `ours.png` | 256x256 | every texture but the emblem's, in the eight rectangles the script lists (`TILES`) |
| `panda.obj` | | the second costume, Pandachan and the ball, as `ours.obj`: two materials, `panda` and `panda-2faces` |
| `panda.png` | 128x128 | its textures. The last 32x32 of it, on the right at the bottom, are the shadow's |
| `ours-2.png` | 256x256 | only without `panda.obj`: `ours.png` for the second costume |
| `logo.png` | 256x256 | the emblem. A pixel shows or it doesn't |
| `nom-selection.png` | 224x64 | his name on the select screen, and before a fight. 200 colours; a pixel shows or it doesn't |
| `nom-combat.png` | 80x16 | his name under his energy bar. 55 colours; the same |
| `portrait.png` | any, 1024x1024 at most | a face for the select screen, kept in the file but not drawn (docs/fv2-custom-fighter.md, His portrait) |
| `image-fin.png` | 4 wide for 3 high, 2048x1536 at most | the last picture of the ending he wins. Without it, the ending is the game's |
| `ours-yeux-plisses.png` | 64x64 | his face with the eyes shut tight, for `HEAD_TILE` of `ours.png`. Without it, no such face |
| `panda-yeux-plisses.png` | 128x128 | the same for Pandachan: her eyes as they are in `panda.png` (`PANDA_EYES`), squeezed |

A face is seen from the side its normals point to, whatever the order of its corners.
Two, four or eight times those sizes will do. Change one, run it again, start the game again: nothing is compiled. A save state made
with an earlier file is best left aside.


## His size

2.42 m from the ground to the top of the hat, his Saturn model's own height. The one he is made from here, on EMI's stage, is
three and a half times larger. The other fighters are as large in both games: from the neck to the ankles, the ten who
are in both measure the same within 6% each, and 0% on the mean. He is 1.3 times as tall as they are, as on Saturn.


## The second costume

On Saturn the second player's Kumachan is Pandachan: another model, without a hat, a beach ball in its paws (`MKUM1.BIN`,
`TKUM1.BIN`). Here its head, its arms, its tail
and its ball are that model's, each face cut in sixteen and rounded without moving the corners it had, on Kumachan's own
belly and legs in a panda's colours. This game changes a costume's textures and not its models, so both bodies are in
the one model he has. Every polygon of it is cut out by its texture, and each body's textures are on squares of the sheet
of their own; in the first costume's set the panda's squares are transparent, in the second's the bear's. His shadow
follows in the same way: the game draws it with the same sheet as the body. Nothing of the port or of the game is
changed for it. The moves and the places to be hit are the same for both, as on Saturn.


## The file in the board

`fv2_added_fighter.cpp` knows nothing about him: the file says where each block goes, in places the game leaves empty,
and which words of the game's change, with what must be there first. All of them are compared before any is written; if
one isn't as the file says, nothing goes in, and it says so. Memory only: the ROM on the disk isn't touched.

| where | what |
|---|---|
| CROM `0xFFBA5F20`, `0xFF8DB110` | motions, moves, commands, textures, names, his record and its lists: 735 KB in two runs of zeros |
| culling RAM, word `0x090000`; polygon RAM, word `0x0C0000` | two nodes, and 58,720 words of polygons: 396 and 1,922 of the two bodies, 470 of their shadows |
| part directory, ids `0x1600` to `0x1602` | where those nodes are: the third is the body with the eyes shut tight |
| record 15's place at `0x0007FA08` | his record, a copy with his lists, his places to be hit and his moves |
| `0x000B4368`, `0xFF980008` | the moves' and the motions' tables, which go on from 3003 to 3163 |
| texture sets 74 and 75 | one for each costume |
| tile set 4, pictures `0x16` and `0x5D` | his names, in a page of tiles nothing loads |

Three things of the game's make way:

- **The two tables of moves** have something behind them: the first moves' data, eight moves that go elsewhere, and the
  list of the motions' names, which only the game's debug windows read. Both are copied and pointed at.
- **Del Sol's second costume** wears the head of record 15. The two instructions that fetched it (`0x00044298`) now name
  Sega's own record.
- **His face**: the instruction that puts a fighter's head in its model (`0x000442DC`) jumps to a routine after the names'
  code. For record 15 it puts the head in `models[12]`, where his head is part of the body, and for the others as before.
  His moves set the face (event 16) as Saturn's do: 1, the eyes shut tight, is part `0x1602`.
- **The names' page** is loaded by two short routines, written over a function nothing calls (`0x0003C90C`), at the end of
  the select screen's loading and of the fight's.

Those last two are instructions, so the native code is made again after them, as it is for the select row.


## His sounds

The disc's own (`SE_GAME.BIN`, song 0x11: tracks 2, 6, 13 and 14) are in the file after the pictures (`FV2ADD02`: a count, a rate,
then each sample's length and bytes, 8-bit signed). His moves ask for them as `A0 7E n`, a bank the game's sound driver has no use for;
the host plays them over the board's (`custom_voices.h`), as it does the custom fighter's on `A0 7F`. `vf3run --wav` mixes them too.


## The select row

| who is on | cursor 14 | cursor 15 |
|---|---|---|
| the custom fighter | id 12 | |
| Kumachan | id 15 | |
| both | id 12 | id 15 |

The list of who is where has sixteen places (`0x000B16B8`), the row's two bounds are numbers in its handler, and the select
screen copies fifteen of the sixteen: with both, that copy is made a byte longer. His face is drawn by the port, as the
custom fighter's is; the two are side by side when both are in.


## The moves

159 moves of the disc: 76 of his own 81, and those he shares with the others, under 160 numbers (one move begins in two ways). 73 places of the list every fighter has are
his; the other 40 keep Bahn's, which are this game's own for everybody: guarding on the move, reaching for a throw, being hit. His body
doesn't bend, so he takes them as a whole.

`docs/fv2-custom-fighter.md` says how a Saturn move becomes one of this game's. What he has and Pepsiman hadn't:

| Saturn | here |
|---|---|
| in reach from behind, standing or crouching (54: 8, 16) | `if_throw 6`, `if_throw 7`, action `0xC80` |
| in reach in front of one who crouches (54: 4) | `do_throw` with the flag for a low throw |
| soon after a blow that lets a throw follow (54: `0x400`; 60) | `if_throw 20`; `follow_throw` |
| a blow that becomes a throw where it hits (`0x3000`); on one who lies there (`0x2F01`) | action `0x2000`; `0x2310` |
| jumping while running (58: `0x40000`) | `if_noted 20` |
| a throw that goes on from another, read only once that one has begun (13 on a throw) | the throw itself, action `0xC00`, with no reach before it: the reach would find no one to take, the other being held already. Three strings of throws are his (677, 721, 733); while one runs the game keeps the next command and plays it at the move's first free frame, so it is entered during the throw before, the stick as he faces then |
| event 14, the camera shakes | event 15, `event_shake`, as strong |
| a shoulder blow, which every fighter has (546-556, 748, 749: status `0x800000`), and what follows when it meets the other's (42: `0x800000`) | status `0x2`, as this game's own (892, 914, 1367...), and `if_foe 30`. Under `0x100`, where the bit fell read the other way round like the rest, his 751 still came out, but a fighter of this game who met his 548 had nothing to follow with |

The places a blow can hit are Saturn's, where they are the same for all its fighters: twenty of the thirty-two balls take their size and place on the
bone from there; the rest had no counterpart and keep this game's. He has no voice in either game.

Of the 75 moves his commands name, 73 come out of the game's own routine when the right keys are played to it. The other two, a second
throw from behind standing and crouching, ask for a direction that doesn't exist, on the disc already. Five want more than a key:

| move | how |
|---|---|
| 293, 294 | a high jump, up held some 16 frames, then D+K or K |
| 718 | a running jump: F, F held, then UF and K together, the K on the take-off |
| 323 | his back to the other, who is against the wall: P, P, P, P: the third 1 to 4 frames after the second, the fourth 7 to 9 after the third, a narrow window |
| 751 | B+K at the same time as the other's shoulder blow (B+P for most of this game's fighters), then B+K again while the two are locked |


## The rules it keeps

- Off unless asked for. With the option off, nothing here writes anything.
- Turned off from the menu, he leaves the row at once, and the game's memory once neither fighter is him.
- Revision A only, from the `fvipers2` set. The first release, which the Yakuza archive carries, plays as it did.
- Online, the version carries a mark made from the checksums of the files in use, his and the custom fighter's
  (`-mod-xxxxxxxx`), in its base: two players meet only with the same ones.


## Using it

```
fv2.exe fvipers2.zip --kumachan          kept in settings.ini as kumachan = 1
fv2.exe fvipers2.zip --no-kumachan       off again
vf3run fvipers2.zip --kumachan FILE ...  without a window
```

`play-fv2-kumachan.cmd` does the first. In the menu, it is Versus > KUMACHAN, under CUSTOM FIGHTER. On the select
screen, press left once from the first cell.


## To be checked once built

1. Option off: `tools/scripts/fv2-fight.txt`, every picture and `--ram-at 3300` identical to a build without this.
2. `--kumachan FILE --rec`: "Kumachan is in" is printed once, and the recompiler stays on.
3. The select row alone and with the custom fighter: each cell, each face, left and right all the way round.
4. The whole body in both costumes, each alone, with its shadow, in the CPU's picture and the GPU's, and against himself.
5. His name in its four places, and every other fighter's unchanged.
6. Del Sol's second costume: her head.
7. A fight: walking, running, jumps, getting up, each throw, a win, a loss; his feet on the ground.
8. An ending he wins, and one another fighter wins.
9. A save state taken in the fight and loaded; the option turned off and on from the menu, during a fight too.
10. The first release, from `fv2.par`: no KUMACHAN line under Versus, `--kumachan` without effect.


## What is not done

What the disc does and this game has no place for: three small effects (events 29, 30, 31), and the second values of nine blows, which belong to a setting of the disc's own. He wears no armour, and the game still counts it. His name in the
ending is whatever the game has for id 15.
