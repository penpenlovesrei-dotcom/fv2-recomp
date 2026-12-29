// The noises of the fighters the game hasn't (docs/fv2-custom-fighter.md, docs/fv2-kumachan.md). The game asks its
// sound board for a cry with three bytes, A0 <bank> <number>; theirs are in banks the board doesn't have: 7F the custom
// fighter's, 7E the added one's. They are taken out of the bytes on their way to it and played here, over what it
// makes. The samples come from the player's own files: none is in the port.
//
// Used on the sound's thread, between the same two calls as the board: feed() for each byte, mix() after its run.
#pragma once
#include <algorithm>
#include <cstdint>
#include <vector>

class CustomVoices {
public:
	float volume = 1.0f;

	// bank 0x7F or 0x7E
	void load(uint8_t bank, const std::vector<std::vector<uint8_t>> &from, uint32_t rate)
	{
		Bank &b = banks[bank & 1];
		b.samples = from;
		b.step = rate / 44100.0;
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
		if (banks[0].samples.empty() && banks[1].samples.empty()) { send(b); return; }
		if (held >= 2) {   // (the number)
			const int bank = held - 2;
			held = 0;
			play(bank, b);
			return;
		}
		if (held == 1) {
			held = 0;
			if (b == 0x7F || b == 0x7E) { held = 2 + (b & 1); return; }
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
			const Bank &bank = banks[v.bank];
			const std::vector<uint8_t> &s = bank.samples[size_t(v.sample)];
			for (size_t i = 0; i + 1 < out.size(); i += 2, v.at += bank.step) {
				const size_t k = size_t(v.at);
				if (k + 1 >= s.size()) { v.sample = -1; break; }
				const double a = int8_t(s[k]), b = int8_t(s[k + 1]), x = (a + (b - a) * (v.at - double(k))) * level;
				for (size_t c = 0; c < 2; c++) out[i + c] = int16_t(std::clamp(out[i + c] + x, -32768.0, 32767.0));
			}
		}
	}

private:
	struct Bank { std::vector<std::vector<uint8_t>> samples; double step = 0.25; };
	Bank banks[2];   // (by the bank's last bit: 7E, 7F)
	struct Voice { int bank = 0, sample = -1; double at = 0; };
	Voice voices[6];   // (two fighters, and the end of a sound under the next: one of the added one's moves plays three at once)
	int held = 0;      // (1: A0 held back; 2 or 3: the number of a sound of bank 7E or 7F comes next)

	void play(int bank, uint8_t n)
	{
		if (n >= banks[bank].samples.size()) return;
		Voice *to = &voices[0];
		for (Voice &v : voices) {
			if (v.sample < 0) { to = &v; break; }
			if (v.at > to->at) to = &v;   // (all busy: the oldest one's)
		}
		*to = { bank, int(n), 0 };
	}
};
