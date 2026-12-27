// THE DREAMCAST'S ENDING, the real one, played over a game held still.
//
// WHAT IT REPLACES. Two files were here before this one, fv2_ending.h and fv2_roll.h. The first laid the
// disc's illustrations over the arcade roll's replays; the second drew a roll of its own, and it followed
// the ATTRACT MODE'S DEMO FILM, which had been taken for the ending. The real one was read the 2026-12-22 in
// the console's own code (modes 14 ENDING_INT and 15 ENDING_DSP, 0x8C0217BC and 0x8C021928), and this file
// is that code, line for line where a line has a meaning here (docs/fv2-dreamcast-ending.md, part 1).
//
// SEVENTY SECONDS, ALL IN 2D, 640 x 480, and one counter runs the whole of it. Seconds are multiplied by the
// display's rate, 60 here; the slides and the fades are counted in frames.
//
//      0 s        the yellow viper on white, and the music
//      1 -  4 s   the heading, still
//      6 - 60 s   22 blocks of credits climbing at 2 pixels a frame, IN FRONT of the illustrations
//      8 - 59 s   the eleven illustrations: in from the left in 20 frames, 4 s, out to the right in 20.
//                 They start at the player's own character and go round. Kuhn and B.M. see the sketches
//     62 s        the player's emblem, at the centre, from eight times its size down to one in 8 frames
//     65 s        black in 30 frames, then the copyright
//     69 s        black again, over the copyright too, and at 70 s it is over
//
// WHY THE OLD ROLL STUTTERED WAS NEVER ISOLATED, so none of its suspects is kept:
//   * the game does not run underneath. main.cpp holds the PowerPC while it plays (dc_hold), so no replay is
//     fought and no scene is built for a picture nobody sees;
//   * the pictures are the disc's own size, 512 x 480 and under. The whole ending is some 14 MB of texture
//     where the old one held 25 pictures of up to 2048 square;
//   * they are read on a thread of their own, behind black, and handed to the card a few at a time;
//   * and it COUNTS ITS OWN PICTURES: the log says, at the end, how many were shown a second and how long the
//     longest gap was. In the player's own window, which is where it has to be judged.
//
// ITS CLOCK IS THE SOUND'S. While it plays, main.cpp hands the sound device its own sound frames, a sixtieth
// of a second each, as the queue drains, and the music is mixed into those very frames, so counting them keeps
// picture and music together. (On the fv2 branch they were the held board's frames, 1/57.52 s each: the
// counter is moved by HZ / frame_hz either way.)
//
// THE FILES ARE THE DISC'S AND NOT IN GIT: assets/menu-console/ending-dreamcast/ (ignored), laid out as the
// extraction lays them out. Without them the ENDING line says ARCADE and cannot be moved.
#pragma once
#include <SDL3/SDL.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <string>
#include <thread>
#include <vector>
#include "png.h"

struct fv2_dc_ending
{
	// ---- Sega's tables, and the address each was read at in 1ST_READ.BIN ----
	static constexpr int HZ = 60;                        // [8C168F68]: 50 or 60, the console's own choice
	static constexpr int ILLUS = 11, BLOCKS = 22, COPY = 4;
	static constexpr int SLIDE = 20, HOLD = 4 * HZ, PERIOD = HOLD + 2 * SLIDE;
	static constexpr int T_TITLE_ON = HZ, T_TITLE_OFF = 4 * HZ, T_ILLUS = 8 * HZ, T_FINAL = 62 * HZ;
	static constexpr int T_BLACK = 65 * HZ, T_BLACK2 = 69 * HZ, T_END = 70 * HZ, FADE = 30;
	static constexpr int CREDITS_X = 53, TITLE_X = 184, TITLE_Y = 208, HOLD_X = 128;
	static constexpr float W = 640, H = 480;
	struct block { int pattern, second; };
	static const block *credits()                        // 0x8C0CCF54: which block, and the second it starts at
	{
		static const block T[BLOCKS] = {
			{ 7, 6 }, { 8, 8 }, { 9, 9 }, { 10, 10 }, { 11, 12 }, { 12, 15 }, { 13, 18 }, { 14, 21 }, { 15, 24 },
			{ 16, 27 }, { 17, 30 }, { 18, 33 }, { 19, 36 }, { 20, 39 }, { 22, 44 }, { 23, 46 }, { 24, 47 },
			{ 25, 48 }, { 26, 49 }, { 27, 50 }, { 28, 52 }, { 29, 55 } };
		return T;
	}
	static int first_illus(int c)                        // 0x8C0E41EC: by character id
	{
		static const int T[16] = { 8, 0, 7, 9, 5, 2, 6, 3, 10, 0, 1, 4, 0, 0, 0, 0 };
		return T[c & 15];
	}
	struct last { int lib, pattern; };
	static last final_picture(int c)                     // 0x8C0CD004: lib 0 the emblems, lib 1 the group's
	{
		static const last T[16] = { { 0, 8 }, { 0, 0 }, { 0, 7 }, { 0, 9 }, { 0, 5 }, { 0, 2 }, { 0, 6 }, { 0, 3 },
			{ 0, 10 }, { 1, 0 }, { 0, 1 }, { 0, 4 }, { 1, 0 }, { 1, 0 }, { 1, 1 }, { 1, 0 } };
		return T[c & 15];
	}
	static bool sketches(int c) { return c == 9 || c == 13; }   // B.M. and Kuhn
	struct place { int pattern, x, y; };
	static const place *copyright()
	{
		static const place T[COPY] = { { 31, 251, 162 }, { 32, 246, 229 }, { 33, 564, 294 }, { 34, 52, 251 } };
		return T;
	}

