<p align="center"><img src="assets/icon/icon.png" alt="Fighting Vipers 2 Recomp" width="160"></p>

<h1 align="center">Fighting Vipers 2 Recomp</h1>

<p align="center"><b>Fighting Vipers 2 (SEGA, arcade, Model 3 Step 2.0, 1998) as a native PC game: the game's own
PowerPC program, recompiled to native code, with render scales up to 6x, widescreen and ultrawide, smooth motion up
to 120 pictures a second and the 3D on the GPU.</b></p>

<p align="center">
  <a href="https://github.com/penpenlovesrei-dotcom/fv2-recomp/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/penpenlovesrei-dotcom/fv2-recomp?label=release"></a>
  <a href="LICENSE"><img alt="Licence: MIT" src="https://img.shields.io/badge/licence-MIT-blue"></a>
  <img alt="Platforms" src="https://img.shields.io/badge/platform-Windows-informational">
</p>

<p align="center">
  <a href="https://github.com/penpenlovesrei-dotcom/fv2-recomp/releases/latest">Download</a> ·
  <a href="https://youtu.be/AcMwLNCbQ5U">Video</a> ·
  <a href="#status">Status</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#what-this-branch-adds">What this branch adds</a> ·
  <a href="#documents">Documents</a> ·
  <a href="https://github.com/penpenlovesrei-dotcom/fv2-recomp/issues">Report a bug</a>
</p>

<p align="center">
  <a href="https://youtu.be/AcMwLNCbQ5U"><img src="https://img.youtube.com/vi/AcMwLNCbQ5U/hqdefault.jpg" alt="Watch it in motion on YouTube" width="560"></a>
  <br><sub>Fighting Vipers 2 Recomp in motion (click to watch on YouTube)</sub>
</p>

> [!IMPORTANT]
> No game files are included: no ROMs and nothing made from them. You need your own dump of the game, as MAME's
> `fvipers2` set (`fvipers2.zip`, Japan Revision A) or as the `fv2.par` archive SEGA's own *Yakuza* games carry.
> It is read on your computer, and the game's program is recompiled there each time it starts. An unofficial fan
> project, not made, approved or supported by SEGA, and not affiliated with it.

> [!NOTE]
> This is a fork of **[Virtua Fighter 3 Recomp](https://github.com/mr-finster/vf3-recomp)** by Mr Finster, which is
> where the engine, the recompiler and the Model 3 work come from. This repository's own subject is **Fighting
> Vipers 2**: the Step 2.0 board, that game's own ROM, and everything the fork has added around it. The same binary
> still runs Virtua Fighter 3 (`--game vf3`) -- for that game, go upstream, which is where its releases and its
> support are.

This branch, `fv2-yakuza-stable36`, is the fork's stable line: the latest package, `fv2-stable-3.5`, is tagged on it,
and what came after (the Dreamcast's training stage and ending, Pepsiman and Kumachan, the enhanced shadows, the
title screen of 1998.06.05, Benchmark, the texture dumps and packs) is in its source only for now, until the next
package.

## About

Fighting Vipers 2 Recomp runs the game's own program, for the board's PowerPC 603e, recompiled to native code from
your ROM each time it starts. The rest of the Model 3 Step 2.0 board is the port's own code: the board itself (memory
map, IRQs, the MPC106 bridge, the JTAG chain, the 315-5881 security chip, EEPROM, inputs), the tile generator and the
Real3D Pro-1000 with two renderers (on the CPU, and on the GPU with SDL_GPU); the sound board's 68000 and two SCSPs
run on MAME's code.

The game's program is a gzip in the CROM that its own boot stub unpacks to RAM, so nothing was added to the boot path:
the PowerPC unpacks it, and the recompiler builds from the image. Every difference between Virtua Fighter 3's Step 1.0
board and this game's Step 2.0 one, and what was measured to settle each, is in
[docs/step2-fvipers2.md](docs/step2-fvipers2.md).

## Status

| Area | State |
| --- | --- |
| The PowerPC program, recompiled to native code | Working: checked against the interpreter frame for frame |
| Board, tile generator, Real3D (CPU and GPU renderers) | Working |
| The pictures themselves | **Not compared with a reference**: what gets drawn is this port's own code |
| Sound board (68000, two SCSPs) | Plays, and has **not** been compared with a reference for this game |
| Render scale up to 6x, antialiasing, widescreen and ultrawide, smooth motion | Working, in the attract and in a fight |
| Menu, keyboard and gamepads, two players, screen filters, portable mode, your own ROM folder | Working |
| Packages | **Windows only** |
| Online play | Not for this game in this build: the menu says so, and sends you to Virtua Fighter 3 for it |

