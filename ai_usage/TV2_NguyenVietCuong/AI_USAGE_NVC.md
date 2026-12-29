# Công khai Sử dụng Trí tuệ Nhân tạo và Minh chứng (Cá nhân — TV2)

Tài liệu này ghi nhận **trung thực, độc lập phần việc cá nhân** của **Nguyễn Việt Cường** về việc sử dụng công cụ AI và hệ thống minh chứng kiểm chứng kèm theo trong học phần **Tính toán song song (`MI4364`)**, tuân thủ đầy đủ quy định tại **mục B.2 (*Sử dụng AI có trách nhiệm*)**.

| Thông tin | Chi tiết |
| :--- | :--- |
| **Họ và tên** | **Nguyễn Việt Cường** |
| **MSSV** | `202418861` |
| **Vai trò trong nhóm** | **TV2** — Song song hóa OpenMP, tích hợp hệ thống, thực nghiệm Máy 1, báo cáo & slide A2 |
| **Tài khoản Git / Nhánh** | `Boneman23` (`cuongnguyen241026@gmail.com`) — nhánh `feature/nvc` |
| **Kho mã nguồn** | https://github.com/Boneman23/Attacking-password-by-Bruteforce |
| **Học phần / Mã lớp** | Tính toán song song (`MI4364`) — Mã lớp: `174399` — Học kỳ: `2026.1` |
| **Giảng viên hướng dẫn** | TS. Vũ Thành Nam — Khoa Toán - Tin, Đại học Bách khoa Hà Nội |
| **Đề tài** | A2 (Chủ đề 09): *Tấn công mật khẩu bằng phương pháp Brute Force song song (C11 + OpenMP)* |
| **Tài liệu liên quan khác** | Báo cáo tổng hợp: [AI_USAGE_BaoCao.md](../AI_USAGE_BaoCao.md) · Nhật ký chung của nhóm: [AI_USAGE.md](../../AI_USAGE.md) · Nhật ký bài chung A1 (TV3): [A1_Dot_Product/AI_USAGE.md](../../A1_Dot_Product/AI_USAGE.md) |

---

## Giải thích nhanh: "Minh chứng" sử dụng AI gồm những gì?

Theo mục B.2 của đề cương học phần, việc **minh chứng** không chỉ là chụp màn hình chat với AI mà cần chứng minh được **3 điều**: *(1) có lịch sử phát triển thật của cá nhân*, *(2) mã nguồn/tài liệu đã được kiểm thử và rà soát*, và *(3) số liệu thực nghiệm được đo trên phần cứng thật*. Tài liệu này gom đủ **4 nhóm minh chứng** cụ thể ở Phần II:

1. **Minh chứng Git:** Lịch sử commit/PR cuốn chiếu của riêng tài khoản `Boneman23` theo từng mốc thời gian (chứng minh không dồn 1–2 commit cuối).
2. **Minh chứng biên dịch & kiểm thử thật:** Log chạy thực tế `scripts/build.ps1 all`, `unit-test` (**89/89 PASS**) và `smoke` (khớp 8/8 mã băm trong `data/sample_hashes.txt`).
3. **Minh chứng dữ liệu thực nghiệm thật:** Thông số phần cứng (`results/environment_laptop1.json`) và đối chiếu toàn vẹn `results/benchmark.csv` (**90 bản ghi đo thật, 0 NaN**), `results/summary_metrics.csv`.
4. **Minh chứng phiên tương tác AI (tùy chọn bổ sung trước khi nộp):** Khung chèn **ảnh chụp màn hình** hoặc **link chia sẻ cuộc hội thoại AI** nếu giảng viên yêu cầu kiểm tra trực tiếp prompt gốc.

---

## Phần I. Nhật ký sử dụng AI (theo đúng mẫu mục B.2)

> **Lưu ý trung thực trước khi nộp:** Ở **Phiên 1, Phiên 2, Phiên 3**, trường `Công cụ/mô hình` đang để khung `[Điền...]` để bạn tự điền đúng công cụ AI bạn đã thực sự dùng (ví dụ: ChatGPT, Claude, Gemini, GitHub Copilot…). Nếu mốc nào bạn tự làm 100% không dùng AI, hãy ghi `"Không sử dụng AI"` hoặc xóa phiên đó. **Phiên 4** đã xác thực chính xác công cụ **Google Antigravity IDE (mô hình Gemini)**.