	// ---- the pictures ----
	struct picture
	{
		std::vector<uint32_t> px;   // kept until the end: a renderer that loses its textures is given them again
		int w = 0, h = 0;
		float size = 1;             // (how large it is shown, against its own pixels)
		SDL_Texture *tex = nullptr;
	};
	enum { P_GROUND, P_TITLE, P_CREDITS, P_COPY = P_CREDITS + BLOCKS, P_ILLUS = P_COPY + COPY,
		P_FINAL = P_ILLUS + ILLUS, PICTURES };

	std::string dir;
	bool ready = false;             // every picture any character may need is there
	bool want = false;              // the player's choice, the ENDING line
	int chara = 0;
	// Another last picture than the disc's: the custom fighter's (docs/fv2-custom-fighter.md), which fills the screen.
	// Set before begin; its pixels stay where they are, and are there until the end.
	const std::vector<uint32_t> *own_px = nullptr;
	int own_w = 0, own_h = 0;

	~fv2_dc_ending() { stop_reading(); }   // (the textures go with the renderer)

	static std::string two(int n) { return (n < 10 ? "0" : "") + std::to_string(n); }
	static const char *who(int i)
	{
		static const char *const N[ILLUS] = { "Bahn", "Charlie", "Jane", "Picky", "Emi", "Sanman", "Honey", "Raxel",
			"Grace", "Tokio", "Mahler" };
		return N[i];
	}
	std::string illus_file(int i, bool sketch) const
	{
		return dir + "illustrations/" + two(i) + "_" + who(i) + "_TEX" + std::to_string(36 + i) + "_motif" + (sketch ? "1" : "0") + ".png";
	}
	std::string final_file(int c) const
	{
		const last f = final_picture(c);
		if (f.lib) return dir + "image-finale/image_" + std::to_string(f.pattern) + "_TEX48.png";
		return dir + "image-finale/embleme_" + two(f.pattern) + "_" + who(f.pattern) + "_TEX47.png";
	}
	std::string text_file(int pattern) const
	{
		return dir + "generique/motif_" + two(pattern) + (pattern == 6 ? "_titre" : pattern >= 31 ? "_copyright" : "_bloc") + ".png";
	}
	std::string music_file() const { return dir + "musique/ADX_15_ending.wav"; }
	std::string file_of(int i, int c) const
	{
		if (i == P_GROUND) return dir + "fond/fond_640x480_visible.png";
		if (i == P_TITLE) return text_file(6);
		if (i < P_COPY) return text_file(credits()[i - P_CREDITS].pattern);
		if (i < P_ILLUS) return text_file(copyright()[i - P_COPY].pattern);
		if (i < P_FINAL) return illus_file(i - P_ILLUS, sketches(c));
		return final_file(c);
	}

