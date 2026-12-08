# BÁO CÁO ĐỒ ÁN LẬP TRÌNH TÍNH TOÁN SONG SONG
## Đề tài: Thiết kế PCAM, Song song hóa và Phân tích Hiệu năng Bài toán Tích vô hướng của Hai Vector với C++17 & OpenMP

---

## 1. Giới thiệu Bài toán và Cơ sở Lý thuyết

Cho hai vector số thực chính xác kép (`IEEE-754 double`, 8 bytes/phần tử) $\mathbf{a}, \mathbf{b} \in \mathbb{R}^N$. Tích vô hướng (*dot product*) được xác định bởi:

$$s = \mathbf{a} \cdot \mathbf{b} = \sum_{i=0}^{N-1} a_i \cdot b_i$$

Đây là nhân tính toán nền tảng (BLAS Level-1 `DDOT`) trong đại số tuyến tính số, phương pháp lặp Gradient liên hợp (Conjugate Gradient), học máy và mô phỏng vật lý. Về mặt hiệu năng máy tính, bài toán mang ba đặc trưng cốt lõi:
1. **Cường độ số học thấp (Memory-Bandwidth Bound)**: Mỗi cặp phần tử $(a_i, b_i)$ tiêu tốn $16\text{ bytes}$ đọc bộ nhớ nhưng chỉ thực hiện $2\text{ FLOPs}$ (1 nhân, 1 cộng), tức cường độ số học $I = 2 / 16 = 0.125\text{ FLOP/Byte}$. Theo **Mô hình Roofline**, khi dữ liệu vượt khỏi bộ nhớ đệm L3 Cache, tốc độ thực thi bị chặn trên bởi băng thông DRAM thay vì năng lực tính toán đỉnh của các nhân CPU.
2. **Mẫu truyền thông tập thể Rút gọn (Reduction)**: Các phép nhân độc lập hoàn toàn nhưng phép cộng dồn tạo phụ thuộc trên biến tổng, đòi hỏi chiến lược tích tụ cục bộ để tránh tranh chấp đồng bộ hóa và hiện tượng **False Sharing** trên cache line 64-byte.
3. **Tính không kết hợp của số học dấu phẩy động**: Trong chuẩn IEEE-754, thứ tự cộng khác nhau giữa tuần tự và song song sinh ra độ lệch làm tròn cỡ $O(N \cdot \varepsilon_{\text{mach}})$ với $\varepsilon_{\text{mach}} \approx 2.22 \times 10^{-16}$, cần được kiểm chứng chặt chẽ bằng thuật toán cộng bù sai số **Kahan Summation**.

---

## 2. Thiết kế Chương trình Song song theo Quy trình PCAM

Quy trình thiết kế 4 bước của Ian Foster (**PCAM**) được áp dụng có hệ thống:

### 2.1. Phân chia / Phân hoạch (Partitioning)
- Áp dụng **Phân rã theo miền dữ liệu (Domain Decomposition)** trên miền chỉ số $i \in \{0, 1, \dots, N-1\}$.
- Khởi đầu với $N$ tác vụ cơ sở mịn $t_i$: đọc $(a_i, b_i)$ và tính tích riêng $p_i = a_i \cdot b_i$.
- Khối lượng tính toán mỗi tác vụ mịn đồng nhất tuyệt đối ($2\text{ FLOPs}$), số tác vụ $N \in [10^5, 10^8]$ lớn hơn nhiều bậc so với số luồng phần cứng $P \le 22$.

