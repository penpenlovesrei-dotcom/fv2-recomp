<!-- Put the Fighting Vipers 2 icon here once assets/icon/ carries it:
<p align="center"><img src="assets/icon/icon.png" alt="Fighting Vipers 2 Recomp" width="160"></p> -->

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
  <a href="#what-this-fork-adds">What this fork adds</a> ·
  <a href="#documents">Documents</a> ·
  <a href="https://github.com/penpenlovesrei-dotcom/fv2-recomp/issues">Report a bug</a>
</p>

<p align="center">
  <a href="docs/img/fv2-widescreen.jpg"><img src="docs/img/fv2-widescreen.jpg" alt="Fighting Vipers 2 Recomp: Bahn against Charlie on Stage 1, in widescreen at 4x" width="820"></a>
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
> still runs Virtua Fighter 3 — for that game, go upstream, which is where its releases and its support are.

## About

Fighting Vipers 2 Recomp runs the game's own program, for the board's PowerPC 603e, recompiled to native code from
your ROM each time it starts. The rest of the Model 3 Step 2.0 board is the port's own code: the board itself (memory
map, IRQs, the MPC106 bridge, the JTAG chain, the 315-5881 security chip, EEPROM, inputs), the tile generator and the
Real3D Pro-1000 with two renderers (on the CPU, and on the GPU with SDL_GPU); the sound board's 68000 and two SCSPs
run on MAME's code.

The game's program is a gzip in the CROM that its own boot stub unpacks to RAM — 897,285 bytes of gzip holding
2,701,982 bytes of program — so nothing was added to the boot path: the PowerPC unpacks it, and the recompiler builds
from the image. Every difference between Virtua Fighter 3's Step 1.0 board and this game's Step 2.0 one, and what was
measured to settle each, is in [docs/step2-fvipers2.md](docs/step2-fvipers2.md).

## Status

| Area | State |
| --- | --- |
| The PowerPC program, recompiled to native code | Working: 69,716 instructions recompiled, and the recompiled code identical to the interpreter on every frame of both scripts (2,231 frames of attract and menus, 4,201 through a match) |
| Board, tile generator, Real3D | Working: the board behind the picture matches the reference exactly over 6,432 frames |
| The pictures themselves | **Not compared with a reference.** What gets drawn is this port's own code and does not appear in the reference's state dump |
| Sound board (68000, two SCSPs) | Plays, and has **not** been compared with a reference for this game. The menu's music / effects split does nothing here: which voice is which is read out of Virtua Fighter 3's sound driver |
| Render scale up to 6x, antialiasing, widescreen and ultrawide, smooth motion | Working, in the attract and in a fight |
| Menu, keyboard and gamepads, two players, screen filters, portable mode, your own ROM folder | Working |
| Packages | **Windows only.** The Mac, Linux / Steam Deck and cross-built packages still name and ship Virtua Fighter 3 |
| Online play | Inherited from upstream and not measured for this game |

