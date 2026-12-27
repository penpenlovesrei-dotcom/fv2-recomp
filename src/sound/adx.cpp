// See adx.h.
#include "adx.h"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iterator>

namespace {
uint16_t be16(const uint8_t *p) { return uint16_t((p[0] << 8) | p[1]); }
uint32_t be32(const uint8_t *p) { return (uint32_t(p[0]) << 24) | (uint32_t(p[1]) << 16) | (uint32_t(p[2]) << 8) | p[3]; }
}

bool AdxMusic::load(const std::string &path, std::string &error)
{
	std::ifstream f(path, std::ios::binary);
	if (!f) { error = "cannot open " + path; return false; }
	const std::vector<uint8_t> d((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
	if (d.size() < 0x30 || d[0] != 0x80 || d[1] != 0x00) { error = "not an ADX stream"; return false; }
	const uint32_t data = be16(&d[2]) + 4;
	const int enc = d[4], frame = d[5], bits = d[6], ch = d[7];
	if (enc != 3 || frame != 18 || bits != 4 || ch < 1 || ch > 2 || data >= d.size() ||
		std::string(reinterpret_cast<const char *>(&d[data - 6]), 6) != "(c)CRI") {
		error = "an ADX form this reader does not know (encoding 3, 18-byte frames, 4 bits, 1 or 2 channels)";
		return false;
	}
	rate_ = int(be32(&d[8]));
	const uint32_t total = be32(&d[12]);
	const int cutoff = be16(&d[16]);
	uint32_t end = total;
	loop_start_ = 0;
	if (d[0x12] == 3 && be16(&d[0x16]) != 0) {   // version 3, loop on
		loop_start_ = be32(&d[0x1C]);
		end = std::min(total, be32(&d[0x24]));
	} else if (d[0x12] == 4 && data >= 0x3C && be32(&d[0x24]) != 0) {   // version 4: the same fields 12 bytes on
		loop_start_ = be32(&d[0x28]);
		end = std::min(total, be32(&d[0x30]));
	}
	if (loop_start_ >= end) loop_start_ = 0;
	// The predictor (CRI's, as every ADX decoder has it): from the cutoff and the rate, two coefficients in 4.12
	const double a = std::sqrt(2.0) - std::cos(2.0 * 3.14159265358979323846 * cutoff / rate_), b = std::sqrt(2.0) - 1.0;
	const double c = (a - std::sqrt((a + b) * (a - b))) / b;
	const int c1 = int(std::floor(c * 8192.0)), c2 = int(std::floor(c * c * -4096.0));
	pcm_.assign(size_t(end) * 2, 0);
	int hist[2][2] = {};
	const size_t frames = (end + 31) / 32;
	for (size_t fr = 0; fr < frames; fr++)
		for (int k = 0; k < ch; k++) {
			const size_t at = data + (fr * size_t(ch) + size_t(k)) * 18;
			if (at + 18 > d.size()) { end = uint32_t(std::min<size_t>(end, fr * 32)); goto done; }
			{
				const int scale = int(be16(&d[at]));   // (the 16-bit word as it is, as Street Fighter III's port reads it too)
				for (int s = 0; s < 32; s++) {
					const size_t n = fr * 32 + size_t(s);
					int nib = (d[at + 2 + s / 2] >> ((s & 1) ? 0 : 4)) & 15;
					if (nib & 8) nib -= 16;
					int v = nib * scale + ((c1 * hist[k][0] + c2 * hist[k][1]) >> 12);
					hist[k][1] = hist[k][0];
					hist[k][0] = v;   // (the history before the clamp)
					v = std::clamp(v, -32768, 32767);
					if (n >= end) continue;
					pcm_[n * 2 + size_t(k)] = int16_t(v);
					if (ch == 1) pcm_[n * 2 + 1] = int16_t(v);
				}
			}
		}
done:
	pcm_.resize(size_t(end) * 2);
	if (loop_start_ >= end) loop_start_ = 0;
	pos_ = 0;
	playing_ = false;
	if (pcm_.empty()) { error = "no samples"; return false; }
	return true;
}

void AdxMusic::mix(std::vector<int16_t> &out, size_t from, float gain, bool play)
{
	if (pcm_.empty()) return;
	if (play && !playing_) { pos_ = 0; fade_ = 1; }
	playing_ = play;
	if (!play && fade_ <= 0) return;
	const size_t frames = pcm_.size() / 2;
	// a stop fades over a fifth of a second rather than cutting a note in two
	const float step = 1.0f / (0.2f * float(rate_));
	for (size_t i = from; i + 1 < out.size(); i += 2) {
		if (!play) { fade_ -= step; if (fade_ <= 0) { fade_ = 0; break; } }
		const float g = gain * fade_;
		for (int k = 0; k < 2; k++) {
			const int v = out[i + size_t(k)] + int(std::lround(pcm_[pos_ * 2 + size_t(k)] * g));
			out[i + size_t(k)] = int16_t(std::clamp(v, -32768, 32767));
		}
		if (++pos_ >= frames) pos_ = loop_start_;
	}
}
