/*
 * test_generator.c -- Kiểm thử module Generator (của TV1)
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Thanh Cương (TV1)
 *
 * Test độc lập, không cần OpenMP.
 * Biên dịch: xem README_TV1.md
 */
#include <stdio.h>
#include <string.h>
#include <stdint.h>

#include "common.h"      /* MAX_PASSWORD_LENGTH */
#include "generator.h"

static int g_pass = 0;
static int g_fail = 0;

#define CHECK(cond, msg) do {                               \
    if (cond) { g_pass++; }                                 \
    else { g_fail++; printf("  [FAIL] %s\n", (msg)); }      \
} while (0)

/* So khớp chuỗi sinh ra với giá trị kỳ vọng. */
static void expect_gen(uint64_t idx, const char *charset, int L,
                       const char *expect) {
    char out[MAX_PASSWORD_LENGTH + 1];
    int ok = generate_password(idx, charset, L, out);
    char msg[128];
    snprintf(msg, sizeof(msg), "generate(%llu) mong '%s' nhan '%s'",
             (unsigned long long)idx, expect, ok ? out : "(loi)");
    CHECK(ok && strcmp(out, expect) == 0, msg);
}

static void test_calculate_search_space(void) {
    printf("-- calculate_search_space\n");
    uint64_t n = 0;

    CHECK(calculate_search_space(&n, 10, 3) && n == 1000ULL,   "10^3 = 1000");
    CHECK(calculate_search_space(&n, 2, 10) && n == 1024ULL,   "2^10 = 1024");
    CHECK(calculate_search_space(&n, 1, 5)  && n == 1ULL,      "1^5 = 1");
    CHECK(calculate_search_space(&n, 62, 10) &&
          n == 839299365868340224ULL,                         "62^10 vua khit uint64");

    /* Tràn: 62^11 > UINT64_MAX => phải trả 0 */
    CHECK(calculate_search_space(&n, 62, 11) == 0,            "62^11 tran -> 0");
    /* Tham số sai */
    CHECK(calculate_search_space(&n, 0, 3)  == 0,             "charset_size 0 -> 0");
    CHECK(calculate_search_space(&n, 10, 0) == 0,             "length 0 -> 0");
    CHECK(calculate_search_space(&n, 10, MAX_PASSWORD_LENGTH + 1) == 0,
                                                              "length > MAX -> 0");
    CHECK(calculate_search_space(NULL, 10, 3) == 0,          "total NULL -> 0");
}

static void test_generate_basic(void) {
    printf("-- generate_password: vi du trong tai lieu\n");
    const char *d = "0123456789";
    expect_gen(0,   d, 3, "000");
    expect_gen(7,   d, 3, "007");
    expect_gen(42,  d, 3, "042");
    expect_gen(999, d, 3, "999");
}

static void test_generate_edge(void) {
    printf("-- generate_password: bien va ngoai mien\n");
    char out[MAX_PASSWORD_LENGTH + 1];

    /* L = 1 */
    expect_gen(0, "ab", 1, "a");
    expect_gen(1, "ab", 1, "b");
    CHECK(generate_password(2, "ab", 1, out) == 0, "index 2 >= 2^1 -> 0");

    /* charset 1 ky tu: chi index 0 hop le */
    expect_gen(0, "x", 4, "xxxx");
    CHECK(generate_password(1, "x", 4, out) == 0, "index 1 >= 1^4 -> 0");

    /* index ngay bien tren cua khong gian */
    CHECK(generate_password(1000, "0123456789", 3, out) == 0,
                                                 "index 1000 = 10^3 -> 0");

    /* tham so sai */
    CHECK(generate_password(0, NULL, 3, out) == 0, "charset NULL -> 0");
    CHECK(generate_password(0, "abc", 3, NULL) == 0, "out NULL -> 0");
    CHECK(generate_password(0, "abc", 0, out) == 0, "length 0 -> 0");
}

/* Kiểm tra toàn vẹn: với không gian nhỏ, mọi index sinh ra chuỗi khác
 * nhau và đúng thứ tự cơ số (ký tự cuối chạy nhanh nhất). */
static void test_generate_full_space(void) {
    printf("-- generate_password: duyet du khong gian abc^2\n");
    const char *cs = "abc";   /* C = 3, L = 2 => N = 9 */
    const char *expect[9] = {
        "aa","ab","ac","ba","bb","bc","ca","cb","cc"
    };
    char out[MAX_PASSWORD_LENGTH + 1];
    int all_ok = 1;
    for (uint64_t i = 0; i < 9; i++) {
        if (!generate_password(i, cs, 2, out) || strcmp(out, expect[i]) != 0) {
            all_ok = 0;
            printf("  [FAIL] i=%llu mong '%s' nhan '%s'\n",
                   (unsigned long long)i, expect[i], out);
        }
    }
    CHECK(all_ok, "abc^2 anh xa dung toan bo");
    CHECK(generate_password(9, cs, 2, out) == 0, "index 9 = 3^2 -> 0");
}

int main(void) {
    printf("=== TEST GENERATOR (TV1) ===\n");
    test_calculate_search_space();
    test_generate_basic();
    test_generate_edge();
    test_generate_full_space();

    printf("----------------------------\n");
    printf("PASS = %d, FAIL = %d\n", g_pass, g_fail);
    return g_fail == 0 ? 0 : 1;
}
