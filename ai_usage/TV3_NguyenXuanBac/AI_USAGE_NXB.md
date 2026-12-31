# Công khai Sử dụng Trí tuệ Nhân tạo và Minh chứng (Cá nhân — TV3)

Tài liệu này ghi nhận **trung thực, độc lập phần việc cá nhân** của **Nguyễn Xuân Bắc** về việc sử dụng công cụ AI và hệ thống minh chứng kiểm chứng kèm theo trong học phần **Tính toán song song (`MI4364`)**, tuân thủ đầy đủ quy định tại **mục B.2 (*Sử dụng AI có trách nhiệm*)**.

| Thông tin | Chi tiết |
| :--- | :--- |
| **Họ và tên** | **Nguyễn Xuân Bắc** |
| **MSSV** | `202418845` |
| **Vai trò trong nhóm** | **TV3** — Toàn bộ bài chung **A1** (`A1_Dot_Product/`), khung Benchmark/CLI/Plotting bài **A2** & thực nghiệm đối chứng **Máy 2** |
| **Tài khoản Git / Nhánh** | `bacdeptrai` / `Nguyen Xuan Bac` (`bbangduong810@gmail.com`) — nhánh `feature/nxb` |
| **Kho mã nguồn** | https://github.com/Boneman23/Attacking-password-by-Bruteforce |
| **Học phần / Mã lớp** | Tính toán song song (`MI4364`) — Mã lớp: `174399` — Học kỳ: `2026.1` |
| **Giảng viên hướng dẫn** | TS. Vũ Thành Nam — Khoa Toán - Tin, Đại học Bách khoa Hà Nội |
| **Đề tài** | **A1:** Tích vô hướng 2 vector (C++17 + OpenMP) & **A2:** Benchmark/CLI/Plotting Brute Force MD5 (đối chứng Máy 2) |
| **Tài liệu liên quan khác** | Nhật ký chi tiết 9 phiên A1: [A1_Dot_Product/AI_USAGE.md](../../A1_Dot_Product/AI_USAGE.md) ([.docx](../../A1_Dot_Product/AI_USAGE.docx)) · Báo cáo tổng hợp: [AI_USAGE_BaoCao.md](../AI_USAGE_BaoCao.md) · Nhật ký chung: [AI_USAGE.md](../../AI_USAGE.md) · TV2: [AI_USAGE_NVC.md](../TV2_NguyenVietCuong/AI_USAGE_NVC.md) |

---

## Hệ thống minh chứng sử dụng AI

Theo mục B.2 của đề cương học phần, việc **minh chứng** tập trung vào tính minh bạch và khả năng kiểm chứng độc lập thông qua **4 nhóm**:

1. **Minh chứng Git:** Lịch sử 17 commit/PR cuốn chiếu của tài khoản `bacdeptrai` / `Nguyen Xuan Bac` trên nhánh `feature/nxb` (từ `2026-12-02` đến `2026-12-31`).
2. **Minh chứng biên dịch & kiểm thử thật:** Log chạy thực tế ngày `31/12/2026` trên **Máy 2** (`MSYS2 GCC/G++ 16.2.0`): A2 `unit-test` (**89/89 PASS**) + `smoke` (**8/8 khớp**) và A1 `test_dot_product.exe` (**PASS** trong `130.755 ms`).
3. **Minh chứng dữ liệu thực nghiệm thật:** Thông số phần cứng & bảng số liệu trích trực tiếp từ `A1_Dot_Product/results/*.csv` (**2.009 bản ghi thật**) và `results/laptop2/benchmark.csv` (**90 bản ghi thật, 0 NaN**).
4. **Ghi chú minh bạch về ảnh/log hội thoại AI:** Ảnh chụp màn hình/transcript gốc của các phiên chat AI trước đây không được lưu trữ riêng nên **không đính kèm hay tạo giả**; mọi đóng góp đều kiểm chứng khách quan qua Minh chứng 1–3.

