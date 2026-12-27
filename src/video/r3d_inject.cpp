// Voir r3d_inject.h.
#include "r3d_inject.h"
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>

namespace video {
namespace {

// Les memoires que lit le Real3D, en mots, et une page de textures, en texels : les tailles de la borne
constexpr size_t POLY_WORDS = 0x100000, CULL_LO_WORDS = 0x100000, CULL_HI_WORDS = 0x40000, TEX_TEXELS = 2048 * 1024;
// La ou vers_real3d.py place chaque morceau (les adresses des noeuds et des modeles en dependent)
constexpr size_t POLY_BASE = 0x60000, CULL_LO_BASE = 0x80000, CULL_HI_BASE = 0x8000;

std::string g_log;   // (vide : stderr seul)

struct Closer { void operator()(FILE *f) const { fclose(f); } };
using File = std::unique_ptr<FILE, Closer>;

bool read_into(const std::string &path, void *dst, size_t room)
{
	File f(fopen(path.c_str(), "rb"));
	if (!f) { injected_note("%s : absent", path.c_str()); return false; }
	fseek(f.get(), 0, SEEK_END);
	const long n = ftell(f.get());
	fseek(f.get(), 0, SEEK_SET);
	if (n <= 0 || size_t(n) > room) {
		injected_note("%s : %ld octets, %zu au plus", path.c_str(), n, room);
		return false;
	}
	return fread(dst, 1, size_t(n), f.get()) == size_t(n);
}

bool read_roles(const std::string &path, std::unordered_map<uint32_t, Injected::Role> &roles)
{
	File f(fopen(path.c_str(), "r"));
	if (!f) { injected_note("%s : absent (tools/roles_decor_test.py l'ecrit)", path.c_str()); return false; }
	static const struct { const char *name; Injected::Kind kind; } NAMES[] = {
		{ "sol", Injected::FLOOR }, { "paroi", Injected::WALL }, { "coin", Injected::CORNER },
		{ "cylindre", Injected::CYLINDER }, { "morceau", Injected::PIECE },
	};
	char line[256];
	while (fgets(line, sizeof line, f.get())) {
		unsigned addr = 0;
		char name[32] = {};
		int index = 0;
		if (line[0] == '#' || sscanf(line, "%x %31s %d", &addr, name, &index) != 3) continue;
		for (auto &k : NAMES)
			if (!strcmp(name, k.name)) roles[addr] = { k.kind, index };
	}
	return !roles.empty();
}

bool read_objects(const std::string &path, int (&objects)[Injected::PIECES])
{
	File f(fopen(path.c_str(), "r"));
	if (!f) { injected_note("%s : absent", path.c_str()); return false; }
	char line[256];
	int n = 0;
	while (fgets(line, sizeof line, f.get())) {
		int rank = 0, id = 0;
		if (line[0] == '#' || sscanf(line, "%d %d", &rank, &id) != 2 || rank < 0 || rank >= Injected::PIECES) continue;
		objects[rank] = id;
		n++;
	}
	return n == Injected::PIECES;
}

std::unique_ptr<Injected> load()
{
	const char *dir = getenv("VF3_SCENE");
	if (!dir || !*dir) return nullptr;
	std::string d(dir);
	if (d.back() != '/' && d.back() != '\\') d += '/';
	g_log = d + "injection.log";
	remove(g_log.c_str());   // (le journal est celui de ce lancement-ci)

	auto in = std::make_unique<Injected>();
	in->poly.assign(POLY_WORDS, 0);
	in->cull_lo.assign(CULL_LO_WORDS, 0);
	in->cull_hi.assign(CULL_HI_WORDS, 0);
	in->tex.assign(TEX_TEXELS, 0);
	// (chacun est lu, meme apres un echec : le journal nomme tout ce qui manque)
	bool ok = read_into(d + "polygones.bin", in->poly.data() + POLY_BASE, (POLY_WORDS - POLY_BASE) * 4);
	ok = read_into(d + "noeuds.bin", in->cull_lo.data() + CULL_LO_BASE, (CULL_LO_WORDS - CULL_LO_BASE) * 4) && ok;
	ok = read_into(d + "culling_haut.bin", in->cull_hi.data() + CULL_HI_BASE, (CULL_HI_WORDS - CULL_HI_BASE) * 4) && ok;
	ok = read_into(d + "planche.bin", in->tex.data(), TEX_TEXELS * 2) && ok;
	ok = read_roles(d + "roles.txt", in->roles) && ok;
	ok = read_objects(d + "objets.txt", in->objects) && ok;
	if (!ok) {
		injected_note("decor TEST : le dossier est incomplet, le decor de la borne reste tel quel");
		return nullptr;
	}
	if (File f{ fopen((d + "corps.txt").c_str(), "r") }) {
		char line[256];
		unsigned w = 0;
		while (fgets(line, sizeof line, f.get()))
			if (line[0] != '#' && sscanf(line, "%x", &w) == 1) in->box.push_back(w);
	}
	if (in->box.size() != size_t(Injected::BOX)) {
		injected_note("corps.txt : %zu mots au lieu de %d, la boite de contact de la borne est gardee", in->box.size(), Injected::BOX);
		in->box.clear();
	}
	injected_note("decor TEST lu : %zu modeles ranges", in->roles.size());
	return in;
}

} // namespace

void injected_note(const char *fmt, ...)
{
	char text[512];
	va_list ap;
	va_start(ap, fmt);
	vsnprintf(text, sizeof text, fmt, ap);
	va_end(ap);
	fprintf(stderr, "%s\n", text);
	if (g_log.empty()) return;
	if (File f{ fopen(g_log.c_str(), "a") }) fprintf(f.get(), "%s\n", text);
}

const Injected *injected_scene()
{
	static const std::unique_ptr<Injected> in = load();
	return in.get();
}

const uint32_t *injected_box()
{
	const Injected *in = injected_scene();
	return in && !in->box.empty() ? in->box.data() : nullptr;
}

} // namespace video
