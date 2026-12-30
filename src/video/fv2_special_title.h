// Fighting Vipers 2: the title screen of 1998.06.05, a hidden one. Two ways to it, and no setting:
//
//   by itself, on the 5th of June of every year (this machine's own date)
//   by a code on the title screen: Down, Up, Right, Punch, Left -- until the program closes, or the code again
//
// The Dreamcast disc holds two title screens. The blue one is the game's; the red one says "1998.06.05 SPECIAL
// VERSION" and nothing in the Dreamcast program ever draws it (docs/fv2-special-version.md). This draws it where
// the arcade game draws its own: over the title picture and UNDER the texts, which are on another layer and stay
// the game's own -- INSERT COIN(S), CREDIT(S), the SEGA logo and its copyright.
//
// Into the picture and never into the board, as the names are (fv2_bm_name.h, fv2_hud_name.h): no save state and
// no rollback can differ by it, and taken back, Sega's title is there on the next frame because it never left.
#pragma once
#include <cstdint>
#include <ctime>
#include <string>
#include <vector>

namespace m3 { class Model3; struct Controls; }

namespace video {

struct SpecialTitle
{
	std::vector<uint32_t> px;   // W x H, 0xAABBGGRR, opaque: the file resampled to the hardware's own picture
	bool have = false;
};

// Its day, by the machine's own calendar
bool fv2_special_day(std::time_t now);

// The code, each player's own presses followed apart. Fed once a frame with the controls the game is given, while
// the title screen is up; true on the frame the last press completes it. What counts is a press going down, so a
// key held or two overlapping are no matter; another direction or button in between starts it over. Coin and Start
// are not looked at.
struct SpecialCode
{
	int at[2] = {};           // how many of the presses are in
	uint32_t was[2] = {};     // what was held the frame before
	bool feed(const m3::Controls &c);
	void reset() { *this = SpecialCode(); }
};

// <assets>/fv2/special_version.png, any size (the disc's is 640 x 480). The file is the player's: it isn't in the
// repository. Missing or unreadable, the reason is said, Sega's title stays, and the next call tries again.
void fv2_special_title_load(const std::string &assets, SpecialTitle &art);

// above: the layers above the 3D as TileGen::aligned gives them (W x H). False if nothing was drawn.
bool fv2_special_title(const m3::Model3 &board, std::vector<uint32_t> &above, const SpecialTitle &art);

} // namespace video