### 1
- **Thời gian:** `2026-11-21` (khớp commit `8991027` — `2026-11-21 17:41:52 +0700`)
- **Người sử dụng:** Nguyễn Việt Cường (`202418861` — `Boneman23`)
- **Công cụ/mô hình:** `[Điền tên công cụ AI bạn đã dùng, vd: ChatGPT / Claude / Gemini — hoặc ghi "Không dùng AI" / xóa phiên nếu tự làm 100%]`
- **Mục đích:** Rà soát thiết kế mô hình song song OpenMP cho vòng lặp vét cạn mật khẩu, kiểm tra cách truyền lịch lập lịch động lúc chạy (`schedule(runtime)`), phân loại biến `shared`/`private`/`reduction` và xây dựng khung kiểm thử đa luồng.
- **Prompt hoặc tóm tắt prompt:** Cung cấp hợp đồng API `include/common.h`, `include/generator.h`, `include/parallel.h` và yêu cầu giải thích cách phòng tránh race condition khi nhiều luồng cùng đếm `attempts` và cập nhật `found_index` nhỏ nhất; cách chọn giữa `static` và `dynamic` tại thời điểm chạy trong OpenMP.
- **Kết quả:** Gợi ý dùng `#pragma omp parallel for schedule(runtime)` kết hợp `omp_set_schedule()` trước vùng song song; khai báo mảng `candidate[]` bên trong thân vòng lặp để mỗi iteration dùng vùng nhớ riêng; dùng `reduction(+:attempts)` và `reduction(min:found_index)` thay cho `critical`/`atomic`; xây dựng `validate_config()` tách biệt lỗi cấu hình (`attempts = 0`) với trường hợp không tìm thấy (`attempts = N, found = 0`).
- **Phần đã sử dụng:** Ý tưởng cấu trúc `schedule(runtime)` + `omp_set_schedule()`, hai mệnh đề `reduction` và bảng phân tích `shared`/`private` trong `docs/parallel_design.md`.
- **Chỉnh sửa của cá nhân:** Bám sát quy ước nhóm (chế độ *exhaustive baseline* không dừng sớm để so sánh công bằng với tuần tự), tự viết mã nguồn `src/parallel.c`, `src/generator_stub.c` (stub tạm để tự kiểm thử trước khi ghép code của TV1), và bộ ca kiểm thử `tests/test_parallel.c` theo 4 vị trí mục tiêu (đầu/giữa/cuối/ngoài miền).
- **Kiểm chứng:** Tự kiểm tra race condition và logic `found_index = UINT64_MAX`, biên dịch với `-Wall -Wextra -fopenmp` và chạy thử `tests/test_parallel.c` trên nhiều mức luồng.
- **Commit/PR liên quan:** Commit `8991027` (`Implement password nvc`) — Pull Request #1 (`affa97f`).

