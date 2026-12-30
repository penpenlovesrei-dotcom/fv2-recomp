// What the game costs the computer (benchmark.h): Windows, Linux (the Steam Deck) and macOS.
#ifdef _WIN32
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif
#define WIN32_LEAN_AND_MEAN
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <pdh.h>
#include <pdhmsg.h>
#include <psapi.h>
#else
#include <sys/resource.h>
#include <unistd.h>
#endif
#ifdef __APPLE__
#include <mach/mach.h>
#endif
#include "benchmark.h"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cwchar>
#include <map>
#include <string>
#include <vector>

namespace benchmark {

namespace {

// the processor time the game has used since it started, all its threads', in seconds; -1 not known
double cpu_seconds()
{
#ifdef _WIN32
	FILETIME created, ended, kernel, user;
	if (!GetProcessTimes(GetCurrentProcess(), &created, &ended, &kernel, &user)) return -1;
	auto s = [](const FILETIME &t) { return double(uint64_t(t.dwHighDateTime) << 32 | t.dwLowDateTime) / 1e7; };
	return s(kernel) + s(user);
#else
	struct rusage u;
	if (getrusage(RUSAGE_SELF, &u) != 0) return -1;
	auto s = [](const struct timeval &t) { return double(t.tv_sec) + double(t.tv_usec) / 1e6; };
	return s(u.ru_utime) + s(u.ru_stime);
#endif
}

int processors()
{
#ifdef _WIN32
	return std::max(1, int(GetActiveProcessorCount(ALL_PROCESSOR_GROUPS)));   // (more than 64: every group's)
#else
	return std::max(1, int(std::thread::hardware_concurrency()));
#endif
}

uint64_t ram_bytes()
{
#ifdef _WIN32
	PROCESS_MEMORY_COUNTERS m{};
	m.cb = sizeof m;
	return GetProcessMemoryInfo(GetCurrentProcess(), &m, sizeof m) ? uint64_t(m.WorkingSetSize) : 0;   // (kernel32's own: psapi.h, PSAPI_VERSION 2)
#elif defined(__APPLE__)
	mach_task_basic_info i{};
	mach_msg_type_number_t n = MACH_TASK_BASIC_INFO_COUNT;
	return task_info(mach_task_self(), MACH_TASK_BASIC_INFO, reinterpret_cast<task_info_t>(&i), &n) == KERN_SUCCESS ? uint64_t(i.resident_size) : 0;
#else
	unsigned long long all = 0, resident = 0;
	if (FILE *f = fopen("/proc/self/statm", "r")) {
		if (fscanf(f, "%llu %llu", &all, &resident) != 2) resident = 0;
		fclose(f);
	}
	return uint64_t(resident) * uint64_t(sysconf(_SC_PAGESIZE));
#endif
}

#ifdef _WIN32
// Windows' "GPU Engine" counters (Windows 10 1709 on), an instance for each process and engine:
//   pid_1234_luid_0x00000000_0x0000C5B4_phys_0_eng_0_engtype_3D
// The game's own are added up engine by engine, and the busiest engine is the figure. pdh.dll is loaded here rather
// than linked, so the game starts without it; the counter's path is the English one, which works in every language.
class gpu_meter
{
public:
	gpu_meter()
	{
		m_dll = LoadLibraryExA("pdh.dll", nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
		if (!m_dll) return;
		m_open = get<decltype(m_open)>("PdhOpenQueryW");
		m_add = get<decltype(m_add)>("PdhAddEnglishCounterW");
		m_collect = get<decltype(m_collect)>("PdhCollectQueryData");
		m_array = get<decltype(m_array)>("PdhGetFormattedCounterArrayW");
		m_close = get<decltype(m_close)>("PdhCloseQuery");
		if (!m_open || !m_add || !m_collect || !m_array || !m_close) return;
		if (m_open(nullptr, 0, &m_query) != ERROR_SUCCESS) { m_query = nullptr; return; }
		if (m_add(m_query, L"\\GPU Engine(*)\\Utilization Percentage", 0, &m_counter) != ERROR_SUCCESS) { m_counter = nullptr; return; }
		m_collect(m_query);   // (a rate: the first figure comes with the second reading)
	}
	~gpu_meter()
	{
		if (m_query) m_close(m_query);
		if (m_dll) FreeLibrary(m_dll);
	}
	gpu_meter(const gpu_meter &) = delete;
	gpu_meter &operator=(const gpu_meter &) = delete;
	double read()
	{
		if (!m_counter || m_collect(m_query) != ERROR_SUCCESS) return -1;
		DWORD size = 0, count = 0;
		if (m_array(m_counter, PDH_FMT_DOUBLE, &size, &count, nullptr) != PDH_STATUS(PDH_MORE_DATA) || !size) return -1;
		std::vector<uint8_t> buf(size);
		auto *items = reinterpret_cast<PDH_FMT_COUNTERVALUE_ITEM_W *>(buf.data());
		if (m_array(m_counter, PDH_FMT_DOUBLE, &size, &count, items) != ERROR_SUCCESS) return -1;
		const std::wstring mine = L"pid_" + std::to_wstring(GetCurrentProcessId()) + L"_";
		std::map<std::wstring, double> engines;
		for (DWORD i = 0; i < count; i++) {
			const PDH_FMT_COUNTERVALUE &v = items[i].FmtValue;
			if (v.CStatus != DWORD(PDH_CSTATUS_VALID_DATA) && v.CStatus != DWORD(PDH_CSTATUS_NEW_DATA)) continue;
			if (std::wcsncmp(items[i].szName, mine.c_str(), mine.size()) != 0) continue;
			engines[items[i].szName + mine.size()] += v.doubleValue;
		}
		double most = 0;
		for (const auto &e : engines) most = std::max(most, e.second);
		return std::min(most, 100.0);
	}

private:
	template <typename F> F get(const char *name) { return reinterpret_cast<F>(reinterpret_cast<void *>(GetProcAddress(m_dll, name))); }
	HMODULE m_dll = nullptr;
	PDH_HQUERY m_query = nullptr;
	PDH_HCOUNTER m_counter = nullptr;
	decltype(&PdhOpenQueryW) m_open = nullptr;
	decltype(&PdhAddEnglishCounterW) m_add = nullptr;
	decltype(&PdhCollectQueryData) m_collect = nullptr;
	decltype(&PdhGetFormattedCounterArrayW) m_array = nullptr;
	decltype(&PdhCloseQuery) m_close = nullptr;
};
#else
// Linux: amdgpu's own figure (the Steam Deck's), the whole chip's and not only the game's. Other drivers, and macOS,
// have none that a program may read: not known.
class gpu_meter
{
public:
	double read()
	{
#ifdef __linux__
		for (int i = 0; i < 8; i++) {
			const std::string path = "/sys/class/drm/card" + std::to_string(i) + "/device/gpu_busy_percent";
			if (FILE *f = fopen(path.c_str(), "r")) {
				int v = -1;
				const bool ok = fscanf(f, "%d", &v) == 1;
				fclose(f);
				if (ok) return std::clamp(v, 0, 100);
			}
		}
#endif
		return -1;
	}
};
#endif

} // namespace

void sampler::run(bool on)
{
	if (on == m_thread.joinable()) return;
	if (on) {
		m_stop = false;   // (no thread yet: no lock needed)
		m_latest = {};
		m_thread = std::thread([this] { loop(); });
	} else {
		{
			std::lock_guard<std::mutex> l(m_lock);
			m_stop = true;
		}
		m_wake.notify_all();
		m_thread.join();
	}
}

sample sampler::latest() const
{
	std::lock_guard<std::mutex> l(m_lock);
	return m_latest;
}

void sampler::loop()
{
	using clock = std::chrono::steady_clock;
	gpu_meter gpu;
	const int cores = processors();
	double cpu_was = cpu_seconds();
	clock::time_point t_was = clock::now();
	std::unique_lock<std::mutex> l(m_lock);
	m_latest.ram = ram_bytes();   // (known at once; the two rates after a second)
	while (!m_wake.wait_for(l, std::chrono::seconds(1), [this] { return m_stop; })) {
		l.unlock();   // (measured without the lock: latest() never waits for it)
		sample s;
		const double cpu_now = cpu_seconds();
		const clock::time_point t_now = clock::now();
		const double secs = std::chrono::duration<double>(t_now - t_was).count();
		if (cpu_was >= 0 && cpu_now >= 0 && secs > 0) s.cpu = std::clamp(100.0 * (cpu_now - cpu_was) / (secs * cores), 0.0, 100.0);
		cpu_was = cpu_now;
		t_was = t_now;
		s.ram = ram_bytes();
		s.gpu = gpu.read();
		l.lock();
		m_latest = s;
	}
}

}
