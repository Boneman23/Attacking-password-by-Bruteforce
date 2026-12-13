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
- Đánh giá thực nghiệm qua tối thiểu 03 kích thước dữ liệu ($10^6, 10^7, 10^8$), 06 cấu hình số luồng ($P \in \{1, 2, 4, 8, 16, 22\}$) và 02 chiến lược lập lịch (`static` vs `dynamic`).
- **Phạm vi học thuật:** Toàn bộ dữ liệu thử nghiệm là giả lập do nhóm tự tạo và chạy cục bộ; không tấn công tài khoản, website hay hệ thống thật.

---

## 2. Thiết kế theo quy trình PCAM và kiến trúc chương trình

### 2.1. Thiết kế song song theo quy trình PCAM
1. **Partitioning (Phân rã):** Phân rã không gian $N = C^L$ thành $N$ tác vụ hạt mịn độc lập theo chỉ số nguyên $i \in [0, N-1]$. Mỗi tác vụ thực hiện: sinh chuỗi `candidate(i)` $\rightarrow$ băm MD5 $\rightarrow$ so khớp 16 byte digest với `target_hash`.
2. **Communication (Giao tiếp):** Các tham số cấu hình (`charset`, `target_hash`, $L$, `total`) chỉ đọc (*shared read-only*). Không có giao tiếp giữa các tác vụ trong quá trình tính toán; chỉ tổng hợp kết quả cuối cùng qua `reduction(+:attempts)` và `reduction(min:found_index)`.
3. **Agglomeration (Gom nhóm):** Gom các chỉ số liên tiếp thành các khối (*chunk*) nhằm giảm chi phí điều phối và tăng hiệu quả bộ nhớ đệm cục bộ. Hỗ trợ 2 chiến lược gom nhóm: `static` (chia đều $N/P$ liên tiếp) và `dynamic` (`chunk_size` $\in \{1, 16, 64, 256\}$). Các vùng đệm `candidate[65]` và `digest[16]` cấp phát cục bộ (*private*) trong thân vòng lặp của từng luồng.
4. **Mapping (Ánh xạ):** Ánh xạ các nhóm tác vụ lên $P$ luồng OpenMP thông qua `num_threads(P)` ($P \in \{1, 2, 4, 8, 16, 22\}$) trên CPU lai đa lõi Intel Core Ultra 7 155H (16 lõi vật lý: 6 P-cores + 8 E-cores + 2 LP E-cores, 22 luồng logic).

### 2.2. Kiến trúc module và biểu diễn cơ số $C$
Chương trình được tổ chức thành các module độc lập thông qua hợp đồng giao diện tại [include/common.h](../include/common.h):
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
Biên dịch bằng MSYS2 MinGW-w64 UCRT64 `gcc 16.2.0` với cờ `-O2 -Wall -Wextra -std=c11 -fopenmp -static`:
- `test_generator.exe`: **24 PASS, 0 FAIL** (kiểm tra $10^3, 2^{10}, 62^{10}$, tràn $62^{11}$, biên `index >= C^L`).
- `test_sequential.exe`: **14 PASS, 0 FAIL** (khớp vector chuẩn RFC 1321 `MD5("abc")`, `MD5("")`, các vị trí đầu/giữa/cuối/ngoài charset).
- `test_parallel.exe`: **51 PASS, 0 FAIL** (đối chiếu 100% với tuần tự trên cả 6 mức luồng `1, 2, 4, 8, 16, 22` và cả `static`/`dynamic`).

---

## 4. Phương pháp đo thời gian theo phạm vi và Môi trường thử nghiệm

