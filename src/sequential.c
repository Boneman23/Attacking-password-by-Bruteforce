/*
 * sequential.c -- Hiện thực Sequential Brute Force (của TV1)
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Hồng Nhung (TV1)
 */
/* Cho clock_gettime/CLOCK_MONOTONIC khi biên dịch với -std=c11 (strict). */
#ifndef _POSIX_C_SOURCE
#  define _POSIX_C_SOURCE 199309L
#endif

#include "sequential.h"

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "generator.h"

/* --- Bộ đếm thời gian: dùng omp_get_wtime nếu biên dịch -fopenmp,
 *     ngược lại dùng clock_gettime(CLOCK_MONOTONIC). Nhờ vậy module
 *     sequential test được độc lập, không bắt buộc OpenMP.           */
#if defined(_OPENMP)
#  include <omp.h>
static double now_seconds(void) { return omp_get_wtime(); }
#else
#  include <time.h>
static double now_seconds(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
}
#endif

/*
 * Kiểm tra cấu hình. Trả về 1 nếu hợp lệ.
 * Phân biệt rõ:
 *   - LỖI CẤU HÌNH (hàm này trả 0): charset rỗng / trùng ký tự, con trỏ
 *     NULL, độ dài sai, target sai độ dài, không gian bị tràn.
 *   - "target hợp lệ về độ dài nhưng chứa ký tự ngoài charset" KHÔNG bị
 *     coi là lỗi ở đây: nó là target NẰM NGOÀI không gian tìm kiếm, vòng
 *     lặp exhaustive sẽ chạy đủ N và trả về found = 0 (trường hợp "không
 *     tồn tại"). Việc so khớp từng ký tự do generator + strcmp đảm nhiệm.
 */
static int validate_config(const SearchConfig *config, uint64_t *total_out) {
    if (config == NULL)              { fprintf(stderr, "[sequential] config NULL\n"); return 0; }
    if (config->charset == NULL)     { fprintf(stderr, "[sequential] charset NULL\n"); return 0; }
    if (config->target == NULL)      { fprintf(stderr, "[sequential] target NULL\n");  return 0; }

    int L = config->password_length;
    if (L < 1 || L > MAX_PASSWORD_LENGTH) {
        fprintf(stderr, "[sequential] password_length khong hop le: %d\n", L);
        return 0;
    }

    size_t cs = strlen(config->charset);
    if (cs < 1) { fprintf(stderr, "[sequential] charset rong\n"); return 0; }

    /* charset không được trùng ký tự */
    int seen[256] = {0};
    for (size_t i = 0; i < cs; i++) {
        unsigned char uc = (unsigned char)config->charset[i];
        if (seen[uc]) { fprintf(stderr, "[sequential] charset trung ky tu\n"); return 0; }
        seen[uc] = 1;
    }

    /* target phải đúng độ dài password_length */
    if (strlen(config->target) != (size_t)L) {
        fprintf(stderr, "[sequential] target sai do dai\n");
        return 0;
    }

    /* tính N và kiểm tra tràn */
    uint64_t total = 0;
    if (!calculate_search_space(&total, (int)cs, L)) {
        fprintf(stderr, "[sequential] khong gian tim kiem bi tran uint64\n");
        return 0;
    }

    *total_out = total;
    return 1;
}

Result run_sequential(const SearchConfig *config) {
    Result r;
    r.attempts     = 0;
    r.found_index  = UINT64_MAX;
    r.elapsed_time = 0.0;
    r.found        = 0;

    uint64_t total = 0;
    if (!validate_config(config, &total)) {
        return r;   /* attempts = 0 => báo hiệu lỗi cấu hình */
    }

    const char *charset = config->charset;
    const char *target  = config->target;
    int L = config->password_length;

    char candidate[MAX_PASSWORD_LENGTH + 1];

    double t0 = now_seconds();

    for (uint64_t i = 0; i < total; i++) {
        /* generate_password luôn thành công vì i < total = C^L */
        generate_password(i, charset, L, candidate);
        r.attempts++;

        if (strcmp(candidate, target) == 0) {
            if (!r.found) {
                r.found       = 1;
                r.found_index = i;
            }
            /* Baseline exhaustive: tiếp tục duyệt hết không gian */
        }
    }

    double t1 = now_seconds();
    r.elapsed_time = t1 - t0;
    if (r.elapsed_time < 0.0) r.elapsed_time = 0.0;

    return r;
}
