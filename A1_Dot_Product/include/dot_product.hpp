#ifndef DOT_PRODUCT_HPP
#define DOT_PRODUCT_HPP

#include <cstddef>

namespace dotprod {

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

} // namespace dotprod

#endif // DOT_PRODUCT_HPP
