# BÁO CÁO ĐỒ ÁN MÔN HỌC: LẬP TRÌNH TÍNH TOÁN SONG SONG

**Đề tài:** Tấn công mật khẩu bằng phương pháp Brute Force song song (*Parallel Password Brute Force Simulator*)  
**Giảng viên hướng dẫn:** TS. Vũ Thành Nam  
**Nhóm sinh viên thực hiện:**
- Nguyễn Thanh Cương
- Nguyễn Việt Cường
- Nguyễn Xuân Bắc

---

## 1. Giới thiệu bài toán, mục tiêu và phạm vi

### 1.1. Đặt vấn đề
Trong các hệ thống xác thực thực tế, mật khẩu người dùng không được lưu ở dạng văn bản rõ (*plaintext*) mà được lưu dưới dạng giá trị băm (*hash*). Kịch bản tấn công vét cạn (*Brute-force*) xuất phát từ một giá trị băm mục tiêu `target_hash = MD5(mật khẩu gốc)` (16 byte), một tập ký tự cho phép (*charset*) gồm $C$ ký tự và độ dài cố định $L$. Không gian tìm kiếm bao gồm toàn bộ $N = C^L$ chuỗi độ dài $L$ cấu thành từ charset.

Độ phức tạp thời gian của phương pháp tuần tự là $T = O(L \cdot C^L)$ — tăng theo cấp số nhân khi $L$ hoặc $C$ tăng. Do mỗi ứng viên được sinh, băm và so khớp độc lập nhau, đây là bài toán **song song dữ liệu (*data parallelism*)** điển hình, phù hợp để triển khai trên kiến trúc bộ nhớ dùng chung với OpenMP.

### 1.2. Mục tiêu và phạm vi
- Biểu diễn không gian tìm kiếm $N = C^L$ bằng chỉ số nguyên không dấu 64-bit $i \in [0, N-1]$ kèm kiểm tra tràn số `uint64_t`.
- Tự cài đặt hàm băm MD5 chuẩn RFC 1321 (`src/hash.c`) dùng chung cho cả phiên bản tuần tự và song song, không phụ thuộc thư viện ngoài.
- Xây dựng phiên bản tuần tự chuẩn (*exhaustive baseline*, luôn duyệt đủ $N$ ứng viên) và phiên bản song song OpenMP hỗ trợ lập lịch `static` và `dynamic`.
- Đo tách riêng thời gian khởi tạo (`T_init`), thời gian tính toán (`T_compute`), thời gian nhập/xuất (`T_I/O`) và tổng thời gian (`T_total`).
- Đánh giá thực nghiệm qua tối thiểu 03 kích thước dữ liệu ($10^6, 10^7, 10^8$), 06 cấu hình số luồng ($P \in \{1, 2, 4, 6, 8, 12\}$) và 02 chiến lược lập lịch (`static` vs `dynamic`).
- **Phạm vi học thuật:** Toàn bộ dữ liệu thử nghiệm là giả lập do nhóm tự tạo và chạy cục bộ; không tấn công tài khoản, website hay hệ thống thật.

---

## 2. Thiết kế theo quy trình PCAM và kiến trúc chương trình

### 2.1. Thiết kế song song theo quy trình PCAM
1. **Partitioning (Phân rã):** Phân rã không gian $N = C^L$ thành $N$ tác vụ hạt mịn độc lập theo chỉ số nguyên $i \in [0, N-1]$. Mỗi tác vụ thực hiện: sinh chuỗi `candidate(i)` $\rightarrow$ băm MD5 $\rightarrow$ so khớp 16 byte digest với `target_hash`.
2. **Communication (Giao tiếp):** Các tham số cấu hình (`charset`, `target_hash`, $L$, `total`) chỉ đọc (*shared read-only*). Không có giao tiếp giữa các tác vụ trong quá trình tính toán; chỉ tổng hợp kết quả cuối cùng qua `reduction(+:attempts)` và `reduction(min:found_index)`.
3. **Agglomeration (Gom nhóm):** Gom các chỉ số liên tiếp thành các khối (*chunk*) nhằm giảm chi phí điều phối và tăng hiệu quả bộ nhớ đệm cục bộ. Hỗ trợ 2 chiến lược gom nhóm: `static` (chia đều $N/P$ liên tiếp) và `dynamic` (`chunk_size` $\in \{1, 16, 64, 256\}$). Các vùng đệm `candidate[65]` và `digest[16]` cấp phát cục bộ (*private*) trong thân vòng lặp của từng luồng.
4. **Mapping (Ánh xạ):** Ánh xạ các nhóm tác vụ lên $P$ luồng OpenMP thông qua `num_threads(P)` ($P \in \{1, 2, 4, 6, 8, 12\}$) trên CPU đa lõi Intel Core i5-12450HX (8 lõi vật lý: 4 P-cores + 4 E-cores, 12 luồng logic).