	// Is it all there? Names only: nothing is read before an ending is played.
	void find(const std::string &assets, FILE *log)
	{
		dir = assets + "/menu-console/ending-dreamcast/";
		std::string missing;
		int gone = 0;
		std::error_code ec;
		for (int c = 0; c < 16; c++)
			for (int i = c ? int(P_ILLUS) : 0; i < PICTURES; i++) {
				const std::string f = file_of(i, c);
				if (std::filesystem::exists(f, ec)) continue;
				gone++;
				if (missing.empty()) missing = f;
			}
		ready = gone == 0;
		if (!log) return;
		if (!ready) fprintf(log, "the Dreamcast ending: not there (%s is missing), the ENDING line stays on ARCADE\n", missing.c_str());
		else fprintf(log, "the Dreamcast ending: its pictures are in %s%s\n", dir.c_str(),
			std::filesystem::exists(music_file(), ec) ? "" : " -- WITHOUT its music");
	}

	// ---- playing it ----
	bool on = false;                // begun and not ended
	bool started = false;           // everything is on the card: the counter runs

	void begin(int c, double from_s, FILE *log)
	{
		end(nullptr);
		chara = c < 0 || c > 15 ? 0 : c;
		start_s = std::max(0.0, from_s);
		on = true;
		began_ns = SDL_GetTicksNS();
		if (log) fprintf(log, "the Dreamcast ending: character %d, illustrations from %s%s, %s at the end\n", chara,
			who(first_illus(chara)), sketches(chara) ? " (the sketches)" : "", final_file(chara).c_str() + dir.size());
		quit = false;
		read = false;
		reader = std::thread([this] { read_all(); });
	}

	// Once a pass, on the renderer's thread. A little over a megabyte a pass, so that no pass is long.
	void pump(SDL_Renderer *ren, FILE *log)
	{
		if (!on || !read) return;
		if (reader.joinable()) reader.join();
		size_t sent = 0;
		for (picture &p : pics) {
			if (p.tex || p.px.empty()) continue;
			if (sent > (1u << 20)) return;
			p.tex = SDL_CreateTexture(ren, SDL_PIXELFORMAT_ABGR8888, SDL_TEXTUREACCESS_STATIC, p.w, p.h);
			if (!p.tex) {
				if (log) fprintf(log, "the Dreamcast ending: no texture (%s)\n", SDL_GetError());
				p.px.clear();   // (asked for once)
				continue;
			}
			SDL_UpdateTexture(p.tex, nullptr, p.px.data(), p.w * 4);
			SDL_SetTextureBlendMode(p.tex, SDL_BLENDMODE_BLEND_PREMULTIPLIED);
			SDL_SetTextureScaleMode(p.tex, SDL_SCALEMODE_LINEAR);
			sent += p.px.size() * 4;
		}
		if (started) return;
		started = true;
		music_at = size_t(start_s * RATE) * 2;
		if (log) {
			if (!trouble.empty()) fprintf(log, "the Dreamcast ending: %s\n", trouble.c_str());
			fprintf(log, "the Dreamcast ending: read and on the card in %.0f ms\n", double(SDL_GetTicksNS() - began_ns) / 1e6);
		}
	}

	// ONE SOUND FRAME: the music laid over what the board made (nothing, once its last notes have died), and
	// the counter moved by it. `gain` is the player's volume and music volume.
	// MUSIC_LEVEL puts the disc's music at the game's own: the WAV is mastered to full scale (-12.5 dBFS on
	// average, peaks at 0), the game's own music -- the name entry's, alone -- averages -22.7 dBFS at volume
	// 100 (measured with VF3_SOUND_WAV, 2026-12-27). Heard at full scale the ending was 10 dB over the game's
	// music: brought down by that.
	static constexpr float MUSIC_LEVEL = 0.31f;   // -10.2 dB
	void sound_frame(std::vector<int16_t> &audio, float gain, double frame_hz)
	{
		if (!started) return;
		gain *= MUSIC_LEVEL;
		for (size_t i = 0; i < audio.size() && music_at < music.size(); i++, music_at++)
			audio[i] = int16_t(std::clamp(int(audio[i]) + int(std::lrint(float(music[music_at]) * gain)), -32768, 32767));
		whole += HZ / frame_hz;
	}
	// The part of the next sound frame already gone by, 0 to 1. Whole counts without smooth motion.
	void set_between(double part, double frame_hz, bool smooth)
	{
		if (!started) return;
		const double t = start_s * HZ + whole + std::clamp(part, 0.0, 1.0) * HZ / frame_hz;
		now = std::max(now, smooth ? t : std::floor(t));   // (never back)
	}
	double counter() const { return now; }
	bool over() const { return started && now > T_END; }