---

## Phần I. Nhật ký sử dụng AI (theo đúng mẫu mục B.2)

### 1
- **Thời gian:** `2026-12-05` (khớp commits `2b252d1`, `7d270d7`)
- **Người sử dụng:** Nguyễn Xuân Bắc (`202418845` — `Nguyen Xuan Bac`)
- **Công cụ/mô hình:** Trợ lý AI tạo sinh (LLM) *(hỗ trợ lập trình & phân tích)*
- **Mục đích:** Xây dựng khung module benchmark (`include/benchmark.h`, `src/benchmark.c`), giao diện CLI (`src/main.c`), `Makefile` và script thống kê/vẽ biểu đồ `scripts/plot_results.py` cho đề tài A2.
- **Prompt hoặc tóm tắt prompt:** Cung cấp đặc tả giao diện `include/benchmark.h` và kế hoạch thí nghiệm EXP-01 (quy mô `N`), EXP-02 (số luồng `P`), EXP-03 (`static` vs `dynamic`), yêu cầu chạy warm-up + tối thiểu 5 lần lặp mỗi cấu hình, xuất CSV và viết script Python tính Median, Min–Max, IQR, Std, Speedup, Efficiency và vẽ biểu đồ PNG.
- **Kết quả:** Khung `src/benchmark.c`, `src/main.c`, `Makefile`, `scripts/plot_results.py` và các biểu đồ `exp01`–`exp03` ban đầu.
- **Phần đã sử dụng:** Cấu trúc vòng lặp warm-up + 5 runs, kiểm tra hợp lệ các cột CSV đầu vào và hàm vẽ biểu đồ bằng `matplotlib`.
- **Chỉnh sửa của cá nhân:** Mở rộng quy mô đo lên `L = 6, 7, 8` (`N = 10^6, 10^7, 10^8`), xử lý fallback baseline tuần tự cho EXP-03 và chuẩn hóa thư mục xuất `results/plots/`.
- **Kiểm chứng:** Chạy thử biên dịch, thực thi `benchmark` tạo CSV và `python scripts/plot_results.py` sinh đầy đủ bảng `summary_metrics.csv` và 5 biểu đồ PNG.
- **Commit/PR liên quan:** `2b252d1`, `7d270d7` — Pull Request #5 (`4a10ed6`).

