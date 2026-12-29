# Báo cáo Tóm tắt — Parallel Password Brute Force Simulator (A2)

> Bản báo cáo **đầy đủ gộp cả A1 (Tích vô hướng 2 vector) và A2 (Brute Force mật khẩu)** dạng LaTeX PDF chuẩn in bản cứng ĐHBK Hà Nội nằm tại [docs/BaoCao_MI4364_TinhToanSongSong.pdf](BaoCao_MI4364_TinhToanSongSong.pdf) (mã nguồn tại [docs/report/main.tex](report/main.tex)).

**Học phần:** Tính toán song song (`MI4364`) — **Mã lớp:** `174399` — Khoa Toán - Tin, Đại học Bách khoa Hà Nội  
**Giảng viên hướng dẫn:** TS. Vũ Thành Nam  
**Học kỳ:** 2026.1 (12/2026)  
**Nhóm sinh viên thực hiện:**
- Nguyễn Việt Cường — MSSV: `202418861` (TV2)
- Nguyễn Thanh Cương — MSSV: `202418857` (TV1)
- Nguyễn Xuân Bắc — MSSV: `202418845` (TV3)

---

## 1. Giới thiệu bài toán & phạm vi

Chương trình mô phỏng tấn công vét cạn theo **giá trị băm MD5** (`target_hash = MD5(password)`, 16 byte), tập ký tự `C` ký tự và độ dài cố định `L` (`N = C^L`). Độ phức tạp thời gian tuần tự là `O(L · C^L)`, bộ nhớ phụ `O(L)`. Do các ứng viên độc lập hoàn toàn, bài toán là ví dụ điển hình của **song song dữ liệu (data parallelism)**. Mọi thực nghiệm chạy cục bộ trên dữ liệu giả lập cho mục đích học thuật.

## 2. Thiết kế PCAM & Cài đặt OpenMP

Xem chi tiết tại [PCAM_DESIGN.md](PCAM_DESIGN.md). Vòng lặp song song tại `src/parallel.c` sử dụng:
- `#pragma omp parallel for schedule(runtime) num_threads(config->num_threads) reduction(+:attempts) reduction(min:found_index)`
- `omp_set_schedule()` để chuyển đổi `static` / `dynamic` kèm `chunk_size` lúc chạy.
- Bộ đệm `candidate[65]` và `digest[16]` cấp phát cục bộ trong thân vòng lặp.
- Hàm băm MD5 chuẩn RFC 1321 tự cài đặt tại `src/hash.c`, dùng chung cho tuần tự và song song.
- Đo tách phạm vi bằng `omp_get_wtime()`: `T_init`, `T_compute`, `T_I/O`, `T_total`.

## 3. Kiểm thử đơn vị

Biên dịch bằng cờ `-O2 -Wall -Wextra -std=c11 -fopenmp`:
- `test_generator`: **24 PASS, 0 FAIL** (`10^3, 2^10, 1^5, 62^10`, tràn `62^11`, biên `index >= C^L`).
- `test_sequential`: **14 PASS, 0 FAIL** (vector chuẩn RFC 1321 `MD5("abc")`, `MD5("")`, đầu/giữa/cuối/ngoài charset).
- `test_parallel`: **51 PASS, 0 FAIL** (khớp tuần tự trên cả 6 mức luồng `1, 2, 4, 6, 8, 12` và cả `static`/`dynamic`).

## 4. Môi trường thực nghiệm

| Thông số | Máy 1 (Chính) | Máy 2 (Đối chứng) |
| :--- | :--- | :--- |
| **CPU** | Intel Core i5-12450HX (4P+4E = 8C / 12T) | Intel Core Ultra 7 155H (6P+8E+2LP-E = 16C / 22T) |
| **RAM** | 12 GB | 31.61 GiB LPDDR5x |
| **Hệ điều hành** | Windows 11 Build 26300 (64-bit) | Windows 11 Build 26300 (64-bit) |
| **Compiler & cờ** | Clang 23.1.4 (`llvm-mingw`), `-O2 -Wall -Wextra -std=c11 -fopenmp` | GCC 16.2.0 (`MSYS2 UCRT64`), `-O2 -Wall -Wextra -std=c11 -fopenmp` |
| **OpenMP Runtime** | OpenMP 5.1 (LLVM `libomp`) | OpenMP 5.2 (GNU `libgomp`) |
| **Lặp lại** | 1 warm-up + 5 lần đo/cấu hình | 1 warm-up + 5 lần đo/cấu hình |

## 5. Kết quả thực nghiệm chính (Máy 1)

### EXP-01: Quy mô dữ liệu (`charset = "0123456789"`, `P = 4 static`)

