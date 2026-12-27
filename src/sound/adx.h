// A CRI ADX stream, decoded whole and played in a loop: the Dreamcast's music for the training stage (TEST).
//
// The arcade board has no music for TEST -- the fourth slot of its record's sound list is 0 -- while the Dreamcast
// points the same slot at its track 24 (0x001800F0: genre 0xF0, the music, index 24 of ADX_DAT.AFS). That stream is
// read from the player's own disc, extracted beside the stage (tools/adx_decor_test.py), never shipped.
//
// The format (standard ADX, "encoding 3"), big-endian:
//   +0x00  0x80 0x00, then the offset of "(c)CRI" minus 2 (the data starts 4 bytes after that offset)
//   +0x04  encoding (3), frame size (18), bits per sample (4), channels
//   +0x08  sample rate, total samples (per channel)
//   +0x10  high-pass cutoff in Hz, from which the predictor's two coefficients are made
//   +0x12  version (3), flags
//   +0x14  (version 3) loop alignment, loop on, loop on, loop start sample, its byte, loop end sample, its byte
// A frame is a 16-bit scale and 32 four-bit samples; the channels' frames alternate.
#pragma once
#include <atomic>
#include <cstdint>
#include <string>
#include <vector>

class AdxMusic
{
public:
	bool load(const std::string &path, std::string &error);
	bool loaded() const { return !pcm_.empty(); }
	// Adds `frames` stereo frames to `out` (interleaved 16-bit, 44100 Hz as the board's) at that gain, looping;
	// from the start again after a silence (play false), as the stage's music does at each fight.
	void mix(std::vector<int16_t> &out, size_t from, float gain, bool play);
	int rate() const { return rate_; }

private:
	std::vector<int16_t> pcm_;   // stereo, interleaved, up to the loop's end
	size_t loop_start_ = 0;      // in frames
	size_t pos_ = 0;
	int rate_ = 44100;
	bool playing_ = false;
	float fade_ = 0;
};
