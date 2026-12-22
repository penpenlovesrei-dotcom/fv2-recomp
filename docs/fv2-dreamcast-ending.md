# The Dreamcast's ending, read in its own code

> **Corrected the 2026-12-22.** The first version of this file (2026-10-29) took the **attract mode's demo
> film** for the ending. Its numbers were read right; the sequence they belong to was named wrong. Part 1 is
> the real ending, new here. Part 2 keeps the old reading, under its true name. Part 3, on this port, is
> unchanged but for two notes. The full account of the ending, with its code and its assets, is kept out of
> this repository, the assets being the disc's: `A FAIRE\ENDING-DREAMCAST\5-retro-ingenierie`.

Frédéric, the 2026-10-29, on rebuilding the ending in this port: "tu devras analyser le code de la version
dreamcast pour savoir l'ordre d'affichage, les zones à afficher, et la vitesse de defilement". Everything in
parts 1 and 2 comes out of `1ST_READ.BIN`, with his own SH-4 disassembler, `desas_sh4.py`, and the resource
mechanism his README already describes.

Nothing here was watched running. Where a number is read out of the binary, its address is given.

## How the two sequences are told apart

Sega left the names of its modes in the binary, each list right after its table of functions:

| table | entry | function | what it runs |
|---|---|---|---|
| main modes, `0x8C0E9038` | 14 `ENDING_INT` | `0x8C02FEFC` | `0x8C0217BC` |
| | 15 `ENDING_DSP` | `0x8C02FF78` | `0x8C021864` — **the ending** |
| ADV sub-modes, `0x8C0E9240` | 13 `ADV_DEMO_DSP` | `0x8C02D208` | `0x8C01011A`, then `0x8C01062A` — **the attract demo** |

## The drawing pair, and what a "pattern" is

Both sequences draw their 2D through the same pair of functions:

| address | role |
|---|---|
| `0x8C02A23A` | `charge_ressource(record)` — makes a resource current |
| `0x8C029598` | `dessine(rank, x, y, depth)` — rank in R4, x in R5, y in R6, depth in FR4 |

A **pattern** is a 10-byte record — descriptor rank in the bank, x, y, width, height — so a rank names a
RECTANGLE CUT OUT OF A TEXTURE. That is the answer to "les zones à afficher": the zone is the pattern.

**The sheets are stored first row at the bottom** (as `textures_dc.py` says of this format): a rectangle at y
in the table is at `512 - y - h` in the raw file, and simply at y once the sheet has been turned upright.

---

# Part 1 — the real ending

Seventy seconds, all 2D, 640 × 480. Times are seconds multiplied by the display rate (50 or 60), except the
slides and the fades, which are counted in frames.

| time | what happens |
|---|---|
| 0 s | the yellow viper on white (TEX 35), and the music, ADX entry 15 (68.0 s) |
| 1 to 4 s | the heading "FightingVipers2 STAFF", still, at (184, 208) |
| 6 to 60 s | **the credits climb**, at x = 53 |
| 8 to 59 s | eleven illustrations, one after another |
| 62 s | the player's emblem, at the centre, zooming down from ×7 to ×1 in 8 frames |
| 65 s | fade to black in 30 frames, then the copyright |
| 69 s | second fade, over the copyright too |
| 70 s | name entry (`NAME_INT`) |

## The order

**The credits** are 22 patterns of TEX 35, resource `0x8C0E8058`, each with the second it starts at, in the
table `0x8C0CCF54`. They hold the Dreamcast team ("Dreamcast version", then "In Cooperation with SCARAB"),
which the demo's pages do not.

**The illustrations** are TEX 36 to 46, in a fixed circle: Bahn, Charlie, Jane, Picky, Emi, Sanman, Honey,
Raxel, Grace, Tokio, Mahler. The roll starts at the character the player finished with (`0x8C0E41EC`).

**BM and Kuhn have their own version**: the design sketches (pattern 1 of the same files) instead of the
colour pictures, and the group illustration (TEX 48) instead of an emblem (TEX 47).

