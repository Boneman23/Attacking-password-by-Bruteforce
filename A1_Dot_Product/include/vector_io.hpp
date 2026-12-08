#ifndef DOT_PRODUCT_VECTOR_IO_HPP
#define DOT_PRODUCT_VECTOR_IO_HPP

#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <new>
#include <stdexcept>
#include <string>

#ifdef _WIN32
#include <malloc.h>
#endif

#ifdef _OPENMP
#include <omp.h>
#endif

namespace dotprod {

/**
 * RAII 64-byte aligned buffer of double precision elements.
 * - Ensures cache-line (64B) and AVX2/AVX-512 alignment.
 * - Guarantees zero memory leaks across all code paths.
 */
class AlignedVector {
public:
    static constexpr std::size_t kAlignment = 64;

    AlignedVector() noexcept : data_(nullptr), size_(0) {}

    explicit AlignedVector(std::size_t n) : data_(nullptr), size_(n) {
        if (n == 0) {
            return;
        }
        const std::size_t bytes = n * sizeof(double);
#ifdef _WIN32
        data_ = static_cast<double*>(_aligned_malloc(bytes, kAlignment));
#else
        void* ptr = nullptr;
        if (posix_memalign(&ptr, kAlignment, bytes) == 0) {
            data_ = static_cast<double*>(ptr);
        }
#endif
        if (!data_) {
            throw std::bad_alloc();
        }
    }

    ~AlignedVector() {
        release();
    }

    AlignedVector(const AlignedVector&) = delete;
    AlignedVector& operator=(const AlignedVector&) = delete;

    AlignedVector(AlignedVector&& other) noexcept
        : data_(other.data_), size_(other.size_) {
        other.data_ = nullptr;
        other.size_ = 0;
    }

    AlignedVector& operator=(AlignedVector&& other) noexcept {
        if (this != &other) {
            release();
            data_ = other.data_;
            size_ = other.size_;
            other.data_ = nullptr;
            other.size_ = 0;
        }
        return *this;
    }

    double* data() noexcept { return data_; }
    const double* data() const noexcept { return data_; }
    std::size_t size() const noexcept { return size_; }

    double& operator[](std::size_t idx) noexcept { return data_[idx]; }
    const double& operator[](std::size_t idx) const noexcept { return data_[idx]; }

private:
    void release() noexcept {
        if (data_) {
#ifdef _WIN32
            _aligned_free(data_);
#else
            std::free(data_);
#endif
            data_ = nullptr;
            size_ = 0;
        }
    }