### 4.1. Đo thời gian tổng và tách phạm vi
Trong [src/benchmark.c](../src/benchmark.c) và [src/main.c](../src/main.c), thời gian một lượt chạy được tách thành 4 thành phần bằng bộ đếm `omp_get_wtime()`:
1. **`init_seconds` ($T_{\text{init}}$):** Khởi tạo `SearchConfig`, băm mật khẩu mục tiêu `password_hash()`, kiểm tra hợp lệ `validate_config` và thiết lập lịch `omp_set_schedule()`.
2. **`compute_seconds` ($T_{\text{compute}}$):** Vùng thực thi thuật toán brute-force `[0 .. N-1]` (đối với bản song song bao gồm cả chi phí tạo/join nhóm luồng OpenMP và `reduction`).
3. **`io_seconds` ($T_{\text{I/O}}$):** Mở tệp, định dạng dòng dữ liệu, ghi/flush ra `results/benchmark.csv` và đóng tệp.
4. **`total_seconds` ($T_{\text{total}}$):** $T_{\text{total}} = T_{\text{init}} + T_{\text{compute}} + T_{\text{I/O}}$.

*(Lưu ý kỹ thuật: Trên MinGW-w64 `libgomp` của Windows, độ phân giải của `omp_get_wtime()` ở mức ~1 ms nên các pha cực ngắn dưới 1 ms như $T_{\text{init}}$ và $T_{\text{I/O}}$ ghi nhận giá trị `0.000 s` hoặc `0.001 s`.)*

### 4.2. Môi trường thử nghiệm
| Thành phần | Thông số thực tế |
|---|---|
| **CPU** | Intel(R) Core(TM) Ultra 7 155H (16 Cores vật lý: 6 P-cores + 8 E-cores + 2 LP E-cores, **22 Logical Processors**, base ~3.00 GHz) |
| **GPU** | Không sử dụng (thực nghiệm thuần CPU đa lõi) |
| **RAM** | 31.61 GiB LPDDR5x |
| **Hệ điều hành** | Microsoft Windows 11 (Build 26300, 64-bit) |
| **Compiler & Cờ tối ưu** | MSYS2 MinGW-w64 UCRT64 `gcc 16.2.0`, `-O2 -Wall -Wextra -std=c11 -fopenmp -static` |
| **Thư viện** | OpenMP 5.2 (`_OPENMP = 202111`, GNU `libgomp`), MD5 nội bộ (RFC 1321), Python 3.13.7 (`pandas 3.0.3`, `matplotlib 3.11.2`, `numpy 2.4.4`) |

Mỗi cấu hình đều thực hiện **1 lượt warm-up** và **5 lượt đo chính thức**, tổng hợp bằng **Median**, **Min–Max**, **IQR** và **Độ lệch chuẩn (Std)**.

---

## 5. Kết quả thực nghiệm và phân tích

### 5.1. Thí nghiệm EXP-01: Ảnh hưởng của quy mô dữ liệu ($N = 10^6, 10^7, 10^8$)
Charset `"0123456789"` ($C=10$), $L \in \{6, 7, 8\}$, so sánh Tuần tự vs. Song song (`static`, $P=4$):

| $N$ ($L$) | Thuật toán | Median (s) | Min – Max (s) | IQR (s) | Std (s) | $T_{\text{init}}$ (s) | $T_{\text{I/O}}$ (s) | Throughput (M/s) | Speedup | Eff. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| $10^6$ ($L=6$) | Seq (1T) | 0.1620 | 0.1610 – 0.1660 | 0.0020 | 0.0020 | 0.000 | 0.000 | 6.17 | 1.00× | 100.0% |
| $10^6$ ($L=6$) | Par (4T) | 0.0470 | 0.0410 – 0.0570 | 0.0060 | 0.0064 | 0.000 | 0.000 | 21.28 | **3.45×** | 86.2% |
| $10^7$ ($L=7$) | Seq (1T) | 1.7110 | 1.6640 – 1.7430 | 0.0500 | 0.0340 | 0.000 | 0.001 | 5.84 | 1.00× | 100.0% |
| $10^7$ ($L=7$) | Par (4T) | 0.4090 | 0.3860 – 0.4380 | 0.0210 | 0.0210 | 0.000 | 0.001 | 24.45 | **4.18×** | 104.6% |
| $10^8$ ($L=8$) | Seq (1T) | 17.3310 | 17.1390 – 17.6070 | 0.2330 | 0.1858 | 0.000 | 0.001 | 5.77 | 1.00× | 100.0% |
| $10^8$ ($L=8$) | Par (4T) | 4.8920 | 4.0190 – 6.5650 | 0.8420 | 1.0114 | 0.000 | 0.001 | 20.44 | **3.54×** | 88.6% |

