/*
 * test_sequential.c -- Kiểm thử Sequential Brute Force (của TV1)
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Thanh Cương (TV1)
 *
 * Mô hình hash (MD5): test dựng target_hash = MD5(mật khẩu gốc) rồi đưa cho
 * brute-force dò. Test độc lập, không cần OpenMP.
 * Biên dịch: xem README_TV1.md
 */
#include <stdio.h>
#include <string.h>
#include <stdint.h>

#include "common.h"
#include "sequential.h"
#include "hash.h"

static int g_pass = 0;
static int g_fail = 0;

#define CHECK(cond, msg) do {                               \
    if (cond) { g_pass++; }                                 \
    else { g_fail++; printf("  [FAIL] %s\n", (msg)); }      \
} while (0)

/* Dựng cấu hình: target_hash = MD5(password). Brute-force không nhận chuỗi rõ. */
static SearchConfig make_cfg(const char *charset, const char *password, int L) {
    SearchConfig c;
    c.charset         = charset;
    password_hash(password, c.target_hash);   /* MD5 của mật khẩu gốc */
    c.password_length = L;
    c.num_threads     = 1;   /* sequential bỏ qua */
    c.chunk_size      = 0;
    return c;
}

/* charset "0123456789", L = 3 => N = 1000.
 * Baseline exhaustive: attempts luôn = 1000, không phụ thuộc vị trí. */
static void test_found_positions(void) {
    printf("-- mat khau o dau / giua / cuoi (do qua MD5)\n");
    const char *d = "0123456789";

    SearchConfig c0 = make_cfg(d, "000", 3);   /* dau  */
    Result r0 = run_sequential(&c0);
    CHECK(r0.found == 1 && r0.found_index == 0   && r0.attempts == 1000,
          "MD5('000') -> found_index 0, attempts 1000");

    SearchConfig c1 = make_cfg(d, "042", 3);   /* giua */
    Result r1 = run_sequential(&c1);
    CHECK(r1.found == 1 && r1.found_index == 42  && r1.attempts == 1000,
          "MD5('042') -> found_index 42, attempts 1000");

    SearchConfig c2 = make_cfg(d, "999", 3);   /* cuoi */
    Result r2 = run_sequential(&c2);
    CHECK(r2.found == 1 && r2.found_index == 999 && r2.attempts == 1000,
          "MD5('999') -> found_index 999, attempts 1000");

    CHECK(r0.elapsed_time >= 0.0 && r1.elapsed_time >= 0.0 &&
          r2.elapsed_time >= 0.0, "elapsed_time khong am");
}

/* MD5 của mật khẩu NGOÀI không gian charset => không ứng viên nào trùng =>
 * duyệt hết N vẫn không thấy: found = 0, attempts = N. */
static void test_not_found(void) {
    printf("-- hash khong co ung vien nao khop\n");
    const char *d = "0123456789";
    SearchConfig c = make_cfg(d, "00a", 3);   /* 'a' ngoai charset */
    Result r = run_sequential(&c);
    CHECK(r.found == 0 && r.found_index == UINT64_MAX && r.attempts == 1000,
          "MD5('00a') -> found 0, found_index UINT64_MAX, attempts 1000");
}

/* Không gian nhỏ khác để kiểm tra attempts = N tổng quát. */
static void test_small_space(void) {
    printf("-- khong gian nho ab^4\n");
    SearchConfig c = make_cfg("ab", "bbbb", 4);  /* N = 2^4 = 16 */
    Result r = run_sequential(&c);
    CHECK(r.found == 1 && r.found_index == 15 && r.attempts == 16,
          "MD5('bbbb') -> found_index 15, attempts 16");
}

/* MD5: tất định, nhạy đầu vào, và khớp vector chuẩn. */
static void test_hash_basic(void) {
    printf("-- MD5 tat dinh, phan biet dau vao, dung chuan\n");
    unsigned char a[16], b[16], c[16];
    password_hash("042", a);
    password_hash("042", b);
    password_hash("043", c);
    CHECK(memcmp(a, b, 16) == 0, "cung dau vao -> cung hash");
    CHECK(memcmp(a, c, 16) != 0, "khac dau vao -> khac hash");

    char hex[33];
    unsigned char habc[16];
    password_hash("abc", habc);
    md5_to_hex(habc, hex);
    CHECK(strcmp(hex, "900150983cd24fb0d6963f7d28e17f72") == 0,
          "MD5('abc') dung vector chuan RFC 1321");

    unsigned char hempty[16];
    char hex2[33];
    password_hash("", hempty);
    md5_to_hex(hempty, hex2);
    CHECK(strcmp(hex2, "d41d8cd98f00b204e9800998ecf8427e") == 0,
          "MD5('') dung vector chuan");
}

/* Các cấu hình lỗi: hàm trả về Result rỗng với attempts = 0.
 * (Không còn kiểm tra "target sai do dai" vì target nay la hash 16 byte.) */
static void test_invalid_config(void) {
    printf("-- cau hinh loi -> attempts 0\n");

    SearchConfig c_dup = make_cfg("aab", "ab", 2);   /* charset trung */
    Result r_dup = run_sequential(&c_dup);
    CHECK(r_dup.attempts == 0 && r_dup.found == 0, "charset trung -> attempts 0");

    SearchConfig c_empty = make_cfg("", "", 1);      /* charset rong */
    Result r_empty = run_sequential(&c_empty);
    CHECK(r_empty.attempts == 0, "charset rong -> attempts 0");

    SearchConfig c_len = make_cfg("0123456789", "", 0); /* password_length sai */
    Result r_len = run_sequential(&c_len);
    CHECK(r_len.attempts == 0, "password_length 0 -> attempts 0");

    Result r_null = run_sequential(NULL);            /* config NULL */
    CHECK(r_null.attempts == 0, "config NULL -> attempts 0");
}

int main(void) {
    printf("=== TEST SEQUENTIAL (TV1) ===\n");
    test_found_positions();
    test_not_found();
    test_small_space();
    test_hash_basic();
    test_invalid_config();

    printf("-----------------------------\n");
    printf("PASS = %d, FAIL = %d\n", g_pass, g_fail);
    return g_fail == 0 ? 0 : 1;
}