### 2.2. Truyền thông / Giao tiếp (Communication)
Trên kiến trúc **Bộ nhớ chia sẻ (Shared Memory - OpenMP)**:
- Hai mảng đầu vào `a[]`, `b[]` là chỉ-đọc nên không phát sinh giao tiếp ghi giữa các luồng.
- Quá trình gom tổng riêng thuộc mẫu **Truyền thông tập thể (Collective Reduction)**. Đồ án cài đặt đối chứng cả 3 mức độ giao tiếp:
  - *Đồng bộ mịn mỗi phần tử (`omp_atomic`)*: $N$ thao tác nguyên tử trên bus bộ nhớ $\rightarrow$ nghẽn cổ chai nghiêm trọng.
  - *Ghi mảng chia sẻ không căn chỉnh (`omp_false_sharing`)*: 8 biến `double` liền kề cùng nằm trên một **cache line 64-byte**, gây bão vô hiệu hóa cache theo giao thức MESI.
  - *Cây rút gọn từ biến riêng (`omp_red_*`, `omp_simd_static`)*: Mỗi luồng chỉ giao tiếp **1 lần duy nhất** khi kết thúc vòng lặp với chi phí $O(P)$ không đáng kể.

### 2.3. Tích tụ (Agglomeration)
- Gom $N$ tác vụ mịn thành $P$ khối chỉ số liên tiếp kích thước $\approx N/P$ (hoặc các lô `chunk` liên tục).
- **Lợi ích đạt được**:
  - Giảm tần suất đồng bộ từ $N$ lần xuống $P$ lần; giữ biến tích lũy `sum` trực tiếp trên thanh ghi CPU.
  - Khai thác tối đa **tính địa phương không gian (Spatial Locality)**: mỗi cache line 64-byte nạp từ RAM phục vụ trọn vẹn 8 phần tử liên tiếp và kích hoạt bộ nạp trước phần cứng (*Hardware Prefetcher*).
  - Kết hợp tích tụ mức dữ liệu **SIMD AVX2/FMA** (`#pragma omp parallel for simd reduction(+:sum) aligned(a, b: 64)`) trên bộ đệm căn chỉnh 64-byte (`_aligned_malloc`), xử lý song song 4 số `double` (256-bit) trong một chu kỳ lệnh.

### 2.4. Ánh xạ (Mapping) trên Kiến trúc Nhân Lai (Hybrid CPU)
Vi xử lý thực nghiệm **Intel Core Ultra 7 155H** có kiến trúc không đồng nhất gồm **6 P-cores (12 luồng HT) + 8 E-cores + 2 LP E-cores = 16 nhân vật lý / 22 luồng logic**. Ba chiến lược ánh xạ được đánh giá thực nghiệm:
- `schedule(static)`: Phân chia tĩnh mỗi luồng một đoạn liên tiếp $N/P$, tối ưu tính địa phương cache và không tốn chi phí điều phối.
- `schedule(dynamic, 65536)`: Cấp phát động từng lô 65,536 phần tử (~1 MiB) giúp nhân P-core gánh nhiều việc hơn nhân E-core/LP E-core.
- `schedule(guided, 4096)`: Lô lớn ở đầu vòng lặp và giảm dần theo hàm mũ về cuối, dung hòa giữa chi phí điều phối thấp và cân bằng tải.

---

## 3. Cài đặt, Quản lý Tài nguyên và Phương pháp Đo đạc

1. **Quản lý bộ nhớ an toàn (RAII & Alignment)**: Lớp `AlignedVector` cấp phát vùng nhớ căn chỉnh 64-byte bằng `_aligned_malloc` và tự động giải phóng trong hàm hủy, xóa copy constructor và hỗ trợ move semantics, đảm bảo không rò rỉ bộ nhớ.
2. **Khởi tạo dữ liệu tất định không tranh chấp**: Sử dụng hàm băm chỉ số phi trạng thái `SplitMix64` (CC0 Public Domain) theo cặp `(seed, index)` giúp khởi tạo tuần tự (`init_vectors_sequential`) và khởi tạo song song First-Touch (`init_vectors_parallel`) tạo ra hai vector **giống hệt nhau từng bit** ở mọi số luồng mà không có trạng thái RNG chia sẻ.
3. **Tách riêng thời gian theo phạm vi**: Sử dụng `std::chrono::steady_clock` đo độc lập 4 pha:
   - `alloc_ms` (cấp phát bộ nhớ), `init_ms` (khởi tạo giá trị), `io_ms` (đọc/ghi tệp trên đĩa), `compute_ms` (thời gian tính tích vô hướng thuần túy) và `total_ms` (tổng thời gian toàn trình).