### 2
- **Thời gian:** `2026-12-06` (khớp commit `e1af6d7` — `2026-12-06 22:01:46 +0700`)
- **Người sử dụng:** Nguyễn Việt Cường (`202418861` — `Boneman23`)
- **Công cụ/mô hình:** `[Điền tên công cụ AI bạn đã dùng, vd: ChatGPT / Claude / Gemini — hoặc ghi "Không dùng AI" / xóa phiên nếu tự làm 100%]`
- **Mục đích:** Hỗ trợ gỡ lỗi tích hợp giữa module song song (`src/parallel.c`) với bộ sinh mật khẩu thật của TV1 và khung benchmark/CLI của TV3 (`src/benchmark.c`, `src/main.c`, `Makefile`); mở rộng bộ test đa luồng.
- **Prompt hoặc tóm tắt prompt:** Mô tả lỗi/xung đột khi ghép `parallel.c` vào `benchmark.c`, `main.c` và `Makefile`; nhờ rà soát tham số dòng lệnh và kiểm tra trường hợp biên của `tests/test_parallel.c` trên các mức luồng `1, 2, 4, 6, 8, 12` với cả hai chế độ `static` và `dynamic`.
- **Kết quả:** Đề xuất chuẩn hóa luồng gọi giữa `main.c` → `benchmark.c` → `run_parallel()`, bổ sung xử lý `chunk_size <= 0` mặc định về `1`, và mở rộng `tests/test_parallel.c` kiểm tra đầy đủ tổ hợp mức luồng và lịch lập lịch.
- **Phần đã sử dụng:** Gợi ý tổ chức ca kiểm thử ma trận `(vị trí mục tiêu × số luồng × kiểu lập lịch)` và rà soát cấu hình `Makefile`.
- **Chỉnh sửa của cá nhân:** Xóa `src/generator_stub.c` (commit `cf30218` ngày `04/12`), tích hợp trực tiếp `src/generator.c`, chạy demo đầy đủ trên máy cá nhân và lưu kết quả thử nghiệm ban đầu vào `results/`.
- **Kiểm chứng:** Biên dịch sạch toàn bộ target bằng `Makefile` và chạy thành công `parallel_password.exe`, `test_parallel.exe` với cờ `-O2 -Wall -Wextra -std=c11 -fopenmp`.
- **Commit/PR liên quan:** Commit `e1af6d7` (`Demo project`) — Pull Request #7 (`1accc5b`).

### 3
- **Thời gian:** `2026-12-12` (khớp commit `0a5c93a` — `2026-12-12 15:54:09 +0700`)
- **Người sử dụng:** Nguyễn Việt Cường (`202418861` — `Boneman23`)
- **Công cụ/mô hình:** `[Điền tên công cụ AI bạn đã dùng, vd: ChatGPT / Claude / Gemini — hoặc ghi "Không dùng AI" / xóa phiên nếu tự làm 100%]`
- **Mục đích:** Tích hợp mô hình dò theo **giá trị băm MD5 16 byte** (`src/hash.c` chuẩn RFC 1321) vào CLI và benchmark (`run-hash`), tách riêng thời gian các pha `T_init / T_compute / T_I/O / T_total`, hỗ trợ viết mô tả kết quả trong `docs/report.md` và bố cục slide thuyết trình.
- **Prompt hoặc tóm tắt prompt:** Hướng dẫn cập nhật `src/benchmark.c` và `src/main.c` để chuyển từ so sánh chuỗi thô sang so sánh `memcmp(digest, target_hash, MD5_DIGEST_LEN)`, xuất thêm các cột `init_seconds`, `compute_seconds`, `io_seconds`, `total_seconds` vào CSV và phác thảo cấu trúc báo cáo A2.
- **Kết quả:** Khung phân pha đo bằng `omp_get_wtime()`, hàm hỗ trợ đọc chuỗi hex MD5 cho lệnh `run-hash`, cập nhật `scripts/plot_results.py` khớp schema CSV mới và đề cương nội dung báo cáo/slide.
- **Phần đã sử dụng:** Khung đo tách pha trong `benchmark.c`, kiểm tra định dạng hex 32 ký tự đầu vào `run-hash` và dàn ý trình bày.
- **Chỉnh sửa của cá nhân:** Tự chạy toàn bộ thực nghiệm chính thức **90 bản ghi** trên phần cứng thật **Máy 1** (`Intel Core i5-12450HX`, Clang 23.1.4, OpenMP 5.1 — `results/benchmark.csv`), sinh bảng thống kê `results/summary_metrics.csv`, biểu đồ trong `results/plots/`, viết `docs/report.md` và hoàn thiện slide `docs/Presentation_Parallel_Brute_Force_HUST.pptx`.
- **Kiểm chứng:** Kiểm thử cả 3 bộ test (`test_generator`: 24 PASS, `test_sequential`: 14 PASS, `test_parallel`: 51 PASS) và đối chiếu số liệu trong `docs/report.md` với `results/summary_metrics.csv`.
- **Commit/PR liên quan:** Commit `0a5c93a` (`Implement hash processing`) — Pull Request #9 (`7b79ec9`).

