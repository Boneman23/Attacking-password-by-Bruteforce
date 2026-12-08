#include "dot_product.hpp"

#include <algorithm>
#include <stdexcept>
#include <vector>

#ifdef _OPENMP
#include <omp.h>
#endif

namespace dotprod {

namespace {

/**
 * 64-byte aligned accumulator cell so each thread occupies a distinct hardware cache line.
 * Uses volatile symmetrically with dot_omp_false_sharing so -O3 does not hoist memory
 * stores into registers, isolating the pure 64-byte cache-line MESI coherence effect.
 */
struct alignas(64) CacheLineAlignedCell {
    volatile double value = 0.0;
    char padding[64 - sizeof(double)]{};
};

struct UnpaddedCell {
    volatile double value = 0.0;
};

int sanitize_threads(int num_threads) noexcept {
#ifdef _OPENMP
    if (num_threads <= 0) {
        return omp_get_max_threads();
    }
    return num_threads;
#else
    (void)num_threads;
    return 1;
#endif
}

} // namespace

double dot_omp_atomic(const double* a, const double* b, std::size_t n, int num_threads) noexcept {
    if (n == 0) {
        return 0.0;
    }
    const int threads = sanitize_threads(num_threads);
    double sum = 0.0;
#ifdef _OPENMP
    #pragma omp parallel for schedule(static) num_threads(threads)
    for (std::size_t i = 0; i < n; ++i) {
        const double prod = a[i] * b[i];
        #pragma omp atomic
        sum += prod;
    }
#else
    (void)threads;
    sum = dot_seq_baseline(a, b, n);
#endif
    return sum;
}

double dot_omp_false_sharing(const double* a, const double* b, std::size_t n, int num_threads) noexcept {
    if (n == 0) {
        return 0.0;
    }
    const int threads = sanitize_threads(num_threads);
    std::vector<UnpaddedCell> partial(static_cast<std::size_t>(threads));

#ifdef _OPENMP
    #pragma omp parallel num_threads(threads)
    {
        const int tid = omp_get_thread_num();
        partial[static_cast<std::size_t>(tid)].value = 0.0;

        #pragma omp for schedule(static)
        for (std::size_t i = 0; i < n; ++i) {
            partial[static_cast<std::size_t>(tid)].value =
                partial[static_cast<std::size_t>(tid)].value + a[i] * b[i];
        }
    }
#else
    partial[0].value = dot_seq_baseline(a, b, n);
#endif

    double total = 0.0;
    for (int t = 0; t < threads; ++t) {
        total += partial[static_cast<std::size_t>(t)].value;
    }
    return total;
}

double dot_omp_padded(const double* a, const double* b, std::size_t n, int num_threads) noexcept {
    if (n == 0) {
        return 0.0;
    }
    const int threads = sanitize_threads(num_threads);
    std::vector<CacheLineAlignedCell> partial(static_cast<std::size_t>(threads));

#ifdef _OPENMP
    #pragma omp parallel num_threads(threads)
    {
        const int tid = omp_get_thread_num();
        partial[static_cast<std::size_t>(tid)].value = 0.0;

        #pragma omp for schedule(static)
        for (std::size_t i = 0; i < n; ++i) {
            partial[static_cast<std::size_t>(tid)].value =
                partial[static_cast<std::size_t>(tid)].value + a[i] * b[i];
        }
    }
#else
    partial[0].value = dot_seq_baseline(a, b, n);
#endif

    double total = 0.0;
    for (int t = 0; t < threads; ++t) {
        total += partial[static_cast<std::size_t>(t)].value;
    }
    return total;
}

double dot_omp_red_static(const double* a, const double* b, std::size_t n, int num_threads) noexcept {
    if (n == 0) {
        return 0.0;
    }
    const int threads = sanitize_threads(num_threads);
    double sum = 0.0;
#ifdef _OPENMP
    #pragma omp parallel for reduction(+:sum) schedule(static) num_threads(threads)
    for (std::size_t i = 0; i < n; ++i) {
        sum += a[i] * b[i];
    }
#else
    (void)threads;
    sum = dot_seq_baseline(a, b, n);
#endif
    return sum;
}

double dot_omp_red_dynamic(const double* a, const double* b, std::size_t n, int num_threads) noexcept {
    if (n == 0) {
        return 0.0;
    }
    const int threads = sanitize_threads(num_threads);
    double sum = 0.0;
#ifdef _OPENMP
    // Chunk size 65536 doubles (~1 MiB across vectors a & b) amortizes queue contention
    #pragma omp parallel for reduction(+:sum) schedule(dynamic, 65536) num_threads(threads)
    for (std::size_t i = 0; i < n; ++i) {
        sum += a[i] * b[i];
    }
#else
    (void)threads;
    sum = dot_seq_baseline(a, b, n);
#endif
    return sum;
}

double dot_omp_red_guided(const double* a, const double* b, std::size_t n, int num_threads) noexcept {
    if (n == 0) {
        return 0.0;
    }
    const int threads = sanitize_threads(num_threads);
    double sum = 0.0;
#ifdef _OPENMP
    #pragma omp parallel for reduction(+:sum) schedule(guided, 4096) num_threads(threads)
    for (std::size_t i = 0; i < n; ++i) {
        sum += a[i] * b[i];
    }
#else
    (void)threads;
    sum = dot_seq_baseline(a, b, n);
#endif
    return sum;
}

double dot_omp_simd_static(const double* a, const double* b, std::size_t n, int num_threads) noexcept {
    if (n == 0) {
        return 0.0;
    }
    const int threads = sanitize_threads(num_threads);
    double sum = 0.0;
#ifdef _OPENMP
    #pragma omp parallel for simd reduction(+:sum) aligned(a, b: 64) schedule(static) num_threads(threads)
    for (std::size_t i = 0; i < n; ++i) {
        sum += a[i] * b[i];
    }
#else
    (void)threads;
    sum = dot_seq_baseline(a, b, n);
#endif
    return sum;
}

const std::vector<KernelSpec>& get_all_kernels() {
    static const std::vector<KernelSpec> specs = {
        {"seq_baseline",      "sequential", "Sequential single-accumulator loop",                        false, 0},
        {"seq_kahan",         "sequential", "Sequential Kahan compensated summation (accuracy ref)",     false, 0},
        {"omp_atomic",        "openmp",     "OpenMP fine-grained #pragma omp atomic (no agglomeration)", true,  1000000},
        {"omp_false_sharing", "openmp",     "OpenMP unpadded shared array (64B cache-line false share)", true,  10000000},
        {"omp_padded",        "openmp",     "OpenMP 64B alignas(64) padded array (no false sharing)",    true,  10000000},
        {"omp_red_static",    "openmp",     "OpenMP reduction(+:sum) with schedule(static)",             true,  0},
        {"omp_red_dynamic",   "openmp",     "OpenMP reduction(+:sum) with schedule(dynamic, 65536)",     true,  0},
        {"omp_red_guided",    "openmp",     "OpenMP reduction(+:sum) with schedule(guided, 4096)",       true,  0},
        {"omp_simd_static",   "openmp",     "OpenMP parallel for simd reduction(+:sum) aligned(64)",     true,  0}
    };
    return specs;
}

double execute_kernel(const std::string& kernel_name,
                      const double* a,
                      const double* b,
                      std::size_t n,
                      int num_threads) {
    if (kernel_name == "seq_baseline")      return dot_seq_baseline(a, b, n);
    if (kernel_name == "seq_kahan")         return dot_seq_kahan(a, b, n);
    if (kernel_name == "omp_atomic")        return dot_omp_atomic(a, b, n, num_threads);
    if (kernel_name == "omp_false_sharing") return dot_omp_false_sharing(a, b, n, num_threads);
    if (kernel_name == "omp_padded")        return dot_omp_padded(a, b, n, num_threads);
    if (kernel_name == "omp_red_static")    return dot_omp_red_static(a, b, n, num_threads);
    if (kernel_name == "omp_red_dynamic")   return dot_omp_red_dynamic(a, b, n, num_threads);
    if (kernel_name == "omp_red_guided")    return dot_omp_red_guided(a, b, n, num_threads);
    if (kernel_name == "omp_simd_static")   return dot_omp_simd_static(a, b, n, num_threads);
    throw std::invalid_argument("Unknown kernel name: " + kernel_name);
}

int get_omp_max_threads() noexcept {
#ifdef _OPENMP
    return omp_get_max_threads();
#else
    return 1;
#endif
}

int get_omp_version() noexcept {
#ifdef _OPENMP
    return _OPENMP;
#else
    return 0;
#endif
}

} // namespace dotprod
