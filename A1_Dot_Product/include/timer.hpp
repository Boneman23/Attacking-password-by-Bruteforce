#ifndef DOT_PRODUCT_TIMER_HPP
#define DOT_PRODUCT_TIMER_HPP

#include <chrono>

namespace dotprod {

/**
 * High-resolution monotonic stopwatch using std::chrono::steady_clock.
 * Suitable for accurately separating Allocation/Init, I/O, Compute, and Total time.
 */
class Stopwatch {
public:
    using clock_t = std::chrono::steady_clock;

    Stopwatch() : start_(clock_t::now()) {}

    void reset() {
        start_ = clock_t::now();
    }

    double elapsed_ms() const {
        const auto now = clock_t::now();
        return std::chrono::duration<double, std::milli>(now - start_).count();
    }

    double elapsed_sec() const {
        const auto now = clock_t::now();
        return std::chrono::duration<double>(now - start_).count();
    }

private:
    clock_t::time_point start_;
};

/**
 * Breakdown of execution time by scope/phase (in milliseconds).
 */
struct PhaseTimings {
    double alloc_ms   = 0.0; // Memory allocation time
    double init_ms    = 0.0; // Data generation / initialization time
    double io_ms      = 0.0; // File input/output time (if reading/writing files)
    double compute_ms = 0.0; // Pure dot-product kernel execution time
    double total_ms   = 0.0; // End-to-end wall-clock time
};

} // namespace dotprod

#endif // DOT_PRODUCT_TIMER_HPP