### 4
- **Thời gian:** `2026-12-24` – `2026-12-30` (khớp commit `962b560` và `e87b875`)
- **Người sử dụng:** Nguyễn Việt Cường (`202418861` — `Boneman23`)
- **Công cụ/mô hình:** **Google Antigravity IDE (mô hình Gemini)**
- **Mục đích:** Chuẩn hóa cấu trúc kho GitHub nộp bài, bổ sung script build/smoke test Windows (`scripts/build.ps1`), bộ dữ liệu mẫu nhỏ (`data/sample_hashes.txt`), tái tạo biểu đồ tiếng Việt và biểu đồ đối chứng Máy 1 vs Máy 2, biên soạn báo cáo tổng hợp LaTeX PDF chuẩn in ấn HUST (`docs/BaoCao_MI4364_TinhToanSongSong.pdf`), hợp nhất `origin/main` giữ nguyên cấu trúc `laptop1/laptop2` và lập tài liệu `AI_USAGE_NVC.md/.docx` này.
- **Prompt hoặc tóm tắt prompt:** Yêu cầu dọn dẹp kho Git loại bỏ tệp nháp/binary thừa, viết script tự động biên dịch và kiểm thử trên Windows, biên soạn báo cáo LaTeX PDF gộp cả A1 và A2 theo quy cách Khoa Toán - Tin (ĐHBK Hà Nội), đồng bộ thông tin thành viên và viết bản công khai sử dụng AI cá nhân kèm minh chứng thật.
- **Kết quả:** Tạo/cập nhật `.gitignore`, `Makefile`, `scripts/build.ps1`, `data/sample_hashes.txt`, `results/environment_laptop1.json`, `scripts/plot_results.py`, `README.md`, `CONTRIBUTIONS.md`, `AI_USAGE.md`, `docs/PCAM_DESIGN.md`, `docs/report.md`, bộ mã nguồn LaTeX `docs/report/` → `docs/BaoCao_MI4364_TinhToanSongSong.pdf`, và bản cá nhân `AI_USAGE_NVC.md` / `AI_USAGE_NVC.docx`.
- **Phần đã sử dụng:** Định dạng LaTeX chuẩn HUST (bìa đôi TikZ, bảng `booktabs`, sơ đồ PCAM), tự động hóa script PowerShell/Python và kiểm chứng chéo tệp CSV/log test.
- **Chỉnh sửa của cá nhân:** Giữ nguyên toàn bộ API C (`include/*.h`), thuật toán song song (`src/parallel.c`) và toàn bộ dữ liệu đo thật (`results/benchmark.csv`, `results/laptop2/benchmark.csv`, `A1_Dot_Product/results/*.csv`); tự rà soát lại công cụ AI đã dùng ở các phiên trước và kiểm tra nội dung trước khi nộp.
- **Kiểm chứng:** Chạy thật `scripts/build.ps1 all`, `unit-test` (**89/89 PASS**), `smoke` (khớp **8/8** mã băm mẫu), kiểm tra `results/benchmark.csv` (**90 dòng đo, 0 NaN**) và dọn sạch tệp build bằng `scripts/build.ps1 clean` (chi tiết log tại Phần II).
- **Commit/PR liên quan:** Commit `962b560` (`hoanthien`) và `e87b875` (`Merge origin/main into feature/nvc (keep unified report and laptop1/laptop2 structure)`).

---

## Phần II. Hệ thống Minh chứng xác thực

### Minh chứng 1 — Lịch sử phát triển cuốn chiếu trên Git (tài khoản `Boneman23`)

Toàn bộ đóng góp của cá nhân **Nguyễn Việt Cường** được phát triển theo từng mốc từ `15/11/2026` đến `30/12/2026` trên tài khoản Git riêng (`Boneman23 <cuongnguyen241026@gmail.com>`), không dồn mã vào 1–2 commit cuối:

