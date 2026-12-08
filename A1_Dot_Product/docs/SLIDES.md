# SLIDE TRÌNH BÀY ĐỒ ÁN LẬP TRÌNH TÍNH TOÁN SONG SONG

---

## Slide 1: Trang bìa
- **Đề tài**: Thiết kế PCAM, Song song hóa và Phân tích Hiệu năng Bài toán Tích vô hướng 2 Vector với C++17 & OpenMP
- **Học phần**: Lập trình Tính toán Song song
- **Công nghệ**: C++17, OpenMP 5.2, AVX2/FMA SIMD, GCC 16.2.0
- **Nền tảng thực nghiệm**: Intel Core Ultra 7 155H (16 nhân / 22 luồng lai P-core & E-core, 31.61 GiB LPDDR5x RAM)

---

## Slide 2: Phát biểu Bài toán & Đặc trưng Roofline
- **Công thức**: $s = \mathbf{a} \cdot \mathbf{b} = \sum_{i=0}^{N-1} a_i b_i$ với $\mathbf{a}, \mathbf{b} \in \mathbb{R}^N$ (`double` 64-bit).
- **Khối lượng tính toán**: $2N$ FLOPs; **Lưu lượng đọc bộ nhớ**: $16N$ Bytes.
- **Cường độ số học**: $I = 0.125 \text{ FLOP/Byte}$ $\Rightarrow$ Điển hình của bài toán **Memory-Bandwidth Bound**.
- **Thách thức kỹ thuật**:
  - Chi phí tạo/đồng bộ luồng khi $N$ nhỏ.
  - Tranh chấp đồng bộ hóa & hiện tượng **False Sharing** trên cache line 64-byte.
  - Cân bằng tải trên kiến trúc CPU nhân lai (6 P-cores + 8 E-cores + 2 LP E-cores).
  - Sai số làm tròn do phép cộng dấu phẩy động IEEE-754 không có tính kết hợp.

---

## Slide 3: Thiết kế Song song theo Quy trình PCAM
1. **P — Phân chia (Partitioning)**: Phân rã miền dữ liệu (*Domain Decomposition*) thành $N$ phép nhân độc lập $p_i = a_i b_i$.
2. **C — Truyền thông (Communication)**: Bộ nhớ chia sẻ (Shared Memory); mảng đầu vào chỉ-đọc, kết quả gom bằng **Truyền thông tập thể Rút gọn (Collective Reduction)**.
3. **A — Tích tụ (Agglomeration)**:
   - Gom thành $P$ khối chỉ số liên tiếp $\rightarrow$ tối ưu tính địa phương không gian (*Spatial Locality*) & Hardware Prefetcher.
   - Tích lũy trên thanh ghi riêng + vector hóa **SIMD 256-bit** trên bộ đệm căn chỉnh 64-byte (`alignas(64)`).
4. **M — Ánh xạ (Mapping)**: Đối chứng `schedule(static)`, `schedule(dynamic, 65536)` và `schedule(guided, 4096)` trên 22 luồng lai.

---

## Slide 4: Các Phương án Cài đặt & Đảm bảo Chất lượng Mã
- **2 Phiên bản tuần tự**:
  - `seq_baseline`: Vòng lặp tích lũy chuẩn (mốc tính Speedup & Efficiency).
  - `seq_kahan`: Cộng bù sai số Kahan (chuẩn đối chiếu độ chính xác số học).
- **7 Biến thể OpenMP**: `omp_atomic` $\rightarrow$ `omp_false_sharing` $\rightarrow$ `omp_padded` (`alignas(64)`) $\rightarrow$ `omp_red_static` / `dynamic` / `guided` $\rightarrow$ `omp_simd_static`.
- **Kiểm chứng an toàn**:
  - RAII `AlignedVector` chống rò rỉ bộ nhớ; hàm băm chỉ số `SplitMix64` (CC0) sinh dữ liệu tất định giống hệt nhau từng bit ở mọi số luồng.
  - Tách riêng 4 pha thời gian: `Alloc`, `Init`, `File I/O`, `Compute`, `Total`.

---

## Slide 5: Thiết lập Thực nghiệm & Thống kê Bền vững
- **Phần cứng**: Intel Core Ultra 7 155H (16 nhân / 22 luồng, 24 MiB L3 Cache, 31.61 GiB RAM, Windows 11).
- **Trình biên dịch**: GCC 16.2.0 (`-std=c++17 -O3 -march=native -fopenmp -static`), OpenMP 5.2.
- **4 Quy mô dữ liệu**:
  - $N = 10^5$ (`1.53 MiB` — L2/L3 Cache)
  - $N = 10^6$ (`15.26 MiB` — Khớp L3 Cache 24 MiB)
  - $N = 10^7$ (`152.6 MiB` — DRAM)
  - $N = 10^8$ (`1.49 GiB` — DRAM quy mô lớn)
- **8 Mức luồng**: $P \in \{1, 2, 4, 6, 8, 12, 16, 22\} \times$ (**1 Warm-up + 7 lần đo** = 2,009 bản ghi thực tế).
- **Chỉ số**: Trung vị (**Median**), **Min-Max**, **IQR**, **StdDev**, Speedup, Efficiency, Băng thông (GB/s).

---

## Slide 6: Kết quả Thời gian Thực thi theo Số luồng & Quy mô
- Hình minh họa: `results/charts/fig1_execution_time_scaling.png`
- $N = 10^5$: `omp_simd_static` đạt `0.0199 ms` ở `P = 1` (nhanh hơn tuần tự `2.30x`), nhưng tăng luồng lên `22` bị chậm xuống `0.0831 ms` do chi phí fork/join barrier (~60 µs) lớn hơn việc tính toán (~20 µs).
- $N = 10^6 \div 10^8$: Thời gian giảm mạnh và ổn định (IQR rất nhỏ) khi tăng số nhân.