	// A picture has reached the screen: what the log says at the end is made of these.
	void shown(uint64_t ns, double screen_hz)
	{
		if (!started) return;
		if (first_ns) {
			const double ms = double(ns - last_ns) / 1e6;
			longest_ms = std::max(longest_ms, ms);
			if (ms > 1500.0 / std::max(30.0, screen_hz)) late++;
		} else first_ns = ns;
		last_ns = ns;
		count++;
	}

	void end(FILE *log)
	{
		stop_reading();
		if (log && count > 1) {
			const double s = double(last_ns - first_ns) / 1e9;
			fprintf(log, "the Dreamcast ending: over at %.2f s of its own, %.2f s by the clock: %llu pictures, %.1f a second, "
				"the longest gap %.1f ms, %llu over a refresh and a half\n", now / HZ, s, (unsigned long long)count,
				s > 0 ? double(count - 1) / s : 0.0, longest_ms, (unsigned long long)late);
		}
		for (picture &p : pics) if (p.tex) SDL_DestroyTexture(p.tex);
		pics.clear();
		std::vector<int16_t>().swap(music);
		trouble.clear();
		on = started = false;
		music_at = 0;
		whole = now = start_s = 0;
		first_ns = last_ns = count = late = 0;
		longest_ms = 0;
	}

	// The renderer lost its textures: they are made again by pump, from the pixels kept for that.
	void textures_lost()
	{
		for (picture &p : pics) if (p.tex) { SDL_DestroyTexture(p.tex); p.tex = nullptr; }
	}

	// ---- drawing: ending_frame, 0x8C021928, from the back to the front ----
	//
	// `mid` is the 4:3 picture and everything keeps Sega's place in it. In widescreen the ground's own edge is
	// carried on to the sides, and the illustrations slide across them.
	void render(SDL_Renderer *ren, const SDL_FRect &all, const SDL_FRect &mid)
	{
		if (!started) return;       // (black, which is what the console shows while it reads)
		const double t = now;
		const float k = mid.w / W, ky = mid.h / H;
		auto put = [&](int i, float x, float y, float s = 1) {
			const picture *p = i < int(pics.size()) ? &pics[size_t(i)] : nullptr;
			if (!p || !p->tex) return;
			const SDL_FRect r = { mid.x + x * k, mid.y + y * ky, float(p->w) * p->size * s * k, float(p->h) * p->size * s * ky };
			SDL_RenderTexture(ren, p->tex, nullptr, &r);
		};
		auto black = [&](double a) {
			SDL_SetRenderDrawBlendMode(ren, SDL_BLENDMODE_BLEND);
			SDL_SetRenderDrawColor(ren, 0, 0, 0, uint8_t(std::clamp(a, 0.0, 1.0) * 255.0));
			SDL_RenderFillRect(ren, &all);
		};
		const SDL_Rect clip = { int(all.x), int(all.y), int(std::ceil(all.w)), int(std::ceil(all.h)) };
		SDL_SetRenderClipRect(ren, &clip);
		if (t < T_BLACK + FADE) {   // (past it the first black covers everything that is under it)
			ground(ren, all, mid);
			slides(t, put);
			if (t > T_TITLE_ON && t < T_TITLE_OFF) put(P_TITLE, TITLE_X, TITLE_Y);
			for (int i = 0; i < BLOCKS; i++) {
				const double d = t - credits()[i].second * HZ;
				if (d <= 0) continue;
				const float y = H - 2.0f * float(d);
				if (y > -float(pics[size_t(P_CREDITS + i)].h)) put(P_CREDITS + i, CREDITS_X, y);
			}
			if (const int d = int(std::floor(t)) - T_FINAL; d > 0) {
				const float s = d < 8 ? float(8 - d) : 1.0f;
				const picture &p = pics[P_FINAL];
				put(P_FINAL, W / 2 - float(p.w) * p.size * s / 2, H / 2 - float(p.h) * p.size * s / 2, s);
			}
		}
		if (t > T_BLACK) black((t - T_BLACK) / FADE);
		if (t >= T_BLACK + FADE) for (int i = 0; i < COPY; i++) put(P_COPY + i, float(copyright()[i].x), float(copyright()[i].y));
		if (t > T_BLACK2) black((t - T_BLACK2) / FADE);
		SDL_SetRenderClipRect(ren, nullptr);
	}

private:
	static constexpr int RATE = 44100;
	std::vector<picture> pics;
	std::vector<int16_t> music;     // stereo, 44.1 kHz
	std::thread reader;
	std::atomic<bool> read{ false }, quit{ false };
	std::string trouble;            // (the reader's, looked at once it has finished)
	size_t music_at = 0;
	double start_s = 0, whole = 0, now = 0;
	uint64_t began_ns = 0, first_ns = 0, last_ns = 0, count = 0, late = 0;
	double longest_ms = 0;

