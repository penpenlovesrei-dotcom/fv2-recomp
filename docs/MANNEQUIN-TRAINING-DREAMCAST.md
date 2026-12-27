# The training dummy: the Dreamcast's CPU RANK, brought over

The training mode exists (`src/host/fv2_versus.h`, TRAINING): a two-player versus with four things on top --
the arena, the clock, the two lives, the announcement. Its dummy used to be player 2's pad with nobody on
it. This adds the console's own choice of dummy, read out of both programs, and nothing else: the four
mechanisms are untouched.

## 1. The arcade's test menu: `<CPU0>` and `<CPU1>`

The two pages (`foo.bin`, records `0x0011D274` and `0x0011D294`, page type `0x1000`) list the CPU work's
fields, offsets into the CPU task:

| offset | field | offset | field |
|---|---|---|---|
| `+0x54` | cpu_flag (bit names at `0x0007A524`) | `+0x5C` | cpu_mode (names at `0x0007A5A4`) |
| `+0x60` | csw_flag | `+0x76` | dont_act |
| `+0x94` | cpu_rank | `+0x95` | *debug_rank (0..30) |
| `+0x96` / `+0x97` | *waza_chk_flag / no | `+0xA8..+0xAF` | attack, nage, guard, yoke, kaeshi, cancel, gacha, ukemi rates |
| `+0x7E..+0x82` | attack / nage / guard waits | `+0xA0..+0xA7` | *D... rates (signed) |

cpu_mode's sixteen names are behaviours (NO_ACT_MODE, FURIMUKI, FORWARD, BACKWARD, RISE, ATTACK, DASH_NAGE,
NAGE, CANCEL, GUARD, YOKE, UKEMI, NAGEKAESHI, GACHA, REVISE, GA_KAESHI). So the pages hold **behaviour**
levers, not only a difficulty. But they are a debugger's view: nothing in a player's hands writes them.

The tasks are found through the table at `0x00075100`: `[0x75108]` player 1 (`0x00700000`), `[0x7510C]`
player 2 (`0x00700100`), `[0x75110]` CPU0 (`0x00700200`), `[0x75114]` CPU1 (`0x00700300`). Measured in a
one-player fight and in a versus: CPU1's word is 1 (alive), its rank 2, its `+0x84..+0x9F` the row of
`0x00082F88` for rank 2.

## 2. The Dreamcast's training: what it offers

TRAINING is the title menu's fifth line (handler `0x8C02CD82`, case 4; the labels are the motifs 10..18 of
the resource `0x8C0E5BC8`, TEX 16: ARCADE, V.S., RANDOM, SURVIVAL, TRAINING, OPTIONS, INTERNET). Case 4
writes the trainee's side into `0x8C1E6359`, sets the versus bit `0x8000` of `[0x8C1E62E8]`, and
`0x8C2129E4 = 0`, `0x8C2129E8 = 1`, `0x8C2129EC = 0`. **The console's training is a versus too.**

Its pause menu is nine lines, drawn by the table `0x8C1189D4` and answered by the table `0x8C1189B0`
(labels: resource `0x8C0E7850`, TEX 57, motifs `0xE3..0xFA`). The three values are edited in
`0x8C3547D8/E0/DC` (`0x8C053B44..0x8C053BEA`) and applied only by SET UP, which copies them into
`0x8C2129E4/EC/E8`:

| line | handler | what it does |
|---|---|---|
| CANCEL | `0x8C053926` | back to the fight, nothing applied |
| SELECT | `0x8C053998` | back to the character select |
| CPU RANK | `0x8C053B44` | G, F, E, D, C, B, A, SuperA, Master (Master only when `0x8C15E78C` is set) |
| ARMOR RECOVERY | `0x8C053B92` | NO, PLY, CPU, ALL |
| DEAD | `0x8C053BD4` | OFF, ON |
| SET UP | `0x8C053C0C` | applies the three, gives the armour back, resumes |
| COMMAND | `0x8C053DA4` (`rts`) | the move list, drawn from the console's own data |
| CONTROLLER | `0x8C053DA8` | the button page (TYPE A, TYPE B, CUSTOM, VIBRATION, INITIALIZE) |
| MENU | `0x8C053DD4` | back to the console's main menu |

The whole of TEX 57 was read (302 motifs): there is no STAND, CROUCH, GUARD, JUMP or RECORD anywhere in it.
The dummy's behaviour on the console is CPU RANK and nothing else.

## 3. The rule: a flag the fight logic tests, not input injection

**The pad bit.** Bit 1 (value 2) of a player's task word says a pad drives him. The arcade's CPU tasks skip
their whole frame while it is set:

```
00062420  lis r9,7 ; lwz r9,0x510C(r9)    player 2's task
00062428  lwz r0,0(r9)
0006242C  andi. r9,r0,2
00062430  bne 0x00062458                  CPU1 does nothing this frame
```

(CPU0: the same at `0x000623B8` against `[0x75108]`.) The game clears it itself at `0x0000DC38`: VS FINISH
off, the loser of a versus is handed to the CPU. The Dreamcast clears it in `0x8C046076`: the trainee keeps
his, the dummy loses his when `0x8C2129E4` is not 0 (`0x8C0460B2` / `0x8C046156`).

