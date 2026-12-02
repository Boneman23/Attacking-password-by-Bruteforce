/*
 * common.h -- Kiểu dữ liệu dùng chung cho toàn project
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Hồng Nhung (TV1)
 *
 * File này là HỢP ĐỒNG GIAO DIỆN chung (mục 3.1 của tài liệu phân công).
 * Đây là file sở hữu chung của cả nhóm; TV1 chỉ hiện thực hoá đúng bản
 * đã thống nhất, KHÔNG tự ý đổi tên trường hay kiểu dữ liệu.
 */
#ifndef COMMON_H
#define COMMON_H

#include <stdint.h>

#define MAX_PASSWORD_LENGTH 64

typedef enum {
    SCHEDULE_STATIC  = 0,
    SCHEDULE_DYNAMIC = 1
} ScheduleKind;

typedef struct {
    const char *charset;      /* Tập ký tự được phép                 */
    const char *target;       /* Mật khẩu mục tiêu giả lập           */
    int password_length;      /* Độ dài cố định của target           */
    int num_threads;          /* Số thread; sequential không dùng    */
    int chunk_size;           /* Chunk cho dynamic scheduling        */
} SearchConfig;

typedef struct {
    uint64_t attempts;        /* Số ứng viên đã kiểm tra             */
    uint64_t found_index;     /* Chỉ số tìm thấy; UINT64_MAX nếu không*/
    double   elapsed_time;    /* Giây                                */
    int      found;           /* 1 nếu tìm thấy, 0 nếu không         */
} Result;

#endif /* COMMON_H */