## The speed

* The credits: `y = 480 - 2 × frames`, so **2 pixels a frame, upward** (`0x8C021A54`) — 120 pixels a second
  at 60 Hz, 100 at 50 Hz. A block is drawn until it has left by the top.
* The illustrations (`0x8C021B4C`): in from the left, x from −512 to 128 in **20 frames**; held **4 seconds**
  at x = 128; out by the right, 128 to 768 in 20 frames. y is 0 and the picture is 512 × 480. The text passes
  in front of it.

This agrees with the capture Frédéric sent the 2026-10-30: credits climbing the left, the fighter standing
the whole height of the right, coming in from the left and leaving by the right.

---

# Part 2 — the attract mode's demo film

This is what the first version of this file called the ending. It is a 3D film of the fighters on their
stages; what follows is its 2D only.

## The demo's ten pages of credits

`0x8C01CC28` is the drawer. Its branch for `param >= 16` copies three static 20-byte tables onto its stack
and indexes them with `i = (param + 0xEB) & 0xFF`:

| i | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| rank (`0x8C0CCC74`) | 79 | 80 | 81 | 82 | 84 | 85 | 86 | 87 | 88 | 89 |
| x (`0x8C0CCC4C`) | 185 | 170 | 170 | 170 | 172 | 172 | 172 | 173 | 172 | 129 |
| y (`0x8C0CCC60`) | 212 | 187 | 158 | 137 | 152 | 152 | 152 | 168 | 57 | 212 |

On `i == 3` it draws a second pattern over the first: rank 83 at (378, 161).

**The x and y handed to the function are thrown away in this branch** — `mov.w @(r0,r12),r5` and
`mov.w @(r0,r11),r6` overwrite them from the tables just before the call.

The other branch, `param < 16`, is the one that USES the caller's x and y: it loads the resource of the
fighter of that number (a 16-byte record at `0x8C0E78D0 + index*16 + 16`) and draws patterns 0 and 1 side by
side, at x and x + 128. Together they are the **fighter's name banner**, 256 × 64 — not an illustration.

## The script: a table of scenes

`0x8C01062A` is the interpreter. The scene it works on is 56 bytes, in a table at **`0x8C0E326C`**, indexed
by the byte at `0x8C15E00D`; there are fifteen scenes, the sixteenth being `-1`. A scene's `+0x18` is its
list of 2D records and its `+0x1C` their count; `+0x1E` is how long the scene lasts, in ticks of the scene
clock `0x8C15E008`, which runs at 57.5 a second whatever the display rate.

A record is 12 bytes:

```
+0  u16  the page to draw (the param above)
+2  s16  x            +6  s16  n, the step of the slide
+4  u16  y            +8  u16  the frame it fires on
                      +A  u16  how many frames it stays
```

When the scene's count of displayed frames (`0x8C15E068`) reaches `+8`, the interpreter copies the record
into RAM — `0x8C15E06C` x, `0x8C15E070` y, `0x8C15E07C` the page, `0x8C15E078` the countdown, `0x8C15E080`
the step — and from then on calls the drawer every frame until the countdown runs out.

## The slide of the name banners

`0x8C0113AA`, called once a frame while a second counter (`0x8C15E074`, set to **15**) is positive:

```
r4 = n ; r4 <<= 2 ; r4 += n ; r4 <<= 1        ; r4 = n * 10
x += r4                                        ; 0x8C15E06C
```

So **x moves by 10 n per frame, for fifteen frames**. With n = ±4 the banners come in at 40 pixels a frame,
600 pixels in all. Nothing writes `0x8C15E070` except the interpreter, so y does not move.

## The demo, scene by scene

