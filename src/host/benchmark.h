// Display > Benchmark: what the game costs the computer while it's played, for the panel at the right of the picture
// (menu.h's bench_figures; the pictures a second are the host's own count, main.cpp). All three are the game's share,
// not the whole computer's:
// - cpu: its processor time out of every logical processor's, as Task Manager counts it (one thread flat out on a
//   16-thread CPU is about 6%, so a low figure doesn't say that no thread is the limit);
// - ram: what it holds in physical memory;
// - gpu: on the graphics chip's busiest engine (3D, copy, video...), as Task Manager's process list has it.
#pragma once
#include <condition_variable>
#include <cstdint>
#include <mutex>
#include <thread>

namespace benchmark {

struct sample
{
	double cpu = -1, gpu = -1;   // percent, 0 to 100; -1 not known (the first second, or this system doesn't say)
	uint64_t ram = 0;            // bytes; 0 not known
};

// Measures once a second on a thread of its own: reading Windows' GPU counters can take several milliseconds, which
// the game's loop doesn't have. No thread, and nothing measured, while it's off.
class sampler
{
public:
	sampler() = default;
	~sampler() { run(false); }
	sampler(const sampler &) = delete;
	sampler &operator=(const sampler &) = delete;
	void run(bool on);       // (called at each pass: does nothing when it's so already)
	sample latest() const;

private:
	void loop();
	std::thread m_thread;
	mutable std::mutex m_lock;
	std::condition_variable m_wake;
	bool m_stop = false;     // (under m_lock, as m_latest)
	sample m_latest;
};

}
