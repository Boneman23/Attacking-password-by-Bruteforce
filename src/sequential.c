/*
 * sequential.c -- Hiện thực Sequential Brute Force (của TV1)
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Thanh Cương (TV1)
 *
 * Mô hình đúng: brute-force CHỈ biết target_hash = password_hash(mật khẩu
 * gốc), KHÔNG biết mật khẩu rõ. Với mỗi ứng viên, tính password_hash(ứng
 * viên) rồi so khớp với target_hash (không so sánh chuỗi rõ).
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
#include "hash.h"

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
 *   - LỖI CẤU HÌNH (hàm này trả 0): con trỏ NULL, charset rỗng / trùng
 *     ký tự, password_length sai, không gian bị tràn uint64.
 *   - "mật khẩu gốc nằm ngoài không gian charset" KHÔNG phải lỗi: khi đó
 *     không ứng viên nào băm ra target_hash, vòng lặp exhaustive chạy đủ
 *     N và trả về found = 0 (trường hợp "không tồn tại").
 *
 * Lưu ý: ở mô hình hash, cấu hình không còn chứa mật khẩu rõ nên không
 * kiểm tra "độ dài target" được nữa — target chỉ là một giá trị hash.
 */
static int validate_config(const SearchConfig *config, uint64_t *total_out) {
    if (config == NULL)              { fprintf(stderr, "[sequential] config NULL\n"); return 0; }
    if (config->charset == NULL)     { fprintf(stderr, "[sequential] charset NULL\n"); return 0; }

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
    int L = config->password_length;

    char candidate[MAX_PASSWORD_LENGTH + 1];

    double t0 = now_seconds();

    for (uint64_t i = 0; i < total; i++) {
        /* generate_password luôn thành công vì i < total = C^L */
        generate_password(i, charset, L, candidate);
        r.attempts++;

        /* Tính MD5 của ứng viên rồi so khớp với target_hash (không so chuỗi rõ). */
        unsigned char digest[MD5_DIGEST_LEN];
        password_hash(candidate, digest);
        if (memcmp(digest, config->target_hash, MD5_DIGEST_LEN) == 0) {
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