### 2
- **Thời gian:** `2026-12-08` (9 phiên chi tiết từ `16:23` đến `21:47` UTC+7)
- **Người sử dụng:** Nguyễn Xuân Bắc (`202418845` — `bacdeptrai`)
- **Công cụ/mô hình:** Google Antigravity IDE (mô hình Gemini)
- **Mục đích:** Thiết kế PCAM, cài đặt, kiểm thử, chạy thực nghiệm đa quy mô và hoàn thiện tài liệu cho toàn bộ **bài thực hiện chung A1 (`A1_Dot_Product/`)** — xem đầy đủ 9 phiên riêng tại [A1_Dot_Product/AI_USAGE.md](../../A1_Dot_Product/AI_USAGE.md).
- **Prompt hoặc tóm tắt prompt:** Yêu cầu lập kế hoạch PCAM 4 bước cho tích vô hướng 2 vector với C++17 & OpenMP, quản lý vùng nhớ căn chỉnh 64-byte theo RAII (`AlignedVector`), sinh dữ liệu tất định phi trạng thái (`SplitMix64` — CC0), tách thời gian `alloc/init/io/compute/total`, cài đặt 2 hàm tuần tự + 7 biến thể OpenMP (`atomic`, `false_sharing`, `padded`, `red_static/dynamic/guided`, `simd_static`), chạy đo thật 4 quy mô × 8 mức luồng × (1 warm-up + 7 runs), vẽ 7 biểu đồ PNG và xuất `REPORT.docx`, `SLIDES.pptx`.
- **Kết quả:** Toàn bộ cây thư mục `A1_Dot_Product/` (42 tệp theo dõi, **2.009 bản ghi đo thật**, 7 biểu đồ `fig1`–`fig7.png`, báo cáo, slide và `AI_USAGE.md/.docx`).
- **Phần đã sử dụng:** Thiết kế PCAM, mã nguồn C++17/OpenMP, bộ script build/experiment/chart/export OpenXML.
- **Chỉnh sửa của cá nhân:** Chuẩn hóa thuật ngữ tiếng Việt theo slide học phần, chọn các mốc luồng `1, 2, 4, 6, 8, 12, 16, 22` khớp CPU `Intel Core Ultra 7 155H`, dùng `volatile double` đối xứng trong `UnpaddedCell`/`CacheLineAlignedCell` để cô lập công bằng hiệu ứng False Sharing, gỡ gitlink lỗi `160000` và replay 8 commits vào `A1_Dot_Product/`.
- **Kiểm chứng:** Biên dịch tĩnh sạch (`-O3 -march=native -fopenmp -static`, `-Wall -Wextra`), chạy `test_dot_product.exe data` đạt `[PASS]`, đối chiếu sai số tương đối với cộng bù Kahan `< 5e-14`, kiểm tra XML hợp lệ trên `.docx`/`.pptx`, xác nhận `git ls-tree HEAD A1_Dot_Product` là `040000 tree`.
- **Commit/PR liên quan:** `22ae553`, `ee6072d`, `7fd6ab4`, `18b6631`, `2fc53d9`, `dee9ab8`, `2948ff9`, `9798c16`, `169cb5d`, `1d79e52` — Pull Request #8 (`1e36b9e`).

### 3
- **Thời gian:** `2026-12-13` (khớp commit `0ed5ee5`)
- **Người sử dụng:** Nguyễn Xuân Bắc (`202418845` — `bacdeptrai`)
- **Công cụ/mô hình:** Google Antigravity IDE (mô hình Gemini)
- **Mục đích:** Chạy lại thực nghiệm đối chứng bài **A2 (Brute Force MD5)** trên **Máy 2 (`Intel Core Ultra 7 155H`, MSYS2 GCC 16.2.0, OpenMP 5.2 / GNU `libgomp`)** với 6 mức luồng `1, 2, 4, 8, 16, 22`, cập nhật biểu đồ và nhận xét kiến trúc CPU lai.
- **Prompt hoặc tóm tắt prompt:** Điều chỉnh mốc luồng EXP-02 trong `src/benchmark.c` và `tests/test_parallel.c` sang `{1, 2, 4, 8, 16, 22}`, biên dịch và chạy lại benchmark đầy đủ, vẽ lại 5 biểu đồ và cập nhật phần phân tích cho CPU lai 6P + 8E + 2LPE.
- **Kết quả:** Tệp dữ liệu đo thô thật (`90` bản ghi, nay lưu tại `results/laptop2/benchmark.csv`), `summary_metrics.csv`, 5 biểu đồ PNG (`results/laptop2/plots/`) và phân tích chuyên sâu trên CPU lai (`16.548 s` → `2.299 s` @ 22T, Speedup `7.20×`, `43.50 M/s`, `dyn(1)` chậm `23.935 s`).
- **Phần đã sử dụng:** Tự động hóa cập nhật tham số luồng, chạy script vẽ biểu đồ và hỗ trợ diễn giải sự khác biệt giữa GNU `libgomp` và LLVM `libomp` cũng như kiến trúc P/E/LP E-core.
- **Chỉnh sửa của cá nhân:** Giữ nguyên toàn bộ số liệu thực đo trên Máy 2 để đối chiếu song song với Máy 1 (`i5-12450HX`) trong báo cáo tổng hợp `docs/BaoCao_MI4364_TinhToanSongSong.pdf`.
- **Kiểm chứng:** Unit tests A2 đạt 24/24, 14/14, 51/51 PASS trên mốc 1–22 luồng; đối chiếu toàn vẹn `benchmark.csv` với `summary_metrics.csv` (0 NaN).
- **Commit/PR liên quan:** `0ed5ee5` — Pull Request #10 (`8195dd8`).

