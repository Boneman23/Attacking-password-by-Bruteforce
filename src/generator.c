/*
 * generator.c -- Hiện thực module Generator (của TV1)
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Thanh Cương (TV1)
 */
#include "generator.h"

#include <stddef.h>
#include <string.h>
#include <stdint.h>

#include "common.h"   /* MAX_PASSWORD_LENGTH */

/*
 * total = charset_size ^ password_length, có kiểm tra tràn uint64_t.
 *
 * Ý tưởng chống tràn: trước mỗi phép nhân total *= charset_size, kiểm tra
 * total > UINT64_MAX / charset_size. Nếu đúng thì phép nhân sẽ tràn.
 */
int calculate_search_space(uint64_t *total,
                           int charset_size,
                           int password_length)
{
    if (total == NULL)                        return 0;
    if (charset_size < 1)                      return 0;
    if (password_length < 1)                   return 0;
    if (password_length > MAX_PASSWORD_LENGTH) return 0;

    uint64_t result = 1;
    uint64_t base   = (uint64_t)charset_size;

    for (int i = 0; i < password_length; i++) {
        if (result > UINT64_MAX / base) {
            return 0;                 /* sẽ tràn ở phép nhân kế tiếp */
        }
        result *= base;
    }

    *total = result;
    return 1;
}

/*
 * Chuyển index -> chuỗi độ dài L theo cơ số C (C = strlen(charset)).
 * Ký tự cuối chuỗi thay đổi nhanh nhất:
 *   out[L-1] = charset[index % C], rồi index /= C, lùi dần về out[0].
 *
 * Phát hiện index ngoài miền MÀ KHÔNG cần tính C^L (tránh tràn):
 *   sau khi rút đủ L "chữ số", nếu phần còn lại khác 0 thì index >= C^L.
 */
int generate_password(uint64_t index,
                      const char *charset,
                      int password_length,
                      char *out)
{
    if (charset == NULL || out == NULL)        return 0;
    if (password_length < 1)                   return 0;
    if (password_length > MAX_PASSWORD_LENGTH) return 0;

    size_t charset_size = strlen(charset);
    if (charset_size < 1) return 0;

    uint64_t base = (uint64_t)charset_size;
    uint64_t idx  = index;

    out[password_length] = '\0';
    for (int pos = password_length - 1; pos >= 0; pos--) {
        out[pos] = charset[idx % base];
        idx /= base;
    }

    if (idx != 0) {
        return 0;                 /* index >= C^L: nằm ngoài không gian */
    }
    return 1;
}