| `N` (`L`) | Thuật toán | Median (s) | Min – Max (s) | IQR (s) | `T_init` (µs) | `T_I/O` (µs) | Throughput (M/s) | Speedup | Eff. |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `10^6` (`6`) | Seq (1T) | 0.2304 | 0.2149 – 0.2539 | 0.0178 | 2.0 | 357.0 | 4.34 | 1.00× | 100.0% |
| `10^6` (`6`) | Par (4T) | 0.0568 | 0.0560 – 0.0587 | 0.0021 | 4.0 | 234.0 | 17.61 | **4.06×** | 101.4% |
| `10^7` (`7`) | Seq (1T) | 2.3095 | 2.2706 – 2.3445 | 0.0305 | 2.0 | 271.0 | 4.33 | 1.00× | 100.0% |
| `10^7` (`7`) | Par (4T) | 0.5821 | 0.5760 – 0.6009 | 0.0135 | 4.0 | 304.0 | 17.18 | **3.97×** | 99.2% |
| `10^8` (`8`) | Seq (1T) | 23.5823 | 23.0308 – 23.7080 | 0.0460 | 2.0 | 292.0 | 4.24 | 1.00× | 100.0% |
| `10^8` (`8`) | Par (4T) | 5.6963 | 5.6788 – 5.7454 | 0.0265 | 3.0 | 293.0 | 17.56 | **4.14×** | 103.5% |

### EXP-02: Mở rộng theo số luồng (`N = 10^8`, `static`)

| Cấu hình | Median (s) | Min – Max (s) | IQR (s) | Std (s) | Throughput (M/s) | Speedup | Eff. |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Seq (1T) | 22.1900 | 16.2357 – 23.8108 | 5.2762 | 3.3817 | 4.51 | 1.00× | 100.0% |
| Par (`P=1`) | 23.3619 | 16.9552 – 23.8893 | 3.4788 | 3.0167 | 4.28 | 0.95× | 95.0% |
| Par (`P=2`) | 11.3881 | 10.8915 – 11.5851 | 0.2284 | 0.2798 | 8.78 | 1.95× | 97.4% |
| Par (`P=4`) | 5.6850 | 5.4179 – 5.8157 | 0.0690 | 0.1456 | 17.59 | 3.90× | 97.6% |
| Par (`P=6`) | 3.7949 | 3.7710 – 4.0672 | 0.0435 | 0.1249 | 26.35 | 5.85× | 97.5% |
| Par (`P=8`) | 2.9371 | 2.9157 – 3.0919 | 0.1064 | 0.0780 | 34.05 | 7.56× | 94.4% |
| Par (`P=12`) | **2.3416** | 2.1253 – 2.4414 | **0.0135** | 0.1159 | **42.71** | **9.48×** | **79.0%** |

### EXP-03 & Đối chứng Máy 1 vs Máy 2 (`N = 10^8, P = 4`)

| Chiến lược | Máy 1 — Median (s) | Máy 1 — Throughput | Máy 2 — Median (s) | Máy 2 — Throughput |
| :--- | ---: | ---: | ---: | ---: |
| `static` | 4.6810 | 21.36 M/s | 5.2040 | 19.22 M/s |
| `dynamic (chunk=1)` | 5.8351 | 17.14 M/s | **23.9350** | 4.18 M/s |
| `dynamic (chunk=16)` | 4.6275 | 21.61 M/s | 6.0360 | 16.57 M/s |
| `dynamic (chunk=64)` | 4.5624 | 21.92 M/s | 5.0120 | 19.95 M/s |
| `dynamic (chunk=256)` | **4.4961** | **22.24 M/s** | **5.0030** | **19.99 M/s** |

**Điểm nhấn đối chứng 2 máy:**
1. Đơn luồng Meteor Lake + GCC 16.2 (`16.548 s`) nhanh hơn Alder Lake-HX + Clang 23.1.4 (`22.190 s`) ~34%.
2. Trên kiến trúc lai 3 tầng 22 luồng (Máy 2), thời gian thấp nhất đạt `2.299 s` (**43.50 M/s**, Speedup **7.20×**, Eff. **32.7%**), thấp hơn đáng kể về hiệu suất so với Máy 1 (`9.48×`, Eff. **79.0%**) do giới hạn nhiệt/điện năng laptop và chênh lệch tốc độ P/E/LP-E-core.
3. Ở `dynamic(chunk=1)`, GNU `libgomp` trên Máy 2 chậm vọt lên `23.935 s` (chậm hơn cả tuần tự!), trong khi LLVM `libomp` trên Máy 1 chỉ `5.835 s` — cho thấy chi phí khóa hàng đợi động phụ thuộc rất mạnh vào cài đặt runtime OpenMP.
