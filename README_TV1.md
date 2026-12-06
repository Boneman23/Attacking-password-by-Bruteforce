# Bàn giao phần TV1 — Generator + Sequential

**Tác giả:** Nguyễn Thanh Cương (TV1)
**Project:** Parallel Password Brute Force Simulator — môn Tính toán song song
**Ngôn ngữ:** C (C11) · build bằng GCC

## 1. File TV1 tạo/sở hữu

| File | Vai trò |
|---|---|
| `include/generator.h` | Giao diện generator (mục 3.2) |
| `include/sequential.h` | Giao diện sequential (mục 3.3) |
| `include/hash.h` | Giao diện hàm băm MD5 dùng chung |
| `src/generator.c` | `calculate_search_space`, `generate_password` |
| `src/sequential.c` | `run_sequential` (exhaustive baseline) |
| `src/hash.c` | `password_hash` (MD5, RFC 1321) + `md5_to_hex` |
| `tests/test_generator.c` | Kiểm thử generator |
| `tests/test_sequential.c` | Kiểm thử sequential + hàm băm |
| `Makefile.tv1` | Build & test riêng của TV1 |

`include/common.h` là file **chung của nhóm** (mục 3.1); bản ở đây là bản đã
thống nhất, chỉ để TV1 biên dịch độc lập. TV1 **không** đổi chữ ký hàm hay
kiểu dữ liệu trong API.

> **Thay đổi hợp đồng (cần nhóm đồng bộ):** mô hình đúng là brute-force dò theo
> **hash**, nên `SearchConfig.target` (chuỗi rõ) đã đổi thành
> `target_hash` — mảng **16 byte** chứa `MD5(mật khẩu gốc)`. TV2 (parallel)
> phải dùng **cùng** `password_hash` (MD5) và so khớp `target_hash` bằng
> `memcmp` 16 byte, nếu không hai module sẽ không khớp.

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

# Test sequential + hash (không cần OpenMP)
gcc -O2 -Wall -Wextra -std=c11 -Iinclude \
    src/generator.c src/sequential.c src/hash.c \
    tests/test_sequential.c -o test_sequential
./test_sequential
```

Để đo thời gian bằng `omp_get_wtime()` đúng quy ước nhóm, thêm `-fopenmp`:

```bash
gcc -O2 -Wall -Wextra -std=c11 -fopenmp -Iinclude \
    src/generator.c src/sequential.c src/hash.c \
    tests/test_sequential.c -o test_sequential
```

> `src/sequential.c` tự chọn bộ đếm thời gian: có `-fopenmp` thì dùng
> `omp_get_wtime()`, không có thì dùng `clock_gettime(CLOCK_MONOTONIC)`.
> Nhờ vậy module test được độc lập, không bắt buộc OpenMP.

## 3. Kết quả test mong đợi

```
=== TEST GENERATOR (TV1) ===
PASS = 24, FAIL = 0
=== TEST SEQUENTIAL (TV1) ===
PASS = 14, FAIL = 0
```

Cả hai chương trình trả mã thoát 0 khi toàn bộ test đạt.
(Trong test sequential có vài dòng `[sequential] ...` in ra **stderr** —
đó là thông báo lỗi cấu hình **cố ý** của các ca test cấu hình sai, không
phải lỗi build.)

## 4. Những điểm thiết kế cần biết khi tích hợp

- **Mô hình băm:** brute-force chỉ biết `target_hash = MD5(mật khẩu gốc)`. Mỗi
  ứng viên được băm `MD5(candidate)` rồi so khớp 16 byte với `target_hash`
  (`memcmp`), **không** so sánh chuỗi rõ. Hàm băm (`password_hash`) nằm ở
  `hash.c`, dùng chung cho cả TV1 và TV2; muốn đổi sang SHA-256 chỉ sửa một nơi.
- **Generator** phát hiện `index` ngoài miền mà không cần tính `C^L`
  (tránh tràn): sau khi rút đủ `L` chữ số, phần còn lại khác 0 ⇒ ngoài miền.
- **`calculate_search_space`** kiểm tra tràn `uint64_t` *trước* mỗi phép nhân.
- **`run_sequential`** luôn chạy **exhaustive** ⇒ `attempts == N`, không phụ
  thuộc vị trí kết quả (đúng quy ước mục 3.7 để TV2/TV3 so sánh công bằng).
- **Quy ước lỗi:** cấu hình sai (charset rỗng/trùng, con trỏ NULL,
  `password_length` không hợp lệ, không gian tràn) ⇒ `run_sequential` in stderr
  và trả Result rỗng với `attempts = 0`. Đây là dấu hiệu phân biệt *lỗi cấu
  hình* với *không tìm thấy* (`attempts = N, found = 0`).
- Nếu **mật khẩu gốc** chứa ký tự ngoài charset (nằm ngoài không gian) ⇒ không
  ứng viên nào băm trùng ⇒ duyệt hết `N` rồi `found = 0` (ca "không tồn tại").