**Nhận xét:** Thời gian thực thi tăng tỷ lệ thuận gần tuyến tính theo $N$ trên đồ thị log-log. Về tách phạm vi thời gian, $T_{\text{init}} < 1\text{ ms}$ (`0.000 s`) và $T_{\text{I/O}} \le 0.001\text{ s}$ (`1 ms`) không đổi khi $N$ tăng: tại $N=10^7$ (4T), $T_{\text{compute}}$ chiếm **99.76%** (`0.409 / 0.410 s`), còn tại $N=10^8$, $T_{\text{compute}}$ chiếm **>99.98%** tổng thời gian (`4.892 / 4.892 s`).

### 5.2. Thí nghiệm EXP-02: Speedup & Efficiency theo số luồng ($P = 1, 2, 4, 8, 16, 22$, $N = 10^8$)

| Cấu hình ($N = 10^8$) | Median (s) | Min – Max (s) | IQR (s) | Std (s) | Throughput (M/s) | Speedup ($T_{\text{seq}}/T_P$) | Efficiency | $S_{\text{norm}}$ ($T_{P1}/T_P$) | $E_{\text{norm}}$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sequential (1T) | 16.5480 | 16.2120 – 17.5300 | 0.3580 | 0.5022 | 6.04 | 1.00× | 100.0% | — | — |
| Parallel Static (P=1) | 15.9520 | 15.8770 – 16.4880 | 0.4420 | 0.2828 | 6.27 | 1.04× | 103.7% | 1.00× | 100.0% |
| Parallel Static (P=2) | 7.7790 | 7.6720 – 8.2000 | 0.2810 | 0.2210 | 12.86 | 2.13× | 106.4% | 2.05× | 102.5% |
| Parallel Static (P=4) | 4.9110 | 4.8760 – 4.9410 | 0.0390 | 0.0276 | 20.36 | 3.37× | 84.2% | 3.25× | 81.2% |
| Parallel Static (P=8) | 3.2710 | 3.2580 – 3.4100 | 0.1100 | 0.0714 | 30.57 | 5.06× | 63.2% | 4.88× | 61.0% |
| Parallel Static (P=16) | 2.7820 | 2.5420 – 3.1040 | 0.1140 | 0.2070 | 35.95 | 5.95× | 37.2% | 5.73× | 35.8% |
| Parallel Static (P=22) | **2.2990** | 2.2420 – 2.5350 | **0.0890** | 0.1152 | **43.50** | **7.20×** | **32.7%** | **6.94×** | 31.5% |

**Phân tích chuyên sâu trên kiến trúc lai Intel Core Ultra 7 155H:**
- **Mốc $P=1, 2$ (thuần P-core với Turbo Boost cao):** Speedup đạt `1.04×` (`P=1`) và `2.13×` (`P=2`, Efficiency `106.4%`) do khi chỉ hoạt động 1–2 luồng, CPU đẩy xung nhịp Turbo trên P-core cao hơn và kích thước $N=10^8$ che lấp hoàn toàn chi phí khởi tạo team OpenMP.
- **Mốc $P=4, 8$ (mở rộng P-core sang E-core):** Từ `P=4` (`4.911 s`, `3.37×`) lên `P=8` (`3.271 s`, `5.06×`), thông lượng tăng lên **30.57 triệu ứng viên/s** nhưng Efficiency giảm còn `63.2%` do giới hạn công suất nhiệt (TDP) làm giảm xung toàn chip và một phần luồng được lập lịch lên các E-core có IPC/xung nhịp thấp hơn P-core.
- **Mốc $P=16$ (tổng số lõi vật lý) và $P=22$ (tổng số luồng logic):** Khi chạy ở `P=16` (`2.782 s`, `5.95×`) và tối đa `P=22` (`2.299 s`, **43.50 triệu ứng viên/s**, Speedup **`7.20×`**), thời gian tiếp tục rút ngắn nhờ tận dụng đồng thời 6 P-cores (12 luồng HT), 8 E-cores và 2 LP E-cores. Tuy nhiên Efficiency giảm xuống `32.7%` vì: (1) Hyper-Threading chia sẻ cùng đơn vị ALU vật lý trên P-core, (2) chênh lệch tốc độ giữa P-core và LP E-core gây chờ đợi tại rào chắn cuối vòng `schedule(static)`, và (3) giảm xung Turbo đa nhân.
- **Độ phân tán:** Các cấu hình đa luồng $P \ge 4$ có độ ổn định rất cao (`IQR` chỉ từ `0.039 s` đến `0.114 s`).