    double* data_;
    std::size_t size_;
};

/**
 * Stateless index-based SplitMix64 hash -> uniform double in [-1.0, 1.0].
 * Reference: Sebastiano Vigna (2015), "splitmix64.c", released under CC0 (Public Domain).
 * Using a stateless index hash ensures sequential and parallel initialization produce
 * bit-identical vectors without any shared RNG state or race conditions.
 */
inline double deterministic_value(std::uint64_t seed, std::size_t index) noexcept {
    std::uint64_t z = seed + static_cast<std::uint64_t>(index) * 0x9E3779B97F4A7C15ULL;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    z = z ^ (z >> 31);
    // Extract 53 bits for IEEE-754 double mantissa in [0, 1), then map to [-1, 1)
    const double unit = static_cast<double>(z >> 11) * (1.0 / 9007199254740992.0);
    return 2.0 * unit - 1.0;
}

/**
 * Sequential deterministic initialization of vectors a and b.
 */
inline void init_vectors_sequential(AlignedVector& a, AlignedVector& b, std::uint64_t seed = 42ULL) {
    if (a.size() != b.size()) {
        throw std::invalid_argument("Vector sizes must match in init_vectors_sequential");
    }
    const std::size_t n = a.size();
    double* pa = a.data();
    double* pb = b.data();
    for (std::size_t i = 0; i < n; ++i) {
        pa[i] = deterministic_value(seed, i);
        pb[i] = deterministic_value(seed ^ 0xA5A5A5A5A5A5A5A5ULL, i);
    }
}

/**
 * Parallel first-touch deterministic initialization of vectors a and b.
 * Produces exact bit-for-bit identical values to init_vectors_sequential.
 */
inline void init_vectors_parallel(AlignedVector& a, AlignedVector& b, int num_threads, std::uint64_t seed = 42ULL) {
    if (a.size() != b.size()) {
        throw std::invalid_argument("Vector sizes must match in init_vectors_parallel");
    }
    const std::size_t n = a.size();
    double* pa = a.data();
    double* pb = b.data();
#ifdef _OPENMP
    #pragma omp parallel for schedule(static) num_threads(num_threads)
    for (std::ptrdiff_t i = 0; i < static_cast<std::ptrdiff_t>(n); ++i) {
        const std::size_t idx = static_cast<std::size_t>(i);
        pa[idx] = deterministic_value(seed, idx);
        pb[idx] = deterministic_value(seed ^ 0xA5A5A5A5A5A5A5A5ULL, idx);
    }
#else
    (void)num_threads;
    init_vectors_sequential(a, b, seed);
#endif
}

/**
 * Load two vectors from a human-readable text file.
 * Format:
 *   Line 1: N [optional_expected_dot_product]
 *   Next N lines: a_i b_i
 */
inline bool load_vectors_text(const std::string& path,
                              AlignedVector& a,
                              AlignedVector& b,
                              double* expected_out = nullptr,
                              bool* has_expected_out = nullptr) {
    std::ifstream in(path);
    if (!in.is_open()) {
        return false;
    }

    std::string header_line;
    while (std::getline(in, header_line)) {
        // Skip empty lines or comment lines starting with '#'
        std::size_t first = header_line.find_first_not_of(" \t\r\n");
        if (first == std::string::npos || header_line[first] == '#') {
            continue;
        }
        break;
    }

    std::size_t n = 0;
    double expected = 0.0;
    bool has_expected = false;
    {
        std::size_t pos = 0;
        n = std::stoull(header_line, &pos);
        const std::size_t rest = header_line.find_first_not_of(" \t\r\n", pos);
        if (rest != std::string::npos && header_line[rest] != '#') {
            expected = std::stod(header_line.substr(rest));
            has_expected = true;
        }
    }

    a = AlignedVector(n);
    b = AlignedVector(n);
    for (std::size_t i = 0; i < n; ++i) {
        if (!(in >> a[i] >> b[i])) {
            return false;
        }
    }

    if (expected_out) {
        *expected_out = expected;
    }
    if (has_expected_out) {
        *has_expected_out = has_expected;
    }
    return true;
}

/**
 * Save two vectors to a binary file: [uint64_t N][N doubles of a][N doubles of b].
 */
inline bool save_vectors_binary(const std::string& path, const AlignedVector& a, const AlignedVector& b) {
    if (a.size() != b.size()) {
        return false;
    }
    std::ofstream out(path, std::ios::binary);
    if (!out.is_open()) {
        return false;
    }
    const std::uint64_t n = static_cast<std::uint64_t>(a.size());
    out.write(reinterpret_cast<const char*>(&n), sizeof(n));
    out.write(reinterpret_cast<const char*>(a.data()), static_cast<std::streamsize>(n * sizeof(double)));
    out.write(reinterpret_cast<const char*>(b.data()), static_cast<std::streamsize>(n * sizeof(double)));
    return out.good();
}

/**
 * Load two vectors from a binary file: [uint64_t N][N doubles of a][N doubles of b].
 */
inline bool load_vectors_binary(const std::string& path, AlignedVector& a, AlignedVector& b) {
    std::ifstream in(path, std::ios::binary);
    if (!in.is_open()) {
        return false;
    }
    std::uint64_t n = 0;
    if (!in.read(reinterpret_cast<char*>(&n), sizeof(n))) {
        return false;
    }
    a = AlignedVector(static_cast<std::size_t>(n));
    b = AlignedVector(static_cast<std::size_t>(n));
    in.read(reinterpret_cast<char*>(a.data()), static_cast<std::streamsize>(n * sizeof(double)));
    in.read(reinterpret_cast<char*>(b.data()), static_cast<std::streamsize>(n * sizeof(double)));
    return in.good();
}

} // namespace dotprod

#endif // DOT_PRODUCT_VECTOR_IO_HPP