### 4
- **Thời gian:** `2026-12-31`
- **Người sử dụng:** Nguyễn Xuân Bắc (`202418845` — `bacdeptrai`)
- **Công cụ/mô hình:** Google Antigravity IDE (mô hình Gemini)
- **Mục đích:** Đồng bộ nhánh `feature/nxb` theo `origin/main` (`d354428`, bảo toàn nguyên vẹn báo cáo LaTeX PDF và toàn bộ kết quả PR #10–#12 của nhóm), bổ sung tài liệu khai báo cá nhân `ai_usage/TV3_NguyenXuanBac/AI_USAGE_NXB.{md,docx}`, xuất bản Word `.docx` cho `AI_USAGE.md` và `CONTRIBUTIONS.md` ở thư mục gốc, và chạy kiểm thử xác nhận lại cả A1 & A2 trên Máy 2.
- **Prompt hoặc tóm tắt prompt:** Rà soát các mục nộp còn thiếu sau khi kiểm tra `origin/main`; giữ nguyên báo cáo LaTeX PDF tổng hợp và tài liệu của TV2, bổ sung `AI_USAGE_NXB.md/.docx` cho TV3, xuất `AI_USAGE.docx`/`CONTRIBUTIONS.docx` gốc, kiểm thử lại toàn bộ và merge/push lên GitHub (không tạo giả ảnh chụp màn hình hay log chat AI).
- **Kết quả:** Tệp `ai_usage/TV3_NguyenXuanBac/AI_USAGE_NXB.{md,docx}`, `AI_USAGE.docx`, `CONTRIBUTIONS.docx`, `scripts/export_docx.py`, cập nhật liên kết điều hướng tại `ai_usage/TV3_NguyenXuanBac/README.md`, `ai_usage/AI_USAGE_BaoCao.md`, `AI_USAGE.md` và `README.md`.
- **Phần đã sử dụng:** Script đóng gói OpenXML thuần thư viện chuẩn Python (`scripts/export_docx.py`) xử lý `<br>` trong bảng, định dạng in đậm/in nghiêng lồng nhau và kiểm tra XML tự động.
- **Chỉnh sửa của cá nhân:** Chỉ cập nhật liên kết bổ sung (không sửa đổi báo cáo LaTeX PDF, mã nguồn C/C++ hay số liệu benchmark của bất kỳ thành viên nào); kiểm tra trực quan các tệp `.docx` xuất ra.
- **Kiểm chứng:** Chạy lại thực tế trên Máy 2: A2 `scripts/build.ps1 unit-test` (**89/89 PASS**) + `smoke` (**8/8 khớp** `data/sample_hashes.txt`); A1 `test_dot_product.exe data` (**PASS** trong `130.755 ms`); kiểm tra cú pháp XML và trực quan từng tệp `.docx`.
- **Commit/PR liên quan:** Commit bổ sung TV3 `AI_USAGE_NXB` & DOCX gốc trên nhánh `feature/nxb`, hợp nhất vào `main`.

---

## Phần II. Hệ thống minh chứng kiểm chứng

### Minh chứng 1 — Lịch sử phát triển Git thật của TV3 (`bacdeptrai` / `Nguyen Xuan Bac`)

| STT | Commit | Thời gian | PR / Loại | Nội dung commit |
| :---: | :---: | :--- | :--- | :--- |
| 1 | `30e3943` | `2026-12-02 22:46:14 +0700` | PR #3 (`6971ce9`) | `A1_A1Dot_A1DotDot_A1DotDotProductg` *(mục khởi tạo ban đầu)* |
| 2 | `2b252d1` | `2026-12-05 10:05:06 +0000` | PR #5 (`4a10ed6`) | `Add benchmark module, CLI runner, Makefile, and plotting script` |
| 3 | `7d270d7` | `2026-12-05 11:24:15 +0000` | PR #5 (`4a10ed6`) | `Update benchmark scale (L=6,7,8) and generate full experiment plots` |
| 4 | `22ae553` | `2026-12-08 21:45:54 +0700` | PR #8 (`1e36b9e`) | `chore(A1_Dot_Product): remove broken gitlink entry before adding project files` |
| 5 | `ee6072d` | `2026-12-08 21:46:08 +0700` | PR #8 (`1e36b9e`) | `chore: initialize repository structure, PCAM design doc, and AI_USAGE log` |
| 6 | `7fd6ab4` | `2026-12-08 21:46:08 +0700` | PR #8 (`1e36b9e`) | `feat(core): implement aligned vector utilities, split-phase timer, and sequential dot product` |
| 7 | `18b6631` | `2026-12-08 21:46:09 +0700` | PR #8 (`1e36b9e`) | `test: add sample datasets, build script, and sequential unit tests` |
| 8 | `2fc53d9` | `2026-12-08 21:46:10 +0700` | PR #8 (`1e36b9e`) | `feat(openmp): implement parallel dot product variants and thread-safety tests` |
| 9 | `dee9ab8` | `2026-12-08 21:46:11 +0700` | PR #8 (`1e36b9e`) | `feat(cli): build benchmark runner, data generator, and experiment scripts` |
| 10 | `2948ff9` | `2026-12-08 21:46:13 +0700` | PR #8 (`1e36b9e`) | `exp: execute multi-scale benchmark suite and record raw measurements` |
| 11 | `9798c16` | `2026-12-08 21:46:15 +0700` | PR #8 (`1e36b9e`) | `analysis: compute robust statistics and generate speedup/efficiency charts` |
| 12 | `169cb5d` | `2026-12-08 21:46:18 +0700` | PR #8 (`1e36b9e`) | `docs: finalize README, report, slides, DOCX/PPTX exports, and AI_USAGE` |
| 13 | `1d79e52` | `2026-12-08 21:47:03 +0700` | PR #8 (`1e36b9e`) | `docs(A1_Dot_Product): align directory paths for group repository integration` |
| 14 | `0ed5ee5` | `2026-12-13 15:56:51 +0700` | PR #10 (`8195dd8`) | `Run Brute-Force benchmark with 1,2,4,8,16,22 threads and update plots/report` |

> **Lệnh tái lập kiểm tra trên Git:**
> ```bash
> git log --reverse --date=iso --format="%h | %ad | %an | %s" --author="bacdeptrai" --author="Nguyen Xuan Bac"
> ```

---

### Minh chứng 2 — Log biên dịch & kiểm thử thật ngày `31/12/2026` trên Máy 2

#### 2.1. Bài riêng A2 (`scripts/build.ps1`, MSYS2 MinGW-w64 UCRT64 `gcc.exe 16.2.0`)

```text
gcc.exe (Rev7, Built by MSYS2 project) 16.2.0
[BUILD] Building parallel_password.exe...
[BUILD] Building unit tests...
[OK] All targets built cleanly into build/.

[TEST] Running test_generator.exe...
=== TEST GENERATOR (TV1) ===
-- calculate_search_space
-- generate_password: vi du trong tai lieu
-- generate_password: bien va ngoai mien
-- generate_password: duyet du khong gian abc^2
----------------------------
PASS = 24, FAIL = 0

[TEST] Running test_sequential.exe...
[sequential] charset trung ky tu
[sequential] charset rong
[sequential] password_length khong hop le: 0
[sequential] config NULL
=== TEST SEQUENTIAL (TV1) ===
-- mat khau o dau / giua / cuoi (do qua MD5)
-- hash khong co ung vien nao khop
-- khong gian nho ab^4
-- MD5 tat dinh, phan biet dau vao, dung chuan
-- cau hinh loi -> attempts 0
-----------------------------
PASS = 14, FAIL = 0

[TEST] Running test_parallel.exe...
[parallel] charset trung ky tu
[parallel] num_threads khong hop le: 0
[parallel] config hoac charset NULL
  (48/48 ca kiem thu target_dau/giua/cuoi/ngoai_khong_gian tren 1,2,4,6,8,12 luong static & dynamic)
Test case: cau hinh khong hop le (attempts = 0)
  [PASS] charset_trung | threads=2 | schedule=static | time=0.000000s
  [PASS] num_threads=0 -> attempts=0
  [PASS] config=NULL -> attempts=0
Tong ket: 51 PASS, 0 FAIL

[OK] All unit test suites passed.

[SMOKE] Testing run mode (seq / static / dynamic)...
found=1 found_index=6 password=0012 target_hash=29150bb2319c182c944841c74d2f8d75 attempts=256 init=0.000000000s compute=0.000000000s
timing_scope: init=0.000000000s compute=0.000000000s io=0.000000000s total=0.000000000s
found=1 found_index=6 password=0012 target_hash=29150bb2319c182c944841c74d2f8d75 attempts=256 init=0.000000000s compute=0.000999928s
timing_scope: init=0.000000000s compute=0.000999928s io=0.000000000s total=0.000999928s
found=1 found_index=6 password=0012 target_hash=29150bb2319c182c944841c74d2f8d75 attempts=256 init=0.000000000s compute=0.005999804s
timing_scope: init=0.000000000s compute=0.005999804s io=0.000000000s total=0.005999804s

[SMOKE] Testing run-hash mode against data/sample_hashes.txt...
  found=1 found_index=0 password=000 target_hash=c6f057b86584942e415435ffb1fa93d4 attempts=1000 init=0.000000000s compute=0.000999928s
  found=1 found_index=42 password=042 target_hash=2ba100d60448c3b5fe2dc55a892104f0 attempts=1000 init=0.000000000s compute=0.000999928s
  found=1 found_index=999 password=999 target_hash=b706835de79a2b4e80506f582af3676a attempts=1000 init=0.000999928s compute=0.001000166s
  found=0 found_index=18446744073709551615 target_hash=f6943b3ce64dfef13bd518bb7e6a7dcd attempts=1000 init=0.000000000s compute=0.000999928s
  found=1 found_index=6 password=0012 target_hash=29150bb2319c182c944841c74d2f8d75 attempts=256 init=0.000000000s compute=0.001000166s
  found=1 found_index=15 password=bbbb target_hash=65ba841e01d6db7733e90a5b7f9e6f80 attempts=16 init=0.000000000s compute=0.002000093s
  found=1 found_index=11 password=bac target_hash=79ec16df80b57696a03bb364410061f3 attempts=27 init=0.000000000s compute=0.001000166s
  found=1 found_index=399 password=000399 target_hash=fddb2c006bcf6da797198e004adfe46c attempts=1000000 init=0.000000000s compute=0.067999840s
[OK] All smoke tests matched data/sample_hashes.txt.
[OK] Cleaned build artifacts.
```

#### 2.2. Bài chung A1 (`A1_Dot_Product/scripts/build.ps1 test`)

```text
[OK] Built (static): A1_Dot_Product\build\test_dot_product.exe
Running test_alignment_and_edge_cases...
Running test_closed_form_identities...
Running test_kahan_numerical_precision...
Running test_sample_files_and_binary_io...
Running test_deterministic_init_consistency...
Running test_openmp_multithread_accuracy_and_race_freedom (OpenMP=202111, max_threads=22)...
[PASS] All sequential & OpenMP parallel unit tests passed in 130.755 ms.
```

---

### Minh chứng 3 — Đối chiếu dữ liệu thực nghiệm thật trên Máy 2

#### 3.1. Bài chung A1 (`A1_Dot_Product/results/environment.json`, `raw_*.csv`)

- **Môi trường:** `Intel(R) Core(TM) Ultra 7 155H` (6P + 8E + 2LPE = 16 nhân vật lý / 22 luồng logic, 24 MiB L3 Cache), RAM `31.61 GiB LPDDR5x`, Windows 11 Build 26300, MSYS2 `g++ 16.2.0` (`-std=c++17 -O3 -march=native -fopenmp -static`), OpenMP 5.2 (`_OPENMP = 202111`), **2.009 bản ghi đo thật** (`raw_scaling.csv`: 1.400, `raw_phases.csv`: 378, `raw_compiler_flags.csv`: 231), 0 NaN.
- **Các mốc chính đã kiểm chứng:**
  - `N = 10^5` (L2/L3 Cache): `omp_simd_static (P=1)` đạt `0.0199 ms` (**2.30×**, `80.40 GB/s`); `P=22` chậm xuống `0.0831 ms` (`0.55×`) do chi phí rào chắn.
  - `N = 10^6` (L3 Cache): `omp_simd_static (P=8)` đạt `0.1343 ms` (**5.07×**, băng thông L3 **119.14 GB/s**).
  - `N = 10^8` (DRAM 1.49 GiB): `omp_red_static (P=22)` đạt `21.4984 ms` (**4.13×**, chạm trần LPDDR5x **74.42 GB/s**).
  - **Đồng bộ & False Sharing (`N = 10^6`):** `omp_atomic (P=22)` chậm **122×** so với tuần tự (`83.16 ms`); `omp_padded (alignas(64))` nhanh hơn `omp_false_sharing` **35.7%** (`0.7208 ms` vs `1.1211 ms` ở `P=8`).
  - **Độ chính xác số học:** Sai số tương đối cực đại so với cộng bù Kahan ở mức `1.1e-16` đến `4.8e-14` (`< 1e-10`).

#### 3.2. Bài riêng A2 — Đối chứng Máy 2 (`results/laptop2/environment_laptop2.json`, `benchmark.csv`)

- **Môi trường:** `Intel(R) Core(TM) Ultra 7 155H` (16C/22T), RAM `31.61 GiB`, MSYS2 `gcc 16.2.0` (`-O2 -Wall -Wextra -std=c11 -fopenmp`), OpenMP 5.2 (GNU `libgomp`), `1 warm-up + 5 lần đo/cấu hình`, **90 bản ghi đo thật** (`EXP01`: 30, `EXP02`: 35, `EXP03`: 25), 0 NaN.
- **Bảng đầy đủ 18 cấu hình trích từ `results/laptop2/summary_metrics.csv`:**

| Thí nghiệm | Thuật toán / Lịch | Quy mô `N` | Luồng `P` | `chunk` | Median (s) | Throughput (M/s) | Speedup | Eff. (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `EXP01` | `sequential / none` | `10^6` | `1` | `0` | `0.162000` | `6.17` | `1.00×` | `100.0%` |
| `EXP01` | `parallel / static` | `10^6` | `4` | `0` | `0.047000` | `21.28` | `3.45×` | `86.2%` |
| `EXP01` | `sequential / none` | `10^7` | `1` | `0` | `1.711000` | `5.84` | `1.00×` | `100.0%` |
| `EXP01` | `parallel / static` | `10^7` | `4` | `0` | `0.409000` | `24.45` | `4.18×` | `104.6%` |
| `EXP01` | `sequential / none` | `10^8` | `1` | `0` | `17.331000` | `5.77` | `1.00×` | `100.0%` |
| `EXP01` | `parallel / static` | `10^8` | `4` | `0` | `4.892000` | `20.44` | `3.54×` | `88.6%` |
| `EXP02` | `sequential / none` | `10^8` | `1` | `0` | `16.548000` | `6.04` | `1.00×` | `100.0%` |
| `EXP02` | `parallel / static` | `10^8` | `1` | `0` | `15.952000` | `6.27` | `1.04×` | `103.7%` |
| `EXP02` | `parallel / static` | `10^8` | `2` | `0` | `7.779000` | `12.86` | `2.13×` | `106.4%` |
| `EXP02` | `parallel / static` | `10^8` | `4` | `0` | `4.911000` | `20.36` | `3.37×` | `84.2%` |
| `EXP02` | `parallel / static` | `10^8` | `8` | `0` | `3.271000` | `30.57` | `5.06×` | `63.2%` |
| `EXP02` | `parallel / static` | `10^8` | `16` | `0` | `2.782000` | `35.95` | `5.95×` | `37.2%` |
| `EXP02` | `parallel / static` | `10^8` | `22` | `0` | **`2.299000`** | **`43.50`** | **`7.20×`** | **`32.7%`** |
| `EXP03` | `parallel / static` | `10^8` | `4` | `0` | `5.204000` | `19.22` | `3.26×` | `81.4%` |
| `EXP03` | `parallel / dynamic` | `10^8` | `4` | `1` | `23.935000` | `4.18` | `0.71×` | `17.7%` |
| `EXP03` | `parallel / dynamic` | `10^8` | `4` | `16` | `6.036000` | `16.57` | `2.81×` | `70.2%` |
| `EXP03` | `parallel / dynamic` | `10^8` | `4` | `64` | `5.012000` | `19.95` | `3.38×` | `84.5%` |
| `EXP03` | `parallel / dynamic` | `10^8` | `4` | `256` | **`5.003000`** | **`19.99`** | **`3.39×`** | **`84.6%`** |

---

### Minh chứng 4 — Ghi chú minh bạch về ảnh chụp màn hình / log hội thoại AI

Các ảnh chụp màn hình hoặc bản xuất hội thoại gốc từ những phiên làm việc trước không được lưu trữ riêng; do đó cá nhân **không đính kèm và tuyệt đối không tạo giả** ảnh chụp màn hình hay log hội thoại AI. Toàn bộ nội dung đóng góp, mã nguồn, kiểm thử và số liệu thực nghiệm được xác minh khách quan thông qua **Minh chứng 1 (lịch sử Git), Minh chứng 2 (log build/unit-test/smoke thật ngày 31/12/2026) và Minh chứng 3 (dữ liệu CSV thực nghiệm thật trên Máy 2)**.

---

## Phần III. Tuyên bố liêm chính học thuật

Tôi — **Nguyễn Xuân Bắc** (MSSV: `202418845`, tài khoản Git: `bacdeptrai` / `Nguyen Xuan Bac`) — cam kết:
1. Khai báo **trung thực, đầy đủ** việc sử dụng công cụ AI trong phần việc cá nhân theo đúng mục B.2 của học phần **MI4364**.
2. **Không** sử dụng AI để tạo số liệu thực nghiệm, biểu đồ, log kiểm thử, ảnh chụp màn hình hay trích dẫn giả; toàn bộ số liệu bài A1 (`2.009` bản ghi) và bài A2 Máy 2 (`90` bản ghi) đều được đo trực tiếp trên phần cứng thật và kiểm thử lại ngày `31/12/2026`.
3. Hiểu rõ, kiểm thử, rà soát race condition/sai số/rò rỉ tài nguyên và **chịu hoàn toàn trách nhiệm** về tính đúng đắn, bản quyền (`SplitMix64` — CC0 1.0, MD5 — RFC 1321) và mọi nội dung đã nộp.

*Hà Nội, ngày 31 tháng 12 năm 2026*  
**Sinh viên thực hiện**  
*(Ký và ghi rõ họ tên)*  
**Nguyễn Xuân Bắc** (`202418845`)