| scene | ticks | fighter | 2D | from x | step | stays (frames) |
|---|---|---|---|---|---|---|
| 0 | 204 | Tokio | name banner 3 | 620 | −40 | 100 |
| 1 | 204 | Charlie | name banner 10 | −280 | +40 | 100 |
| 2 | 204 | Jane | name banner 5 | 620 | −40 | 100 |
| 3 | 204 | Picky | name banner 7 | −280 | +40 | 100 |
| 4 | 613 | — | **credits** 22 to 25: ranks 80, 81, 82, 84 at y 187, 158, 137, 152 | — | — | 140 each, at frames 0, 154, 307, 460 |
| 5 | 204 | Grace | name banner 0 | 620 | −40 | 100 |
| 6 | 613 | — | **credits** 26 to 29: ranks 85, 86, 87, 88 at y 152, 152, 168, 57 | — | — | 140 each, at frames 0, 154, 307, 460 |
| 7 | 204 | Emi | name banner 11 | 620 | −40 | 100 |
| 8 | 102 | Kuhn | no banner | | | |
| 9 | 409 | Bahn | name banner 1 | −280 | +40 | 100 (at frame 307) |
| 10 | 204 | Mahler | name banner 8 | −280 | +40 | 100 |
| 11 | 204 | Sanman | name banner 4 | 620 | −40 | 100 |
| 12 | 409 | Raxel | name banner 2 | 620 | −40 | 100 (at frame 307) |
| 13 | 409 | Honey | name banner 6 | −280 | +40 | 100 (at frame 307) |
| 14 | 102 | BM | no banner | | | |

About 75 seconds, then the title logo for 204 frames.

**Eight pages of credits**, not ten: the scenes use i = 1 to 8. The two left over, i = 0 (rank 79) and
i = 9 (rank 89), belong to params 21 and 30, which no scene of this table asks for.

**These pages do not move**: n is 0 on all eight records. Their y differs from page to page only because each
block is centred by its height; it is not a climb. The credits that climb are the real ending's.

## The demo's zones, read out of the pattern list

The façade's resource record at `0x8C0E5BC8` says: TEX entry **16**, its descriptor array at `0x8C0E56C8`,
its pattern list at `0x8C0E5808`. Descriptors 3, 4 and 5 are three 512 × 512 VQ textures at `0x0A1000`,
`0x0B1800` and `0x0C2000` of that entry -- the three sheets these credits are painted on.

The eleven patterns those pages draw from, each a rectangle in its sheet:

| rank | sheet | x | y | w | h | what it holds |
|---|---|---|---|---|---|---|
| 79 | 3 | 0 | 0 | 272 | 64 | FightingVipers2 STAFF, the heading |
| 80 | 3 | 0 | 64 | 304 | 112 | Director, Game Coordinator |
| 81 | 3 | 0 | 184 | 304 | 168 | Chief Programmer, Chief Designer, Sound Director |
| 82 | 3 | 304 | 0 | 208 | 192 | Programmers -- the LEFT half of those six names |
| 83 | 3 | 304 | 216 | 144 | 168 | their RIGHT half, drawn beside it at (378, 161) |
| 84 | 4 | 0 | 336 | 360 | 168 | Motion Designers |
| 85 | 4 | 0 | 0 | 384 | 168 | Character Designers, Original Character Designer |
| 86 | 4 | 0 | 168 | 328 | 168 | Stage Designers, Visual Effect Designer |
| 87 | 5 | 0 | 368 | 328 | 144 | Special Thanks to |
| 88 | 5 | 0 | 0 | 360 | 312 | Publicity by, Assistant Companies, the two studios |
| 89 | 5 | 0 | 312 | 408 | 56 | Presented by Original Game, SEGA ENTERPRISES, LTD. |

THE PROGRAMMERS' NAMES ARE CUT IN TWO BY THE SHEET'S EDGE, and that is not damage: pattern 82 ends at
x = 512, the sheet's right edge, and pattern 83 holds the rest of the same six names. The page draws 82 at
its own place and 83 at (378, 161) -- 208 to the right, which is exactly 82's width, and 24 lower, which is
the height of the Programmers heading. Side by side they read as one block.

Cut out and looked at, every one of the eleven is a clean block of credits with nothing of its neighbours in
it, which is what says the rectangles are read right.

---

# Part 3 — this port

