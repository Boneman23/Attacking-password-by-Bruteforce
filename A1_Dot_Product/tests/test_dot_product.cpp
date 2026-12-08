#include "dot_product.hpp"
#include "timer.hpp"
#include "vector_io.hpp"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

namespace {

int g_failures = 0;

void check_true(bool cond, const char* expr, int line, const std::string& msg) {
    if (!cond) {
        std::cerr << "[FAIL] Line " << line << ": " << expr << " (" << msg << ")\n";
        ++g_failures;
    }
}

void check_near(double actual, double expected, double tol, const char* label, int line) {
    const double diff = std::fabs(actual - expected);
    if (!(diff <= tol)) {
        std::cerr << "[FAIL] Line " << line << " [" << label << "]: actual=" << actual
                  << ", expected=" << expected << ", diff=" << diff << " > tol=" << tol << "\n";
        ++g_failures;
    }
}

#define CHECK_TRUE(cond, msg) check_true((cond), #cond, __LINE__, (msg))
#define CHECK_NEAR(actual, expected, tol, label) check_near((actual), (expected), (tol), (label), __LINE__)

void test_alignment_and_edge_cases() {
    std::cout << "Running test_alignment_and_edge_cases...\n";

    // N = 0 edge case
    dotprod::AlignedVector empty_a(0), empty_b(0);
    CHECK_NEAR(dotprod::dot_seq_baseline(empty_a.data(), empty_b.data(), 0), 0.0, 0.0, "empty baseline");
    CHECK_NEAR(dotprod::dot_seq_kahan(empty_a.data(), empty_b.data(), 0), 0.0, 0.0, "empty kahan");

    // 64-byte alignment check
    dotprod::AlignedVector a(1024), b(1024);
    const auto addr_a = reinterpret_cast<std::uintptr_t>(a.data());
    const auto addr_b = reinterpret_cast<std::uintptr_t>(b.data());
    CHECK_TRUE(addr_a % 64 == 0, "Vector a must be 64-byte aligned");
    CHECK_TRUE(addr_b % 64 == 0, "Vector b must be 64-byte aligned");

    // N = 1 edge case
    a[0] = -3.5;
    b[0] = 4.0;
    CHECK_NEAR(dotprod::dot_seq_baseline(a.data(), b.data(), 1), -14.0, 1e-15, "single element baseline");
    CHECK_NEAR(dotprod::dot_seq_kahan(a.data(), b.data(), 1), -14.0, 1e-15, "single element kahan");
}

void test_closed_form_identities() {
    std::cout << "Running test_closed_form_identities...\n";

    const std::size_t n = 2000;
    dotprod::AlignedVector a(n), b(n);
    for (std::size_t i = 0; i < n; ++i) {
        a[i] = static_cast<double>(i + 1);
        b[i] = static_cast<double>(i + 1);
    }
    // sum_{k=1..n} k^2 = n(n+1)(2n+1)/6 = 2000 * 2001 * 4001 / 6 = 2668667000
    const double expected = 2668667000.0;
    CHECK_NEAR(dotprod::dot_seq_baseline(a.data(), b.data(), n), expected, 1e-6, "sum of squares baseline");
    CHECK_NEAR(dotprod::dot_seq_kahan(a.data(), b.data(), n), expected, 1e-9, "sum of squares kahan");
}

void test_kahan_numerical_precision() {
    std::cout << "Running test_kahan_numerical_precision...\n";

    // Ill-conditioned series: 1e14 + 10000 * 1.0 - 1e14 = 10000.0
    const std::size_t n = 10002;
    dotprod::AlignedVector a(n), b(n);
    a[0] = 1.0e14;
    b[0] = 1.0;
    for (std::size_t i = 1; i + 1 < n; ++i) {
        a[i] = 1.0;
        b[i] = 1.0;
    }
    a[n - 1] = -1.0e14;
    b[n - 1] = 1.0;

    const double kahan_val = dotprod::dot_seq_kahan(a.data(), b.data(), n);
    CHECK_NEAR(kahan_val, 10000.0, 1e-6, "Kahan compensated summation retains accuracy");
}

void test_sample_files_and_binary_io(const std::string& data_dir) {
    std::cout << "Running test_sample_files_and_binary_io...\n";

    const std::vector<std::string> files = {
        data_dir + "/sample_small_10.txt",
        data_dir + "/sample_ortho_8.txt",
        data_dir + "/sample_fractional_6.txt"
    };

    for (const auto& f : files) {
        dotprod::AlignedVector a, b;
        double expected = 0.0;
        bool has_expected = false;
        const bool ok = dotprod::load_vectors_text(f, a, b, &expected, &has_expected);
        CHECK_TRUE(ok, "Failed to load sample file: " + f);
        CHECK_TRUE(has_expected, "Expected reference dot product in header: " + f);
        if (ok && has_expected) {
            CHECK_NEAR(dotprod::dot_seq_baseline(a.data(), b.data(), a.size()), expected, 1e-12, f.c_str());
            CHECK_NEAR(dotprod::dot_seq_kahan(a.data(), b.data(), a.size()), expected, 1e-12, f.c_str());
        }
    }

    // Binary I/O round-trip test
    dotprod::AlignedVector src_a(257), src_b(257);
    dotprod::init_vectors_sequential(src_a, src_b, 12345ULL);

    const std::string tmp_bin = data_dir + "/test_roundtrip_tmp.bin";
    CHECK_TRUE(dotprod::save_vectors_binary(tmp_bin, src_a, src_b), "save_vectors_binary");

    dotprod::AlignedVector dst_a, dst_b;
    CHECK_TRUE(dotprod::load_vectors_binary(tmp_bin, dst_a, dst_b), "load_vectors_binary");
    CHECK_TRUE(dst_a.size() == src_a.size(), "binary loaded size match");

    bool bit_equal = (dst_a.size() == src_a.size());
    for (std::size_t i = 0; bit_equal && i < src_a.size(); ++i) {
        if (dst_a[i] != src_a[i] || dst_b[i] != src_b[i]) {
            bit_equal = false;
        }
    }
    CHECK_TRUE(bit_equal, "binary I/O round-trip bit-exactness");
    std::remove(tmp_bin.c_str());
}

void test_deterministic_init_consistency() {
    std::cout << "Running test_deterministic_init_consistency...\n";

    const std::size_t n = 4096;
    dotprod::AlignedVector seq_a(n), seq_b(n);
    dotprod::AlignedVector par_a(n), par_b(n);

    dotprod::init_vectors_sequential(seq_a, seq_b, 2026ULL);
    dotprod::init_vectors_parallel(par_a, par_b, 4, 2026ULL);

    bool identical = true;
    for (std::size_t i = 0; i < n; ++i) {
        if (seq_a[i] != par_a[i] || seq_b[i] != par_b[i]) {
            identical = false;
            break;
        }
    }
    CHECK_TRUE(identical, "Sequential and parallel deterministic initialization must match bit-for-bit");
}

} // namespace

int main(int argc, char** argv) {
    const std::string data_dir = (argc > 1) ? argv[1] : "data";

    dotprod::Stopwatch sw;
    test_alignment_and_edge_cases();
    test_closed_form_identities();
    test_kahan_numerical_precision();
    test_sample_files_and_binary_io(data_dir);
    test_deterministic_init_consistency();

    if (g_failures == 0) {
        std::cout << "[PASS] All sequential & I/O unit tests passed in "
                  << sw.elapsed_ms() << " ms.\n";
        return 0;
    }
    std::cerr << "[FAIL] " << g_failures << " test(s) failed.\n";
    return 1;
}
