// Fighting Vipers 2's custom fighter: id 12 made a fighter of its own (docs/fv2-custom-fighter.md).
//
// Sega left two Kuhns in the game, ids 12 and 13. Nothing but the hidden fourteenth cell of the select row reaches
// id 12, and it has its own record, part lists and command script already; what it shares with Kuhn is its bones,
// its move list, the places it can be hit and its colours. Here those four get copies of their own, so that they can
// be changed later without Kuhn changing, and every part of its body is replaced: none of Kuhn's is drawn any more.
//
// All of it is DATA, in RAM, in the CROM as it is held here and in the graphics board's memories: no instruction is
// touched here (the select row is fv2_select_row's), so the native code stays good. The copies are taken from the
// running game, so nothing of Sega's is in this file.
//
// What he is comes from two files beside settings.ini, and nothing of them is in the port: his body and its textures
// (tools/fv2/mk_custom_body.py), without which there is no custom fighter; and his moves, his commands and his noises,
// which the player makes from his own Fighting Vipers disc (tools/fv2/mk_saturn_pack.py). Without that one he moves
// as Kuhn does. That his body reflects is the renderer's work (r3d_scene.cpp, reflected).
#include "model3.h"
#include <algorithm>
#include <cstdio>
#include <cstring>

namespace m3 {

namespace {

inline uint32_t &word(std::vector<uint8_t> &v, size_t at) { return *reinterpret_cast<uint32_t *>(&v[at]); }

constexpr uint32_t N_SLOTS = 24, HEAD = 3, FIST_R = 7, FIST_L = 11, OPEN = 0x100, SHADOW = 0x200;   // (OPEN: the open hand of that side)

// ---- what the game has, measured on the Japan Revision A set ----
constexpr uint32_t RECORDS = 0x0007F9CC;      // the sixteen fighters' records, by id
constexpr uint32_t RECORD = 0x0007F7EC;       // id 12's
constexpr uint32_t DIRECTORY = 0x003003CC;    // where each part is in the culling RAM: 10,000 words, 5,298 used
constexpr uint32_t LAST_PART = 0x14B1, LAST_PART_AT = 0x0007978E;   // (the last one in: the directory is loaded)
// Id 12's four part lists -- all its armour, the upper half off, the lower, both -- and how far on Kuhn's own are,
// which hold the same numbers: 69 words each, 24 for the body, 21 for what bends between its parts, 24 for the shadow.
constexpr uint32_t LISTS[4] = { 0x0007E10C, 0x0007E334, 0x0007E220, 0x0007E448 };
constexpr uint32_t KUHN_LISTS = 0x450, SHADOWS = 45, LIST_WORDS = 69;
constexpr uint32_t LOADED_CHARAS = 0x002748B8;   // whose textures each player's are, two bytes: 255 for nobody's

// ---- what this adds, in places the game leaves empty ----
constexpr uint32_t PART = 0x14B2;             // the first part number free
constexpr uint32_t NODES_AT = 0x00080000;     // culling RAM, in words (the game's nodes end at 0x79797)
constexpr uint32_t POLYGONS_AT = 0x00060000;  // polygon RAM, in words (the game's end at 0x58FC6)

// What id 12 shares with Kuhn: where it is, how much, and where the copy goes -- the directory's own tail, zero from
// part 0x14B2 on.
struct Shared { uint32_t from, to, words; };
constexpr Shared SHARED[] = {
	{ 0x000AF06C, 0x00306000, 960 },          // the 64 bones, 15 words each
	{ 0x000E9EEC, 0x00306F00, 61 },           // the 121 moves, a halfword each
	{ 0x00081B68, 0x00307000, 160 },          // the 32 places a blow can hit, 5 words each
	{ 0x0007FACC, 0x00307280, 4 },            // the colours of the two costumes
};
constexpr uint32_t HEADS_AT = 0x00307300;     // the head for each face it pulls: sixteen halfwords
constexpr uint32_t HANDS_R_AT = 0x00307320, HANDS_L_AT = 0x00307330;   // each hand's eight shapes, halfwords
constexpr uint32_t NO_ARMOUR_AT = 0x00307340; // 24 words of nothing: the pieces that fly off, and this body has none
constexpr uint32_t RAM_END = 0x0030A00C;      // the directory's end (his commands, from the file: 0x003073A0 on)
constexpr uint32_t CROM_AT = 0xFF800000;      // the fixed CROM

// The pointers that make the game use them, all of them id 12's alone
struct Pointer { uint32_t at, from, to; };
constexpr Pointer POINTERS[] = {
	{ RECORD + 0x3C, 0x000AF06C, 0x00306000 },
	{ RECORD + 0x40, 0x000E9EEC, 0x00306F00 },
	{ RECORD + 0x44, 0x00081B68, 0x00307000 },
	{ RECORD + 0x74, 0x0007FACC, 0x00307280 },
	{ 0x000828F0, 0x00082910, HEADS_AT },     // the head, with the upper armour and without
	{ 0x000828F4, 0x0008291A, HEADS_AT },
	{ 0x00082490, 0x000824A0, HANDS_R_AT },   // the hands, likewise
	{ 0x00082494, 0x000824B0, HANDS_L_AT },
	{ 0x00082498, 0x000824C0, HANDS_R_AT },
	{ 0x0008249C, 0x000824D0, HANDS_L_AT },
	{ 0x000862D4, 0x00086704, NO_ARMOUR_AT }, // the armour's pieces, by fighter
};

// A block of ours, before it is written: in already, room for it (all zero), or somebody else's
enum class Room { ours, empty, taken };
template <class At, class Want> Room room(uint32_t n, At at, Want want)
{
	bool ours = true, empty = true;
	for (uint32_t i = 0; i < n && (ours || empty); i++) {
		const uint32_t w = at(i);
		if (w != want(i)) ours = false;
		if (w != 0) empty = false;
	}
	return ours ? Room::ours : empty ? Room::empty : Room::taken;
}

} // namespace

int Model3::fv2_custom_fighter(bool on)
{
	if (set != "fvipers2") return -1;
	if (fighter_body.parts.empty()) return 0;
	if (!on) {   // (his moves and textures first: they stand on the copies the body made)
		const int moves = fighter_pack_put(fighter_pack, false), textures = fighter_pack_put(fighter_body, false), body = fv2_custom_body(false);
		return body < 0 ? body : moves > 0 || textures > 0 || body > 0;
	}
	const int body = fv2_custom_body(true);
	if (body < 0 || word(ram, RECORD + 0x40) != SHARED[1].to) return body;   // (not in yet)
	const int textures = fighter_pack_put(fighter_body, true);
	if (textures < 0 || fighter_body.refused) {
		fv2_custom_body(false);
		return -2;
	}
	return fighter_pack_put(fighter_pack, true) > 0 || textures > 0 || body > 0;
}

bool Model3::fv2_custom_on() const
{
	return set == "fvipers2" && !fighter_body.parts.empty() && ram.size() >= RAM_END &&
	       *reinterpret_cast<const uint32_t *>(&ram[RECORD + 0x40]) == SHARED[1].to;
}

// ---- the ending's last picture ----
//
// (his, or the added fighter's: fv2_added_fighter.cpp)
// The game's ending finishes with two pages of the staff, 128 frames each: steps 5 and 6. At the end of the second his
// picture comes in, and that page is held under it. What counts the frames held is a word the ending has no more use
// for by then (how long a match's textures took), so that it is in the board's memory, as the rest of the ending is.
namespace {
constexpr uint32_t MAIN_MODE = 0x0058FD98, ENDING_STEP = 0x0058FDB4, WHO_PLAYS = 0x0058145A;   // bytes
constexpr uint32_t FIGHTERS = 0x0007511C, CHARA_IN_FIGHTER = 0xB8;       // the two fighters' own places; who he is, a byte
constexpr uint32_t PAGE_BEGAN = 0x00580DA0, HELD = 0x00580DA8, FRAMES_NOW = 0x005819F8;
constexpr uint32_t PAGE_FRAMES = 120, HOLD_FRAMES = 240;                 // (the page is over past 127)
constexpr uint8_t ENDING_DSP = 13, HIS_ID = 12;
}

const Model3::FighterPack::Face *Model3::fv2_own_ending(int id) const
{
	const FighterPack::Face *f = id == HIS_ID && fv2_custom_on() ? &fighter_body.ending :
	                             id == int(fighter_added.id) && fv2_added_on() ? &fighter_added.ending : nullptr;
	return f && !f->px.empty() ? f : nullptr;
}

const Model3::FighterPack::Face *Model3::fv2_ending_shown() const
{
	if (!fv2_custom_on() && !fv2_added_on()) return nullptr;
	const uint32_t fighter = *reinterpret_cast<const uint32_t *>(&ram[FIGHTERS + (ram[WHO_PLAYS ^ 3] == 2 ? 4 : 0)]);
	if (fighter == 0 || fighter >= ram.size() - CHARA_IN_FIGHTER - 1) return nullptr;
	return fv2_own_ending(ram[(fighter + CHARA_IN_FIGHTER) ^ 3]);
}

static int his_ending_step(const Model3 &m)   // 5 or 6 on those pages, if the one who won has a picture; 0 otherwise
{
	auto byte = [&m](uint32_t at) { return m.ram[at ^ 3]; };
	if (byte(MAIN_MODE) != ENDING_DSP) return 0;
	const int step = byte(ENDING_STEP);
	return (step == 5 || step == 6) && m.fv2_ending_shown() ? step : 0;
}

int Model3::fv2_custom_ending() const
{
	if (his_ending_step(*this) != 6) return 0;
	return int(std::min(*reinterpret_cast<const uint32_t *>(&ram[HELD]), 16u) * 255 / 16);
}

void Model3::fv2_custom_ending_hold()
{
	const int step = his_ending_step(*this);
	if (step == 5) word(ram, HELD) = 0;
	if (step != 6 || word(ram, HELD) >= HOLD_FRAMES || word(ram, FRAMES_NOW) - word(ram, PAGE_BEGAN) < PAGE_FRAMES) return;
	word(ram, HELD)++;
	word(ram, PAGE_BEGAN) = word(ram, FRAMES_NOW) - PAGE_FRAMES;
}

std::pair<uint32_t, uint32_t> Model3::custom_body_polygons() const
{
	const std::vector<uint32_t> &words = fighter_body.polygons;
	if (words.empty() || poly_ram.size() < POLYGONS_AT + words.size() || poly_ram[POLYGONS_AT] != words[0]) return { 0, 0 };
	return { POLYGONS_AT, POLYGONS_AT + uint32_t(words.size()) };
}

// The files, big-endian. The body's begins with "FV2BODY3", how many parts and words of polygons, {the slot it hangs from
// (the open hands: OPEN more; what casts the shadow: SHADOW more), its first word, its radius twice as the culling node
// has it} and the words. The moves' begins with "FV2CUST1". Then, in both: how many blocks, changes and samples, the samples' rate; {where, words, the
// words} for places the game leaves empty; {where, what is there, what goes there}; {bytes, the bytes}. Then in the
// body's: how many copies, {from, to, words, their sum}, what the blocks have of the game's own; and two
// pictures, his face and the ending's last (0 by 0 for none), each its width, its height and a word a pixel. And the CRC of all of it before.
bool Model3::load_fighter_pack(const std::string &path, FighterPack &into, std::string &why)
{
	const bool with_body = &into == &fighter_body;
	into = {};
	std::vector<uint8_t> d;
	FILE *f = fopen(path.c_str(), "rb");
	if (!f) { why = "none"; return false; }
	uint8_t part[65536];
	for (size_t n; (n = fread(part, 1, sizeof part, f)) > 0 && d.size() < (32u << 20);) d.insert(d.end(), part, part + n);
	fclose(f);
	size_t p = 8;
	bool good = d.size() >= 28 && !memcmp(d.data(), with_body ? "FV2BODY3" : "FV2CUST1", 8);
	auto be = [&]() -> uint32_t {
		if (p + 4 > d.size()) { good = false; return 0; }
		p += 4;
		return uint32_t(d[p - 4]) << 24 | uint32_t(d[p - 3]) << 16 | uint32_t(d[p - 2]) << 8 | d[p - 1];
	};
	if (good) {
		uint32_t crc = 0xFFFFFFFF, table[256];
		for (uint32_t i = 0; i < 256; i++) {
			table[i] = i;
			for (int k = 0; k < 8; k++) table[i] = table[i] >> 1 ^ (table[i] & 1 ? 0xEDB88320 : 0);
		}
		for (size_t i = 0; i < d.size() - 4; i++) crc = crc >> 8 ^ table[(crc ^ d[i]) & 0xFF];
		p = d.size() - 4;
		good = be() == ~crc;
		p = 8;
	}
	if (!good) { why = "it isn't a whole file of this kind"; return false; }
	FighterPack r;
	r.crc = uint32_t(d[d.size() - 4]) << 24 | uint32_t(d[d.size() - 3]) << 16 | uint32_t(d[d.size() - 2]) << 8 | d[d.size() - 1];
	auto inside = [&](uint32_t at, uint64_t bytes) {
		const uint64_t end = at + bytes;
		return at % 4 == 0 && (at >= CROM_AT ? end - CROM_AT <= crom.size() : end <= ram.size());
	};
	if (with_body) {
		const uint32_t parts = be(), words = be();
		good = good && parts >= N_SLOTS / 2 && parts <= 3 * N_SLOTS && words > 0 && words <= d.size() / 4;
		static constexpr uint32_t NAMED[5] = { HEAD, FIST_R, FIST_L, OPEN | FIST_R, OPEN | FIST_L };   // (the tables' own parts)
		uint32_t seen = 0;
		for (uint32_t i = 0; good && i < parts; i++) {
			const uint32_t slot = be(), first = be(), radius = be();
			if ((slot & 0xFF) >= N_SLOTS || slot >= 2 * SHADOW || first >= words) good = false;
			r.parts.push_back({ slot, first, radius });
			for (uint32_t k = 0; k < 5; k++)
				if (slot == NAMED[k]) seen |= 1u << k;
		}
		if (seen != 31) good = false;
		for (uint32_t i = 0; good && i < words; i++) r.polygons.push_back(be());
	}
	const uint32_t blocks = be(), changes = be(), samples = be();
	r.rate = be();
	good = good && (samples == 0 || (r.rate >= 4000 && r.rate <= 48000));
	for (uint32_t i = 0; good && i < blocks; i++) {
		FighterPack::Block b;
		b.at = be();
		const uint32_t n = be();
		if (!good || n > d.size() / 4 || !inside(b.at, uint64_t(n) * 4)) { good = false; break; }
		for (uint32_t k = 0; good && k < n; k++) b.words.push_back(be());
		r.blocks.push_back(std::move(b));
	}
	for (uint32_t i = 0; good && i < changes; i++) {
		const uint32_t at = be(), from = be(), to = be();
		if (!inside(at, 4)) good = false;
		r.changes.push_back({ at, from, to });
	}
	for (uint32_t i = 0; good && i < samples; i++) {
		const uint32_t n = be();
		if (!good || n > d.size() - p) { good = false; break; }
		r.samples.emplace_back(d.begin() + long(p), d.begin() + long(p + n));
		p += n;
	}
	if (with_body) {
		const uint32_t copies = be();
		for (uint32_t i = 0; good && i < copies; i++) {
			const uint32_t from = be(), to = be(), n = be(), sum = be();
			bool in_block = false;
			for (const FighterPack::Block &b : r.blocks)
				in_block = in_block || (to >= b.at && (to - b.at) % 4 == 0 && uint64_t(to - b.at) + uint64_t(n) * 4 <= b.words.size() * 4);
			if (!in_block || from >= CROM_AT || !inside(from, uint64_t(n) * 4)) good = false;
			r.copies.push_back({ from, to, n, sum });
		}
		for (FighterPack::Face *f : { &r.face, &r.ending }) {
			const uint32_t w = be(), h = be(), most = f == &r.face ? 1024 : 2048;
			if (!good || w > most || h > most || (f == &r.face && w * h == 0) || d.size() - p < size_t(w) * h * 4 + 4) { good = false; break; }
			f->w = int(w);
			f->h = int(h);
			f->px.reserve(size_t(w) * h);
			for (uint32_t i = 0; i < w * h; i++) f->px.push_back(be());
		}
	}
	if (!good || p + 4 != d.size() || r.changes.empty()) { why = "what it holds doesn't stand"; return false; }
	into = std::move(r);
	return true;
}

// 1 if it wrote just now, 0 if there was nothing to do, -2 if a place isn't as the file says (and then nothing is written)
int Model3::fighter_pack_put(FighterPack &pack, bool on)
{
	if (pack.changes.empty() || pack.refused) return 0;
	const char *what = pack.parts.empty() ? "moves" : "textures";
	auto at = [this](uint32_t a) -> uint32_t & { return a >= CROM_AT ? word(crom, a - CROM_AT) : word(ram, a); };
	auto put = [&](uint32_t a, uint32_t w) {
		if (at(a) == w) return;
		at(a) = w;
		if (a < CROM_AT) cpu.ram_written(a);
	};
	bool in = true, out = true;
	for (const FighterPack::Change &c : pack.changes) {
		const uint32_t w = at(c.at);
		if (w != c.to) in = false;
		if (w != c.from) out = false;
		if (w != c.to && w != c.from) {
			if (!on) continue;
			pack.refused = true;
			fprintf(stderr, "the custom fighter's %s: %08X holds %08X, not %08X: left out\n", what, c.at, w, c.from);
			return -2;
		}
	}
	if (on ? in : out) return 0;
	if (on && !pack.copied) {   // (once, and only if it is what the file was made for)
		for (const FighterPack::Copy &c : pack.copies) {
			uint32_t sum = 0;
			for (uint32_t i = 0; i < c.words; i++) sum += at(c.from + i * 4);
			if (sum != c.sum) {
				pack.refused = true;
				fprintf(stderr, "the custom fighter's names: what is at %08X isn't what they go with: left out\n", c.from);
				return -2;
			}
		}
		for (const FighterPack::Copy &c : pack.copies)
			for (FighterPack::Block &b : pack.blocks)
				if (c.to >= b.at && c.to - b.at < b.words.size() * 4)
					for (uint32_t i = 0; i < c.words; i++) b.words[(c.to - b.at) / 4 + i] |= at(c.from + i * 4);
		pack.copied = true;
	}
	if (on)
		for (const FighterPack::Block &b : pack.blocks) {
			if (room(uint32_t(b.words.size()), [&](uint32_t i) { return at(b.at + i * 4); }, [&](uint32_t i) { return b.words[i]; }) == Room::taken) {
				pack.refused = true;
				fprintf(stderr, "the custom fighter's %s: the place at %08X isn't empty: left out\n", what, b.at);
				return -2;
			}
		}
	if (on)
		for (const FighterPack::Block &b : pack.blocks)
			for (uint32_t i = 0; i < b.words.size(); i++) put(b.at + i * 4, b.words[i]);
	// (off, the blocks stay: a fighter on screen may still be in one of these moves, and nothing leads to them after)
	for (const FighterPack::Change &c : pack.changes)
		if (on || at(c.at) == c.to) put(c.at, on ? c.to : c.from);
	if (on) pack.in_rom = true;
	if (!pack.parts.empty()) put(LOADED_CHARAS, at(LOADED_CHARAS) | 0xFFFF0000);   // (his textures aren't the ones loaded for his id)
	return 1;
}

// The CROM as it was read, or with the files in it again: online play compares what both players' boards hold
void Model3::fighter_pack_rom(bool on)
{
	for (const FighterPack *pack : { &fighter_body, &fighter_pack }) {
		if (!pack->in_rom) continue;
		for (const FighterPack::Block &b : pack->blocks)
			if (b.at >= CROM_AT)
				for (uint32_t i = 0; i < b.words.size(); i++) word(crom, b.at - CROM_AT + i * 4) = on ? b.words[i] : 0;
		for (const FighterPack::Change &c : pack->changes)
			if (c.at >= CROM_AT) word(crom, c.at - CROM_AT) = on ? c.to : c.from;
	}
}

int Model3::fv2_custom_body(bool on)
{
	const std::vector<uint32_t> &polygons = fighter_body.polygons;
	const uint32_t n_polygons = uint32_t(polygons.size()), n_parts = uint32_t(fighter_body.parts.size());
	if (ram.size() < RAM_END || cull_lo.size() < NODES_AT + n_parts * 10 || poly_ram.size() < POLYGONS_AT + n_polygons) return -1;
	// the number of the part that hangs from a slot
	auto part_of = [&](uint32_t slot) -> uint32_t {
		for (uint32_t i = 0; i < n_parts; i++)
			if (fighter_body.parts[i].slot == slot) return PART + i;
		return 0xFFFFFFFF;
	};
	// what a list's word k becomes: a part of this body, or nothing (the hands have tables of their own)
	auto in_list = [&](uint32_t k) {
		return k >= SHADOWS ? part_of(SHADOW | (k - SHADOWS)) : k < N_SLOTS && k != FIST_R && k != FIST_L ? part_of(k) : 0xFFFFFFFF;
	};

	// The program is a gzip the boot unpacks, and the parts are loaded after it: until every word below reads as
	// the game (or this) wrote it, this is not the moment, and nothing is written.
	if (word(ram, RECORDS + 12 * 4) != RECORD) return 0;
	bool in = true, out = true;
	auto look = [&](uint32_t at, uint32_t from, uint32_t to) {
		const uint32_t w = word(ram, at);
		if (w != to) in = false;
		if (w != from) out = false;
		return w == from || w == to;
	};
	for (const Pointer &p : POINTERS)
		if (!look(p.at, p.from, p.to)) return 0;
	for (uint32_t list : LISTS)
		for (uint32_t k = 1; k < LIST_WORDS; k++)
			if (!look(list + k * 4, word(ram, list + KUHN_LISTS + k * 4), in_list(k))) return 0;

	int wrote = 0;
	auto put = [&](uint32_t at, uint32_t w) {
		if (word(ram, at) == w) return;
		word(ram, at) = w;
		cpu.ram_written(at);
		wrote = 1;
	};

	// Off: id 12 is Kuhn's twin again. What was added stays where it is, since a fighter on screen may still hold
	// its addresses; nothing points at it once the next one is loaded.
	if (!on) {
		if (out) return 0;
		for (const Pointer &p : POINTERS) put(p.at, p.from);
		for (uint32_t list : LISTS)
			for (uint32_t k = 1; k < LIST_WORDS; k++) put(list + k * 4, word(ram, list + KUHN_LISTS + k * 4));
		return wrote;
	}

	// Every part's node: a place of its own (0, 0, 0), its model, no sibling, its radius twice
	auto node = [&](uint32_t i) -> uint32_t {
		switch (i % 10) {
		case 0: return 0x80000012;
		case 3: return 0x20000000;
		case 7: return 0x01000000 | (POLYGONS_AT + fighter_body.parts[i / 10].first);
		case 8: return 0x01000000;
		case 9: return fighter_body.parts[i / 10].radius;
		default: return 0;
		}
	};
	// (each frame: in, and the board still holds it -- all of it: a save state can bring back another body than the file's)
	const bool drawn = !memcmp(&poly_ram[POLYGONS_AT], polygons.data(), size_t(n_polygons) * 4);
	if (in && drawn && cull_lo[NODES_AT + 7] == node(7)) return 0;
	if (word(ram, DIRECTORY + LAST_PART * 4) != LAST_PART_AT) return 0;

	// (the face FV2 numbers 1, his mouth open wide: the head hung from its slot with OPEN more, if the body has one)
	const uint32_t head = part_of(HEAD), face = part_of(OPEN | HEAD) != 0xFFFFFFFF ? part_of(OPEN | HEAD) : head;
	auto hands = [&](uint32_t i, uint32_t slot) {   // (shapes 0, 2 and 3 are open ones, the rest the fist)
		const uint32_t fist = part_of(slot), open = part_of(OPEN | slot);
		return i == 0 ? open << 16 | fist : i == 1 ? open << 16 | open : fist << 16 | fist;
	};
	auto tables = [&](uint32_t i) -> uint32_t {   // from HEADS_AT to the end of NO_ARMOUR
		if (i < 8) return head << 16 | (i == 0 ? face : head);
		if (i < 12) return hands(i - 8, FIST_R);
		if (i < 16) return hands(i - 12, FIST_L);
		return 0;
	};
	constexpr uint32_t N_TABLES = 16 + 24;
	auto from_ram = [this](uint32_t base) { return [this, base](uint32_t i) { return word(ram, base + i * 4); }; };
	auto in_culling = [&](uint32_t i) { return cull_lo[NODES_AT + i]; };
	auto in_polygons = [&](uint32_t i) { return poly_ram[POLYGONS_AT + i]; };
	auto part_at = [](uint32_t i) { return NODES_AT + i * 10; };
	auto polygon = [&](uint32_t i) { return polygons[i]; };

	// Every place looked at before any is written: all of it goes in, or none.
	// (already in, only the board's side is made again: his copy of the moves' list may have his own in it by now)
	const bool mine = word(ram, DIRECTORY + PART * 4) == NODES_AT;   // (an earlier body of this fighter's: its places are his)
	if (!in)
		for (const Shared &s : SHARED)
			if (room(s.words, from_ram(s.to), from_ram(s.from)) == Room::taken) return -2;
	const Room culling = room(n_parts * 10, in_culling, node), shapes = room(n_polygons, in_polygons, polygon);
	if (!mine && (room(N_TABLES, from_ram(HEADS_AT), tables) == Room::taken || room(n_parts, from_ram(DIRECTORY + PART * 4), part_at) == Room::taken ||
	              culling == Room::taken || shapes == Room::taken)) return -2;

	if (shapes != Room::ours) {
		for (uint32_t i = 0; i < n_polygons; i++) {
			poly_ram[POLYGONS_AT + i] = polygon(i);
			touch(3, size_t(POLYGONS_AT + i) * 4);   // (a save state copies the pages written)
		}
		wrote = 1;
	}
	if (culling != Room::ours) {
		for (uint32_t i = 0; i < n_parts * 10; i++) {
			cull_lo[NODES_AT + i] = node(i);
			touch(1, size_t(NODES_AT + i) * 4);
		}
		wrote = 1;
	}
	for (const Shared &s : SHARED)
		for (uint32_t i = 0; !in && i < s.words; i++) put(s.to + i * 4, word(ram, s.from + i * 4));
	for (uint32_t i = 0; i < N_TABLES; i++) put(HEADS_AT + i * 4, tables(i));
	for (uint32_t i = 0; i < n_parts; i++) put(DIRECTORY + (PART + i) * 4, part_at(i));
	// and last, what makes the game use them
	for (const Pointer &p : POINTERS) put(p.at, p.to);
	for (uint32_t list : LISTS)
		for (uint32_t k = 1; k < LIST_WORDS; k++) put(list + k * 4, in_list(k));
	return wrote;
}

} // namespace m3
