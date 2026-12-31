# Công khai Sử dụng Trí tuệ Nhân tạo (AI_USAGE)

Tài liệu này ghi nhận trung thực việc sử dụng công cụ AI trong học phần **Tính toán song song (`MI4364` — Mã lớp: `174399`) — Khoa Toán - Tin, Đại học Bách khoa Hà Nội**, tuân thủ đầy đủ quy định tại mục B.2 (*Sử dụng AI có trách nhiệm*).

- **Bài thực hiện chung A1 (Tích vô hướng 2 vector):** Toàn bộ 9 phiên nhật ký chi tiết được lưu riêng tại [A1_Dot_Product/AI_USAGE.md](A1_Dot_Product/AI_USAGE.md).
- **Đề tài riêng A2 (Parallel Password Brute Force) & Báo cáo tổng hợp:** Ghi nhận ở các mục bên dưới.
- **Thư mục tập trung `ai_usage/` (báo cáo & từng thành viên):**
  - Báo cáo tổng hợp & đóng gói nộp bài: [ai_usage/AI_USAGE_BaoCao.md](ai_usage/AI_USAGE_BaoCao.md)
  - TV1 — Nguyễn Thanh Cương (`202418857`): [ai_usage/TV1_NguyenThanhCuong/](ai_usage/TV1_NguyenThanhCuong/)
  - TV2 — Nguyễn Việt Cường (`202418861`): [ai_usage/TV2_NguyenVietCuong/](ai_usage/TV2_NguyenVietCuong/) ([AI_USAGE_NVC.md](ai_usage/TV2_NguyenVietCuong/AI_USAGE_NVC.md), [AI_USAGE_NVC.docx](ai_usage/TV2_NguyenVietCuong/AI_USAGE_NVC.docx))
  - TV3 — Nguyễn Xuân Bắc (`202418845`): [ai_usage/TV3_NguyenXuanBac/](ai_usage/TV3_NguyenXuanBac/) ([AI_USAGE_NXB.md](ai_usage/TV3_NguyenXuanBac/AI_USAGE_NXB.md), [AI_USAGE_NXB.docx](ai_usage/TV3_NguyenXuanBac/AI_USAGE_NXB.docx))

---

## Lịch sử

### 1
- **Thời gian:** 2026-12 (giai đoạn thiết kế & cài đặt A2)
- **Người sử dụng:** Nguyễn Thanh Cương (`202418857`), Nguyễn Việt Cường (`202418861`), Nguyễn Xuân Bắc (`202418845`)
- **Công cụ/mô hình:** Trợ lý AI tạo sinh (hỗ trợ lập trình & tra cứu kỹ thuật)
- **Mục đích:** Phản biện hợp đồng API giữa các module, rà soát cơ chế đồng bộ OpenMP (`reduction(+:attempts)`, `reduction(min:found_index)`), kiểm tra lỗi tràn số `uint64_t` và hỗ trợ viết khung kiểm thử đơn vị / script vẽ biểu đồ.
- **Prompt hoặc tóm tắt prompt:** Cung cấp đặc tả giao diện `common.h`–`parallel.h`–`benchmark.h`, yêu cầu kiểm tra các tình huống biên (`index >= C^L`, tràn `62^11`, mật khẩu ngoài charset, race condition khi đếm `attempts` và cập nhật `found_index`) và gợi ý cách dùng `omp_set_schedule()` kết hợp `schedule(runtime)`.
- **Kết quả:** Gợi ý kiểm tra `result > UINT64_MAX / base` trước mỗi phép nhân; kiểm tra `idx != 0` sau khi rút đủ `L` chữ số trong `generate_password`; dùng `reduction(+)` và `reduction(min)` thay vì `critical`/`atomic`; xây dựng hàm `validate_config` tách biệt lỗi cấu hình (`attempts = 0`) với không tìm thấy (`attempts = N, found = 0`).
- **Phần đã sử dụng:** Ý tưởng kiểm tra tràn số trước khi nhân, phân loại biến `shared`/`private`/`reduction`, khung script `scripts/plot_results.py` để thống kê Median/Min-Max/IQR/StdDev.
- **Chỉnh sửa của nhóm:** Chuyển sang mô hình dò theo giá trị băm `target_hash` (MD5 16 byte tự cài đặt theo RFC 1321 tại `src/hash.c`), cập nhật `Makefile`, `src/main.c` hỗ trợ `run-hash` và tách phạm vi đo thời gian `init_seconds / compute_seconds / io_seconds / total_seconds`.
- **Kiểm chứng:** Biên dịch sạch với cờ `-O2 -Wall -Wextra -std=c11 -fopenmp`; chạy đạt `test_generator` (24/24 PASS), `test_sequential` + vector chuẩn RFC 1321 (14/14 PASS) và `test_parallel` (51/51 PASS trên 6 mức luồng `1, 2, 4, 6, 8, 12` và cả `static`/`dynamic`).
- **Commit/issue liên quan:** PR #1, PR #2, PR #4, PR #5, PR #6, PR #7, commit `0a5c93a`

