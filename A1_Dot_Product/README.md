# Tính Tích Vô Hướng 2 Vector Song Song với C++17 & OpenMP (Thiết kế PCAM)

Đồ án học phần **Lập trình Tính toán Song song** — Thiết kế theo quy trình **PCAM** (Partitioning, Communication, Agglomeration, Mapping), cài đặt phiên bản tuần tự và 7 biến thể song song OpenMP, tách pha thời gian (`Alloc/Init`, `File I/O`, `Compute`, `Total`) và phân tích thực nghiệm đa quy mô.

---

## 1. Cấu trúc Thư mục

```text
dot_product_openmp/
├── README.md                  # Tài liệu hướng dẫn cài đặt, chạy và tái lập thực nghiệm
├── AI_USAGE.md                # Nhật ký công khai sử dụng AI theo mẫu quy định (mục B.2)
├── AI_USAGE.docx              # Bản Microsoft Word của nhật ký công khai sử dụng AI
├── include/
│   ├── dot_product.hpp        # Khai báo giao diện 2 hàm tuần tự + 7 hàm song song OpenMP
│   ├── timer.hpp              # Đồng hồ đơn điệu độ phân giải cao & cấu trúc tách pha thời gian
│   └── vector_io.hpp          # Lớp RAII AlignedVector (căn chỉnh 64B), khởi tạo tất định, đọc/ghi file
├── src/
│   ├── dot_sequential.cpp     # Tuần tự chuẩn (seq_baseline) & cộng bù sai số Kahan (seq_kahan)
│   ├── dot_openmp.cpp         # 7 biến thể OpenMP: atomic, false_sharing, padded, static/dynamic/guided, simd
│   └── main.cpp               # Chương trình CLI đo đạc tách pha và xuất dữ liệu CSV
├── tests/
│   └── test_dot_product.cpp   # Bộ kiểm thử đơn vị (căn chỉnh 64B, trường hợp biên, sai số, đa luồng)
├── data/
│   ├── sample_small_10.txt    # Dữ liệu mẫu nhỏ N=10 (kết quả giải tích = 220.0)
│   ├── sample_ortho_8.txt     # Dữ liệu mẫu 2 vector trực giao N=8 (kết quả = 0.0)
│   └── sample_fractional_6.txt# Dữ liệu mẫu số thực âm/dương N=6 (kết quả = 1.25)
├── scripts/
│   ├── build.ps1              # Biên dịch tĩnh (-static) bộ kiểm thử, benchmark và 3 mức cờ tối ưu
│   ├── generate_data.py       # Script sinh dữ liệu mẫu lớn dạng nhị phân hoặc văn bản
│   ├── collect_env.py         # Tự động trích xuất thông số phần cứng, HĐH và trình biên dịch ra JSON
│   ├── run_experiments.ps1    # Chạy tự động toàn bộ ma trận thực nghiệm (Scaling, Phases, Compiler Flags)
│   ├── analyze_and_plot.py    # Tính Median, Min-Max, IQR, StdDev, Speedup, Efficiency & xuất JSON/CSV
│   ├── generate_charts.ps1    # Vẽ 7 biểu đồ PNG độ phân giải cao (1600px) bằng .NET System.Drawing
│   └── export_docs.py         # Xuất báo cáo (REPORT.docx), slide (SLIDES.pptx, HTML) và AI_USAGE.docx
├── results/
│   ├── environment.json       # Cấu hình phần cứng/phần mềm thực tế khi chạy thực nghiệm
│   ├── raw_*.csv              # Dữ liệu đo thô từng lần chạy (2,009 bản ghi thực nghiệm)
│   ├── summary_*.csv / .json  # Dữ liệu tổng hợp thống kê Median, IQR, StdDev, Speedup, Bandwidth
│   └── charts/                # 7 biểu đồ PNG phân tích hiệu năng
└── docs/
    ├── PCAM_DESIGN.md         # Tài liệu thiết kế 4 bước PCAM chi tiết
    ├── REPORT.md / .docx      # Báo cáo kỹ thuật đầy đủ (Markdown & Microsoft Word)
    └── SLIDES.md / .pptx      # Slide trình bày báo cáo (Markdown, PowerPoint 16:9 & HTML)
```

---

## 2. Môi trường Thực nghiệm Đã Kiểm chứng

Toàn bộ kết quả trong thư mục `results/` được đo thực tế trên hệ thống:
- **CPU**: `Intel(R) Core(TM) Ultra 7 155H` — Kiến trúc lai (Hybrid Meteor Lake): **16 nhân vật lý** (6 P-cores có Hyper-Threading + 8 E-cores + 2 LP E-cores), **22 luồng logic**, 24 MiB L3 Cache, xung nhịp cơ sở ~3.0 GHz.
- **RAM**: `31.61 GiB` LPDDR5x.
- **Hệ điều hành**: Windows 11 (`Windows-11-10.0.26300-SP0`, 64-bit).
- **Trình biên dịch**: MSYS2 MinGW-w64 UCRT64 `g++ 16.2.0` (`C++17`).
- **Thư viện song song**: **OpenMP 5.2** (`_OPENMP = 202111`), cờ biên dịch chính: `-std=c++17 -O3 -march=native -fopenmp -static` (có đối chứng thêm `-O0` và `-O2`).
- **Python**: Python `3.13.7` (`numpy`, `pandas`).

