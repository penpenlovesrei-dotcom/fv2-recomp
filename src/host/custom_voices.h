// The custom fighter's noises (docs/fv2-custom-fighter.md). The game asks its sound board for a cry with three bytes,
// A0 <bank> <number>; his are in bank 7F, which that board doesn't have. They are taken out of the bytes on their way
// to it and played here, over what it makes. The samples come from the player's own file: none is in the port.
//
// Used on the sound's thread, between the same two calls as the board: feed() for each byte, mix() after its run.
#pragma once
#include <algorithm>
#include <cstdint>
#include <vector>

class CustomVoices {
public:
	float volume = 1.0f;

	void load(const std::vector<std::vector<uint8_t>> &from, uint32_t rate)
	{
		samples = from;
		step = rate / 44100.0;
		reset();
	}
	void reset()
	{
		for (Voice &v : voices) v = {};
		held = 0;
	}
	// A byte on its way to the sound board: send(b) for each that is the board's
	template <class Send> void feed(uint8_t b, Send send)
	{
		if (samples.empty()) { send(b); return; }
		if (held == 2) {   // (the number)
			held = 0;
			play(b);
			return;
		}
		if (held == 1) {
			held = 0;
			if (b == BANK) { held = 2; return; }
			send(uint8_t(0xA0));
		}
		if (b == 0xA0) { held = 1; return; }   // (sent with the byte after it, which comes in the same frame)
		send(b);
	}
	// Over the samples just made: stereo, 16-bit, 44,100 a second
	void mix(std::vector<int16_t> &out, double gain)
	{
		const double level = gain * volume * 36.0;   // (the board peaks 12 dB under full scale, and the host's volume goes to 4)
		for (Voice &v : voices) {
			if (v.sample < 0) continue;
			const std::vector<uint8_t> &s = samples[size_t(v.sample)];
			for (size_t i = 0; i + 1 < out.size(); i += 2, v.at += step) {
				const size_t k = size_t(v.at);
				if (k + 1 >= s.size()) { v.sample = -1; break; }
				const double a = int8_t(s[k]), b = int8_t(s[k + 1]), x = (a + (b - a) * (v.at - double(k))) * level;
				for (size_t c = 0; c < 2; c++) out[i + c] = int16_t(std::clamp(out[i + c] + x, -32768.0, 32767.0));
			}
		}
	}

private:
	static constexpr uint8_t BANK = 0x7F;
	struct Voice { int sample = -1; double at = 0; };
	Voice voices[4];   // (two fighters, and the end of a cry under the next)
	std::vector<std::vector<uint8_t>> samples;
	double step = 0.25;
	int held = 0;

	void play(uint8_t n)
	{
		if (n >= samples.size()) return;
		Voice *to = &voices[0];
		for (Voice &v : voices) {
			if (v.sample < 0) { to = &v; break; }
			if (v.at > to->at) to = &v;   // (all four busy: the oldest one's)
		}
		*to = { int(n), 0 };
	}
};