Please report anything that looks or plays differently from the arcade in
[Issues](https://github.com/penpenlovesrei-dotcom/fv2-recomp/issues), with the `log.txt` from the game's data folder.

## Play

| System | Download |
| --- | --- |
| Windows 10 or 11 (64-bit) | `FightingVipers2-windows.zip` |

1. Unzip it anywhere (not inside Program Files).
2. Run `FightingVipers2.exe`.
3. Choose your `fvipers2.zip` -- or the `fv2.par` out of a *Yakuza* game -- when it asks. A copy is kept, so you
   only do this once.

**Out of a Yakuza game.** Three of SEGA's own games carry Fighting Vipers 2 whole, as `fv2.par`: *Yakuza Kiwami 2*,
*Like a Dragon Gaiden: The Man Who Erased His Name* and *Like a Dragon: Pirate Yakuza in Hawaii* (the two *Like a
Dragon* games at `pre3/image/fv2.par`, with `pre3/image/SOUND/fv2.acb` and `fv2.awb` beside it). The archive is known
by the hashes of its ROM regions, not by the game it came out of, and one this build does not know is refused with a
reason. That copy is the game's **first release**, and it carries no sound ROMs at all: the sound is CRI's own bank,
which the port reads and plays in the sound board's place -- the music, the effects and the voices. The two ways of
playing stand apart and nothing is borrowed between them: your `fvipers2` set alone, or the package alone. The menu
is the same page either way. [yakuza/README.md](yakuza/README.md).

**Your own ROM folder:** `--roms <folder>`, the environment variable `VF3_ROMS`, or `roms_folder = <folder>` in
`settings.ini` (the command line wins, then `VF3_ROMS`, then `settings.ini`). The game looks there first and only
reads it; `log.txt` names the folder it used.

**Portable mode:** a file named `portable.txt` beside the program, or in the folder above it, keeps everything in
that folder -- settings, saves, screenshots, `log.txt` and the copy of your ROM -- with nothing in `%APPDATA%`.

> [!NOTE]
> The Windows build isn't signed. If SmartScreen warns, choose More info > Run anyway.

## Controls

Change them in the menu (<kbd>Esc</kbd>, or View / Select on a pad).

| Key | Does |
| --- | --- |
| <kbd>↑</kbd> <kbd>↓</kbd> <kbd>←</kbd> <kbd>→</kbd> | Player 1: move |
| <kbd>Z</kbd> <kbd>X</kbd> <kbd>C</kbd> <kbd>V</kbd> | Player 1: guard, punch, kick, escape |
| <kbd>1</kbd> | Player 1: start |
| <kbd>I</kbd> <kbd>J</kbd> <kbd>K</kbd> <kbd>L</kbd> | Player 2: move |
| <kbd>B</kbd> <kbd>N</kbd> <kbd>M</kbd> <kbd>,</kbd> | Player 2: guard, punch, kick, escape |
| <kbd>2</kbd> | Player 2: start |
| <kbd>5</kbd> <kbd>6</kbd> | Coins (Arcade play style: the PC one is always free play) |
| <kbd>Esc</kbd> | The menu (a pad: View, L3 + R3, or the touchpad's click) |
| <kbd>P</kbd> / <kbd>F3</kbd> | Pause / reset |
| <kbd>F5</kbd> / <kbd>F6</kbd> | Render scale / picture shape |
| <kbd>F11</kbd>, <kbd>F</kbd> or <kbd>Alt</kbd>+<kbd>Enter</kbd> | Fullscreen |
| <kbd>F9</kbd> | The frame rate and timings in the title bar |
| <kbd>F12</kbd> | A screenshot of the picture (in the Screenshots folder) |
| <kbd>Tab</kbd> (held) | As fast as it goes |
| <kbd>F2</kbd> / <kbd>9</kbd> | The arcade's test and service buttons (in its test menu, Down and Start do too) |
| <kbd>F4</kbd> | Free camera (see below) |

Gamepads: d-pad or left stick, X guard, A punch, B kick, Y escape, LT guard + punch, RB punch + kick, LB guard + kick,
RT all three, Start. The menu: View (tapped), L3 + R3, or the touchpad's click (View + Start too). View + LB: render
scale; View + RB: picture shape. For Arcade play on a pad, set a Coin button in Controls.

Arcade sticks the game doesn't know (DirectInput sticks such as HORI's Virtua Stick High Grade or the Astro City
Mini) get a fighting stick's layout; Controls > Player 1 (or 2) > Set up buttons sets theirs by pressing each in turn. A
`gamecontrollerdb.txt` (SDL's mappings) in the data folder or beside the program is read too.

### Free camera

Fly a camera around the fight: <kbd>F4</kbd>, on a pad View (Back / Select) + R3, or Display > Free camera. It starts
at the game's camera; the game goes on (or stays paused with <kbd>P</kbd> while you fly), only the picture changes, and
the HUD is hidden. Not while playing online yourself (watching a match, yes). Off at each start. The sky is the stage's own
backdrop wherever you look (the game's map of it: on most stages it comes round four times a turn, as it does for the
game's own camera), with the game's plain colour above and below it.

| Keyboard and mouse | Pad | Does |
| --- | --- | --- |
| Mouse, or the arrows | Right stick | Look |
| <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> | Left stick | Move, strafe |
| <kbd>E</kbd> / <kbd>Space</kbd>, <kbd>Q</kbd> / <kbd>Ctrl</kbd> | RT, LT | Up, down |
| <kbd>Shift</kbd> (x4), <kbd>Alt</kbd> (x0.25) | L3 held (x4) | Faster, slower while held |
| Mouse wheel | LB, RB | Base speed down, up |
| <kbd>R</kbd> | Y | Back to the game's camera |
| <kbd>F4</kbd> | View + R3 | Leave |

## What this branch adds

All of it on Fighting Vipers 2 only; Virtua Fighter 3 plays as upstream has it.

- **Modes on the menu's main page.** *Training*, a mode the board has not got: the round's clock stopped, both lives
  coming back a moment after the last hit, no K.O., one pad picking both fighters and a column reading back what was
  pressed and the damage it did. Its pause page is the Dreamcast's: CPU RANK hands the dummy to the game's own CPU,
  with ARMOR RECOVERY and DEAD ([docs/MANNEQUIN-TRAINING-DREAMCAST.md](docs/MANNEQUIN-TRAINING-DREAMCAST.md)).
  *Versus*, the board's own two-player game, with its page for the round's length, the number of rounds and the
  hidden fighters.
- **The Dreamcast's training stage**, read out of the Dreamcast program and drawn in the fights, its music, its walls
  that break, and its even rounds where only the cylinder lies down: [docs/DECOR-TRAINING-DREAMCAST.md](docs/DECOR-TRAINING-DREAMCAST.md).
  Its geometry is the Dreamcast disc's, so nothing of it is in this repository: the game reads it from a folder you
  make from your own disc, named by `VF3_SCENE`. Without it, Training is in Marble Arena.
- **The hidden fighters** (Game > Hidden fighters): Del Sol, Kuhn and B.M. on the select screen, the cursor's row
  opened from ten faces to thirteen.
- **The Dreamcast's ending** (Game > Ending: ARCADE or DREAMCAST): seventy seconds of the disc's credits and
  illustrations at the end of an arcade ladder, then the game's own name entry or GAME OVER. It needs the disc's
  pictures in `assets/menu-console/ending-dreamcast`, which are not in this repository; without them, the arcade's
  ending plays.
- **Pepsiman** (`--custom-fighter`, or Versus > CUSTOM FIGHTER), from your `fvipers2` set (Revision A) and off unless
  asked for: the second Kuhn, which nothing in the game reaches, given a body and moves read from two files you make,
  his moves from your own Saturn *Fighting Vipers* disc: [docs/fv2-custom-fighter.md](docs/fv2-custom-fighter.md).
- **Kumachan** (`--kumachan`, or Versus > KUMACHAN), the bear of the first game, likewise, on the id this game names
  KUMA and never uses, with or without Pepsiman: [docs/fv2-kumachan.md](docs/fv2-kumachan.md).
- **Enhanced shadows** (Display > Quality > Enhanced shadows, off unless asked for): the fighters' real shapes cast
  along the stage's own light, in place of the flat pieces the board lays on the floor, and on the fighters
  themselves; the floor's texture stays readable in them. On the GPU's 3D only (checked on Vulkan; built for
  Direct3D 12 but not checked there yet; off on Macs). Off, the picture is the one from before to the pixel:
  [docs/fv2-ombres.md](docs/fv2-ombres.md).
- **The title screen of 1998.06.05**, the red one the Dreamcast disc carries and never draws, "SPECIAL VERSION":
  over the arcade's title on the 5th of June, or after Down, Up, Right, Punch, Left on the title screen (again:
  Sega's back). It needs the picture in `assets/fv2/special_version.png`, made from your own disc and not in this
  repository: [docs/fv2-special-version.md](docs/fv2-special-version.md).
- **Benchmark** (Display > Benchmark, off unless asked for): a panel at the right of the picture, under the energy
  bars: the pictures a second, and the game's own share of the CPU, the GPU and the memory, in place of Show FPS.
- **Texture dumps and packs**, from the command line only, off unless asked for: `--hd-3d-dump` and `--tile-dump`
  write out the game's 3D textures and 2D tiles as it draws them; `--hd-3d` / `--hd-3d-pack` and `--tile-scale` /
  `--tile-pack` draw a pack of your own over them ([docs/fv2-hd-3d.md](docs/fv2-hd-3d.md),
  [docs/fv2-hd-2d.md](docs/fv2-hd-2d.md)). What they write is the game's own pictures: keep it to yourself.

## Documents

The port's own record, step by step: [docs/step1-measure.md](docs/step1-measure.md),
[docs/step2-core.md](docs/step2-core.md), [docs/step3-recompiler.md](docs/step3-recompiler.md),
[docs/step4-game.md](docs/step4-game.md), and this game's own [docs/step2-fvipers2.md](docs/step2-fvipers2.md).
The *Yakuza* archive: [yakuza/README.md](yakuza/README.md), [yakuza/docs/par_format.md](yakuza/docs/par_format.md),
[yakuza/docs/yakuza_set.md](yakuza/docs/yakuza_set.md). Online play as upstream has it:
[docs/netplay.md](docs/netplay.md). How the work was organised and checked:
[docs/HOW-IT-WAS-MADE.md](docs/HOW-IT-WAS-MADE.md).

## Run it yourself

Needs a C++20 compiler, zlib, SDL 3.4 and FreeType. On Windows, MSYS2 (`pacman -S mingw-w64-x86_64-sdl3`); `make`
must be handed a writable temp directory.

```
make build/bin/fv2 build/bin/vf3run    # the game and the headless tool (MSYS2 on Windows: add OS=Windows_NT)
build/bin/fv2 path/to/fvipers2.zip --game fvipers2
```

- `jouer-fv2.cmd` opens the game; `play-fv2-custom.cmd` and `play-fv2-kumachan.cmd` open it with Pepsiman or
  Kumachan; `play-fv2-shadows.cmd` with the enhanced shadows on.
- `construire.cmd` builds the headless tools (`vf3run`, `vf3lock`); `lancer-fv2.cmd` runs the game on the
  interpreter, headless, and reports its state; `verifier-vf3.cmd` checks that Virtua Fighter 3 still plays as
  upstream's.
- `vf3run <zip> --script FILE [--shots DIR] [--wav FILE]`: the game headless with an input script, writing the CPU's
  state after every frame, screenshots and the sound. This is what the measurements were made with.
- `vf3lock <zip> --script FILE`: the interpreter and the recompiled code side by side, compared after every frame.

## Credits

**Virtua Fighter 3 Recomp** by [Mr Finster](https://github.com/mr-finster/vf3-recomp) -- the engine, the recompiler,
the Model 3 and Real3D work and the host this fork is built on, MIT. Built on MAME's work: the 68000 core (Olivier
Galibert), the SCSP and its DSP (ElSemi, R. Belmont) and the Model 3 sound board's design (R. Belmont, Ville Linde),
all BSD-3-Clause (`third_party/mame/README.md` lists the files). Supermodel (Bart Trzynadlowski, Ian Curtis, Nik
Henson and others) was read as documentation of the Model 3 and its Real3D, and was the reference everything was
checked against; none of its code is in this one. Also SLJIT (Zoltan Herczeg, BSD-2-Clause), RmlUi (MIT), SDL 3
(zlib), FreeType, zlib, and the Barlow Condensed font (SIL Open Font License). The *Yakuza* archive's sound is
decoded with vgmstream's code (`yakuza/third_party`, its own licence).

Made with the help of AI coding tools, and every build checked: the recompiled program runs side by side with the
interpreter, and the port's own state is compared with the reference's.

Fighting Vipers 2 and Virtua Fighter 3 are SEGA's. This project is not affiliated with or endorsed by SEGA.

## Licence

MIT for this project's own code: see [LICENSE](LICENSE). Code from MAME keeps its BSD-3-Clause licence and notices;
the rest of `third_party/` keeps its own (`third_party/README.md`), the *Yakuza* reader's `yakuza/LICENSE` and
`yakuza/third_party` theirs, and the Barlow Condensed font the SIL Open Font License. The app icon (`assets/icon/`)
is the game's own logo, SEGA's.
