# Đồ án Học phần Tính toán song song (MI4364) — HUST

> **Khoa Toán - Tin, Đại học Bách khoa Hà Nội**  
> **Học phần:** Tính toán song song (`MI4364`) — **Mã lớp:** `174399`  
> **Giảng viên hướng dẫn:** TS. Vũ Thành Nam  
> **Học kỳ:** 2026.1 (12/2026)

[![Language](https://img.shields.io/badge/Language-C11%20%7C%20C%2B%2B17-1B365D.svg)](#)
[![Parallelism](https://img.shields.io/badge/OpenMP-5.1%20%2F%205.2-0D9488.svg)](#)
[![Report](https://img.shields.io/badge/Report-LaTeX%20PDF-A8001A.svg)](docs/BaoCao_MI4364_TinhToanSongSong.pdf)
[![Purpose](https://img.shields.io/badge/Use-Academic%20Only-D97706.svg)](#phạm-vi-và-đạo-đức-học-thuật)

Kho lưu trữ này chứa trọn bộ mã nguồn, bộ kiểm thử, dữ liệu đo đạc thực nghiệm thật, biểu đồ phân tích, slide thuyết trình và báo cáo LaTeX PDF cho **02 nội dung bắt buộc** của học phần **MI4364 — Tính toán song song**:

1. **Bài thực hiện chung (A1):** Tính tích vô hướng hai vector song song với C++17 & OpenMP (`A1_Dot_Product/`).
2. **Đề tài riêng (A2 — Chủ đề 09):** Tấn công mật khẩu bằng phương pháp Brute Force song song (*Parallel Password Brute Force Simulator*) với C11 & OpenMP (thư mục gốc).

---

## Phạm vi và đạo đức học thuật

Toàn bộ phần mô phỏng dò mật khẩu brute-force ở đề tài A2 **chỉ thực hiện cho mục đích học thuật**, chạy cục bộ trên dữ liệu giả lập tự sinh (`target_hash = MD5(password)`). Dự án **không** tấn công tài khoản, website hay hệ thống thực tế, không kết nối mạng và không thu thập dữ liệu cá nhân.

---

## Nhóm sinh viên thực hiện

| STT | Họ và tên | MSSV | Vai trò chính |
| :---: | :--- | :---: | :--- |
| 1 | **Nguyễn Việt Cường** | `202418861` | TV2 — Song song hóa OpenMP (`parallel.c`), tích hợp, đo Máy 1, báo cáo & slide A2 |
| 2 | **Nguyễn Thanh Cương** | `202418857` | TV1 — Generator, hàm băm MD5 RFC 1321 (`hash.c`), baseline tuần tự & unit test |
| 3 | **Nguyễn Xuân Bắc** | `202418845` | TV3 — Toàn bộ bài chung A1 (`A1_Dot_Product/`), benchmark/CLI/plotting A2 & đối chứng Máy 2 |

Xem chi tiết phân công và lịch sử commit tại [CONTRIBUTIONS.md](CONTRIBUTIONS.md).

---

## Tài liệu bàn giao chính

- **Báo cáo tổng hợp LaTeX (PDF in bản cứng A4):** [docs/BaoCao_MI4364_TinhToanSongSong.pdf](docs/BaoCao_MI4364_TinhToanSongSong.pdf) — mã nguồn tại [docs/report/main.tex](docs/report/main.tex)
- **Slide thuyết trình (PowerPoint 16:9):** [docs/Presentation_Parallel_Brute_Force_HUST.pptx](docs/Presentation_Parallel_Brute_Force_HUST.pptx)
- **Thiết kế PCAM (A2):** [docs/PCAM_DESIGN.md](docs/PCAM_DESIGN.md) | **Thiết kế PCAM (A1):** [A1_Dot_Product/docs/PCAM_DESIGN.md](A1_Dot_Product/docs/PCAM_DESIGN.md)
- **Báo cáo Markdown rút gọn (A2):** [docs/report.md](docs/report.md) | **Báo cáo A1:** [A1_Dot_Product/docs/REPORT.md](A1_Dot_Product/docs/REPORT.md)
- **Công khai sử dụng AI (mục B.2):** [AI_USAGE.md](AI_USAGE.md) ([.docx](AI_USAGE.docx)) · [ai_usage/TV2_NguyenVietCuong/AI_USAGE_NVC.md](ai_usage/TV2_NguyenVietCuong/AI_USAGE_NVC.md) · [ai_usage/TV3_NguyenXuanBac/AI_USAGE_NXB.md](ai_usage/TV3_NguyenXuanBac/AI_USAGE_NXB.md) ([.docx](ai_usage/TV3_NguyenXuanBac/AI_USAGE_NXB.docx)) · [A1_Dot_Product/AI_USAGE.md](A1_Dot_Product/AI_USAGE.md)
- **Phân công & đóng góp thành viên:** [CONTRIBUTIONS.md](CONTRIBUTIONS.md) ([.docx](CONTRIBUTIONS.docx))

---

## Cấu trúc thư mục

```text
Attacking-password-by-Bruteforce/
├── README.md                          # Tổng quan dự án và hướng dẫn tái lập
├── CONTRIBUTIONS.md                   # Bảng đóng góp của 3 thành viên
├── AI_USAGE.md                        # Nhật ký công khai sử dụng AI (mục B.2)
├── Makefile                           # Build/test đa nền tảng (Linux/WSL/MinGW)
├── include/                           # Hợp đồng API C11 (A2)
│   ├── common.h                       # SearchConfig (target_hash MD5 16B), Result, ScheduleKind
│   ├── generator.h                    # Tính không gian C^L & ánh xạ chỉ số -> chuỗi
│   ├── hash.h                         # Giao diện hàm băm MD5 (RFC 1321)
│   ├── sequential.h                   # Giao diện tuần tự exhaustive baseline
│   ├── parallel.h                     # Giao diện song song OpenMP (static / dynamic)
│   └── benchmark.h                    # Điều phối EXP-01..03 và xuất CSV
├── src/                               # Mã nguồn cài đặt A2 (C11 + OpenMP)
│   ├── generator.c                    # Chống tràn uint64_t, ánh xạ cơ số C
│   ├── hash.c                         # Cài đặt MD5 độc lập theo RFC 1321
│   ├── sequential.c                   # Phiên bản tuần tự
│   ├── parallel.c                     # OpenMP parallel for + schedule(runtime) + reduction
│   ├── benchmark.c                    # Tách pha T_init / T_compute / T_I/O / T_total
│   └── main.c                         # CLI (benchmark / run / run-hash)
├── tests/                             # 3 bộ kiểm thử đơn vị (89/89 ca PASS)
│   ├── test_generator.c               # 24 ca kiểm thử generator & tràn số
│   ├── test_sequential.c              # 14 ca kiểm thử tuần tự & vector RFC 1321
│   └── test_parallel.c                # 51 ca kiểm thử song song (1–12 luồng, static/dynamic)
├── data/
│   └── sample_hashes.txt              # Bộ dữ liệu mẫu nhỏ kèm mã băm MD5 đối chứng
├── scripts/
│   ├── build.ps1                      # Script PowerShell: build, unit-test, smoke, clean
│   └── plot_results.py                # Tổng hợp thống kê (Median/IQR/Std) & vẽ biểu đồ PNG
├── results/
│   ├── environment_laptop1.json       # Môi trường đo Máy 1 (i5-12450HX, Clang 23.1.4)
│   ├── benchmark.csv                  # 90 bản ghi đo thật trên Máy 1
│   ├── summary_metrics.csv            # Bảng tổng hợp thống kê Máy 1
│   ├── plots/                         # Biểu đồ EXP-01..03 & so sánh Máy 1 vs Máy 2
│   └── laptop2/                       # Dữ liệu đối chứng Máy 2 (Ultra 7 155H, GCC 16.2.0)
│       ├── environment_laptop2.json
│       ├── benchmark.csv              # 90 bản ghi đo thật trên Máy 2
│       ├── summary_metrics.csv
│       └── plots/
├── docs/
│   ├── BaoCao_MI4364_TinhToanSongSong.pdf  # Báo cáo tổng hợp A1 + A2 (bản in cứng A4)
│   ├── Presentation_Parallel_Brute_Force_HUST.pptx
│   ├── PCAM_DESIGN.md                 # Tài liệu thiết kế PCAM (A2)
│   ├── report.md                      # Tóm tắt báo cáo Markdown (A2)
│   └── report/                        # Mã nguồn LaTeX (XeLaTeX / Tectonic / Overleaf)
│       ├── main.tex
│       ├── assets/hust_logo.png
│       └── chapters/
└── A1_Dot_Product/                    # Bài thực hiện chung A1 (C++17 & OpenMP, 2.009 bản ghi)
    ├── README.md
    ├── AI_USAGE.md
    ├── include/, src/, tests/, data/, scripts/, results/, docs/
```

---

## Hướng dẫn biên dịch, kiểm thử và tái lập (A2)

### Cách 1: Windows PowerShell (`scripts/build.ps1`)

```powershell
# 1. Biên dịch chương trình chính và 3 bộ kiểm thử vào build/
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1 all

# 2. Chạy toàn bộ kiểm thử đơn vị (24 + 14 + 51 = 89 PASS)
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1 unit-test

# 3. Kiểm thử nhanh CLI với bộ dữ liệu mẫu data/sample_hashes.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1 smoke

# 4. (Tùy chọn) Chạy lại toàn bộ benchmark EXP-01..03 -> results/benchmark.csv
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1 benchmark

# 5. Dọn tệp biên dịch sau khi xong
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1 clean
```

### Cách 2: Linux / WSL / MinGW Make

```bash
make all           # Biên dịch parallel_password
make unit-test     # Chạy test_generator, test_sequential, test_parallel
make test          # Chạy thử CLI trên seq / static / dynamic
make benchmark     # Xuất results/benchmark.csv (1 warm-up + 5 runs/cấu hình)
make clean         # Xóa tệp thực thi & object
```

### Ví dụ chạy CLI thủ công

```bash
# Tự băm mật khẩu giả lập rồi dò lại (exhaustive)
./build/parallel_password.exe run static 0123456789 000399 4 16

# Dò trực tiếp từ chuỗi hex MD5 cho trước (ví dụ từ data/sample_hashes.txt)
./build/parallel_password.exe run-hash dynamic abc 79ec16df80b57696a03bb364410061f3 3 4 16
```

### Tái tạo bảng thống kê & biểu đồ

```bash
# Máy 1 + biểu đồ đối chứng Máy 1 vs Máy 2
python scripts/plot_results.py \
  --csv results/benchmark.csv \
  --summary results/summary_metrics.csv \
  --out-dir results/plots \
  --compare-csv results/laptop2/benchmark.csv

# Biểu đồ riêng cho Máy 2
python scripts/plot_results.py \
  --csv results/laptop2/benchmark.csv \
  --summary results/laptop2/summary_metrics.csv \
  --out-dir results/laptop2/plots
```

### Chạy bài thực hiện chung A1 (`A1_Dot_Product/`)

Xem hướng dẫn đầy đủ tại [A1_Dot_Product/README.md](A1_Dot_Product/README.md).

```powershell
cd A1_Dot_Product
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1 all
.\build\test_dot_product.exe .\data
```

---

## Tóm tắt kết quả thực nghiệm nổi bật

### 1. Bài chung A1 — Tích vô hướng 2 vector (`Intel Core Ultra 7 155H`, GCC 16.2.0, OpenMP 5.2)

- **2.009 bản ghi thực nghiệm** (1 warm-up + 7 lần đo/cấu hình), sai số tương đối so với cộng bù Kahan ở mức `1.1e-16` đến `4.8e-14`.
- **`N = 10^5` (L2/L3 Cache):** `omp_simd_static (P=1)` đạt `0.0199 ms` (**2.30×** tuần tự); đa luồng bị chậm do chi phí barrier.
- **`N = 10^6` (L3 Cache 24 MiB):** `omp_simd_static (P=8)` đạt `0.1343 ms` (**5.07×**, băng thông L3 **119.14 GB/s**).
- **`N = 10^8` (DRAM 1.49 GiB):** `omp_red_static (P=22)` đạt `21.50 ms` (**4.13×**, chạm trần băng thông LPDDR5x **74.42 GB/s**).
- **Tranh chấp đồng bộ & False Sharing (`N = 10^6, P = 8`):** `omp_atomic` chậm **122×** ở 22 luồng; căn chỉnh 64-byte (`omp_padded`) nhanh hơn `omp_false_sharing` **35.7%**.

![Speedup và Efficiency bài toán A1](A1_Dot_Product/results/charts/fig2_speedup_and_efficiency.png)

### 2. Đề tài riêng A2 — Brute Force mật khẩu MD5 (`N = 10^8`, 1 warm-up + 5 lần đo/cấu hình)

| Môi trường | CPU / Compiler / OpenMP | Seq (`N=10^8`) | Tốt nhất (`static`) | Speedup | Efficiency | Throughput | `dyn(chunk=1)` ở `P=4` |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Máy 1** | i5-12450HX (8C/12T), Clang 23.1.4 / LLVM `libomp` 5.1 | `22.190 s` | `2.342 s` (`P=12`) | **9.48×** | **79.0%** | **42.71 M/s** | `5.835 s` (chậm ~24.7% so với `static`) |
| **Máy 2** | Ultra 7 155H (16C/22T), GCC 16.2.0 / GNU `libgomp` 5.2 | `16.548 s` | `2.299 s` (`P=22`) | **7.20×** | **32.7%** | **43.50 M/s** | `23.935 s` (chậm ~4.6× so với `static`) |

![So sánh EXP-02 Máy 1 và Máy 2](results/plots/compare_exp02_laptop1_vs_laptop2.png)

![So sánh EXP-03 Máy 1 và Máy 2](results/plots/compare_exp03_laptop1_vs_laptop2.png)

---

## Biên dịch lại báo cáo LaTeX

Mã nguồn LaTeX đặt tại `docs/report/main.tex` (tương thích **Tectonic**, **XeLaTeX** và **Overleaf**; tự động dùng *Times New Roman* trên Windows hoặc *TeX Gyre Termes* trên Linux/Overleaf):

```powershell
# Dùng Tectonic
cd docs\report
tectonic main.tex
Copy-Item -Force main.pdf ..\BaoCao_MI4364_TinhToanSongSong.pdf
```

```bash
# Hoặc dùng XeLaTeX (chạy 2 lần để cập nhật mục lục & tham chiếu)
cd docs/report
xelatex main.tex && xelatex main.tex
cp main.pdf ../BaoCao_MI4364_TinhToanSongSong.pdf
```

---

## Nguồn tham khảo & giấy phép mã nguồn ngoài

- **MD5 (`src/hash.c`):** Tự cài đặt theo chuẩn **RFC 1321** (R. Rivest, 1992), không phụ thuộc thư viện bên ngoài.
- **SplitMix64 (`A1_Dot_Product/include/vector_io.hpp`):** Tham khảo Sebastiano Vigna (2015), giấy phép **CC0 1.0 Universal (Public Domain)**.
- **Tài liệu học thuật:** Ian Foster (1995) *Designing and Building Parallel Programs*; R. Chandra et al. (2001) *Parallel Programming in OpenMP*; S. Williams et al. (2009) *Roofline Model*; OpenMP Architecture Review Board (5.1/5.2 Specification); Bài giảng học phần *Tính toán song song (MI4364)* — Khoa Toán - Tin, Đại học Bách khoa Hà Nội.
