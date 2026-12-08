#ifndef DOT_PRODUCT_HPP
#define DOT_PRODUCT_HPP

#include <cstddef>
#include <string>
#include <vector>

namespace dotprod {

// ============================================================================
// Sequential Implementations
// ============================================================================

/**
 * Standard left-to-right sequential dot product (O(N) time, O(1) extra memory).
 * Serves as the primary sequential baseline T_seq for Speedup and Efficiency.
 */
double dot_seq_baseline(const double* a, const double* b, std::size_t n) noexcept;

/**
 * Sequential dot product using Kahan compensated summation.
 * Reduces floating-point rounding error from O(N * eps) to O(eps) and serves
 * as the numerical accuracy reference when validating parallel reductions.
 */
double dot_seq_kahan(const double* a, const double* b, std::size_t n) noexcept;

// ============================================================================
// Parallel OpenMP Implementations
// ============================================================================

/**
 * Fine-grained atomic accumulation without agglomeration (anti-pattern benchmark).
 * Demonstrates synchronization bottleneck when updating shared scalar every element.
 */
double dot_omp_atomic(const double* a, const double* b, std::size_t n, int num_threads) noexcept;

/**
 * Unpadded shared partial-sum array (volatile per-iteration L1 store).
 * Demonstrates MESI cache-line False Sharing (8 doubles share one 64-byte line).
 */
double dot_omp_false_sharing(const double* a, const double* b, std::size_t n, int num_threads) noexcept;

/**
 * 64-byte cache-line padded partial-sum array (symmetric volatile per-iteration L1 store).
 * Eliminates False Sharing by placing each thread's accumulator on an exclusive cache line.
 */
double dot_omp_padded(const double* a, const double* b, std::size_t n, int num_threads) noexcept;

/**
 * OpenMP parallel reduction with static block mapping: schedule(static).
 * Keeps partial sums in private CPU registers and reduces once at region exit.
 */
double dot_omp_red_static(const double* a, const double* b, std::size_t n, int num_threads) noexcept;

/**
 * OpenMP parallel reduction with dynamic work-stealing chunks: schedule(dynamic, 65536).
 * Evaluates dynamic load balancing across heterogeneous P-cores and E-cores.
 */
double dot_omp_red_dynamic(const double* a, const double* b, std::size_t n, int num_threads) noexcept;

/**
 * OpenMP parallel reduction with guided decreasing chunks: schedule(guided, 4096).
 * Balances low scheduling overhead early with fine load balancing near completion.
 */
double dot_omp_red_guided(const double* a, const double* b, std::size_t n, int num_threads) noexcept;

/**
 * OpenMP multithreading + explicit SIMD vectorization on 64B-aligned buffers:
 * #pragma omp parallel for simd reduction(+:sum) aligned(a, b: 64) schedule(static)
 */
double dot_omp_simd_static(const double* a, const double* b, std::size_t n, int num_threads) noexcept;

// ============================================================================
// Kernel Registry & Runtime Query Helpers
// ============================================================================

struct KernelSpec {
    std::string name;
    std::string category;     // "sequential" or "openmp"
    std::string description;
    bool is_parallel;
    std::size_t max_recommended_n; // Safeguard for slow anti-patterns like omp_atomic
};

const std::vector<KernelSpec>& get_all_kernels();

/**
 * Execute a named kernel. Throws std::invalid_argument if kernel_name is unknown.
 */
double execute_kernel(const std::string& kernel_name,
                      const double* a,
                      const double* b,
                      std::size_t n,
                      int num_threads);

int get_omp_max_threads() noexcept;
int get_omp_version() noexcept;

} // namespace dotprod

#endif // DOT_PRODUCT_HPP