| STT | Mã commit | Thời gian (UTC+7) | PR / Loại | Thông điệp commit | Phạm vi tệp chính |
| :---: | :---: | :--- | :---: | :--- | :--- |
| 1 | `bd2df8c` | `2026-11-15 23:29:18` | Commit gốc | `Initial commit` | Khởi tạo `README.md` |
| 2 | `8804703` | `2026-11-20 15:01:07` | Commit | `Create initial project structure` | Cây thư mục `include/`, `src/`, `tests/`, `scripts/`, `results/`, `docs/`, `Makefile`, `.gitignore` |
| 3 | `8991027` | `2026-11-21 17:41:52` | PR #1 (`affa97f`) | `Implement password nvc` | `include/common.h`, `include/generator.h`, `include/parallel.h`, `src/parallel.c`, `src/generator_stub.c`, `tests/test_parallel.c`, `docs/parallel_design.md` |
| 4 | `6c3bddb` | `2026-12-04 08:46:55` | PR #4 (`d57cc84`) | `2 files docs` | `request.docx`, `Phan_cong_project_Parallel_Password_Brute_Force.docx` |
| 5 | `cf30218` | `2026-12-04 19:49:54` | Commit | `Delete src/generator_stub.c` | Gỡ file stub sau khi tích hợp `src/generator.c` thật |
| 6 | `e1af6d7` | `2026-12-06 22:01:46` | PR #7 (`1accc5b`) | `Demo project` | `src/parallel.c`, `src/benchmark.c`, `src/main.c`, `Makefile`, `tests/test_parallel.c`, `results/*` |
| 7 | `0a5c93a` | `2026-12-12 15:54:09` | PR #9 (`7b79ec9`) | `Implement hash processing` | `src/benchmark.c`, `src/main.c`, `tests/test_parallel.c`, `scripts/plot_results.py`, `docs/report.md`, `Presentation_Parallel_Brute_Force_HUST.pptx`, `results/*` |
| 8 | `962b560` | `2026-12-30 01:16:18` | Commit | `hoanthien` | `.gitignore`, `Makefile`, `scripts/build.ps1`, `data/sample_hashes.txt`, `scripts/plot_results.py`, `README.md`, `CONTRIBUTIONS.md`, `AI_USAGE.md`, `docs/PCAM_DESIGN.md`, `docs/report/*`, `BaoCao_MI4364_TinhToanSongSong.pdf`, `results/environment_laptop1.json`, `results/laptop2/*` |
| 9 | `e87b875` | `2026-12-30 01:22:12` | Merge commit | `Merge origin/main into feature/nvc` | Hợp nhất nhánh `origin/main`, giữ nguyên báo cáo tổng hợp và cấu trúc `laptop1/laptop2` |

> **Lệnh tái lập kiểm tra trên Git:**
> ```bash
> git log --author="Boneman23" --date=iso --format="%h | %ad | %s"
> ```

---

### Minh chứng 2 — Log kiểm chứng biên dịch sạch, Unit Test (89/89 PASS) & Smoke Test

Kết quả dưới đây được **chạy trực tiếp** vào ngày `30/12/2026` bằng script `scripts/build.ps1` với trình biên dịch **Clang 23.1.4** (`llvm-mingw-20261020-ucrt-x86_64`, target `x86_64-w64-windows-gnu`) và cờ biên dịch `-O2 -Wall -Wextra -std=c11 -fopenmp -Iinclude`:

```text
=== BUILD ALL ===
[BUILD] Building parallel_password.exe...
[BUILD] Building unit tests...
[OK] All targets built cleanly into build/.

=== UNIT TEST ===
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
  (12 ca test x 4 nhom: target_dau, target_giua, target_cuoi, target_ngoai_khong_gian
   tren 6 muc luong 1, 2, 4, 6, 8, 12 voi ca static & dynamic -> 48/48 PASS)
Test case: cau hinh khong hop le (attempts = 0)
  [PASS] charset_trung | threads=2 | schedule=static | time=0.000000s
  [PASS] num_threads=0 -> attempts=0
  [PASS] config=NULL -> attempts=0
Tong ket: 51 PASS, 0 FAIL

[OK] All unit test suites passed.

=== SMOKE TEST ===
[SMOKE] Testing run mode (seq / static / dynamic)...
found=1 found_index=6 password=0012 target_hash=29150bb2319c182c944841c74d2f8d75 attempts=256 init=0.000006400s compute=0.000066100s
timing_scope: init=0.000006400s compute=0.000066100s io=0.000064700s total=0.000137200s
found=1 found_index=6 password=0012 target_hash=29150bb2319c182c944841c74d2f8d75 attempts=256 init=0.000008600s compute=0.044320800s
timing_scope: init=0.000008600s compute=0.044320800s io=0.000044700s total=0.044374100s
found=1 found_index=6 password=0012 target_hash=29150bb2319c182c944841c74d2f8d75 attempts=256 init=0.000006200s compute=0.017297400s
timing_scope: init=0.000006200s compute=0.017297400s io=0.000053200s total=0.017356800s

[SMOKE] Testing run-hash mode against data/sample_hashes.txt...
  found=1 found_index=0 password=000 target_hash=c6f057b86584942e415435ffb1fa93d4 attempts=1000 init=0.000006500s compute=0.011090600s
  found=1 found_index=42 password=042 target_hash=2ba100d60448c3b5fe2dc55a892104f0 attempts=1000 init=0.000014100s compute=0.007301000s
  found=1 found_index=999 password=999 target_hash=b706835de79a2b4e80506f582af3676a attempts=1000 init=0.000014800s compute=0.006204900s
  found=0 found_index=18446744073709551615 target_hash=f6943b3ce64dfef13bd518bb7e6a7dcd attempts=1000 init=0.000006000s compute=0.021714400s
  found=1 found_index=6 password=0012 target_hash=29150bb2319c182c944841c74d2f8d75 attempts=256 init=0.000007600s compute=0.003085200s
  found=1 found_index=15 password=bbbb target_hash=65ba841e01d6db7733e90a5b7f9e6f80 attempts=16 init=0.000017600s compute=0.001526000s
  found=1 found_index=11 password=bac target_hash=79ec16df80b57696a03bb364410061f3 attempts=27 init=0.000025000s compute=0.004575900s
  found=1 found_index=399 password=000399 target_hash=fddb2c006bcf6da797198e004adfe46c attempts=1000000 init=0.000006800s compute=0.079612200s
[OK] All smoke tests matched data/sample_hashes.txt.
=== CLEAN ===
[OK] Cleaned build artifacts.
```

> **Tái lập kiểm thử:** `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1 unit-test` và `smoke`.

---

### Minh chứng 3 — Đối chiếu dữ liệu thực nghiệm thật trên Máy 1 (không dùng AI tạo số liệu)

- **Phần cứng & môi trường (`results/environment_laptop1.json`):** `12th Gen Intel(R) Core(TM) i5-12450HX` (4P + 4E = 8 nhân vật lý / 12 luồng logic), RAM `12 GB`, Windows 11 Build 26300 (64-bit), `Clang 23.1.4` (`llvm-mingw`), `-O2 -Wall -Wextra -std=c11 -fopenmp`, `OpenMP 5.1 (LLVM libomp)`, quy trình `1 warm-up + 5 lần đo/cấu hình`.
- **Kiểm tra toàn vẹn dữ liệu thô (`results/benchmark.csv`):** Tổng cộng **90 bản ghi đo thật** (`EXP01`: 30 dòng, `EXP02`: 35 dòng, `EXP03`: 25 dòng), **0 ô trống/NaN**, đầy đủ 18 cột (`elapsed_seconds`, `init_seconds`, `compute_seconds`, `io_seconds`, `total_seconds`, `throughput`, …).
- **Bảng tổng hợp trích từ `results/summary_metrics.csv` (18 cấu hình):**