---

## Slide 7: Phân tích Speedup & Parallel Efficiency
- Hình minh họa: `results/charts/fig2_speedup_and_efficiency.png`
- **Đỉnh Speedup tại L3 Cache ($N = 10^6$)**: Đạt **5.07x** tại `P = 8` (`0.6804 ms` $\rightarrow$ `0.1343 ms`); tại `P = 4` đạt `4.97x` (Efficiency `124.2%` so với bản tuần tự vô hướng nhờ cộng hưởng đa nhân + SIMD AVX2).
- **Trên DRAM lớn ($N = 10^8$)**: Speedup tăng đều từ `1.70x` (`P = 2`) $\rightarrow$ `2.74x` (`P = 4`) $\rightarrow$ `3.47x` (`P = 6`) và đạt **4.13x** tại `P = 22` (`88.83 ms` $\rightarrow$ `21.50 ms`).

---

## Slide 8: Giải thích bằng Mô hình Roofline & Băng thông Bộ nhớ
- Hình minh họa: `results/charts/fig3_bandwidth_roofline.png`
- **Băng thông L3 Cache ($N = 10^6$)**: Chạm ngưỡng **119.14 GB/s** tại `P = 8`.
- **Trần băng thông LPDDR5x DRAM ($N = 10^8$)**: Một nhân chỉ đọc được `18.01 GB/s`; từ `12..22` luồng toàn hệ thống bão hòa ở **74.42 GB/s** — giải thích chính xác vì sao Speedup bài toán Memory-Bound hội tụ quanh `~4.1x` dù có 16 nhân / 22 luồng.

---

## Slide 9: Chi phí Đồng bộ hóa & Khắc phục False Sharing
- Hình minh họa: `results/charts/fig4_synchronization_false_sharing.png`
- Tại $N = 10^6$:
  - `omp_atomic`: `83.16 ms` ở `P = 22` — **chậm hơn tuần tự 122 lần** do tranh chấp khóa atomic mỗi phần tử.
  - `omp_false_sharing` vs `omp_padded`: Căn chỉnh `alignas(64)` tách mỗi luồng sang một cache line riêng giúp giảm thời gian tại `P = 8` từ `1.121 ms` xuống `0.721 ms` (**giảm 35.7%**).
  - Chuyển sang tích tụ thanh ghi + SIMD (`omp_simd_static`): Giảm tiếp xuống **`0.134 ms`** (**nhanh thêm 5.4x**).

---

## Slide 10: Ánh xạ trên CPU Lai (Static vs Dynamic vs Guided)
- Hình minh họa: `results/charts/fig5_hybrid_scheduling.png`
- Tại $N = 10^8$:
  - **$P \le 6$ (thuần P-cores)**: `static` và `guided` tốt nhất do tốc độ các nhân đồng nhất.
  - **$P = 8$ (pha trộn P-core & E-core/HT)**: `schedule(guided)` đạt **`3.95x` (`22.49 ms`)**, vượt `schedule(static)` (`3.52x`, `25.24 ms`) **11%** nhờ tự động giao nhiều việc hơn cho P-core.
  - **$P = 22$ (bão hòa RAM)**: `schedule(static)` dẫn đầu (`4.13x`, `21.50 ms`) nhờ tránh chi phí tranh chấp hàng đợi chunk động giữa 22 luồng.

---

## Slide 11: Tách pha Thời gian (Init / I/O / Compute) & Cờ Biên dịch
- Hình minh họa: `results/charts/fig6_phase_breakdown_amdahl.png` & `fig7_compiler_flags.png`
- **Định luật Amdahl thực tế ($N = 10^7$)**:
  - Đọc đĩa nhị phân (`61.6 ms` I/O vs `4.5 ms` Compute): I/O chiếm 90.4% $\Rightarrow$ `Speedup_total` bị ghim ở **1.03x**.
  - Khởi tạo tuần tự (`49.3 ms` Init): `Speedup_total` bị ghim ở **1.17x**.
  - Khởi tạo song song First-Touch: Giảm tổng thời gian từ `52.45 ms` xuống **`19.48 ms` (`Speedup_total = 2.69x`)**.
- **Cờ tối ưu hóa**: `-O3 -march=native` giúp `omp_simd_static (P = 22)` đạt `2.49 ms`, nhanh gấp **8.51 lần** bản tuần tự `-O0` (`21.15 ms`); sai số tương đối mọi cấu hình $< 5 \times 10^{-14}$.

---

## Slide 12: Kết luận & Sử dụng AI Có Trách nhiệm
- **Kết luận kỹ thuật**:
  - $N \lesssim 2 \times 10^5$: Dùng 1 luồng + SIMD (`2.30x`).
  - $N \approx 10^6$ (L3 Cache): Dùng 4–8 luồng + SIMD (`5.07x`, `119.1 GB/s`).
  - $N \ge 10^7$ (DRAM): Kết hợp *Parallel First-Touch Init* + `guided` (vùng lai vừa) hoặc `static + SIMD` (`4.13x`, `74.4 GB/s`).
- **Minh bạch & Trách nhiệm**:
  - Lịch sử Git phát triển cuốn chiếu 8 commits rõ ràng; kiểm thử tự động pass 100%.
  - 100% số liệu & biểu đồ đo trực tiếp trên máy thật; toàn bộ quá trình hỗ trợ của AI được ghi nhật ký chi tiết và kiểm chứng tại `AI_USAGE.md` / `AI_USAGE.docx`.