4. **Quy trình thống kê**: Mỗi cấu hình chạy **1 lần Warm-up** + **07 lần đo chính thức** ($\ge 05$ lần theo yêu cầu). Báo cáo sử dụng **Trung vị (Median)** để tính Speedup $S_p = T_{\text{seq}} / T_p$ và Efficiency $E_p = S_p / P$, kèm độ phân tán **Min-Max**, **Khoảng tứ phân vị (IQR = Q3 - Q1)** và **Độ lệch chuẩn mẫu (StdDev)**.

---

## 4. Môi trường Thực nghiệm

| Thành phần | Thông số chi tiết (trích xuất từ `results/environment.json`) |
| :--- | :--- |
| **Bộ xử lý (CPU)** | Intel(R) Core(TM) Ultra 7 155H (~3.0 GHz base, 24 MiB L3 Cache) |
| **Cấu trúc nhân / luồng** | 16 nhân vật lý (6 P-cores + 8 E-cores + 2 LP E-cores), **22 luồng logic** |
| **Bộ nhớ RAM** | 31.61 GiB LPDDR5x (khả dụng ~17.86 GiB khi đo) |
| **Hệ điều hành** | Windows 11 64-bit (`Windows-11-10.0.26300-SP0`) |
| **Trình biên dịch** | MSYS2 MinGW-w64 UCRT64 `g++ 16.2.0` (chuẩn `C++17`) |
| **Phiên bản thư viện** | OpenMP 5.2 (`_OPENMP = 202111`) |
| **Cờ tối ưu hóa** | Chính: `-O3 -march=native -fopenmp -static` (đối chứng: `-O0`, `-O2`) |
| **Kiểu dữ liệu & Căn chỉnh** | `double` IEEE-754 64-bit, căn chỉnh bộ nhớ `64 bytes` |

---

## 5. Kết quả Thực nghiệm và Phân tích Chuyên sâu

### 5.1. Thời gian Thực thi, Speedup và Efficiency theo Quy mô Dữ liệu

Bảng dưới tổng hợp kết quả đo thực tế (7 lần lặp/cấu hình) của phương án tối ưu `omp_simd_static` và `omp_red_static` đối chiếu với `seq_baseline`:

| Cỡ dữ liệu $N$ (Dung lượng) | Phương án | Luồng $P$ | Median (ms) | Min - Max (ms) | IQR (ms) | StdDev (ms) | Speedup $S_p$ | Efficiency $E_p$ | Băng thông (GB/s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **$10^5$** (1.53 MiB - L2/L3) | `seq_baseline` | 1 | 0.0457 | 0.0454 - 0.0462 | 0.0001 | 0.0003 | 1.00x | 100.0% | 35.01 |
| **$10^5$** (1.53 MiB - L2/L3) | `omp_simd_static` | 1 | **0.0199** | 0.0199 - 0.0203 | 0.0001 | 0.0001 | **2.30x** | 229.6% | **80.40** |
| **$10^5$** (1.53 MiB - L2/L3) | `omp_simd_static` | 4 | 0.0373 | 0.0369 - 0.0419 | 0.0006 | 0.0018 | 1.23x | 30.6% | 42.90 |
| **$10^5$** (1.53 MiB - L2/L3) | `omp_simd_static` | 22 | 0.0831 | 0.0772 - 0.0853 | 0.0032 | 0.0028 | 0.55x | 2.5% | 19.25 |
| **$10^6$** (15.3 MiB - L3) | `seq_baseline` | 1 | 0.6804 | 0.6591 - 0.7280 | 0.0331 | 0.0258 | 1.00x | 100.0% | 23.52 |
| **$10^6$** (15.3 MiB - L3) | `omp_simd_static` | 1 | 0.3679 | 0.3510 - 0.4008 | 0.0121 | 0.0155 | 1.85x | 184.9% | 43.49 |
| **$10^6$** (15.3 MiB - L3) | `omp_simd_static` | 4 | 0.1370 | 0.1345 - 0.1811 | 0.0165 | 0.0171 | 4.97x | 124.2% | 116.79 |
| **$10^6$** (15.3 MiB - L3) | `omp_simd_static` | 8 | **0.1343** | 0.1313 - 0.1533 | 0.0059 | 0.0076 | **5.07x** | 63.3% | **119.14** |
| **$10^6$** (15.3 MiB - L3) | `omp_red_static` | 6 | 0.1463 | 0.1355 - 0.1893 | 0.0406 | 0.0235 | 4.65x | 77.5% | 109.36 |
| **$10^7$** (152.6 MiB - DRAM) | `seq_baseline` | 1 | 7.4861 | 7.1290 - 8.2165 | 0.7477 | 0.4494 | 1.00x | 100.0% | 21.37 |
| **$10^7$** (152.6 MiB - DRAM) | `omp_simd_static` | 8 | 3.1403 | 2.6600 - 4.0413 | 0.7217 | 0.5061 | 2.38x | 29.8% | 50.95 |
| **$10^7$** (152.6 MiB - DRAM) | `omp_simd_static` | 22 | **2.4292** | 2.2856 - 3.5553 | 0.4355 | 0.4363 | **3.08x** | 14.0% | **65.87** |
| **$10^8$** (1.49 GiB - DRAM) | `seq_baseline` | 1 | 88.8310 | 84.5303 - 94.7568 | 6.1306 | 3.9141 | 1.00x | 100.0% | 18.01 |
| **$10^8$** (1.49 GiB - DRAM) | `omp_red_static` | 2 | 52.2363 | 50.6190 - 58.3879 | 4.4510 | 2.9482 | 1.70x | 85.0% | 30.63 |
| **$10^8$** (1.49 GiB - DRAM) | `omp_red_static` | 4 | 32.4246 | 31.8390 - 33.8351 | 0.9242 | 0.7358 | 2.74x | 68.5% | 49.35 |
| **$10^8$** (1.49 GiB - DRAM) | `omp_red_static` | 6 | 25.5631 | 24.4883 - 30.8501 | 3.1910 | 2.3821 | 3.47x | 57.9% | 62.59 |
| **$10^8$** (1.49 GiB - DRAM) | `omp_red_guided` | 8 | 22.4893 | 22.1260 - 25.4959 | 1.3484 | 1.2417 | 3.95x | 49.4% | 71.14 |
| **$10^8$** (1.49 GiB - DRAM) | `omp_red_static` | 12 | 22.5759 | 21.8551 - 24.4810 | 1.6541 | 1.0315 | 3.93x | 32.8% | 70.87 |
| **$10^8$** (1.49 GiB - DRAM) | `omp_red_static` | 22 | **21.4984** | 21.0226 - 23.0954 | 1.2861 | 0.7852 | **4.13x** | 18.8% | **74.42** |
| **$10^8$** (1.49 GiB - DRAM) | `omp_simd_static` | 22 | 21.7882 | 20.9999 - 22.9502 | 1.2160 | 0.7324 | 4.08x | 18.5% | 73.43 |

![Thời gian thực thi theo số luồng trên 4 quy mô dữ liệu](../results/charts/fig1_execution_time_scaling.png)

![Speedup và Efficiency trên 4 quy mô dữ liệu](../results/charts/fig2_speedup_and_efficiency.png)

![Băng thông bộ nhớ hiệu dụng và trần Roofline DRAM](../results/charts/fig3_bandwidth_roofline.png)

**Nhận xét khoa học từ số liệu thực nghiệm:**
1. **Miền kích thước nhỏ ($N = 10^5$, 1.53 MiB — Chi phí quản lý luồng chiếm ưu thế)**:
   - Ở `P = 1`, chỉ thị `#pragma omp simd` giúp tăng tốc **2.30 lần** (`0.0457 ms` $\rightarrow$ `0.0199 ms`, đạt `80.4 GB/s` từ L2/L3 Cache) nhờ trình biên dịch vector hóa AVX2/FMA (trong khi `seq_baseline` không dùng `-ffast-math` phải cộng tuần tự trái sang phải để tuân thủ IEEE-754).
   - Khi tăng lên `2..22` luồng, thời gian tính toán thực tế chỉ ~20 µs trong khi chi phí đánh thức và đồng bộ rào chắn (*barrier*) cho 22 luồng tốn ~60 µs, làm thời gian tăng ngược lên `0.0831 ms` (`Speedup = 0.55x`). Kết quả này chỉ ra ngưỡng hạt (*granularity threshold*): không nên bật đa luồng cho tích vô hướng khi $N \lesssim 2 \times 10^5$.
2. **Miền khớp bộ nhớ đệm L3 ($N = 10^6$, 15.26 MiB < 24 MiB L3 Cache — Đỉnh Speedup)**:
   - Toàn bộ 2 vector nằm gọn trong L3 Cache nên các nhân không bị nghẽn bởi RAM. Sự kết hợp giữa đa nhân và vector hóa SIMD (`omp_simd_static`) đưa Speedup lên tới **4.97x ở 4 luồng** (Efficiency quy chiếu theo bản tuần tự vô hướng đạt `124.2%`) và đạt đỉnh **5.07x ở 8 luồng** với băng thông L3 thực tế đạt **119.14 GB/s**.
3. **Miền dữ liệu lớn trên DRAM ($N = 10^8$, 1.49 GiB — Bão hòa băng thông bộ nhớ)**:
   - Một nhân đơn chỉ khai thác được `18.01 GB/s` băng thông đọc RAM (`88.83 ms`).
   - Khi mở rộng lên `6` nhân P-core, băng thông đạt `62.59 GB/s` (`Speedup = 3.47x`). Từ `8` đến `22` luồng, đường cong băng thông tiệm cận ngang tại trần vật lý của bus LPDDR5x trên máy là **~74.4 GB/s** (`21.50 ms`, `Speedup = 4.13x`). Đây là minh chứng thực nghiệm chuẩn xác cho **Mô hình Roofline** đối với bài toán có cường độ số học `0.125 FLOP/Byte`.

---

### 5.2. Tác động của Tranh chấp Đồng bộ hóa và False Sharing

Tại $N = 10^6$ (dữ liệu nằm trong L3 Cache giúp bộc lộ rõ nhất chi phí giao thức đồng bộ cache MESI):
- **Không tích tụ (`omp_atomic`)**: Tốn `8.61 ms` ở 1 luồng và vọt lên **`83.16 ms` ở 22 luồng** — chậm hơn bản tuần tự **122 lần** (`Speedup = 0.0082x`) và chậm hơn `omp_simd_static` tới **619 lần** do 22 luồng liên tục khóa tranh chấp một địa chỉ ô nhớ duy nhất.
- **False Sharing vs. Cache-Line Padding (`alignas(64)`)**: Khi các luồng ghi liên tục vào mảng `partial[tid]` không căn chỉnh (8 phần tử `double` dùng chung 1 cache line 64-byte), thời gian tại `P = 8` là `1.1211 ms`. Chỉ cần bổ sung đệm căn chỉnh 64-byte (`omp_padded`), thời gian giảm xuống `0.7208 ms` (**nhanh hơn 35.7%**).
- **Tích tụ trên thanh ghi (`omp_red_static` & `omp_simd_static`)**: Loại bỏ hoàn toàn thao tác ghi bộ nhớ L1 ở mỗi vòng lặp, rút thời gian từ `0.7208 ms` xuống `0.1343 ms` (**nhanh thêm 5.37 lần**).

![Phân tích chi phí đồng bộ hóa và False Sharing](../results/charts/fig4_synchronization_false_sharing.png)

---

### 5.3. Chiến lược Ánh xạ (Static, Dynamic, Guided) trên CPU Lai P-core / E-core

Tại $N = 10^8$ trên vi xử lý lai **Intel Core Ultra 7 155H**:
- **Ở vùng chỉ dùng nhân P-core ($P \le 6$)**: Các nhân có tốc độ đồng đều nên `schedule(static)` (`25.56 ms`) và `schedule(guided)` (`25.23 ms`) vượt trội hơn `schedule(dynamic, 65536)` (`26.79 ms`) nhờ không tốn chi phí cấp phát chunk động.
- **Ở vùng chuyển tiếp lai ($P = 8$: kết hợp P-core và E-core/HT)**: Sự chênh lệch xung nhịp giữa các luồng lộ rõ khi băng thông RAM chưa bão hòa hoàn toàn. Lúc này `schedule(guided)` đạt **`22.49 ms` (`3.95x`)** và `schedule(dynamic)` đạt **`23.57 ms` (`3.77x`)**, vượt qua `schedule(static)` (`25.24 ms`, `3.52x`) tới **11%** nhờ tự động chia nhiều khối công việc hơn cho các P-core nhanh.
- **Ở vùng bão hòa toàn chip ($P = 22$)**: Khi cả 22 luồng cùng bão hòa trần băng thông DRAM `~74 GB/s`, `schedule(static)` đạt tốt nhất (`21.50 ms`, `4.13x`) vì bảo toàn tính địa phương luồng bộ nhớ và tránh tranh chấp hàng đợi chunk của 22 luồng (`dynamic` bị chậm xuống `25.91 ms`).

![So sánh ánh xạ Static, Dynamic, Guided trên CPU lai](../results/charts/fig5_hybrid_scheduling.png)

---

### 5.4. Phân tích Tách pha Thời gian (`Init`, `Disk I/O`, `Compute`) và Định luật Amdahl

Kết quả đo toàn trình từ cấp phát đến ghi kết quả tại $N = 10^7$ (152.6 MiB):

| Kịch bản toàn trình | Luồng $P$ | Alloc + Init (ms) | File I/O (ms) | Compute (ms) | Total (ms) | Speedup Compute | Speedup Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Khởi tạo tuần tự** (`phase_seq_init`) | 1 | 49.27 | 0.63 | 6.69 | 56.56 | 1.00x | 1.00x |
| **Khởi tạo tuần tự** (`phase_seq_init`) | 16 | 43.48 | 0.45 | **4.12** | 48.37 | **1.62x** | **1.17x** |
| **Khởi tạo song song** (`phase_par_init`) | 1 | 45.29 | 0.56 | 6.79 | 52.45 | 1.00x | 1.00x |
| **Khởi tạo song song** (`phase_par_init`) | 8 | **16.82** | 0.55 | **2.88** | **20.26** | **2.35x** | **2.59x** |
| **Khởi tạo song song** (`phase_par_init`) | 22 | **16.17** | 0.53 | 3.31 | **19.48** | 2.05x | **2.69x** |
| **Đọc tệp nhị phân đĩa** (`phase_disk_io`) | 1 | 0.00 | 61.61 | 6.55 | 68.53 | 1.00x | 1.00x |
| **Đọc tệp nhị phân đĩa** (`phase_disk_io`) | 8 | 0.00 | 65.05 | **4.50** | 69.55 | **1.46x** | **0.99x** |

![Phân tách thời gian Init, Disk I/O, Compute và Định luật Amdahl](../results/charts/fig6_phase_breakdown_amdahl.png)

- Khi đọc dữ liệu từ ổ cứng (`phase_disk_io`), thời gian I/O chiếm **90.4%** tổng thời gian (`61.61 / 68.53 ms`). Theo **Định luật Amdahl**, dù pha tính toán giảm xuống `4.50 ms`, tổng thời gian hầu như không giảm (`Speedup_total` bị chặn dưới ngưỡng lý thuyết $\frac{1}{0.904} = 1.11\times$).
- Tương tự, nếu chỉ song song hóa phép nhân vô hướng mà để khởi tạo dữ liệu tuần tự (`phase_seq_init`, chiếm 87.1% thời gian), `Speedup_total` bị kẹt ở **1.17x**. Khi song song hóa cả bước khởi tạo theo chiến lược **First-Touch** (`phase_par_init`), tổng thời gian giảm từ `52.45 ms` xuống **`19.48 ms` (`Speedup_total = 2.69x`)**, đồng thời cải thiện cả tốc độ pha `Compute` (`4.60 ms` $\rightarrow$ `2.88 ms` ở `P = 8`) nhờ trang bộ nhớ được cấp phát gần nhân xử lý.

---

### 5.5. Ảnh hưởng của Cờ Tối ưu Trình biên dịch và Kiểm chứng Độ chính xác Số học

1. **So sánh cờ biên dịch (`-O0` vs `-O2` vs `-O3 -march=native` tại $N = 10^7$)**:
   - Ở `seq_baseline (P = 1)`, bật `-O3 -march=native` giảm thời gian từ `21.15 ms` (`-O0`) xuống `8.29 ms` (**nhanh hơn 2.55 lần**).
   - Ở `-O0`, chỉ thị `#pragma omp simd` tại `P = 1` không kích hoạt được tập lệnh vector (`23.75 ms`), nhưng khi biên dịch với `-O3 -march=native`, trình biên dịch sinh mã AVX2 + FMA giúp thời gian giảm xuống `6.49 ms` tại `P = 1` và đạt **`2.49 ms` tại `P = 22`** (**tăng tốc tổng cộng 8.51 lần** so với tuần tự `-O0`).
2. **Kiểm chứng sai số dấu phẩy động**:
   - Trên toàn bộ 2,009 lần chạy thực nghiệm (kể cả tại $N = 10^8$), sai số tương đối lớn nhất $|\hat{s} - s_{\text{kahan}}| / |s_{\text{kahan}}|$ của các phương án `omp_red_*` và `omp_simd_static` đều nằm trong khoảng **`1.1e-16` đến `4.8e-14`**, nhỏ hơn nhiều bậc so với ngưỡng dung sai kỹ thuật (`1e-10`) và chứng minh việc chia cây tổng riêng theo khối vừa loại bỏ race condition vừa cải thiện độ ổn định số học (tương tự *pairwise summation*).

![Ảnh hưởng của cờ tối ưu hóa trình biên dịch](../results/charts/fig7_compiler_flags.png)

---

## 6. Kết luận và Khuyến nghị Kỹ thuật

1. **Quy trình PCAM** giúp nhận diện chính xác bản chất bài toán tích vô hướng: phân rã miền dữ liệu đồng nhất, khử giao tiếp bằng tích tụ thanh ghi + SIMD 64-byte aligned, và lựa chọn chiến lược ánh xạ phù hợp với kiến trúc nhân lai P-core/E-core.
2. **Ngưỡng áp dụng thực tế**:
   - Với vector nhỏ ($N \lesssim 2 \times 10^5$): Nên dùng **1 luồng kết hợp vector hóa SIMD** (`omp_simd_static` với `P = 1`, nhanh gấp `2.30x` tuần tự chuẩn) để tránh chi phí tạo/đồng bộ luồng OpenMP.
   - Với vector trung bình nằm trong L3 Cache ($N \approx 10^6$): Dùng `omp_simd_static` với **`4 - 8` luồng** đạt hiệu quả cao nhất (`Speedup = 5.07x`, băng thông L3 `119.1 GB/s`).
   - Với vector lớn trên DRAM ($N \ge 10^7$): Cần song song hóa đồng thời cả khâu khởi tạo dữ liệu (*Parallel First-Touch*); sử dụng `schedule(guided)` ở số luồng trung bình (`P = 8`) trên CPU lai hoặc `schedule(static)` + SIMD ở `12 - 22` luồng để chạm trần băng thông bộ nhớ vật lý (`~74.4 GB/s`, `Speedup = 4.13x`).
