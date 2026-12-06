/*
 * generator.h -- Giao diện module Generator (của TV1)
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Thanh Cương (TV1)
 *
 * Giữ nguyên chữ ký hàm theo mục 3.2 của tài liệu phân công.
 */
#ifndef GENERATOR_H
#define GENERATOR_H

#include <stdint.h>

/*
 * Tính total = charset_size ^ password_length.
 * - Có kiểm tra tràn uint64_t TRƯỚC mỗi phép nhân.
 * - Trả về 1 nếu thành công; 0 nếu tham số không hợp lệ hoặc bị tràn.
 *   Khi trả về 0, *total không được dùng.
 */
int calculate_search_space(uint64_t *total,
                           int charset_size,
                           int password_length);

/*
 * Chuyển index thành chuỗi có đúng password_length ký tự theo cơ số C
 * (C = độ dài charset). Ký tự CUỐI chuỗi thay đổi nhanh nhất.
 * - out phải có ít nhất password_length + 1 byte; hàm tự ghi '\0'.
 * - Trả về 1 nếu thành công; 0 nếu tham số sai hoặc index >= C^L
 *   (index nằm ngoài miền [0, C^L - 1]).
 */
int generate_password(uint64_t index,
                      const char *charset,
                      int password_length,
                      char *out);

#endif /* GENERATOR_H */
