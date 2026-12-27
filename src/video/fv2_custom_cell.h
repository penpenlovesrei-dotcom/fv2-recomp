// Fighting Vipers 2: the custom fighter's face on the select screen (docs/fv2-custom-fighter.md), and the added one's
// (docs/fv2-kumachan.md), beside it when both are in.
//
// The game's row of faces is eleven wide and fills the picture from side to side; the cells past it have no face, only
// a fighter. His is drawn here, the size of the others, over the middle of the row: dim, and lit with the bars the
// game puts on the others when a player's cursor is on him. As B.M.'s name is (fv2_bm_name.h), it is drawn into the
// layers above the 3D: only the picture, never the board, so a save state or a rollback cannot differ by it.
#pragma once
#include <cstdint>
#include <vector>

namespace m3 { class Model3; }

namespace video {

// above: the layers above the 3D, W x H at scale 1, W*scale x H*scale for the HD 2D plane. False if it drew nothing.
bool fv2_custom_cell(const m3::Model3 &board, std::vector<uint32_t> &above, int scale);

} // namespace video
