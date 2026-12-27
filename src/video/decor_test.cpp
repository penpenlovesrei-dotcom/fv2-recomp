// LE DECOR D'ENTRAINEMENT (TEST) COMPOSE AVEC L'IMAGE DU JEU.
//
// Tout ce qui suit a ete LU, dans 1ST_READ.BIN (Dreamcast, SH-4, charge en 0x8C010000) et dans le programme de la
// borne (PowerPC, ses deux versions) : docs/DECOR-TRAINING-DREAMCAST.md donne chaque adresse. Le jeu tient deja toute la
// simulation -- la projection dans une paroi, le masque des parois cassees, les corps rigides des morceaux, le
// son ; il ne lui manque que la geometrie. On lit donc son etat, et on dessine.
//
// Ce que la Dreamcast dessine :
//
//     sol, parois, coins      M . S(s, 1, s)            s = demi-cote de l'arene / 6
//     cylindre, manche impaire M . T(0, -h, 0) . T(0, 500 k, 0)                               k de -7 a 7
//     cylindre, manche paire   M . Rz(80) . Ry(a) . T(0, +h, 0) . S(1/2, 1, 1/2) . T(0, 500 k, 0)
//     morceau                  M . Ry(angle de la paroi) . corps
//
// ou M est la camera seule. Les rotations du cylindre ne touchent QUE lui : appliquees au reste, elles couchent le
// ring. Il n'y a pas de roulis de camera aux manches paires, l'horizon des captures est droit.
#include "r3d_scene.h"
#include "r3d_inject.h"
#include "../machine/model3.h"
#include <algorithm>
#include <cmath>
#include <cstring>

