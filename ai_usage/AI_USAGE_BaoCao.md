# Công khai Sử dụng AI — Báo cáo Tổng hợp & Hoàn thiện Nộp bài

Tài liệu này ghi nhận riêng việc sử dụng công cụ AI trong quá trình **biên soạn báo cáo tổng hợp LaTeX PDF, đồng bộ slide, tái tạo biểu đồ và chuẩn hóa kho GitHub nộp bài** cho học phần **Tính toán song song (`MI4364` — Mã lớp: `174399`)**, tuân thủ mục **B.2 (*Sử dụng AI có trách nhiệm*)**.

## Cấu trúc thư mục `ai_usage/`

| Thành phần | Đường dẫn | Nội dung |
| :--- | :--- | :--- |
| **Báo cáo tổng hợp** | [AI_USAGE_BaoCao.md](AI_USAGE_BaoCao.md) | Nhật ký sử dụng AI & kiểm chứng cho báo cáo LaTeX PDF, slide, biểu đồ và hoàn thiện kho Git |
| **TV1 — Nguyễn Thanh Cương (`202418857`)** | [TV1_NguyenThanhCuong/](TV1_NguyenThanhCuong/) | Tài khoản Git `cuonghoctoantin69` — đặt `AI_USAGE` & minh chứng cá nhân (generator, MD5 RFC 1321, tuần tự, unit test) |
| **TV2 — Nguyễn Việt Cường (`202418861`)** | [TV2_NguyenVietCuong/](TV2_NguyenVietCuong/) | Tài khoản Git `Boneman23` — đã có [AI_USAGE_NVC.md](TV2_NguyenVietCuong/AI_USAGE_NVC.md) và [AI_USAGE_NVC.docx](TV2_NguyenVietCuong/AI_USAGE_NVC.docx) |
| **TV3 — Nguyễn Xuân Bắc (`202418845`)** | [TV3_NguyenXuanBac/](TV3_NguyenXuanBac/) | Tài khoản Git `bacdeptrai` — đã có [AI_USAGE_NXB.md](TV3_NguyenXuanBac/AI_USAGE_NXB.md), [AI_USAGE_NXB.docx](TV3_NguyenXuanBac/AI_USAGE_NXB.docx) và 9 phiên A1 tại [A1_Dot_Product/AI_USAGE.md](../A1_Dot_Product/AI_USAGE.md) |

> Bản tóm tắt chung của cả nhóm (được tham chiếu trong `README.md` và Phụ lục A báo cáo PDF) vẫn được giữ nguyên tại [AI_USAGE.md](../AI_USAGE.md).

---

## Nhật ký sử dụng AI cho Báo cáo tổng hợp & Đóng gói nộp bài

### 1
- **Thời gian:** `2026-12-24` – `2026-12-30` (khớp commit `962b560` và `e87b875`)
- **Người sử dụng:** Nhóm sinh viên thực hiện (`202418861`, `202418857`, `202418845`)
- **Công cụ/mô hình:** **Google Antigravity IDE (mô hình Gemini)**
- **Mục đích:**
  1. Biên soạn báo cáo tổng hợp LaTeX chuẩn in ấn bản cứng HUST (gộp cả **A1 — Tích vô hướng 2 vector** và **A2 — Brute Force mật khẩu MD5**) xuất ra [docs/BaoCao_MI4364_TinhToanSongSong.pdf](../docs/BaoCao_MI4364_TinhToanSongSong.pdf).
  2. Tái tạo biểu đồ tiếng Việt độ phân giải cao và biểu đồ đối chứng **Máy 1 vs Máy 2** (`scripts/plot_results.py`).
  3. Đồng bộ thông tin/MSSV 3 thành viên trên trang bìa slide [docs/Presentation_Parallel_Brute_Force_HUST.pptx](../docs/Presentation_Parallel_Brute_Force_HUST.pptx), tài liệu `README.md`, `CONTRIBUTIONS.md`, `docs/PCAM_DESIGN.md`, `docs/report.md`.
  4. Dọn dẹp kho Git, loại bỏ tệp nháp/binary thừa, thêm `scripts/build.ps1`, `data/sample_hashes.txt` và `results/environment_laptop1.json`.
