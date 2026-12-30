#include "fv2_special_title.h"
#include "tilegen.h"
#include "../machine/model3.h"
#include "../host/png.h"
#include <algorithm>
#include <cmath>
#include <cstdio>

namespace video {

namespace {

// HOW THE ARCADE GAME'S TITLE IS MADE, read from the tile generator's RAM and registers in the middle of it
// (vf3run --ram-at 1255, the attract loop; the title is up from frame 1194):
//
//   register 0x20 = 0x0F00     the four layers above the 3D, all of 8-bit tiles
//   layer 0                    INSERT COIN(S), CREDIT(S), the SEGA logo and its copyright, and nothing else
//   layer 2                    the title picture, opaque from edge to edge
//   layers 1 and 3             on, and empty
//   the mask                   0xFFFF on every line: layer 0 over layer 1, layer 2 over layer 3
//   scrolls, colour offsets    0
//
// So the picture to replace is everything layer 0 doesn't cover, and layer 0 is asked pixel by pixel.
constexpr int S = 2;                       // (TileGen::aligned moves the picture 2 pixels up and left)
constexpr uint32_t ON = 0x80000000u;
constexpr int TITLE_DSP = 5;               // the sub-state that shows the title; 4, one frame, is still building it

// Its day: the 5th of June
constexpr int MONTH = 6, DAY = 5;

// The code
enum : uint32_t { UP = 1, DOWN = 2, LEFT = 4, RIGHT = 8, PUNCH = 16, KICK = 32, GUARD = 64, ESCAPE = 128 };
constexpr uint32_t CODE[] = { DOWN, UP, RIGHT, PUNCH, LEFT };
constexpr int CODE_N = int(sizeof CODE / sizeof CODE[0]);

} // namespace

bool fv2_special_day(std::time_t now)
{
	const std::tm *t = std::localtime(&now);
	return t && t->tm_mon + 1 == MONTH && t->tm_mday == DAY;
}

bool SpecialCode::feed(const m3::Controls &c)
{
	bool done = false;
	for (int p = 0; p < 2; p++) {
		const uint32_t held = (c.up[p] ? UP : 0) | (c.down[p] ? DOWN : 0) | (c.left[p] ? LEFT : 0) | (c.right[p] ? RIGHT : 0) |
		                      (c.punch[p] ? PUNCH : 0) | (c.kick[p] ? KICK : 0) | (c.guard[p] ? GUARD : 0) | (c.escape[p] ? ESCAPE : 0);
		const uint32_t pressed = held & ~was[p];
		was[p] = held;
		if (!pressed) continue;
		// (a wrong press may still be the first of another try)
		at[p] = pressed == CODE[at[p]] ? at[p] + 1 : pressed == CODE[0] ? 1 : 0;
		if (at[p] == CODE_N) { at[p] = 0; done = true; }
	}
	return done;
}

void fv2_special_title_load(const std::string &assets, SpecialTitle &art)
{
	if (art.have) return;
	const std::string path = assets + "/fv2/special_version.png";
	std::vector<uint32_t> src;
	int w = 0, h = 0;
	std::string why;
	if (!read_png(path.c_str(), src, w, h, why) || w < 1 || h < 1) {
		fprintf(stderr, "the 1998.06.05 title screen: %s not read (%s): Sega's own stays\n", path.c_str(), why.c_str());
		return;
	}
	// To the hardware's own picture, once, both filling the same 4:3 screen
	art.px.assign(size_t(W) * H, 0);
	for (int y = 0; y < H; y++) {
		const float fy = std::clamp((y + 0.5f) * h / H - 0.5f, 0.0f, float(h - 1));
		const int y0 = int(fy), y1 = std::min(y0 + 1, h - 1);
		const float ty = fy - y0;
		for (int x = 0; x < W; x++) {
			const float fx = std::clamp((x + 0.5f) * w / W - 0.5f, 0.0f, float(w - 1));
			const int x0 = int(fx), x1 = std::min(x0 + 1, w - 1);
			const float tx = fx - x0;
			const uint32_t p[4] = { src[size_t(y0) * w + x0], src[size_t(y0) * w + x1],
			                        src[size_t(y1) * w + x0], src[size_t(y1) * w + x1] };
			const float g[4] = { (1 - tx) * (1 - ty), tx * (1 - ty), (1 - tx) * ty, tx * ty };
			uint32_t out = 0xFF000000u;
			for (int sh = 0; sh < 24; sh += 8) {
				float c = 0;
				for (int i = 0; i < 4; i++) c += g[i] * float((p[i] >> sh) & 0xFF);
				out |= uint32_t(std::clamp(int(std::lround(c)), 0, 255)) << sh;
			}
			art.px[size_t(y) * W + x] = out;
		}
	}
	art.have = true;
	fprintf(stderr, "the 1998.06.05 title screen: read, %d x %d\n", w, h);
}

bool fv2_special_title(const m3::Model3 &board, std::vector<uint32_t> &above, const SpecialTitle &art)
{
	if (!art.have || art.px.size() < size_t(W) * H || above.size() < size_t(W) * H) return false;
	if (!board.is_fv2() || !board.fv2_on_title() || board.fv2_submode() != TITLE_DSP) return false;
	if (board.tile_ram.size() < 0x120000) return false;
	const uint32_t *vram = reinterpret_cast<const uint32_t *>(board.tile_ram.data());
	const uint32_t *pal = vram + 0x40000;
	const uint32_t *regs = board.tile_regs;
	// The layers as they were read above, or nothing: layer 2 on, layers 0 and 2 above the 3D, layer 0 of 8-bit tiles
	const uint32_t order = regs[0x20 / 4], a = regs[0x60 / 4], b = regs[0x68 / 4];
	if (!(b & ON) || (order & 0x500) != 0x500 || (order & 0x1000)) return false;
	// and the picture filling the screen, as the title does: not the frame it comes or goes on, if one is bare
	for (int y = 0; y < H; y += 16)
		for (int x = 0; x < W; x += 16)
			if (!(above[size_t(y) * W + x] >> 24)) return false;
	// The colour offsets of layer 2's pair, by which the game would fade its own (0 while the title stands)
	const uint32_t o = regs[0x44 / 4];
	const int off[3] = { int(int8_t(o)) * 2, int(int8_t(o >> 8)) * 2, int(int8_t(o >> 16)) * 2 };
	const bool faded = off[0] || off[1] || off[2];
	const uint32_t *names = vram + 0xF8000 / 4;
	const int sy = int((a >> 16) & 0x1FF);
	for (int y = 0; y < H; y++) {
		const int hy = std::min(y + S, H - 1);   // the hardware's line, and below its column
		const uint32_t mask = (vram[0xF7000 / 4 + hy] >> 16) & 0xFFFF;
		const int sx = (a & 0x8000) ? int((vram[0xF6000 / 4 + hy / 2] >> ((1 - (hy & 1)) * 16)) & 0xFFFF) : int(a & 0x3FF);
		const int py = (hy + sy) & 511;
		for (int x = 0; x < W; x++) {
			const int hx = std::min(x + S, W - 1);
			if ((a & ON) && ((mask >> (15 - hx / 32)) & 1)) {
				const int px = (hx + sx) & 511;
				const uint32_t two = names[(py / 8) * 32 + px / 16], e = (px & 8) ? (two & 0xFFFF) : (two >> 16);
				const int fx = px & 7, fy = py & 7;
				const uint32_t w = vram[((e & 0x3FFF) * 16 + fy * 2 + (fx >> 2)) & 0x3FFFF];
				const uint32_t v = pal[((e & 0x7F00) | ((w >> ((3 - (fx & 3)) * 8)) & 0xFF)) & 0x7FFF];
				if (!(v & 0x8000)) continue;   // a text's pixel: the game's own
			}
			uint32_t c = art.px[size_t(hy) * W + hx];
			if (faded) {
				uint32_t f = 0xFF000000u;
				for (int i = 0; i < 3; i++) f |= uint32_t(std::clamp(int((c >> (8 * i)) & 0xFF) + off[i], 0, 255)) << (8 * i);
				c = f;
			}
			above[size_t(y) * W + x] = c;
		}
	}
	return true;
}

} // namespace video