### 5.3. Thí nghiệm EXP-03: Static vs. Dynamic Scheduling ($N = 10^8, P = 4$)

| Chiến lược lập lịch | Median (s) | Min – Max (s) | IQR (s) | Std (s) | Throughput (M/s) | Speedup (vs. fallback 16.940 s) |
|---|---:|---:|---:|---:|---:|---:|
| `static` | 5.2040 | 5.0520 – 5.2440 | 0.1320 | 0.0859 | 19.22 | 3.26× |
| `dynamic (chunk=1)` | **23.9350** | 22.6870 – 27.2610 | 2.4510 | 1.8831 | 4.18 | **0.71×** |
| `dynamic (chunk=16)` | 6.0360 | 5.9820 – 6.3980 | 0.3310 | 0.2010 | 16.57 | 2.81× |
| `dynamic (chunk=64)` | 5.0120 | 4.8770 – 5.1320 | **0.0770** | 0.0944 | 19.95 | 3.38× |
| `dynamic (chunk=256)` | **5.0030** | 4.7150 – 6.4570 | 0.2350 | 0.7010 | **19.99** | **3.39×** |

**Nhận xét:**
- `dynamic (chunk=1)` chậm thảm hại (**23.935 s**, thậm chí chậm hơn cả chạy tuần tự 1 luồng `16.940 s` với Speedup `0.71×`) vì 4 luồng phải tranh chấp khóa đồng bộ nội bộ để lấy từng ứng viên đơn lẻ **100 triệu lần**, khiến chi phí điều phối lấn át hoàn toàn chi phí tính 1 mã MD5.
- Khi tăng `chunk_size` lên `16` (`6.036 s`), `64` (`5.012 s`, `IQR = 0.077 s`) và `256` (`5.003 s`, `19.99 triệu/s`), chi phí lấy chunk được phân bổ đều và giảm xuống không đáng kể; thậm chí `dynamic (chunk=64/256)` nhỉnh nhẹ hơn `static` (`5.204 s`) khoảng ~**4%** do cân bằng tải tốt hơn nếu có chênh lệch nhỏ giữa các lõi trên CPU lai.

---

## 6. Kết luận, hạn chế và hướng phát triển

- **Kết quả đạt được:** Thiết kế thành công theo quy trình PCAM, cài đặt đúng đắn cả bản tuần tự và song song OpenMP, tách phạm vi đo thời gian `T_init / T_compute / T_I/O / T_total`, và thực nghiệm đầy đủ trên 3 kích thước dữ liệu ($10^6, 10^7, 10^8$) cùng 6 mức luồng ($1, 2, 4, 8, 16, 22$). Phiên bản song song tăng tốc tối đa **7.20×** ở 22 luồng (đạt **43.50 triệu ứng viên/giây**, giảm thời gian từ `16.548 s` xuống `2.299 s`).
- **Hạn chế:** Mới triển khai chế độ *exhaustive* (chưa đo riêng *early-stopping*), chưa mở rộng sang tập ký tự đầy đủ ($C=62$) hoặc tính toán phân tán trên GPU/đa nút.
- **Hướng phát triển:** Bổ sung chế độ *early-stopping* với cờ `atomic` hoặc `#pragma omp cancel for`; vector hóa hàm băm MD5 bằng SIMD (AVX2) để băm đồng thời nhiều ứng viên trên mỗi lõi; và mở rộng sang CUDA/OpenCL hoặc MPI + OpenMP.