Here "ending" means the ARCADE's, modes 12 and 13 of the program this port runs. The port's own roll
(`fv2_roll.h`) was written from the first version of this file, so it follows **the demo**: its eight pages
plus the two unasked ones, its text without the Dreamcast team, and a column speed of the port's own because
"the Dreamcast scrolls nothing". It does. Part 1 is what a roll faithful to the disc would follow.

## Cutting the replays: not through MODE_SUB

Frédéric asked for the fight passages to go: "est il possible de supprimer proprement les phases de combat
du ending ?". Three of the ending's seven sub-states are the replay and nothing else — `ending_replay_init`,
`ending_replay_ctrl`, `ending_replay_next` — and this port already knows how to ask a sub-state to move on:
`Model3::fv2_cut_submode` writes `SUBMODE_REQUEST` and Sega's dispatcher copies it into `MODE_SUB` on the
next tick, which is the door training uses for the round's announcement.

**It is not that door.** Watched byte by byte through a whole roll (`VF3_RAM_WATCH=0x0058FD90:16`),
`0x0058FD99` — `MODE_SUB` — reads **11** from the first frame of mode 12 to the last of mode 13 and never
moves; only `MODE_MAIN` steps, 12 then 13. The ending's seven sub-states are kept in its own task's block,
not in the game's mode pair, so cutting them means finding that block first.

Nothing of the replays is seen meanwhile: the port owns the screen for the whole ending (`fv2_roll.h`), so
they run under a picture that is not drawn. What they still cost is time — the ending lasts about 110
seconds whatever is on it, which is why the roll's own speed is set to fill that length.

## Shut, the 2026-10-30, and why

Frédéric, after three runs: "c'est catastrophique après 3 relances, toujours pas de 60fps, revient à la
version qui fonctionnait bien, rend la ligne ending grisée et non selectionnable". The roll is therefore
closed on the player's road, and this is the record of what was and was not established.

**What the setting does now.** `cfg.ending_dc` is forced to false where the console's pictures are read
(`src/host/main.cpp`), `ending_dreamcast` is no longer read out of `settings.ini`, and the roll's 25
pictures are not loaded at all unless `VF3_ENDING_DC=1` is set: on the player's road the feature costs no
VRAM, no boot time and no frame. The ENDING line keeps its place on GAME ASSIGNMENTS, reads ARCADE, and is
given neither a `step` nor an `act` — the one way `fv2_options.h` is told a line is not to be picked
(`skipped()` passes the cursor over it, and the drawing gives it `MUTED`). The roll's code, its assets and
everything above in this file stay as they are. (Written before the correction of the 2026-12-22.)

**The measurement trap that cost three runs.** The pace line's `a frame` counts only what the loop's own
thread spends. With smooth motion the frame is run on the game's own thread, started by `job_start`, and
`job_start` passed `picture = true` unconditionally -- so the skip written into the frame loop was reached
only on the passes that start no half, which is almost never. Worse, the figure that was used to call it
fixed (0.28 ms a frame) was measured on the thread that was doing nothing. The port now prints the real
one, every pace line:

    on the game's own thread: 115 frames, 3.82 ms each

With `picture` carried through to that thread, the roll's frame measures **3.5 to 4.2 ms** against **5.3 to
6.8 ms** at the attract, in a hidden run at 2732x1536 -- well inside the 16.7 ms of a 60 Hz frame. The
arcade ending on the same build and the same machine measures 3.7 to 5.6 ms.

**So the cause of what Frédéric sees was never isolated.** Three things were never measured in his own
window, and whoever takes this up starts there:

* the roll's own drawing. A hidden run reports `a picture 0.35 ms`, but it draws through the CPU path; his
  window draws through the GPU renderer, where the roll lays a full-window fill, the ground, ten text
  quads and one 1024-tall illustration scaled to 1536 lines, 130 times a second.
* the VRAM the 25 preloaded pictures hold while the game's own textures are live.
* the pace line's own figures during the drop, on his machine, which were never read after the fix: every
  number above comes from a hidden run.