	void stop_reading()
	{
		quit = true;
		if (reader.joinable()) reader.join();
	}

	void read_all()
	{
		std::vector<picture> got(PICTURES);
		for (int i = 0; i < PICTURES && !quit; i++) {
			std::string why;
			const std::string f = file_of(i, chara);
			picture &p = got[size_t(i)];
			if (i == P_FINAL && own_px && own_w > 0) {
				p.px = *own_px;
				p.w = own_w;
				p.h = own_h;
				p.size = W / float(own_w);
			} else if (!read_png(f.c_str(), p.px, p.w, p.h, why)) {
				trouble += (trouble.empty() ? "" : "; ") + f + " " + why;
				p.px.clear();
				continue;
			}
			// PREMULTIPLIED, because these are magnified: a straight alpha read between two pixels mixes in
			// the colour of the transparent one, which is black, and every letter gets a dark rim.
			for (uint32_t &c : p.px) {
				const uint32_t a = c >> 24;
				if (a == 255) continue;
				auto by = [a](uint32_t v) { return (v * a + 127) / 255; };
				c = a << 24 | by(c >> 16 & 255) << 16 | by(c >> 8 & 255) << 8 | by(c & 255);
			}
		}
		SDL_AudioSpec from{}, to{ SDL_AUDIO_S16, 2, RATE };
		Uint8 *raw = nullptr, *made = nullptr;
		Uint32 raw_n = 0;
		int made_n = 0;
		if (!quit && SDL_LoadWAV(music_file().c_str(), &from, &raw, &raw_n) &&
			SDL_ConvertAudioSamples(&from, raw, int(raw_n), &to, &made, &made_n))
			music.assign(reinterpret_cast<int16_t *>(made), reinterpret_cast<int16_t *>(made) + made_n / 2);
		else if (!quit) trouble += (trouble.empty() ? "" : "; ") + std::string("no music, ") + SDL_GetError();
		SDL_free(raw);
		SDL_free(made);
		pics = std::move(got);
		read = true;
	}

	void ground(SDL_Renderer *ren, const SDL_FRect &all, const SDL_FRect &mid)
	{
		const picture &p = pics[P_GROUND];
		if (!p.tex) return;
		const SDL_FRect sl = { 0, 0, 1, float(p.h) }, sr = { float(p.w - 1), 0, 1, float(p.h) };
		const SDL_FRect dl = { all.x, mid.y, mid.x - all.x + 1, mid.h };
		const SDL_FRect dr = { mid.x + mid.w - 1, mid.y, all.x + all.w - mid.x - mid.w + 1, mid.h };
		if (dl.w > 1.5f) SDL_RenderTexture(ren, p.tex, &sl, &dl);
		if (dr.w > 1.5f) SDL_RenderTexture(ren, p.tex, &sr, &dr);
		SDL_RenderTexture(ren, p.tex, nullptr, &mid);
	}

	template <typename Put> void slides(double t, Put &put)   // 0x8C021B4C
	{
		t -= T_ILLUS;
		if (t < 0 || t >= ILLUS * PERIOD) return;
		const int n = int(t) / PERIOD;
		t -= n * PERIOD;
		const float x = t < SLIDE ? float(W * t / SLIDE - 512)
			: t < SLIDE + HOLD ? float(HOLD_X) : float(W * (t - SLIDE - HOLD) / SLIDE + HOLD_X);
		put(P_ILLUS + (first_illus(chara) + n) % ILLUS, x, 0);
	}
};
