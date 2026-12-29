// Fighting Vipers 2's added fighter: one more, on an id the game never uses (docs/fv2-kumachan.md).
//
// The game has room for sixteen fighters, and the last, 15, is a name and nothing else: KUMA, with Bahn's moves and no
// way to choose him. What makes a whole fighter of him comes from one file beside settings.ini, which the player makes
// (tools/fv2/mk_kumachan.py) and which this port hasn't got: where he goes in the board's memories, every place empty
// in the game's own, and each word of the game's that has to change for it to find him -- with what must be there first.
//
// So there is nothing about him here but his file's rules. Some of those words are instructions: the caller makes the
// native code again after them, as it does for the select row (main.cpp, hold_roster).
#include "model3.h"
#include <algorithm>
#include <cstdio>
#include <cstring>

namespace m3 {

namespace {

inline uint32_t &word(std::vector<uint8_t> &v, size_t at) { return *reinterpret_cast<uint32_t *>(&v[at]); }

constexpr uint32_t CROM_AT = 0xFF800000;         // the fixed CROM
constexpr uint32_t RECORDS = 0x0007F9CC;         // the sixteen fighters' records, by id
constexpr uint32_t LOADED_CHARAS = 0x002748B8;   // whose textures each player's are, two bytes: 255 for nobody's
constexpr uint32_t FIGHTERS = 0x0007511C, CHARA_IN_FIGHTER = 0xB8;   // the two fighters' own places; who he is, a byte
constexpr uint32_t CULLING = 1, POLYGONS = 2;    // (a block's memory; 0 the processor's: RAM and CROM)

} // namespace

// The file, big-endian: "FV2ADD01"; his id; {where, what is there} once the game has loaded what he stands on; how many
// blocks, how many changes; the blocks, {which memory, where, words, the words}; the changes, {where, what is there,
// what goes there}; his face and the ending's last picture, each its width, its height and a word a pixel (0 by 0 for
// none); and the CRC of all of it before. "FV2ADD02" has his sounds before the CRC: how many, their rate, and each
// {bytes, the bytes up to a word}, signed 8-bit.
bool Model3::load_added_fighter(const std::string &path, std::string &why)
{
	fighter_added = {};
	std::vector<uint8_t> d;
	FILE *f = fopen(path.c_str(), "rb");
	if (!f) { why = "none"; return false; }
	std::vector<uint8_t> part(65536);
	for (size_t n; (n = fread(part.data(), 1, part.size(), f)) > 0 && d.size() < (32u << 20);) d.insert(d.end(), part.begin(), part.begin() + long(n));
	fclose(f);
	size_t p = 8;
	const bool sounds = d.size() >= 8 && !memcmp(d.data(), "FV2ADD02", 8);
	bool good = d.size() >= 48 && d.size() % 4 == 0 && (sounds || !memcmp(d.data(), "FV2ADD01", 8));
	auto be = [&]() -> uint32_t {
		if (p + 4 > d.size()) { good = false; return 0; }
		p += 4;
		return uint32_t(d[p - 4]) << 24 | uint32_t(d[p - 3]) << 16 | uint32_t(d[p - 2]) << 8 | d[p - 1];
	};
	AddedFighter r;
	if (good) {
		uint32_t crc = 0xFFFFFFFF, table[256];
		for (uint32_t i = 0; i < 256; i++) {
			table[i] = i;
			for (int k = 0; k < 8; k++) table[i] = table[i] >> 1 ^ (table[i] & 1 ? 0xEDB88320 : 0);
		}
		for (size_t i = 0; i < d.size() - 4; i++) crc = crc >> 8 ^ table[(crc ^ d[i]) & 0xFF];
		p = d.size() - 4;
		r.crc = be();
		good = r.crc == ~crc;
		p = 8;
	}
	if (!good) { why = "it isn't a whole file of this kind"; return false; }
	auto inside = [&](uint32_t space, uint32_t at, uint64_t words) {
		if (space == CULLING) return at + words <= cull_lo.size();
		if (space == POLYGONS) return at + words <= poly_ram.size();
		return space == 0 && at % 4 == 0 && (at >= CROM_AT ? at - CROM_AT + words * 4 <= crom.size() : at + words * 4 <= ram.size());
	};
	r.id = be();
	r.ready_at = be();
	r.ready = be();
	const uint32_t blocks = be(), changes = be();
	good = good && r.id < 16 && inside(0, r.ready_at, 1) && r.ready_at < CROM_AT;
	for (uint32_t i = 0; good && i < blocks; i++) {
		AddedFighter::Block b;
		b.space = be();
		b.at = be();
		const uint32_t n = be();
		if (!good || n > d.size() / 4 || !inside(b.space, b.at, n)) { good = false; break; }
		b.words.reserve(n);
		for (uint32_t k = 0; good && k < n; k++) b.words.push_back(be());
		r.blocks.push_back(std::move(b));
	}
	for (uint32_t i = 0; good && i < changes; i++) {
		const uint32_t at = be(), from = be(), to = be();
		if (!inside(0, at, 1)) { good = false; break; }
		if (at == RECORDS + r.id * 4) { r.record = at; r.sega_record = from; r.own_record = to; }
		r.changes.push_back({ at, from, to });
	}
	for (FighterPack::Face *face : { &r.face, &r.ending }) {
		const uint32_t w = be(), h = be(), most = face == &r.face ? 1024 : 2048;
		if (!good || w > most || h > most || d.size() - p < size_t(w) * h * 4 + 4) { good = false; break; }
		face->w = int(w);
		face->h = int(h);
		face->px.reserve(size_t(w) * h);
		for (uint32_t i = 0; i < w * h; i++) face->px.push_back(be());
	}
	if (good && sounds) {
		const uint32_t n = be();
		r.rate = be();
		good = good && n <= 256 && r.rate >= 4000 && r.rate <= 48000;
		for (uint32_t i = 0; good && i < n; i++) {
			const uint32_t size = be();
			if (!good || size > d.size() - p) { good = false; break; }
			r.samples.emplace_back(d.begin() + long(p), d.begin() + long(p + size));
			p += (size + 3) & ~3u;
		}
	}
	if (!good || p + 4 != d.size() || r.record == 0) { why = "what it holds doesn't stand"; return false; }
	fighter_added = std::move(r);
	return true;
}

bool Model3::fv2_added_on() const
{
	const AddedFighter &a = fighter_added;
	return set == "fvipers2" && a.record != 0 && *reinterpret_cast<const uint32_t *>(&ram[a.record]) == a.own_record;
}

int Model3::fv2_added_fighter(bool on)
{
	if (set != "fvipers2") return -1;
	AddedFighter &a = fighter_added;
	if (a.record == 0 || a.refused || word(ram, a.ready_at) != a.ready) return 0;   // (no file; or the boot isn't there yet)
	// His record in the CROM is this file's doing, or that of an earlier one, which a save state can bring back: the
	// places are his then, whatever is in them.
	const uint32_t record = word(ram, a.record);
	const bool his = record != a.sega_record && record >= CROM_AT;
	if (!on) {
		if (!his) return 0;
		// (as long as one of the two fighters is him, he stays: the moves he is in are his)
		for (uint32_t k = 0; k < 2; k++) {
			const uint32_t fighter = word(ram, FIGHTERS + k * 4);
			if (fighter != 0 && fighter < ram.size() - CHARA_IN_FIGHTER - 1 && ram[(fighter + CHARA_IN_FIGHTER) ^ 3] == a.id) on = true;
		}
	}

	auto at = [this](uint32_t space, uint32_t where, uint32_t i) -> uint32_t & {
		if (space == CULLING) return cull_lo[where + i];
		if (space == POLYGONS) return poly_ram[where + i];
		return where >= CROM_AT ? word(crom, where - CROM_AT + i * 4) : word(ram, where + i * 4);
	};
	bool wrote = false;
	auto put = [&](uint32_t space, uint32_t where, uint32_t i, uint32_t w) {
		uint32_t &is = at(space, where, i);
		if (is == w) return;
		is = w;
		wrote = true;
		if (space == CULLING) touch(1, size_t(where + i) * 4);   // (a save state copies the pages written)
		else if (space == POLYGONS) touch(3, size_t(where + i) * 4);
		else if (where < CROM_AT) cpu.ram_written(where + i * 4);
	};

	if (on) {
		// Every place looked at before any is written: all of it goes in, or none
		bool in = true;
		for (const FighterPack::Change &c : a.changes) {
			const uint32_t is = at(0, c.at, 0);
			if (is == c.to) continue;
			in = false;
			if (is == c.from || his) continue;
			a.refused = true;
			fprintf(stderr, "the added fighter: %08X holds %08X, not %08X: left out\n", c.at, is, c.from);
			return -2;
		}
		for (const AddedFighter::Block &b : a.blocks) {
			bool ours = true, empty = true;
			// (once in, a look at the beginning is enough for the CROM: nothing but this writes there)
			const size_t looked = a.in_rom && b.space == 0 && b.at >= CROM_AT ? std::min<size_t>(b.words.size(), 64) : b.words.size();
			for (uint32_t i = 0; i < looked && (ours || empty); i++) {
				const uint32_t is = at(b.space, b.at, i);
				if (is != b.words[i]) ours = false;
				if (is != 0) empty = false;
			}
			if (ours) continue;
			in = false;
			if (empty || his) continue;
			a.refused = true;
			fprintf(stderr, "the added fighter: the place at %08X (memory %u) isn't empty: left out\n", b.at, b.space);
			return -2;
		}
		if (in) return 0;
		for (const AddedFighter::Block &b : a.blocks)
			for (uint32_t i = 0; i < b.words.size(); i++) put(b.space, b.at, i, b.words[i]);
		a.in_rom = true;
	}
	// (off, the blocks stay: nothing leads to them any more)
	for (const FighterPack::Change &c : a.changes) put(0, c.at, 0, on ? c.to : c.from);
	put(0, LOADED_CHARAS, 0, word(ram, LOADED_CHARAS) | 0xFFFF0000);   // (his textures aren't the ones loaded for his id)
	return wrote;
}

// The CROM as it was read, or with him in it again: online play compares what both players' boards hold
void Model3::fv2_added_rom(bool on)
{
	const AddedFighter &a = fighter_added;
	if (!a.in_rom) return;
	const bool changed = fv2_added_on();   // (turned off, only the blocks are still there)
	for (const AddedFighter::Block &b : a.blocks)
		if (b.space == 0 && b.at >= CROM_AT)
			for (uint32_t i = 0; i < b.words.size(); i++) word(crom, b.at - CROM_AT + i * 4) = on ? b.words[i] : 0;
	for (const FighterPack::Change &c : a.changes)
		if (c.at >= CROM_AT) word(crom, c.at - CROM_AT) = on && changed ? c.to : c.from;
}

} // namespace m3
