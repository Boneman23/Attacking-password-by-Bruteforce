# Đóng góp của các thành viên (CONTRIBUTIONS)

**Học phần:** Tính toán song song (`MI4364`) — **Mã lớp:** `174399` — Khoa Toán - Tin, Đại học Bách khoa Hà Nội  
**Giảng viên hướng dẫn:** TS. Vũ Thành Nam  
**Học kỳ:** 2026.1 (12/2026)

---

## Bảng phân công và đóng góp tổng thể

| STT | Họ và tên | MSSV | Tài khoản Git | Phạm vi đảm nhận chính | Đóng góp ước tính |
| :---: | :--- | :---: | :--- | :--- | :---: |
| 1 | **Nguyễn Việt Cường** (TV2) | `202418861` | `Boneman23` | • Thiết kế & cài đặt `include/parallel.h`, `src/parallel.c` (OpenMP `static`/`dynamic`, `reduction(+)` & `reduction(min)`)<br>• Hoàn thiện `tests/test_parallel.c` (51/51 PASS trên 1–12 luồng)<br>• Tích hợp `hash.c` vào benchmark & CLI (`src/benchmark.c`, `src/main.c`), đo tách phạm vi `T_init / T_compute / T_I/O / T_total`<br>• Thực hiện bộ đo chính thức trên **Máy 1** (Intel Core i5-12450HX, Clang 23.1.4)<br>• Soạn slide `Presentation_Parallel_Brute_Force_HUST.pptx` và báo cáo A2 | ~33.3% |
| 2 | **Nguyễn Thanh Cương** (TV1) | `202418857` | `cuonghoctoantin69` | • Thiết kế hợp đồng API chung `include/common.h` (chuyển sang mô hình `target_hash` 16 byte)<br>• Cài đặt module sinh mật khẩu `include/generator.h`, `src/generator.c` (ánh xạ cơ số `C`, kiểm tra tràn `uint64_t`)<br>• Tự cài đặt hàm băm MD5 chuẩn RFC 1321 (`include/hash.h`, `src/hash.c`) dùng chung cho cả tuần tự & song song<br>• Cài đặt baseline tuần tự exhaustive `include/sequential.h`, `src/sequential.c`<br>• Viết bộ kiểm thử `tests/test_generator.c` (24/24 PASS) và `tests/test_sequential.c` (14/14 PASS) cùng phân tích độ phức tạp | ~33.3% |
| 3 | **Nguyễn Xuân Bắc** (TV3) | `202418845` | `bacdeptrai` / `Nguyen Xuan Bac` | • Thực hiện toàn bộ bài chung **A1 — Tích vô hướng 2 vector** (`A1_Dot_Product/`: PCAM, C++17/OpenMP 7 biến thể, 2.009 bản ghi thực nghiệm, 7 biểu đồ, báo cáo & slide)<br>• Xây dựng khung ban đầu cho `src/benchmark.c`, `src/main.c`, `Makefile`, `scripts/plot_results.py` ở bài **A2**<br>• Chạy đối chứng bài A2 trên **Máy 2** (Intel Core Ultra 7 155H, GCC 16.2.0 / GNU `libgomp`) tại `results/laptop2/`<br>• Phối hợp tổng hợp biểu đồ đối chứng đa nền tảng và rà soát số liệu báo cáo | ~33.3% |

---

## Tổng hợp lịch sử commit theo thành viên

Kho Git được phát triển cuốn chiếu theo nhánh tính năng riêng của từng thành viên (`feature/ntc`, `feature/nvc`, `feature/nxb`) và hợp nhất vào `main` qua Pull Request:

- **`cuonghoctoantin69` (TV1 — Nguyễn Thanh Cương):** Các commit xây dựng nền tảng `generator`, `sequential`, tự cài đặt hàm băm MD5 RFC 1321 và 2 bộ kiểm thử (`test_generator`, `test_sequential`), tích hợp qua PR #2 và PR #6.
- **`Boneman23` (TV2 — Nguyễn Việt Cường):** Khởi tạo kho, cài đặt `parallel.c` & `test_parallel.c`, tích hợp toàn bộ mô hình băm MD5 vào CLI/benchmark tách pha `T_init / T_compute / T_I/O / T_total`, chạy thực nghiệm Máy 1 và biên soạn slide thuyết trình, tích hợp qua PR #1, PR #4, PR #7 và nhánh `feature/nvc`.
- **`bacdeptrai` / `Nguyen Xuan Bac` (TV3 — Nguyễn Xuân Bắc):** Xây dựng `benchmark.c`, `Makefile`, `scripts/plot_results.py` (PR #5) và phát triển chuỗi 8 commit hoàn chỉnh bài toán chung **A1 (`A1_Dot_Product/`)** (PR #3, PR #8), đồng thời bổ sung dữ liệu đối chứng Máy 2 (`results/laptop2/`).

---

## Trách nhiệm chung của cả nhóm

- Thống nhất hợp đồng giao diện API (`include/common.h`), chế độ **exhaustive baseline** và quy ước báo lỗi (`attempts = 0` khi cấu hình sai).
- Đọc hiểu, rà soát race condition và kiểm chứng chéo toàn bộ mã nguồn A1 & A2 trước khi hoàn thiện báo cáo tổng hợp LaTeX PDF (`docs/BaoCao_MI4364_TinhToanSongSong.pdf`).
- Chịu trách nhiệm hoàn toàn về tính đúng đắn của mã nguồn, dữ liệu thực nghiệm thật và nội dung đã nộp.
