/*
 * sequential.h -- Giao diện module Sequential Brute Force (của TV1)
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Thanh Cương (TV1)
 *
 * Giữ nguyên chữ ký hàm theo mục 3.3 của tài liệu phân công.
 */
#ifndef SEQUENTIAL_H
#define SEQUENTIAL_H

#include "common.h"

/*
 * Duyệt tuần tự toàn bộ không gian [0, N-1] (chế độ exhaustive baseline):
 * sinh ứng viên, tính password_hash(ứng viên) rồi SO KHỚP với
 * config->target_hash, đếm attempts.
 *
 * Quy ước kết quả (mục 3.6):
 *   - found = 1, found_index = chỉ số nhỏ nhất khớp; nếu không khớp
 *     found = 0, found_index = UINT64_MAX.
 *   - attempts = N ở chế độ exhaustive.
 *   - elapsed_time: chỉ đo vùng thuật toán, luôn >= 0.
 *   - Nếu cấu hình KHÔNG hợp lệ: in thông báo ra stderr và trả về Result
 *     rỗng {attempts=0, found=0, found_index=UINT64_MAX, elapsed_time=0}.
 *     attempts = 0 là dấu hiệu phân biệt lỗi cấu hình với "không tìm thấy".
 */
Result run_sequential(const SearchConfig *config);

#endif /* SEQUENTIAL_H */