**The rank.** The CPU task's start (`0x0006221C`) writes `+0x94` from the arcade's table (`0x000622DC`) and
copies row `rank x 16` of `0x00082F88` into `+0x84..+0x9F`. The Dreamcast's same routine (`0x8C0224EE`)
replaces the value, in a training, with its table `0x8C0CD1FF[0x8C2129E4]` = 0xFF, 0, 2, 6, 10, 16, 24, 28,
30, written at `0x8C022554` into `+0x94` of the CPU work. The AI reads `+0x94` live at `0x00062D38`,
`0x00062DB8`, `0x00062E04`, `0x000634E4`, `0x00063D4C`, `0x00063DE4`, `0x0006416C`. The mid-match re-ranking
(`0x0006252C`, which also honours debug_rank at `0x0006264C`) is gated on PLAYERS being 1 or 2
(`0x0006254C`): in a versus nothing of the game's writes the rank back.

**Proof by measure** (vf3run, a two-player versus, both pads idle from the fight on): untouched, both
fighters stand and neither life moves; with only `0x700100`'s pad bit cleared (`0x2A -> 0x28`), player 2
attacks and knocks player 1 down.

## 4. ARMOR RECOVERY and DEAD, read

**ARMOR RECOVERY.** SET UP (`0x8C053CD0`) takes the trainee's record for PLY, the dummy's for CPU, both for
ALL, and calls `0x8C011B48` on each. That routine is the arcade's `0x00067BE4` instruction for instruction,
on the same record layout (armor_flag at +0xF44 on both: the arcade reads it there at `0x00057A1C`):

```
00067C40..48   stw 0 -> +0xF44, +0xF38, +0xF3C      armor_flag and the two damage counters
00067C54..5C   stb 0 -> +0xEFA, +0x19CA, +0x19C9
00067C60..64   word 0 &= ~2
00067CB0       +0xF40, +0xF42 (the two limits), +0xA0, +0xF34, +0xF2C, +0xF30, +0xF44
00068248       24 pieces of 0x70 bytes from +0xF48
```

Measured on a fight where player 1 stands: +0xF38 and +0xF3C climb with each hit (25, 81, 133, 157) under
the limits +0xF40 = 300 and +0xF42 = 400.

**DEAD.** In the damage routine (`0x8C03B576..0x8C03B59A`), when a training runs: the trainee's K.O. is always
skipped; the dummy's is skipped when DEAD is OFF. SET UP with DEAD OFF also fills the dummy's life
(`0x8C053C7A`: +100 copied to +98). The console starts at DEAD ON (`0x8C2129E8 = 1` at the title).

## 5. What the port does

The training pause page (Start in a round) is the console's, in its order and its words. Two departures from
the console, both asked by the player who tested it: **CPU RANK and DEAD act as soon as they are changed**
(the console waits for SET UP), and **closing the page with Start or Escape applies** what was set; only
CANCEL drops it. Under CPU RANK, ARMOR RECOVERY and DEAD a line says what the value shown does, and follows
it as it changes.

- **CANCEL**: back to the fight, CPU RANK and DEAD put back as they were when the page opened.
- **SELECT**: the road CHANGE YOUR VIPER already takes, which keeps the training.
- **CPU RANK**: each frame of a round being fought, player 2's pad bit cleared and CPU1's `+0x94` and row held
  at the console's rank (the CPU task writes its own rank when a round starts). G leaves the pad bit alone.
- **ARMOR RECOVERY**: when the page applies, the armour put back as the game's own reset left it: every byte
  that reset writes (+0xA0..+0xA3, +0xEFA, +0xF2C..+0x19DB, word 0 bit 1) is copied at the round's first
  fought frame and written back (`Model3::fv2_armor_take`, `fv2_armor_put`).
- **DEAD**: OFF keeps the dummy's life held, as this mode always did: the floor, and the fill after the
  delay; applying the page fills it. ON leaves the dummy's life alone altogether -- no floor, no fill: it
  only goes down, and he can be knocked out (the damage he takes is still counted). The trainee's life stays
  held either way. OFF is the default here, unlike the console, because the hold is one of the four measured
  mechanisms.
- **SET UP**: applies the three and resumes.
- **CONTROLLER**: the port's own controls page.
- **MENU**: leaves the training (the former EXIT).

Each lever is read before it is written and given back: the pad bit and the rank when the round is no
longer being fought, when the training ends, when CPU RANK goes back to G, and in an online match. The log
says each step.

**A bug found on the way:** the port first took bit 0 of player 2's task word for "alive". It is not: the
word is `0x2A` in a fight (bit 0 clear) and `0` with nobody in. Taken for absent, the dummy was never handed
to the CPU and CPU RANK did nothing. The test is now the word being non-zero.

**Measured:**

- the pad bit, in a scripted versus: untouched, both fighters stand; with only player 2's pad bit cleared,
  player 2 attacks and knocks player 1 down;
- CPU RANK A in the windowless program (`VF3_TEST_TRAINING=1500:6:0`): the log says the dummy handed to the
  CPU at rank 24, and on the pictures he attacks and floors player 1;
- DEAD ON with the dummy standing (`VF3_TEST_TRAINING=1500:0:1`): over thirty seconds of hits his bar only
  goes down;
- the page by hand, by the player: the three choices take.

**Not yet seen on screen:** armour given back after it broke (the scripted fight ends before any piece
falls).

`VF3_TEST_TRAINING=F:R:D` (main.cpp's test list): at game frame F, the TRAINING row chosen and CPU RANK R
(0..8), DEAD D applied, without a hand on the page.

## 6. What stays open

- **COMMAND**: the move list is the console's own data, not carried by this port.
- **CONTROLLER**: the console's page (TYPE A, TYPE B, CUSTOM) is replaced by the port's own.
- **Master's unlock** (`0x8C15E78C`): offered here unconditionally.
- **After a dummy K.O. with DEAD ON**: the round ends and the versus goes on to the next, as the game does;
  what the console does after it was not followed.
- **cpu_mode / dont_act** as fixed behaviours: the console offers none, so none is ported.
