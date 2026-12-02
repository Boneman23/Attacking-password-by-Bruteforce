# Bàn giao phần TV1 — Generator + Sequential

**Tác giả:** Nguyễn Hồng Nhung (TV1)
**Project:** Parallel Password Brute Force Simulator — môn Tính toán song song
**Ngôn ngữ:** C (C11) · build bằng GCC

## 1. File TV1 tạo/sở hữu

| File | Vai trò |
|---|---|
| `include/generator.h` | Giao diện generator (mục 3.2) |
| `include/sequential.h` | Giao diện sequential (mục 3.3) |
| `src/generator.c` | `calculate_search_space`, `generate_password` |
| `src/sequential.c` | `run_sequential` (exhaustive baseline) |
| `tests/test_generator.c` | Kiểm thử generator |
| `tests/test_sequential.c` | Kiểm thử sequential |
| `Makefile.tv1` | Build & test riêng của TV1 |

`include/common.h` là file **chung của nhóm** (mục 3.1); bản ở đây là bản đã
thống nhất, chỉ để TV1 biên dịch độc lập. TV1 **không** đổi chữ ký hàm hay
kiểu dữ liệu trong API.

## 2. Build & chạy test

Cách nhanh nhất:

```bash
make -f Makefile.tv1 test
```

Hoặc gõ tay bằng GCC:

```bash
# Test generator (không cần OpenMP)
gcc -O2 -Wall -Wextra -std=c11 -Iinclude \
    src/generator.c tests/test_generator.c -o test_generator
./test_generator

# Test sequential (không cần OpenMP)
gcc -O2 -Wall -Wextra -std=c11 -Iinclude \
    src/generator.c src/sequential.c tests/test_sequential.c -o test_sequential
./test_sequential
```

Để đo thời gian bằng `omp_get_wtime()` đúng quy ước nhóm, thêm `-fopenmp`:

```bash
gcc -O2 -Wall -Wextra -std=c11 -fopenmp -Iinclude \
    src/generator.c src/sequential.c tests/test_sequential.c -o test_sequential
```

> `src/sequential.c` tự chọn bộ đếm thời gian: có `-fopenmp` thì dùng
> `omp_get_wtime()`, không có thì dùng `clock_gettime(CLOCK_MONOTONIC)`.
> Nhờ vậy module test được độc lập, không bắt buộc OpenMP.

## 3. Kết quả test mong đợi

```
=== TEST GENERATOR (TV1) ===
PASS = 24, FAIL = 0
=== TEST SEQUENTIAL (TV1) ===
PASS = 10, FAIL = 0
```

Cả hai chương trình trả mã thoát 0 khi toàn bộ test đạt.
(Trong test sequential có vài dòng `[sequential] ...` in ra **stderr** —
đó là thông báo lỗi cấu hình **cố ý** của các ca test cấu hình sai, không
phải lỗi build.)

## 4. Những điểm thiết kế cần biết khi tích hợp

- **Generator** phát hiện `index` ngoài miền mà không cần tính `C^L`
  (tránh tràn): sau khi rút đủ `L` chữ số, phần còn lại khác 0 ⇒ ngoài miền.
- **`calculate_search_space`** kiểm tra tràn `uint64_t` *trước* mỗi phép nhân.
- **`run_sequential`** luôn chạy **exhaustive** ⇒ `attempts == N`, không phụ
  thuộc vị trí target (đúng quy ước mục 3.7 để TV2/TV3 so sánh công bằng).
- **Quy ước lỗi:** cấu hình sai (charset rỗng/trùng, con trỏ NULL, target sai
  độ dài, không gian tràn) ⇒ `run_sequential` in stderr và trả Result rỗng
  với `attempts = 0`. Đây là dấu hiệu phân biệt *lỗi cấu hình* với *không tìm
  thấy* (`attempts = N, found = 0`).
- Target đúng độ dài nhưng chứa ký tự ngoài charset được coi là *target nằm
  ngoài không gian* ⇒ duyệt hết `N` rồi `found = 0` (ca "không tồn tại").