- **Prompt hoặc tóm tắt prompt:** Yêu cầu viết báo cáo học phần bằng LaTeX xuất PDF chuẩn HUST (chèn logo ĐHBK Hà Nội, thông tin Khoa Toán - Tin, MI4364, mã lớp `174399`, MSSV 3 thành viên, gộp cả A1 và A2), tái tạo biểu đồ rõ nét từ số liệu CSV thật, dọn dẹp kho GitHub và gộp nhánh `origin/main` giữ nguyên cấu trúc `laptop1/laptop2`.
- **Kết quả:**
  - Bộ mã nguồn LaTeX tại `docs/report/` (bìa đôi TikZ, bảng `booktabs`, sơ đồ PCAM TikZ, nhúng biểu đồ thật từ `results/plots/`, `results/laptop2/plots/`, `A1_Dot_Product/results/charts/`) và tệp PDF cuối cùng `docs/BaoCao_MI4364_TinhToanSongSong.pdf`.
  - Cập nhật `.gitignore`, `Makefile`, `scripts/build.ps1`, `data/sample_hashes.txt`, `scripts/plot_results.py`, `README.md`, `CONTRIBUTIONS.md`, `AI_USAGE.md`, `docs/PCAM_DESIGN.md`, `docs/report.md` và trang bìa PPTX.
- **Phần đã sử dụng:** Định dạng trình bày LaTeX/TikZ, bố cục bảng biểu, tự động hóa script build/test/plotting và kiểm tra chéo tài liệu.
- **Chỉnh sửa của nhóm:**
  - Giữ nguyên **100%** API C (`include/*.h`), mã nguồn tính toán (`src/*.c`, `A1_Dot_Product/src/*.cpp`) và toàn bộ dữ liệu đo thô trên phần cứng thật (`results/benchmark.csv`, `results/laptop2/benchmark.csv`, `A1_Dot_Product/results/*.csv`).
  - Tự đối chiếu các con số trong bảng/nhận xét báo cáo với tệp `summary_*.csv` gốc và chịu trách nhiệm toàn bộ nội dung nộp.
- **Kiểm chứng:**
  - Biên dịch sạch với Clang 23.1.4 (`-O2 -Wall -Wextra -std=c11 -fopenmp`), chạy `scripts/build.ps1 unit-test` đạt **89/89 PASS** (`test_generator`: 24/24, `test_sequential`: 14/14, `test_parallel`: 51/51).
  - Chạy `scripts/build.ps1 smoke` khớp **8/8** mã băm mẫu trong `data/sample_hashes.txt`.
  - Kiểm tra toàn vẹn `results/benchmark.csv` (**90 dòng đo thật, 0 ô trống/NaN**).
  - Đối chiếu chéo số liệu báo cáo LaTeX với các tệp CSV gốc và rà soát trực quan các trang PDF đã biên dịch.
- **Commit/PR liên quan:** Commit `962b560` (`hoanthien`) và `e87b875` (`Merge origin/main into feature/nvc (keep unified report and laptop1/laptop2 structure)`).

---

## Tuyên bố liêm chính học thuật

Nhóm cam kết **không** dùng AI để tạo số liệu thực nghiệm, biểu đồ, log kiểm thử hay trích dẫn giả. Toàn bộ bảng số liệu và biểu đồ trong báo cáo đều được tổng hợp trực tiếp từ các tệp CSV đo thật trên phần cứng của thành viên nhóm (`Máy 1: Intel Core i5-12450HX`, `Máy 2: Intel Core Ultra 7 155H`). Nhóm chịu hoàn toàn trách nhiệm về tính đúng đắn, bản quyền và mọi nội dung đã nộp.