| Thí nghiệm | Thuật toán / Lịch | Quy mô `N` | Luồng `P` | `chunk` | Median (s) | Throughput (M/s) | Speedup | Eff. (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `EXP01` | `sequential / none` | `10^6` | `1` | `0` | `0.230395` | `4.34` | `1.00×` | `100.0%` |
| `EXP01` | `parallel / static` | `10^6` | `4` | `0` | `0.056791` | `17.61` | `4.06×` | `101.4%` |
| `EXP01` | `sequential / none` | `10^7` | `1` | `0` | `2.309483` | `4.33` | `1.00×` | `100.0%` |
| `EXP01` | `parallel / static` | `10^7` | `4` | `0` | `0.582097` | `17.18` | `3.97×` | `99.2%` |
| `EXP01` | `sequential / none` | `10^8` | `1` | `0` | `23.582298` | `4.24` | `1.00×` | `100.0%` |
| `EXP01` | `parallel / static` | `10^8` | `4` | `0` | `5.696309` | `17.56` | `4.14×` | `103.5%` |
| `EXP02` | `sequential / none` | `10^8` | `1` | `0` | `22.189957` | `4.51` | `1.00×` | `100.0%` |
| `EXP02` | `parallel / static` | `10^8` | `1` | `0` | `23.361912` | `4.28` | `0.95×` | `95.0%` |
| `EXP02` | `parallel / static` | `10^8` | `2` | `0` | `11.388069` | `8.78` | `1.95×` | `97.4%` |
| `EXP02` | `parallel / static` | `10^8` | `4` | `0` | `5.685009` | `17.59` | `3.90×` | `97.6%` |
| `EXP02` | `parallel / static` | `10^8` | `6` | `0` | `3.794948` | `26.35` | `5.85×` | `97.5%` |
| `EXP02` | `parallel / static` | `10^8` | `8` | `0` | `2.937065` | `34.05` | `7.56×` | `94.4%` |
| `EXP02` | `parallel / static` | `10^8` | `12` | `0` | **`2.341607`** | **`42.71`** | **`9.48×`** | **`79.0%`** |
| `EXP03` | `parallel / static` | `10^8` | `4` | `0` | `4.680985` | `21.36` | `4.89×` | `122.2%` |
| `EXP03` | `parallel / dynamic` | `10^8` | `4` | `1` | `5.835140` | `17.14` | `3.92×` | `98.1%` |
| `EXP03` | `parallel / dynamic` | `10^8` | `4` | `16` | `4.627470` | `21.61` | `4.95×` | `123.6%` |
| `EXP03` | `parallel / dynamic` | `10^8` | `4` | `64` | `4.562354` | `21.92` | `5.02×` | `125.4%` |
| `EXP03` | `parallel / dynamic` | `10^8` | `4` | `256` | **`4.496089`** | **`22.24`** | **`5.09×`** | **`127.3%`** |

---

### Minh chứng 4 — Ảnh chụp màn hình / Liên kết phiên tương tác AI *(tùy chọn chèn trước khi nộp)*

Nếu giảng viên yêu cầu xem trực tiếp giao diện hội thoại với AI, bạn có thể chèn **1–2 ảnh chụp màn hình** (hoặc dán link chia sẻ hội thoại) vào hai khung dưới đây *(mở bản Word `AI_USAGE_NVC.docx` để dán ảnh trực tiếp)*:

- **Ảnh/Link 1 — Phiên trao đổi kỹ thuật OpenMP / MD5 / debug (Phiên 1–3):**  
  `[Chèn ảnh chụp màn hình hoặc dán liên kết chia sẻ cuộc trò chuyện AI — ẩn thông tin cá nhân/khóa API nếu có]`
- **Ảnh/Link 2 — Phiên hoàn thiện repo, báo cáo LaTeX PDF & kiểm chứng trên Google Antigravity IDE (Phiên 4):**  
  `[Chèn ảnh chụp màn hình phiên làm việc trong Google Antigravity IDE — ví dụ màn hình chạy kiểm thử / biên soạn LaTeX / lập tài liệu AI_USAGE]`

---

## Phần III. Tuyên bố liêm chính học thuật

Tôi — **Nguyễn Việt Cường** (MSSV: `202418861`, tài khoản Git: `Boneman23`) — cam kết:
1. Khai báo **trung thực, đầy đủ** việc sử dụng công cụ AI trong phần việc cá nhân của mình theo đúng mục B.2 của học phần **MI4364**.
2. **Không** sử dụng AI để tạo số liệu thực nghiệm, biểu đồ, log kiểm thử hay trích dẫn giả; toàn bộ số liệu của Máy 1 trong `results/benchmark.csv` được đo trực tiếp trên phần cứng thật và log kiểm thử ở Phần II được chạy thực tế ngày `30/12/2026`.
3. Hiểu rõ, kiểm thử, rà soát race condition/rò rỉ tài nguyên và **chịu hoàn toàn trách nhiệm** về tính đúng đắn, bản quyền và mọi nội dung đã nộp.

*Hà Nội, ngày 30 tháng 12 năm 2026*  
**Sinh viên thực hiện**  
*(Ký và ghi rõ họ tên)*  
**Nguyễn Việt Cường** (`202418861`)