---

## 3. Hướng dẫn Biên dịch, Kiểm thử và Tái lập Thực nghiệm

Mở **Windows PowerShell** tại thư mục gốc `dot_product_openmp/` và thực hiện tuần tự các bước sau:

### Bước 1: Biên dịch mã nguồn và bộ kiểm thử
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1 all
```
Lệnh trên tạo các tệp thực thi liên kết tĩnh trong `build/`:
- `build\test_dot_product.exe`: Bộ kiểm thử đơn vị tuần tự & đa luồng OpenMP.
- `build\dot_bench.exe`: Công cụ đo hiệu năng chính (`-O3 -march=native -fopenmp`).
- `build\dot_bench_O0.exe`, `dot_bench_O2.exe`, `dot_bench_O3_native.exe`: Phục vụ thí nghiệm so sánh cờ tối ưu.

### Bước 2: Chạy bộ kiểm thử tự động (Unit Tests)
```powershell
.\build\test_dot_product.exe .\data
```
Kiểm tra căn chỉnh địa chỉ 64-byte, trường hợp biên (`N = 0`, `N = 1`, `N < P`), công thức tổng bình phương giải tích, độ chính xác cộng bù Kahan, đọc/ghi tệp văn bản & nhị phân, và kiểm tra không có race condition trên cả 9 phương án với `1..22` luồng.

### Bước 3: Chạy thử trên tệp dữ liệu mẫu hoặc sinh dữ liệu lớn
```powershell
# Chạy trên tệp dữ liệu mẫu nhỏ có sẵn
.\build\dot_bench.exe --mode file --input .\data\sample_small_10.txt --threads 8

# Sinh tệp dữ liệu nhị phân lớn (ví dụ N = 10,000,000 phần tử ~ 152.6 MiB) và đo thời gian I/O + Compute
python .\scripts\generate_data.py --n 10000000 --seed 42 --format binary --out .\data\large_10m.bin
.\build\dot_bench.exe --mode file --format binary --input .\data\large_10m.bin --threads 16
```

### Bước 4: Tái lập toàn bộ ma trận thực nghiệm
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\run_experiments.ps1 -SkipBuild -Runs 7 -Warmup 1
```
Script tự động ghi `results/environment.json` và chạy 3 bộ đo (mỗi cấu hình 1 warm-up + 7 lần đo chính thức):
1. `results/raw_scaling.csv`: 4 kích thước (`10^5, 10^6, 10^7, 10^8`) $\times$ 8 mức luồng (`1, 2, 4, 6, 8, 12, 16, 22`) $\times$ 9 phương án.
2. `results/raw_phases.csv`: Tách riêng thời gian `Alloc`, `Init`, `Disk I/O`, `Compute`, `Total` cho 3 kịch bản (`phase_seq_init`, `phase_par_init`, `phase_disk_io`).
3. `results/raw_compiler_flags.csv`: So sánh `-O0`, `-O2`, `-O3 -march=native` tại `N = 10^7`.

### Bước 5: Thống kê kết quả, vẽ biểu đồ và xuất báo cáo Word/Slide
```powershell
python .\scripts\analyze_and_plot.py
python .\scripts\export_docs.py
```

---

## 4. Nguồn Tham khảo & Giấy phép Mã nguồn Ngoài

Toàn bộ mã nguồn tính toán tuần tự, song song OpenMP, bộ kiểm thử và script phân tích được tự phát triển cho đồ án. Thành phần thuật toán tham khảo duy nhất:
- **Hàm trộn bit tất định `SplitMix64`** dùng trong `deterministic_value()` (`include/vector_io.hpp`) để khởi tạo dữ liệu ngẫu nhiên tái lập độc lập chỉ số mà không dùng trạng thái chia sẻ:
  - *Tác giả gốc*: Sebastiano Vigna (2015), `splitmix64.c` (`https://prng.di.unimi.it/splitmix64.c`).
  - *Giấy phép*: **CC0 1.0 Universal (Public Domain Dedication)** — cho phép sử dụng tự do trong nghiên cứu và phần mềm, đã ghi rõ nguồn trong mã nguồn và tài liệu này.
- **Tài liệu học thuật tham khảo**:
  1. Ian Foster (1995), *Designing and Building Parallel Programs* (Quy trình thiết kế PCAM), Addison-Wesley.
  2. Bài giảng học phần *Tính toán song song* — Viện Toán ứng dụng và Tin học, Đại học Bách khoa Hà Nội (HUST).
  3. Rohit Chandra et al. (2001), *Parallel Programming in OpenMP*, Morgan Kaufmann.
  4. Samuel Williams, Andrew Waterman, David Patterson (2009), *Roofline: An Insightful Visual Performance Model for Multicore Architectures*, Communications of the ACM.
