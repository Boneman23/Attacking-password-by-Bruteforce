#include "dot_product.hpp"

namespace dotprod {

double dot_seq_baseline(const double* a, const double* b, std::size_t n) noexcept {
    double sum = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
        sum += a[i] * b[i];
    }
    return sum;
}

double dot_seq_kahan(const double* a, const double* b, std::size_t n) noexcept {
    double sum = 0.0;
    double compensation = 0.0; // Running compensation for lost low-order bits
    for (std::size_t i = 0; i < n; ++i) {
        const double prod = a[i] * b[i];
        const double y = prod - compensation;
        const double t = sum + y;
        compensation = (t - sum) - y;
        sum = t;
    }
    return sum;
}

} // namespace dotprod