**This is an alpha.** Known rough edges: getting a credit in is awkward (this game's coin settings are not known, so
it is never put in FREE PLAY and only the cabinet's hardwired `5` and `6`, the test menu on `F2` or the Arcade play
style let you in); and the boot takes about 16 seconds of game time while the game's own stub unpacks the gzip, run
unseen. Please report anything that looks or plays differently from the arcade in
[Issues](https://github.com/penpenlovesrei-dotcom/fv2-recomp/issues), with the `log.txt` from the game's data folder.

## Play

| System | Download |
| --- | --- |
| Windows 10 or 11 (64-bit) | `FightingVipers2-windows.zip` |

1. Unzip it anywhere (not inside Program Files).
2. Run `FightingVipers2.exe`.
3. Choose your `fvipers2.zip` — or the `fv2.par` out of a *Yakuza* game — when it asks. A copy is kept, so you only
   do this once.

**Out of a Yakuza game.** Three of SEGA's own games carry Fighting Vipers 2 whole, as `fv2.par`: *Yakuza Kiwami 2*,
*Like a Dragon Gaiden: The Man Who Erased His Name* and *Like a Dragon: Pirate Yakuza in Hawaii* (the two *Like a
Dragon* games at `pre3/image/fv2.par`, with `pre3/image/SOUND/fv2.acb` and `fv2.awb` beside it). The archive is known
by the hashes of its ROM regions, not by the game it came out of, and one this build does not know is refused with a
reason. That copy is the game's **first release**, and it carries no sound ROMs at all: the sound is CRI's own bank,
which the port reads and plays in the sound board's place — the music, the effects and the voices. The two ways of
playing stand apart and nothing is borrowed between them: your `fvipers2` set alone, or the package alone.
[yakuza/README.md](yakuza/README.md).

**Your own ROM folder:** `--roms <folder>`, the environment variable `VF3_ROMS`, or `roms_folder = <folder>` in
`settings.ini` (the command line wins, then `VF3_ROMS`, then `settings.ini`). The game looks there first and only
reads it; `log.txt` names the folder it used.

**Portable mode:** a file named `portable.txt` beside the program, or in the folder above it, keeps everything in
that folder — settings, saves, screenshots, `log.txt` and the copy of your ROM — with nothing in `%APPDATA%`.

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
| <kbd>5</kbd> <kbd>6</kbd> | Coins (and the only way in outside the Arcade play style, see Status) |
| <kbd>Esc</kbd> | The menu (a pad: View, L3 + R3, or the touchpad's click) |
| <kbd>P</kbd> / <kbd>F3</kbd> | Pause / reset |
| <kbd>F5</kbd> / <kbd>F6</kbd> | Render scale / picture shape |
| <kbd>F11</kbd>, <kbd>F</kbd> or <kbd>Alt</kbd>+<kbd>Enter</kbd> | Fullscreen |
| <kbd>F9</kbd> | The frame rate and timings in the title bar |
| <kbd>F12</kbd> | A screenshot (in the Screenshots folder) |
| <kbd>Tab</kbd> (held) | As fast as it goes |
| <kbd>F2</kbd> / <kbd>9</kbd> | The arcade's test and service buttons |
| <kbd>F4</kbd> | Free camera |

Gamepads: d-pad or left stick, X guard, A punch, B kick, Y escape, and the combinations on the shoulders. Arcade
sticks the game doesn't know get a fighting stick's layout; Controls > Player 1 (or 2) > Set up buttons sets theirs
by pressing each in turn.

**Free camera** (<kbd>F4</kbd>, pad: View + R3): fly a camera around the fight. It starts at the game's camera, the
game goes on, only the picture changes and the HUD is hidden. Mouse or arrows to look, <kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>
to move, <kbd>E</kbd>/<kbd>Q</kbd> up and down, <kbd>R</kbd> back to the game's camera.

## What this fork adds

Everything here was measured on the game's own ROM, headless, and each line has a document behind it.

- **The hidden fighters, made selectable** — Sega left a second mode in the cursor handler that wraps at 14 instead
  of 10 and puts **Del Sol, Kuhn, BM and Dural** on the row with everyone else, gated behind something no player can
  reach. `--full-roster`: [docs/fv2-roster.md](docs/fv2-roster.md), with the names above them
  ([docs/fv2-select-names.md](docs/fv2-select-names.md)) and what actually separates the two Kuhns
  ([docs/fv2-two-kuhn.md](docs/fv2-two-kuhn.md)).
- **The console way** — a third play style beside PC and arcade: a console's own menu over the game, on free play,
  the way the Dreamcast version opened. `--console`: [docs/fv2-console.md](docs/fv2-console.md), read against the
  Dreamcast's own menus ([docs/fv2-dreamcast-menus.md](docs/fv2-dreamcast-menus.md)) and its ending, rebuilt from
  that version's own code ([docs/fv2-dreamcast-ending.md](docs/fv2-dreamcast-ending.md)).
- **Your own select-screen portraits** — the row of faces is two 256x256 textures in the VROM, and `--portraits
  <folder>` puts your PNGs there at start-up, with nothing written to your zip or to disk:
  [docs/fv2-portraits.md](docs/fv2-portraits.md).
- **A texture pack over the 3D** — images of any size, recognised by the content of the texture they stand in for, on
  both rasterisers. `--hd-3d`, `--hd-3d-pack`, `--hd-3d-dump`: [docs/fv2-hd-3d.md](docs/fv2-hd-3d.md).
- **The 2D replaced the same way** — the tile generator's menus, logos and HUD, as larger pictures or whole layers.
  `--tile-dump`, `--tile-scale`, `--tile-pack`: [docs/fv2-hd-2d.md](docs/fv2-hd-2d.md).
- **Honey's costume**, the one players have told each other about for twenty-odd years after thirty straight wins,
  found in Sega's own code — in her cloth handler and nobody else's: [docs/fv2-honey.md](docs/fv2-honey.md).
- **Kuhn's four colours** instead of two, the extra pair being the Dreamcast's blue and black, which took finding
  that his armour has no texture at all: [docs/fv2-colours.md](docs/fv2-colours.md).
- **A fighter's body is a list of part ids**, and another fighter can be given it — four bytes, and his pose does not
  move by a pixel: [docs/fv2-parts.md](docs/fv2-parts.md).

## Documents

The port's own record, step by step: [docs/step1-measure.md](docs/step1-measure.md),
[docs/step2-core.md](docs/step2-core.md), [docs/step3-recompiler.md](docs/step3-recompiler.md),
[docs/step4-game.md](docs/step4-game.md), and this game's own
[docs/step2-fvipers2.md](docs/step2-fvipers2.md). The match flow, screen by screen, is
[docs/fv2-match-flow.md](docs/fv2-match-flow.md); the game's states and its title screen,
[docs/fv2-states.md](docs/fv2-states.md); the sound program read in its own code,
[docs/fv2-sound-program.md](docs/fv2-sound-program.md). The sound as a whole lives in five places in the tree and
nine documents, with a single entry point that says where each thing is: [scsp/docs/sound.md](scsp/docs/sound.md).
How the work was organised and checked: [docs/HOW-IT-WAS-MADE.md](docs/HOW-IT-WAS-MADE.md).

## Run it yourself

Needs a C++20 compiler, zlib, SDL 3.4 and FreeType. On Windows, MSYS2 (`pacman -S mingw-w64-x86_64-sdl3`); `make`
must be handed a writable temp directory, which the `.cmd` scripts in the root do.

```
make                           # build/bin/vf3 (the game), vf3run and vf3lock (the tools)
build/bin/vf3 path/to/fvipers2.zip
```

- `play-fv2.cmd` opens the game; `play-fv2-roster.cmd`, `play-fv2-console.cmd`, `play-fv2-portraits.cmd`,
  `play-fv2-hd3d.cmd` and `play-fv2-hd2d.cmd` open it with each of the above.
- `build-tools.cmd` builds the tools, `verify-vf3.cmd` runs the whole regression in one go.
- `vf3run <zip> --script FILE [--shots DIR] [--wav FILE]`: the game headless with an input script, writing the CPU's
  state after every frame, screenshots and the sound. This is what every measurement above was made with.
- `vf3lock <zip> --script FILE`: the interpreter and the recompiled code side by side, compared after every frame.

## Credits

**Virtua Fighter 3 Recomp** by [Mr Finster](https://github.com/mr-finster/vf3-recomp) — the engine, the recompiler,
the Model 3 and Real3D work and the host this fork is built on, MIT. Built on MAME's work: the 68000 core (Olivier
Galibert), the SCSP and its DSP (ElSemi, R. Belmont) and the Model 3 sound board's design (R. Belmont, Ville Linde),
all BSD-3-Clause (`third_party/mame/README.md` lists the files). Supermodel (Bart Trzynadlowski, Ian Curtis, Nik
Henson and others) was read as documentation of the Model 3 and its Real3D, and was the reference everything was
checked against; none of its code is in this one. Also SLJIT (Zoltan Herczeg, BSD-2-Clause), RmlUi (MIT), SDL 3
(zlib), FreeType, zlib, and the Barlow Condensed font (SIL Open Font License).

Made with the help of AI coding tools, and every build checked: the recompiled program runs side by side with the
interpreter, and the port's own state is compared with the reference's.

Fighting Vipers 2 and Virtua Fighter 3 are SEGA's. This project is not affiliated with or endorsed by SEGA.

## Licence

MIT for this project's own code: see [LICENSE](LICENSE). Code from MAME keeps its BSD-3-Clause licence and notices;
the rest of `third_party/` keeps its own (`third_party/README.md`), and the Barlow Condensed font the SIL Open Font
License. The app icon (`assets/icon/`) is by Mr Finster under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