### 2.2. Kiến trúc module và biểu diễn cơ số $C$
Chương trình được tổ chức thành các module độc lập thông qua hợp đồng giao diện tại [include/common.h](file:///D:/study/Năm%203/TTSS/Attacking-password-by-Bruteforce/include/common.h):
- `generator.c/.h`: Tính $N = C^L$ có kiểm tra tràn `uint64_t` trước mỗi phép nhân (`result > UINT64_MAX / base`); ánh xạ chỉ số `index` $\rightarrow$ chuỗi theo cơ số $C$ (ký tự cuối thay đổi nhanh nhất) và phát hiện `index >= C^L` mà không cần tính lại $C^L$.
- `hash.c/.h`: Cài đặt chuẩn MD5 (RFC 1321), xuất 16 byte digest (`MD5_DIGEST_LEN = 16`, tức 128 bit).
- `sequential.c/.h`: Phiên bản tuần tự `run_sequential()` duyệt toàn bộ `[0, N-1]`.
- `parallel.c/.h`: Phiên bản song song `run_parallel()` dùng OpenMP.
- `benchmark.c/.h` & `main.c`: Điều phối 3 kịch bản thực nghiệm, tách phạm vi đo thời gian và xuất CSV.

---

## 3. Cài đặt phiên bản Tuần tự và Song song hóa

### 3.1. Phiên bản Tuần tự (`src/sequential.c`)
- Kiểm tra cấu hình hợp lệ (con trỏ `NULL`, charset rỗng/trùng ký tự, $1 \le L \le 64$, chống tràn $N$). Cấu hình sai trả về `attempts = 0`; mật khẩu ngoài không gian charset trả về `attempts = N, found = 0`.
- Vòng lặp duyệt `i = 0 .. total - 1`, sinh chuỗi ứng viên $O(L)$, tính MD5 $O(L)$ và so khớp 16 byte $O(1)$ bằng `memcmp`.
- **Độ phức tạp:** Thời gian $O(L \cdot C^L)$; bộ nhớ phụ $O(L)$ (không cấp phát theo $N$).

### 3.2. Phiên bản Song song hóa (`src/parallel.c`)
- Sử dụng `#pragma omp parallel for schedule(runtime) num_threads(config->num_threads) reduction(+:attempts) reduction(min:found_index)` kết hợp `omp_set_schedule()` trước vùng song song để chuyển đổi linh hoạt giữa `SCHEDULE_STATIC` và `SCHEDULE_DYNAMIC`.
- **Phân loại dữ liệu & xử lý Race Condition:**
  - `charset`, `target_hash`, `password_length`, `total`: `shared` (chỉ đọc).
  - `index`: `private` (biến chỉ số vòng lặp OpenMP).
  - `candidate[MAX_PASSWORD_LENGTH + 1]`, `digest[MD5_DIGEST_LEN]`: `private` (khai báo cục bộ trong thân vòng lặp).
  - `attempts`: `reduction(+)` tránh mất lượt đếm (*lost update*).
  - `found_index`: `reduction(min)` tìm chỉ số nhỏ nhất khớp mà không cần `critical`/`atomic`.

### 3.3. Kiểm thử đơn vị
Biên dịch bằng Clang/GCC 23.1.4 với cờ `-O2 -Wall -Wextra -std=c11 -fopenmp`:
- `test_generator.exe`: **24 PASS, 0 FAIL** (kiểm tra $10^3, 2^{10}, 62^{10}$, tràn $62^{11}$, biên `index >= C^L`).
- `test_sequential.exe`: **14 PASS, 0 FAIL** (khớp vector chuẩn RFC 1321 `MD5("abc")`, `MD5("")`, các vị trí đầu/giữa/cuối/ngoài charset).
- `test_parallel.exe`: **51 PASS, 0 FAIL** (đối chiếu 100% với tuần tự trên cả 6 mức luồng `1, 2, 4, 6, 8, 12` và cả `static`/`dynamic`).

---

## 4. Phương pháp đo thời gian theo phạm vi và Môi trường thử nghiệm

### 4.1. Đo thời gian tổng và tách phạm vi
Trong [src/benchmark.c](file:///D:/study/Năm%203/TTSS/Attacking-password-by-Bruteforce/src/benchmark.c) và [src/main.c](file:///D:/study/Năm%203/TTSS/Attacking-password-by-Bruteforce/src/main.c), thời gian một lượt chạy được tách thành 4 thành phần bằng bộ đếm độ phân giải cao `omp_get_wtime()`:
1. **`init_seconds` ($T_{\text{init}}$):** Khởi tạo `SearchConfig`, băm mật khẩu mục tiêu `password_hash()`, kiểm tra hợp lệ `validate_config` và thiết lập lịch `omp_set_schedule()`.
2. **`compute_seconds` ($T_{\text{compute}}$):** Vùng thực thi thuật toán brute-force `[0 .. N-1]` (đối với bản song song bao gồm cả chi phí tạo/join nhóm luồng OpenMP và `reduction`).
3. **`io_seconds` ($T_{\text{I/O}}$):** Mở tệp, định dạng dòng dữ liệu, ghi/flush ra `results/benchmark.csv` và đóng tệp.
4. **`total_seconds` ($T_{\text{total}}$):** $T_{\text{total}} = T_{\text{init}} + T_{\text{compute}} + T_{\text{I/O}}$.

### 4.2. Môi trường thử nghiệm
| Thành phần | Thông số thực tế |
|---|---|
| **CPU** | 12th Gen Intel(R) Core(TM) i5-12450HX (8 Cores: 4 P-cores + 4 E-cores, 12 Logical Processors, base 2.40 GHz) |
| **GPU** | Không sử dụng (thực nghiệm thuần CPU đa lõi) |
| **RAM** | 12 GB vật lý (12,064 MB) |
| **Hệ điều hành** | Microsoft Windows 11 Home (Build 26300, 64-bit) |
| **Compiler & Cờ tối ưu** | Clang 23.1.4 (`llvm-mingw-20261020-ucrt-x86_64`), `-O2 -Wall -Wextra -std=c11 -fopenmp` |
| **Thư viện** | OpenMP 5.1 (`_OPENMP = 202011`, LLVM `libomp`), MD5 nội bộ (RFC 1321), Python 3.13.0 (`pandas 2.3.2`, `matplotlib 3.10.6`, `numpy 2.3.2`) |

Mỗi cấu hình đều thực hiện **1 lượt warm-up** và **5 lượt đo chính thức**, tổng hợp bằng **Median**, **Min–Max**, **IQR** và **Độ lệch chuẩn (Std)**.

---

## 5. Kết quả thực nghiệm và phân tích

### 5.1. Thí nghiệm EXP-01: Ảnh hưởng của quy mô dữ liệu ($N = 10^6, 10^7, 10^8$)
Charset `"0123456789"` ($C=10$), $L \in \{6, 7, 8\}$, so sánh Tuần tự vs. Song song (`static`, $P=4$):

| $N$ ($L$) | Thuật toán | Median (s) | Min – Max (s) | IQR (s) | Std (s) | $T_{\text{init}}$ (µs) | $T_{\text{I/O}}$ (µs) | Throughput (M/s) | Speedup | Eff. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| $10^6$ ($L=6$) | Seq (1T) | 0.2304 | 0.2149 – 0.2539 | 0.0178 | 0.0155 | 2.0 | 357.0 | 4.34 | 1.00× | 100.0% |
| $10^6$ ($L=6$) | Par (4T) | 0.0568 | 0.0560 – 0.0587 | 0.0021 | 0.0013 | 4.0 | 234.0 | 17.61 | **4.06×** | 101.4% |
| $10^7$ ($L=7$) | Seq (1T) | 2.3095 | 2.2706 – 2.3445 | 0.0305 | 0.0284 | 2.0 | 271.0 | 4.33 | 1.00× | 100.0% |
| $10^7$ ($L=7$) | Par (4T) | 0.5821 | 0.5760 – 0.6009 | 0.0135 | 0.0104 | 4.0 | 304.0 | 17.18 | **3.97×** | 99.2% |
| $10^8$ ($L=8$) | Seq (1T) | 23.5823 | 23.0308 – 23.7080 | 0.0460 | 0.2684 | 2.0 | 292.0 | 4.24 | 1.00× | 100.0% |
| $10^8$ ($L=8$) | Par (4T) | 5.6963 | 5.6788 – 5.7454 | 0.0265 | 0.0265 | 3.0 | 293.0 | 17.56 | **4.14×** | 103.5% |

**Nhận xét:** Thời gian thực thi tăng tuyến tính theo $N$ trên đồ thị log-log. Về tách phạm vi thời gian, $T_{\text{init}}$ chỉ khoảng 2–4 µs và $T_{\text{I/O}}$ khoảng 230–360 µs: tại $N=10^6$ (4T), $T_{\text{I/O}}$ chiếm ~0.41% tổng thời gian (`0.057029 s`), còn tại $N=10^8$, $T_{\text{compute}}$ chiếm >99.99% tổng thời gian (`5.696491 s`).

### 5.2. Thí nghiệm EXP-02: Speedup & Efficiency theo số luồng ($P = 1, 2, 4, 6, 8, 12$, $N = 10^8$)

| Cấu hình ($N = 10^8$) | Median (s) | Min – Max (s) | IQR (s) | Std (s) | Throughput (M/s) | Speedup ($T_{\text{seq}}/T_P$) | Efficiency | $S_{\text{norm}}$ ($T_{P1}/T_P$) | $E_{\text{norm}}$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sequential (1T) | 22.1900 | 16.2357 – 23.8108 | 5.2762 | 3.3817 | 4.51 | 1.00× | 100.0% | — | — |
| Parallel Static (P=1) | 23.3619 | 16.9552 – 23.8893 | 3.4788 | 3.0167 | 4.28 | 0.95× | 95.0% | 1.00× | 100.0% |
| Parallel Static (P=2) | 11.3881 | 10.8915 – 11.5851 | 0.2284 | 0.2798 | 8.78 | 1.95× | 97.4% | 2.05× | 102.6% |
| Parallel Static (P=4) | 5.6850 | 5.4179 – 5.8157 | 0.0690 | 0.1456 | 17.59 | 3.90× | 97.6% | 4.11× | 102.7% |
| Parallel Static (P=6) | 3.7949 | 3.7710 – 4.0672 | 0.0435 | 0.1249 | 26.35 | 5.85× | 97.5% | 6.16× | 102.6% |
| Parallel Static (P=8) | 2.9371 | 2.9157 – 3.0919 | 0.1064 | 0.0780 | 34.05 | 7.56× | 94.4% | 7.95× | 99.4% |
| Parallel Static (P=12) | **2.3416** | 2.1253 – 2.4414 | **0.0135** | 0.1159 | **42.71** | **9.48×** | **79.0%** | **9.98×** | 83.1% |

**Phân tích chuyên sâu:**
- **Hiệu năng từ $P=1$ đến $P=6$:** Efficiency duy trì rất cao (~95.0%–97.6%) nhờ bản chất song song dữ liệu hoàn toàn độc lập của brute-force và kích thước $N=10^8$ đủ lớn để che lấp chi phí khởi tạo team OpenMP.
- **Mốc $P=8$ (số lõi vật lý) và $P=12$ (tổng số luồng logic):** Tại $P=8$, Efficiency giảm nhẹ còn 94.4% (Speedup **7.56×**) do bắt đầu sử dụng đồng thời các E-core có xung nhịp thấp hơn P-core. Khi tăng lên $P=12$ (khai thác toàn bộ 12 luồng logic qua Hyper-Threading trên 4 P-core + 4 E-core), thời gian tiếp tục giảm từ `2.937 s` xuống **`2.342 s`** (đạt **`42.71 triệu ứng viên/s`**, Speedup **`9.48×`**), nhưng Efficiency giảm xuống **`79.0%`** vì các luồng logic dùng chung đơn vị thực thi vật lý.
- **Độ phân tán:** Ở 1 luồng (`Seq` và `P=1`), IQR lớn (`5.276 s` và `3.479 s`) do lập lịch CPU hybrid P-core/E-core và Turbo Boost; khi $P \ge 4$, độ phân tán rất nhỏ (`IQR` chỉ còn `0.014 s` ở $P=12$).

### 5.3. Thí nghiệm EXP-03: Static vs. Dynamic Scheduling ($N = 10^8, P = 4$)

| Chiến lược lập lịch | Median (s) | Min – Max (s) | IQR (s) | Std (s) | Throughput (M/s) | Speedup (vs. fallback 22.886 s) |
|---|---:|---:|---:|---:|---:|---:|
| `static` | **4.6810** | 4.6550 – 4.7276 | 0.0463 | 0.0310 | 21.36 | 4.89× |
| `dynamic (chunk=1)` | **5.8351** | 5.6923 – 5.9034 | 0.0379 | 0.0776 | 17.14 | 3.92× |
| `dynamic (chunk=16)` | 4.6275 | 4.5670 – 4.6482 | 0.0470 | 0.0342 | 21.61 | 4.95× |
| `dynamic (chunk=64)` | 4.5624 | 4.4977 – 4.6781 | 0.0473 | 0.0668 | 21.92 | 5.02× |
| `dynamic (chunk=256)` | **4.4961** | 4.4841 – 4.5575 | **0.0189** | 0.0304 | **22.24** | **5.09×** |

**Nhận xét:** `dynamic (chunk=1)` chậm hơn ~**24.7%** so với `static` (`5.835 s` vs. `4.681 s`) do phải đồng bộ cấp phát $10^8$ lần từ hàng đợi công việc. Khi tăng `chunk_size` lên `16, 64, 256`, chi phí điều phối được triệt tiêu, giúp hiệu năng quay lại ngang và nhỉnh nhẹ hơn `static` (`4.496 s` tại `chunk=256` với `IQR = 0.0189 s`). *(Lưu ý: `baseline_seq_time` của `EXP03` được script tổng hợp lấy trung vị từ `EXP01` và `EXP02` là `22.886 s`; khi chạy `EXP03`, 4 luồng được hệ điều hành giữ ổn định trên các P-core nên thời gian trung vị ~`4.5–4.7 s`, dẫn tới chỉ số speedup hiển thị 4.89×–5.09×.)*

---

## 6. Kết luận, hạn chế và hướng phát triển

- **Kết quả đạt được:** Thiết kế thành công theo quy trình PCAM, cài đặt đúng đắn cả bản tuần tự và song song OpenMP, bổ sung đo tách phạm vi `T_init / T_compute / T_I/O / T_total`, và thử nghiệm đầy đủ trên 3 kích thước dữ liệu ($10^6, 10^7, 10^8$) cùng 6 mức luồng ($1, 2, 4, 6, 8, 12$). Phiên bản song song tăng tốc tối đa **9.48×** ở 12 luồng (đạt **42.71 triệu ứng viên/giây**).
- **Hạn chế:** Mới triển khai chế độ *exhaustive* (chưa đo riêng *early-stopping*), chưa mở rộng sang tập ký tự đầy đủ ($C=62$) hoặc tính toán phân tán trên GPU/đa nút.
- **Hướng phát triển:** Bổ sung chế độ *early-stopping* với cờ `atomic` hoặc `#pragma omp cancel for`; vector hóa hàm băm MD5 bằng SIMD (AVX2) để băm đồng thời nhiều ứng viên trên mỗi lõi; và mở rộng sang CUDA/OpenCL hoặc MPI + OpenMP.