namespace video {
namespace {

constexpr float TURN = 6.283185307179586f / 65536.0f;   // les angles des deux machines : 65536 par tour

Mat4 translation(float x, float y, float z)
{
	Mat4 r = Mat4::identity();
	r.m[12] = x; r.m[13] = y; r.m[14] = z;
	return r;
}

Mat4 scaling(float x, float y, float z)
{
	Mat4 r = Mat4::identity();
	r.m[0] = x; r.m[5] = y; r.m[10] = z;
	return r;
}

// colonnes 0 (cos, 0, -sin) et 2 (sin, 0, cos) : 0x8C0BAE10 et 0x00002470
Mat4 turn_y(uint16_t angle)
{
	const float c = std::cos(angle * TURN), s = std::sin(angle * TURN);
	Mat4 r = Mat4::identity();
	r.m[0] = c; r.m[2] = -s; r.m[8] = s; r.m[10] = c;
	return r;
}

// colonnes 0 (cos, sin, 0) et 1 (-sin, cos, 0) : 0x8C0BAED0
Mat4 turn_z(uint16_t angle)
{
	const float c = std::cos(angle * TURN), s = std::sin(angle * TURN);
	Mat4 r = Mat4::identity();
	r.m[0] = c; r.m[1] = s; r.m[4] = -s; r.m[5] = c;
	return r;
}

float as_float(uint32_t v)
{
	float f;
	memcpy(&f, &v, 4);
	return f;
}

// La RAM de la borne, bornee : un pointeur du jeu n'est pas garanti hors d'un combat
struct Ram
{
	const m3::Model3 &b;
	uint32_t u32(uint32_t a) const { return a < 0x800000 && !(a & 3) && b.ram.size() > a + 3 ? b.peek32(a) : 0; }
	uint8_t u8(uint32_t a) const { return a < 0x800000 && b.ram.size() > (a ^ 3) ? b.ram[a ^ 3] : 0; }
	uint16_t u16(uint32_t a) const { return uint16_t(u8(a) << 8 | u8(a + 1)); }
	float f32(uint32_t a) const { return as_float(u32(a)); }
};

// Les quinze copies du cylindre, par |k| : la couleur dont la routine 0x8C048878 le module. Celles d'en bas (k < 0)
// ont le vert ou le haut a le bleu, d'ou deux tables.
constexpr int COPIES = 7;
constexpr float SHADE_UP[COPIES + 1][3] = {
	{ 1, 1, 1 }, { 1, 1, 1 }, { 1, 1, 1 }, { .9f, .9f, 1 }, { .7f, .7f, .9f }, { .5f, .5f, .8f }, { .2f, .2f, .7f }, { .1f, .1f, .5f } };
constexpr float SHADE_DOWN[COPIES + 1][3] = {
	{ 1, 1, 1 }, { 1, 1, 1 }, { 1, 1, 1 }, { .9f, 1, .9f }, { .7f, .9f, .7f }, { .5f, .8f, .5f }, { .2f, .7f, .2f }, { .1f, .5f, .1f } };

Meshes shaded(const Meshes &from, const float (&k)[3])
{
	auto out = std::make_shared<std::vector<Mesh>>(*from);
	for (Mesh &me : *out)
		for (Vertex &v : me.verts)
			for (int c = 0; c < 3; c++) v.colour[c] = uint8_t(std::lround(v.colour[c] * k[c]));
	return out;
}

// LE SOL BOUCHE-TROU DU JEU : un carre plat de douze unites au niveau zero, un maillage, six sommets (modele
// 0x860542 en VROM). Sur les autres decors leur geometrie le couvre ; ici il serait au-dessus de la notre, le sol de
// la Dreamcast etant quelques centiemes sous zero. L'etendue le distingue des ombres des combattants.
bool placeholder_floor(const Model &m)
{
	if (!m.meshes || m.meshes->size() != 1) return false;
	const std::vector<Vertex> &s = (*m.meshes)[0].verts;
	if (s.size() != 6) return false;
	float lo[2] = { 1e30f, 1e30f }, hi[2] = { -1e30f, -1e30f };
	for (const Vertex &p : s) {
		if (p.pos[1] != s[0].pos[1]) return false;
		for (int k = 0; k < 2; k++) { lo[k] = std::min(lo[k], p.pos[k * 2]); hi[k] = std::max(hi[k], p.pos[k * 2]); }
	}
	for (int k = 0; k < 2; k++)
		if (hi[k] - lo[k] < 10 || lo[k] < -8 || hi[k] > 8) return false;
	return true;
}

} // namespace

// La scene du disque parcourue UNE FOIS, par le meme code que celle de la borne : elle ne change pas, et ses modeles
// sont dans le repere du monde (sa camera est l'identite).
void SceneBuilder::load_decor_test(const Injected &in)
{
	decor_loaded = true;
	const uint32_t *const sp = poly, *const sl = cull_lo, *const sh = cull_hi;
	const bool was_off = cull_off;
	const uint32_t was_visits = visits, was_table = colour_table;
	const uint32_t was_marker[2] = { hidden_marker[0], hidden_marker[1] };
	Vertex was_prev[4];
	uint16_t was_uv[4][2];
	std::copy(&prev[0], &prev[0] + 4, &was_prev[0]);
	memcpy(was_uv, prev_uv, sizeof was_uv);

	poly = in.poly.data();
	cull_lo = in.cull_lo.data();
	cull_hi = in.cull_hi.data();
	cull_off = decor_reading = true;
	visits = 0;
	hidden_marker[0] = hidden_marker[1] = 0;
	Scene mine;
	viewport(in.viewport_addr, mine, 0);

	poly = sp; cull_lo = sl; cull_hi = sh;
	cull_off = was_off;
	decor_reading = false;
	visits = was_visits;
	colour_table = was_table;
	hidden_marker[0] = was_marker[0]; hidden_marker[1] = was_marker[1];
	std::copy(&was_prev[0], &was_prev[0] + 4, &prev[0]);
	memcpy(prev_uv, was_uv, sizeof was_uv);

	size_t unknown = 0;
	if (!mine.viewports.empty())
		for (Model &m : mine.viewports[0].models) {
			dyn_cache.erase(m.addr);   // (ces adresses-la sont aussi celles du jeu, dans une autre memoire)
			const auto role = in.roles.find(m.addr);
			if (role == in.roles.end()) { unknown++; continue; }
			// Une copie a nous : le drapeau ne doit pas atteindre un maillage que le cache partagerait
			auto own = std::make_shared<std::vector<Mesh>>(*m.meshes);
			for (Mesh &me : *own) me.injected = true;
			m.meshes = own;
			if (role->second.kind == Injected::CYLINDER)
				for (int k = -COPIES; k <= COPIES; k++)
					cylinder_shades.push_back(shaded(own, k < 0 ? SHADE_DOWN[-k] : SHADE_UP[k]));
			decor_models.push_back({ std::move(m), int(role->second.kind), role->second.index });
		}
	injected_note("decor TEST : %zu modeles construits, %zu sans role, %zu attendus", decor_models.size(), unknown, in.roles.size());
}

void SceneBuilder::decor_test(const m3::Model3 &board, Scene &scene)
{
	const Injected *in = injected_scene();
	if (!in || !board.fv2_test_stage()) return;
	const Ram ram{ board };

	// EST-IL A L'ECRAN ? La fiche du decor reste celle du dernier combat sur l'ecran de selection ; le sol
	// bouche-trou, lui, n'est dessine qu'avec le decor. A defaut, le mode : 6 et 7 sont le combat.
	size_t removed = 0;
	for (Viewport &v : scene.viewports) {
		const size_t before = v.models.size();
		v.models.erase(std::remove_if(v.models.begin(), v.models.end(), placeholder_floor), v.models.end());
		removed += before - v.models.size();
	}
	const int mode = board.fv2_mode();
	if (!removed && mode != 6 && mode != 7) return;

	// LA CAMERA DU COMBAT : le viewport qui porte le plus de modeles, donc les combattants. Sa priorite compte
	// autant que sa matrice, la profondeur etant videe a chaque niveau.
	const Viewport *fight = nullptr;
	for (const Viewport &v : scene.viewports)
		if (v.root_matrix >= 0 && (!fight || v.models.size() > fight->models.size())) fight = &v;
	if (!fight) return;

	if (!decor_loaded) load_decor_test(*in);
	if (decor_models.empty()) return;

	// Un viewport a nous. L'ombrage est peint dans la donnee Dreamcast : soleil 1 et ambiante 0 le rendent tel quel,
	// la ou la lumiere du decor le delavait. Pas de projecteur, et pas de brouillard : les mots TSP de cette entree
	// portent tous le mode 2, << sans brouillard >>.
	Viewport out = *fight;
	out.models.clear();
	out.sun_intensity = 1;
	out.ambient = 0;
	std::fill(std::begin(out.spot_ellipse), std::end(out.spot_ellipse), 0.0f);
	std::fill(std::begin(out.spot_range), std::end(out.spot_range), 0.0f);
	std::fill(std::begin(out.spot_colour), std::end(out.spot_colour), 0.0f);
	std::fill(std::begin(out.spot_fog_colour), std::end(out.spot_fog_colour), 0.0f);
	out.fog_density = out.fog_start = out.fog_attenuation = 0;
	out.fog_ambient = 1;
	out.scroll_fog = out.scroll_att = 0;
	const Mat4 camera = fight->root;

	// L'ARENE. Les objets sont modeles pour un demi-cote de 6 ; la borne tient le sien en 0x005813F8.
	float half = ram.f32(0x005813F8);
	if (!(half > 0.5f && half < 100)) half = 5;
	const Mat4 arena = camera * scaling(half / 6, 1, half / 6);

	// LES PAROIS CASSEES. L'indice des parois est celui de la boucle de la Dreamcast,
	// angle 0x4000 * i ; le bit de chacune n'est pas 1 << i. Le coin i est entre les parois i et i + 1, et ne tombe
	// qu'avec les deux.
	static const uint8_t WALL_BIT[4] = { 1, 8, 4, 2 };   // z = -D, x = -D, z = +D, x = +D
	const uint32_t broken = board.fv2_broken_walls();
	auto down = [&](int i) { return (broken & WALL_BIT[i & 3]) != 0; };

	// CE QUI EST ENTRE LA CAMERA ET LE RING NE SE DESSINE PAS (Dreamcast 0x8C049950, masque 0x8C1E6630, lu par les
	// dessins des parois 0x8C049EC0 et des coins 0x8C049DC4). La camera est en [0x8C0E428C] + 0x10 (x) et + 0x18 (z).
	//   paroi i : normale n (0x8C0DCC48 : (0,-6), (-6,0), (0,6), (6,0)), point p = n * s * distance du decor
	//             (0x8C0DCB24, 1 pour TEST) ; dessinee si n . (p - camera) > 0 : la camera du cote interieur de son plan
	//   coin i  : p = (+-D, +-D) (0x8C111054 * demi-cote) ; dessine si p . (p - camera) > 0
	// Le meme masque ecarte ce qui sort de l'ecran ; le portage laisse ce tri-la a son rendu. La Dreamcast ne pose la
	// regle qu'en combat ([0x8C1F56C8] de 8 a 13, 22, 23 ; 0x8C04A280) et la leve pour quelques plans de la camera ;
	// le portage la pose toujours : la camera dans le ring, elle ne retire rien.
	// La camera dans le repere de l'arene : -A^-1 t, A et t ceux de `camera`.
	float eye_x = 0, eye_z = 0;
	{
		const float *m = camera.m;
		const float a = m[0], b = m[4], c = m[8], d = m[1], e = m[5], f = m[9], g = m[2], h = m[6], k = m[10];
		const float det = a * (e * k - f * h) - b * (d * k - f * g) + c * (d * h - e * g);
		if (std::fabs(det) > 1e-12f) {
			const float tx = -m[12], ty = -m[13], tz = -m[14];
			eye_x = (tx * (e * k - f * h) - b * (ty * k - f * tz) + c * (ty * h - e * tz)) / det;
			eye_z = (a * (e * tz - ty * h) - b * (d * tz - ty * g) + tx * (d * h - e * g)) / det;
		}
	}
	static const float WALL_N[4][2] = { { 0, -1 }, { -1, 0 }, { 0, 1 }, { 1, 0 } };   // (x, z)
	static const float CORNER[4][2] = { { -1, -1 }, { -1, 1 }, { 1, 1 }, { 1, -1 } };
	auto wall_seen = [&](int i) {
		const float *n = WALL_N[i & 3];
		return n[0] * (n[0] * half - eye_x) + n[1] * (n[1] * half - eye_z) > 0;
	};
	auto corner_seen = [&](int i) {
		const float x = CORNER[i & 3][0] * half, z = CORNER[i & 3][1] * half;
		return x * (x - eye_x) + z * (z - eye_z) > 0;
	};

	const m3::Model3::TestStage &t = board.test_stage;
	const int round = ram.u8(0x00581456);
	const bool lying = round != 0 && !(round & 1);
	Mat4 cylinder = camera;
	if (lying)
		cylinder = cylinder * turn_z(0x38E4) * turn_y(t.angle) * translation(0, float(t.height), 0) * scaling(0.5f, 1, 0.5f);
	else
		cylinder = cylinder * translation(0, -float(t.height), 0);

	// LES MORCEAUX. Memes portes que le dessin de la borne (0x00028420). Le compte peut depasser deux, mais il n'y a
	// que deux jeux : au-dela elle redessine le second au meme endroit.
	int sets = 0;
	const uint32_t state = ram.u32(0x0058FD4C), state2 = ram.u32(0x0058FD50);
	if (!ram.u8(0x0058FDA6) && !ram.u8(0x0058FDA3) &&
		((state & 0x000C0000) || ((state & 0x03000000) && !(state2 & 0x84007000) && !(state & 0x00200000))))
		sets = std::min<int>(ram.u8(0x005818D9), 2);
	const uint32_t entries = ram.u32(0x00581A04);
	if (!entries) sets = 0;

	// (le chemin separe les exemplaires d'un meme modele pour l'interpolation entre deux images)
	auto draw = [&](const DecorModel &d, const Mat4 &at, uint32_t which, float alpha = 1) {
		Model m = d.model;
		m.matrix = at * d.model.matrix;
		m.alpha = d.model.alpha * alpha;
		m.node_path = d.model.node_path * 31 + which;
		out.models.push_back(std::move(m));
	};
	for (const DecorModel &d : decor_models)
		switch (d.kind) {
		case Injected::FLOOR:
			draw(d, arena, 0);
			break;
		case Injected::WALL:   // les lasers : une transparence tiree au sort a chaque image, nulle une fois sur deux
			if (!down(d.index) && wall_seen(d.index) && t.laser > 0) draw(d, arena, 0, t.laser);
			break;
		case Injected::CORNER:
			if (!(down(d.index) && down(d.index + 1)) && corner_seen(d.index)) draw(d, arena, 0);
			break;
		case Injected::CYLINDER:
			for (int k = -COPIES; k <= COPIES; k++) {
				draw(d, cylinder * translation(0, 500.0f * k, 0), uint32_t(k + COPIES + 1));
				out.models.back().meshes = cylinder_shades[size_t(k + COPIES)];
			}
			break;
		case Injected::PIECE:
			for (int s = 0; s < sets; s++) {
				const Mat4 wall = camera * turn_y(ram.u16(s ? 0x005818C8 : 0x005817FC));
				for (int i = 0; i < Injected::PIECES; i++) {
					if (in->objects[i] != d.index) continue;
					if (ram.u8(entries + uint32_t(s) * 0x210 + uint32_t(i) * 0x10 + 0xC) == 2) continue;   // (retire)
					const uint32_t body = (s ? 0x0058589C : 0x00581A1C) + uint32_t(i) * 0x1B4 + 0xD4;
					Mat4 b = Mat4::identity();   // trois colonnes, puis la translation
					bool sane = true;
					for (int k = 0; k < 12; k++) {
						const float f = ram.f32(body + uint32_t(k) * 4);
						sane = sane && std::isfinite(f);
						b.m[(k / 3) * 4 + k % 3] = f;
					}
					if (sane) draw(d, wall * b, uint32_t(s * Injected::PIECES + i + 1));
				}
			}
			break;
		}

	// Le journal ne parle que quand quelque chose change
	const uint32_t now = broken | uint32_t(sets) << 4 | uint32_t(lying) << 8 | uint32_t(removed != 0) << 9;
	if (now != decor_said) {
		decor_said = now;
		injected_note("decor TEST : manche %d, arene %.2f, parois cassees %X, %d jeu(x) de morceaux, %zu modeles, sol de la borne %s",
			round, half, broken, sets, out.models.size(), removed ? "retire" : "absent");
	}
	scene.viewports.push_back(std::move(out));   // (en dernier : `fight` pointe dans ce vecteur)
}

} // namespace video