### 2
- **Thời gian:** 2026-12-24
- **Người sử dụng:** Nhóm sinh viên thực hiện (tổng hợp nộp đồ án)
- **Công cụ/mô hình:** Google Antigravity IDE (trợ lý AI kỹ thuật)
- **Mục đích:** Dọn dẹp cấu trúc kho Git để trưng bày trên GitHub, bổ sung script build/smoke test Windows (`scripts/build.ps1`), bộ dữ liệu mẫu nhỏ (`data/sample_hashes.txt`), tái tạo biểu đồ tiếng Việt sắc nét và biên soạn báo cáo tổng hợp LaTeX (xuất PDF in bản cứng chuẩn HUST) từ số liệu thực nghiệm thật đã đo sẵn.
- **Prompt hoặc tóm tắt prompt:** Yêu cầu viết báo cáo môn học bằng LaTeX xuất PDF để in nộp bản cứng cho giảng viên (gộp cả A1 và A2, chèn logo ĐHBK Hà Nội, thông tin Khoa Toán - Tin, MI4364, MSSV 3 thành viên), hoàn thiện dự án, loại bỏ tệp nháp/thừa và trình bày kho GitHub chuyên nghiệp.
- **Kết quả:** Tạo/cập nhật `.gitignore`, `Makefile`, `scripts/build.ps1`, `data/sample_hashes.txt`, `scripts/plot_results.py`, `README.md`, `CONTRIBUTIONS.md`, `AI_USAGE.md`, `docs/PCAM_DESIGN.md`, `docs/report.md`, mã nguồn LaTeX tại `docs/report/` và tệp PDF cuối cùng `docs/BaoCao_MI4364_TinhToanSongSong.pdf`. Đồng thời đồng bộ MSSV vào trang bìa `docs/Presentation_Parallel_Brute_Force_HUST.pptx`.
- **Phần đã sử dụng:** Định dạng trình bày LaTeX (khung bìa đôi TikZ chuẩn HUST, bảng biểu `booktabs`, sơ đồ PCAM TikZ, nhúng biểu đồ) và tự động hóa dọn dẹp/kiểm thử kho Git.
- **Chỉnh sửa của nhóm:** Giữ nguyên toàn bộ API C (`include/*.h`) và toàn bộ dữ liệu đo thực tế (`results/benchmark.csv`, `results/laptop2/benchmark.csv`, `A1_Dot_Product/results/*.csv`); không tự tạo hay sửa đổi bất kỳ số liệu benchmark nào.
- **Kiểm chứng:** Chạy `scripts/build.ps1 unit-test` (89/89 PASS), `scripts/build.ps1 smoke` (khớp toàn bộ `data/sample_hashes.txt`), đối chiếu chéo mọi con số trong báo cáo LaTeX với các tệp `summary_*.csv` gốc và kiểm tra trực quan các trang PDF đã biên dịch bằng Tectonic/XeLaTeX.
- **Commit/issue liên quan:** Phiên hoàn thiện nộp đồ án cuối kỳ trên nhánh `feature/nvc`.

---

## Tuyên bố

Nhóm cam kết **không** sử dụng AI để tạo số liệu, biểu đồ, log thực nghiệm hay trích dẫn giả. Mọi kết quả đo đạc trong `results/benchmark.csv` (Máy 1), `results/laptop2/benchmark.csv` (Máy 2) và `A1_Dot_Product/results/*.csv` đều được đo trực tiếp trên phần cứng thật. Nhóm chịu hoàn toàn trách nhiệm về tính đúng đắn, bản quyền, số liệu thực nghiệm và mọi nội dung đã nộp.
