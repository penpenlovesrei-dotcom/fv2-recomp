#include "fv2_custom_cell.h"
#include "tilegen.h"
#include "../machine/model3.h"
#include <algorithm>
#include <cmath>

namespace video {

namespace {

constexpr uint32_t CURSORS = 0x00279668, PLAYERS = 0x0058FDAA;   // a byte a player; bit 0 player 1 is choosing, bit 1 player 2
constexpr uint32_t ROW = 0x000B16B8;                             // who is at each cursor, a byte each (Model3::fv2_select_row)
constexpr int CELL = 14, CELLS = 2, CUSTOM_ID = 12;

// The row as the game draws it: 7.1 from an eye that sees 45 degrees across, so 84.3 pixels a unit; a cell is 0.5 x 0.7
// of its dark blue, the face in it 0.45 x 0.65, the bars 0.45 x 0.075 at 0.363 above and below its middle.
constexpr float UNIT = 84.3f, MIDDLE_X = 248, MIDDLE_Y = 187;   // (the row's middle is at y 327, the names' strip from 224 on)
constexpr float APART = 45;                                     // from one cell's middle to the next's
constexpr uint32_t BLUE = 0xFF280800, BARS[2] = { 0xFF00FFFF, 0xFFFFFF00 };   // 0xAABBGGRR: yellow for player 1, cyan for player 2

struct Box { int x0, y0, x1, y1; };
Box box(float middle, float w, float h, float dy, int scale)
{
	auto at = [scale](float v) { return int(std::lround(v * scale)); };
	return { at(middle - w * UNIT / 2), at(MIDDLE_Y + (dy - h / 2) * UNIT), at(middle + w * UNIT / 2), at(MIDDLE_Y + (dy + h / 2) * UNIT) };
}

// Under what is there: the tiles stay in front, as they are for the game's own row
uint32_t under(uint32_t front, uint32_t back)
{
	const uint32_t a = front >> 24;
	if (a == 255) return front;
	uint32_t out = 0xFF000000u;
	for (int k = 0; k < 24; k += 8) out |= (((front >> k & 0xFF) * a + (back >> k & 0xFF) * (255 - a)) / 255) << k;
	return out;
}

template <class Colour> void fill(std::vector<uint32_t> &above, int scale, const Box &b, Colour colour)
{
	for (int y = std::max(b.y0, 0); y < std::min(b.y1, H * scale); y++)
		for (int x = std::max(b.x0, 0); x < std::min(b.x1, W * scale); x++) {
			uint32_t &d = above[size_t(y) * W * scale + x];
			d = under(d, colour(x - b.x0, y - b.y0));
		}
}

// One cell, its middle at x, in the light when a player's cursor is on it
void draw_cell(const m3::Model3 &board, std::vector<uint32_t> &above, int scale, const m3::Model3::FighterPack::Face &face, int cell, float x)
{
	bool on[2];
	for (int p = 0; p < 2; p++) on[p] = (board.ram[PLAYERS ^ 3] >> p & 1) && board.ram[(CURSORS + p) ^ 3] == cell;
	const bool lit = on[0] || on[1];

	// (what is nearer first: each goes under what is there)
	if (lit) {
		const uint32_t top = BARS[on[0] ? 0 : 1], bottom = BARS[on[1] ? 1 : 0];
		fill(above, scale, box(x, 0.45f, 0.075f, -0.363f, scale), [&](int, int) { return top; });
		fill(above, scale, box(x, 0.45f, 0.075f, 0.363f, scale), [&](int, int) { return bottom; });
	}
	const Box b = box(x, 0.45f, 0.65f, 0, scale);
	const int w = b.x1 - b.x0, h = b.y1 - b.y0;
	fill(above, scale, b, [&](int px, int y) -> uint32_t {
		// the mean of the picture's pixels that fall in this one, over the cell's blue
		const int x0 = px * face.w / w, x1 = std::max(x0 + 1, (px + 1) * face.w / w);
		const int y0 = y * face.h / h, y1 = std::max(y0 + 1, (y + 1) * face.h / h);
		uint32_t sum[3] = { 0, 0, 0 }, n = uint32_t((x1 - x0) * (y1 - y0));
		for (int v = y0; v < y1; v++)
			for (int u = x0; u < x1; u++) {
				const uint32_t c = under(face.px[size_t(v) * face.w + u], BLUE);
				for (int k = 0; k < 3; k++) sum[k] += c >> (8 * k) & 0xFF;
			}
		uint32_t out = 0xFF000000u;
		for (int k = 0; k < 3; k++) out |= (lit ? sum[k] / n : sum[k] * 45 / (n * 100)) << (8 * k);
		return out;
	});
	fill(above, scale, box(x, 0.5f, 0.7f, 0, scale), [](int, int) { return BLUE; });
}

} // namespace

bool fv2_custom_cell(const m3::Model3 &board, std::vector<uint32_t> &above, int scale)
{
	if (scale < 1 || (!board.fv2_custom_on() && !board.fv2_added_on()) || board.fv2_task_state() != 5) return false;
	if (above.size() < size_t(W) * H * scale * scale || board.ram.size() <= PLAYERS + 3) return false;
	// Who is at the cursors past the row, as the game itself has it, and has a face
	struct { const m3::Model3::FighterPack::Face *face; int cell; } shown[CELLS];
	int n = 0;
	for (int cell = CELL; cell < CELL + CELLS; cell++) {
		const int id = board.ram[(ROW + uint32_t(cell)) ^ 3];
		const m3::Model3::FighterPack::Face *face = id == CUSTOM_ID && board.fv2_custom_on() ? &board.fighter_body.face :
		                                            id == int(board.fighter_added.id) && board.fv2_added_on() ? &board.fighter_added.face : nullptr;
		if (face && !face->px.empty()) shown[n++] = { face, cell };
	}
	for (int k = 0; k < n; k++)
		draw_cell(board, above, scale, *shown[k].face, shown[k].cell, MIDDLE_X + (float(k) - float(n - 1) / 2) * APART);
	return n > 0;
}

} // namespace video
