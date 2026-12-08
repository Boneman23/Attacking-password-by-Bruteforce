# Công khai Sử dụng Trí tuệ Nhân tạo (AI_USAGE)

Tài liệu này ghi nhận trung thực, đầy đủ quá trình sử dụng công cụ AI hỗ trợ trong đồ án **Lập trình Tính toán Song song: Tích vô hướng của 2 Vector (C++ / OpenMP)** theo đúng quy định tại mục B.2 (Sử dụng AI có trách nhiệm).

## Lịch sử

### 1
- Thời gian: 2026-12-08 16:23 - 16:31 (UTC+7)
- Công cụ/mô hình: Google Antigravity IDE (mô hình Gemini)
- Mục đích: Phân tích yêu cầu đề bài, đối chiếu thuật ngữ quy trình thiết kế PCAM với bài giảng học phần, lập kế hoạch thí nghiệm và khởi tạo cấu trúc kho Git ban đầu.
- Prompt hoặc tóm tắt prompt: Cung cấp đề cương yêu cầu đồ án (thiết kế PCAM cho tích vô hướng 2 vector, cài đặt tuần tự & song song, tách thời gian Init/IO/Compute/Total, chạy >= 3 kích thước dữ liệu x >= 5 lần lặp với thống kê Median/Min-Max/IQR/StdDev, quy tắc Git và AI_USAGE). Yêu cầu lập kế hoạch thiết kế PCAM với C++/OpenMP trong thư mục riêng `dot_product_openmp/` và phát triển cuốn chiếu từng commit.
- Kết quả: Bản kế hoạch thực hiện, tài liệu thiết kế chi tiết 4 bước PCAM (`docs/PCAM_DESIGN.md`), cấu trúc thư mục dự án, `.gitignore` và mẫu nhật ký `AI_USAGE.md`.
- Phần đã sử dụng: Sử dụng cấu trúc phân tích PCAM (Phân chia miền dữ liệu, Truyền thông rút gọn trên bộ nhớ chia sẻ, Tích tụ khối liên tiếp + SIMD & khử False Sharing, Ánh xạ Static/Dynamic/Guided trên kiến trúc CPU lai) và lộ trình 8 commits.
- Chỉnh sửa: Chuẩn hóa thuật ngữ tiếng Việt khớp với bài giảng học phần (*Phân chia, Truyền thông, Tích tụ, Ánh xạ, Phụ thuộc dữ liệu, Cân bằng tải*) và điều chỉnh các mốc số luồng (`1, 2, 4, 6, 8, 12, 16, 22`) phù hợp với phần cứng thực tế của máy thí nghiệm (`Intel Core Ultra 7 155H`).
- Kiểm chứng: Đối chiếu trực tiếp với slide bài giảng Bài 14 (Thiết kế các chương trình song song) và kiểm tra cấu hình phần cứng máy thật (16 nhân vật lý / 22 luồng logic, 31.61 GiB RAM).
- Commit/issue liên quan: `5ecbb45` (`chore: initialize repository structure, PCAM design doc, and AI_USAGE log`)

### 2
- Thời gian: 2026-12-08 16:31 - 16:33 (UTC+7)
- Công cụ/mô hình: Google Antigravity IDE (mô hình Gemini)
- Mục đích: Cài đặt lớp quản lý vùng nhớ căn chỉnh 64-byte theo RAII, bộ sinh dữ liệu tất định không phụ thuộc số luồng, bộ đo thời gian tách pha (`alloc`, `init`, `io`, `compute`, `total`) và các hàm tích vô hướng tuần tự.
- Prompt hoặc tóm tắt prompt: Triển khai bước 2 theo kế hoạch đã duyệt (`include/timer.hpp`, `include/vector_io.hpp`, `include/dot_product.hpp`, `src/dot_sequential.cpp`), đảm bảo chống rò rỉ tài nguyên, không có trạng thái RNG chia sẻ gây race condition, và ghi nguồn hàm băm công cộng SplitMix64.
- Kết quả: Cài đặt `AlignedVector` dùng `_aligned_malloc`/`_aligned_free` (64B), hàm băm chỉ số `deterministic_value` (SplitMix64 - CC0), hàm đọc/ghi tệp text & nhị phân, `Stopwatch`/`PhaseTimings`, `dot_seq_baseline` và `dot_seq_kahan`.
- Phần đã sử dụng: Toàn bộ các tệp header nền tảng và cài đặt tuần tự làm mốc đối chiếu chuẩn (`T_seq` và chuẩn độ chính xác Kahan).
- Chỉnh sửa: Tách rõ khởi tạo tuần tự (`init_vectors_sequential`) và khởi tạo song song First-Touch (`init_vectors_parallel`) dùng chung hàm băm chỉ số để hai vector sinh ra giống hệt nhau từng bit ở mọi số luồng.
- Kiểm chứng: Rà soát quản lý vòng đời bộ nhớ RAII (xóa copy constructor, cài đặt move semantics và giải phóng trong destructor) và chuẩn bị kiểm thử biên dịch + đối chiếu đáp án giải tích ở bước tiếp theo.
- Commit/issue liên quan: `365bc8c` (`feat(core): implement aligned vector utilities, split-phase timer, and sequential dot product`)

### 3
- Thời gian: 2026-12-08 16:33 - 16:42 (UTC+7)
- Công cụ/mô hình: Google Antigravity IDE (mô hình Gemini)
- Mục đích: Tạo bộ dữ liệu mẫu nhỏ có đáp án giải tích, viết script biên dịch tĩnh `scripts/build.ps1` và bộ kiểm thử đơn vị cho thuật toán tuần tự & I/O.
- Prompt hoặc tóm tắt prompt: Tạo các tệp dữ liệu mẫu trong `data/`, viết `tests/test_dot_product.cpp` kiểm tra căn chỉnh bộ nhớ 64B, trường hợp biên, công thức tổng bình phương, độ chính xác Kahan trên chuỗi triệt tiêu số học lớn, đọc/ghi tệp text & binary và tính nhất quán khởi tạo song song.
- Kết quả: 3 tệp dữ liệu mẫu (`sample_small_10.txt`, `sample_ortho_8.txt`, `sample_fractional_6.txt`), script `scripts/build.ps1` hỗ trợ liên kết tĩnh `-static -O3 -march=native -fopenmp` trên MSYS2 UCRT64 `g++`, và `tests/test_dot_product.cpp`.
- Phần đã sử dụng: Toàn bộ bộ dữ liệu mẫu, script build và bộ kiểm thử đơn vị.
- Chỉnh sửa: Cấu hình `scripts/build.ps1` tự động nạp đường dẫn `C:\msys64\ucrt64\bin` vào `PATH` khi gọi `g++.exe` và ưu tiên liên kết tĩnh (`-static`) để tệp thực thi chạy độc lập không phụ thuộc DLL ngoài.
- Kiểm chứng: Biên dịch thành công không có cảnh báo (`-Wall -Wextra`) và chạy `build/test_dot_product.exe data` đạt `[PASS] All sequential & I/O unit tests passed in 14.0135 ms`.
- Commit/issue liên quan: `e2ef82b` (`test: add sample datasets, build script, and sequential unit tests`)

### 4
- Thời gian: 2026-12-08 16:43 - 16:46 (UTC+7)
- Công cụ/mô hình: Google Antigravity IDE (mô hình Gemini)
- Mục đích: Cài đặt 7 biến thể song song OpenMP theo thiết kế PCAM và mở rộng bộ kiểm thử đa luồng để kiểm chứng không có race condition, deadlock hoặc sai số dấu phẩy động vượt ngưỡng.
- Prompt hoặc tóm tắt prompt: Cài đặt `omp_atomic`, `omp_false_sharing`, `omp_padded`, `omp_red_static`, `omp_red_dynamic`, `omp_red_guided`, `omp_simd_static` trong `src/dot_openmp.cpp` và kiểm thử trên các mức luồng `1, 2, 4, 6, 8, 12, 16, 22` với kích thước số nguyên tố `N = 100003` cũng như trường hợp biên `N < P`.
- Kết quả: Hoàn thiện `include/dot_product.hpp`, `src/dot_openmp.cpp` và bộ kiểm thử đa luồng trong `tests/test_dot_product.cpp`.
- Phần đã sử dụng: Toàn bộ 7 kernel OpenMP và bộ kiểm thử tự động đa luồng.
- Chỉnh sửa: Sử dụng `volatile double` đối xứng trong cả `UnpaddedCell` (`omp_false_sharing`) và `alignas(64) CacheLineAlignedCell` (`omp_padded`) để trình biên dịch ở mức `-O3` không nâng biến mảng lên thanh ghi, từ đó cô lập công bằng tác động vật lý của xung đột cache line 64-byte (giao thức MESI) so với khi căn chỉnh 64-byte.
- Kiểm chứng: Biên dịch với OpenMP 5.2 (`_OPENMP = 202111`, `max_threads = 22`) không có cảnh báo; chạy toàn bộ test đa luồng đạt `[PASS] All sequential & OpenMP parallel unit tests passed in 86.8656 ms`, sai số tương đối mọi phương án so với chuẩn `seq_kahan` đều nhỏ hơn `1e-10`.
- Commit/issue liên quan: `42c15ab` (`feat(openmp): implement parallel dot product variants and thread-safety tests`)

### 5
- Thời gian: 2026-12-08 16:47 - 16:50 (UTC+7)
- Công cụ/mô hình: Google Antigravity IDE (mô hình Gemini)
- Mục đích: Xây dựng giao diện CLI chạy thực nghiệm (`src/main.cpp`), script sinh dữ liệu lớn (`scripts/generate_data.py`), script biên dịch đa mức tối ưu (`-O0`, `-O2`, `-O3 -march=native`) và script điều phối thực nghiệm tự động (`scripts/run_experiments.ps1`).
- Prompt hoặc tóm tắt prompt: Hoàn thiện CLI hỗ trợ 4 chế độ (`scaling`, `phases`, `file`, `info`) xuất log CSV chi tiết từng lần chạy với tách pha thời gian (`alloc_ms`, `init_ms`, `io_ms`, `compute_ms`, `total_ms`) và sai số so với Kahan; bổ sung biến `volatile` chống loại bỏ mã chết (DCE) ở `-O3`.
- Kết quả: Tệp `src/main.cpp`, `scripts/generate_data.py`, cập nhật `scripts/build.ps1` và `scripts/run_experiments.ps1`.
- Phần đã sử dụng: Toàn bộ mã nguồn CLI và bộ script tự động hóa thí nghiệm.
- Chỉnh sửa: Thiết lập ngưỡng an toàn `max_recommended_n` cho các phương án đối chứng chậm (`omp_atomic` chạy tới `N = 10^6`, `omp_false_sharing` và `omp_padded` chạy tới `N = 10^7`) để thu thập đầy đủ bằng chứng thực nghiệm mà không gây treo lâu ở `N = 10^8`.
- Kiểm chứng: Biên dịch thành công cả 5 tệp thực thi với GCC 16.2.0; chạy kiểm tra `--mode info`, `--mode file` trên dữ liệu mẫu text và trên tệp nhị phân sinh bởi `generate_data.py` (`N = 5000`, sai số tương đối `2.37e-16`).
- Commit/issue liên quan: `7e239a8` (`feat(cli): build benchmark runner, data generator, and experiment scripts`)

### 6
- Thời gian: 2026-12-08 16:50 - 16:52 (UTC+7)
- Công cụ/mô hình: Google Antigravity IDE (mô hình Gemini)
- Mục đích: Tách script thu thập thông số phần cứng/phần mềm độc lập (`scripts/collect_env.py`) và chạy thực nghiệm thực tế trên máy để ghi nhận toàn bộ dữ liệu đo thô vào `results/`.
- Prompt hoặc tóm tắt prompt: Khắc phục lỗi truyền chuỗi nhiều dòng trong `python -c` trên Windows PowerShell 5.1 bằng cách tách thành `scripts/collect_env.py`, chạy trọn bộ 3 nhóm thí nghiệm (Scaling đa quy mô, Tách pha Init/Disk I/O/Compute, So sánh cờ tối ưu `-O0`/`-O2`/`-O3 -march=native`) với 1 lần warm-up và 7 lần đo mỗi cấu hình.
- Kết quả: Tạo `scripts/collect_env.py`, tệp cấu hình môi trường `results/environment.json` và 3 tệp dữ liệu đo thực tế: `results/raw_scaling.csv` (1,400 dòng đo), `results/raw_phases.csv` (378 dòng đo), `results/raw_compiler_flags.csv` (231 dòng đo).
- Phần đã sử dụng: Toàn bộ 2,009 bản ghi đo thời gian thực nghiệm thật trên CPU `Intel(R) Core(TM) Ultra 7 155H` (16 nhân / 22 luồng, 31.61 GiB RAM, GCC 16.2.0, OpenMP 5.2).
- Chỉnh sửa: Chuyển đoạn trích xuất Registry/Memory/Compiler Info sang `scripts/collect_env.py` để chạy tin cậy trên mọi phiên bản PowerShell.
- Kiểm chứng: Kiểm tra tính toàn vẹn số dòng, không có giá trị NaN, và đối chiếu sai số tương đối cột `rel_error` trong cả 3 tệp CSV đều ở mức `1e-16` đến `1e-13` so với chuẩn cộng bù Kahan.
- Commit/issue liên quan: `9696d4f` (`exp: execute multi-scale benchmark suite and record raw measurements`)

### 7
- Thời gian: 2026-12-08 16:52 - 16:58 (UTC+7)
- Công cụ/mô hình: Google Antigravity IDE (mô hình Gemini)
- Mục đích: Tính toán đầy đủ các chỉ số thống kê bền vững (`Median`, `Mean`, `Min`, `Max`, `Q1`, `Q3`, `IQR`, `StdDev`), `Speedup`, `Efficiency`, băng thông bộ nhớ hiệu dụng (`GB/s`), thông lượng (`GFLOP/s`) sang CSV/JSON và vẽ 7 biểu đồ PNG phân tích hiệu năng.
- Prompt hoặc tóm tắt prompt: Viết `scripts/analyze_and_plot.py` tổng hợp dữ liệu từ 3 tệp CSV thô ra `summary_scaling.csv`, `summary_phases.csv`, `summary_compiler_flags.csv`, `summary_all.json` và `scripts/generate_charts.ps1` dựng 7 biểu đồ PNG độ phân giải cao (1600px) bằng `.NET System.Drawing` không phụ thuộc thư viện đồ họa ngoài.
- Kết quả: 4 tệp thống kê tổng hợp (CSV & JSON) và 7 biểu đồ PNG trong `results/charts/` (`fig1` đến `fig7`).
- Phần đã sử dụng: Toàn bộ bảng tổng hợp thống kê và 7 biểu đồ phân tích thực nghiệm.
- Chỉnh sửa: Kiểm tra trực quan từng ảnh PNG sau khi xuất; điều chỉnh vị trí nhãn trần băng thông DRAM trên `fig3` để không cắt đường dữ liệu `N = 10^5` và bổ sung râu sai số khoảng tứ phân vị (`IQR` whiskers) lên từng cột của `fig5`.
- Kiểm chứng: Đối chiếu chéo các con số trung vị, IQR, Speedup trên biểu đồ với bảng `summary_scaling.csv` và `summary_phases.csv` (ví dụ: ở `N = 10^8`, `omp_red_static` đạt `21.50 ms`, Speedup `4.13x`, băng thông `74.42 GB/s`; ở `N = 10^6`, `omp_simd_static` đạt `0.1343 ms`, Speedup `5.07x`, băng thông L3 `119.14 GB/s`).
- Commit/issue liên quan: `0a95583` (`analysis: compute robust statistics and generate speedup/efficiency charts`)

### 8
- Thời gian: 2026-12-08 16:58 - 17:04 (UTC+7)
- Công cụ/mô hình: Google Antigravity IDE (mô hình Gemini)
- Mục đích: Biên soạn hướng dẫn tái lập `README.md`, báo cáo kỹ thuật `docs/REPORT.md`, nội dung trình chiếu `docs/SLIDES.md`, và viết script `scripts/export_docs.py` tự động xuất sang định dạng Microsoft Word (`.docx`), PowerPoint (`.pptx`) và HTML trình chiếu.
- Prompt hoặc tóm tắt prompt: Tổng hợp trung thực toàn bộ số liệu thống kê thực nghiệm đã đo trên máy vào báo cáo và slide; xuất đầy đủ các tệp bàn giao `docs/REPORT.docx` (nhúng 7 biểu đồ PNG), `docs/SLIDES.pptx` (12 trang 16:9 nhúng biểu đồ), `docs/SLIDES_PRESENTATION.html` và `AI_USAGE.docx` kèm kiểm tra cú pháp XML tự động.
- Kết quả: Hoàn thiện `README.md`, `docs/REPORT.md`, `docs/REPORT.docx`, `docs/SLIDES.md`, `docs/SLIDES.pptx`, `docs/SLIDES_PRESENTATION.html`, `scripts/export_docs.py`, `AI_USAGE.md` và `AI_USAGE.docx`.
- Phần đã sử dụng: Cấu trúc trình bày báo cáo, bảng tổng hợp số liệu từ `results/summary_*.csv`, nội dung 12 trang slide và công cụ đóng gói chuẩn OpenXML (`.docx`, `.pptx`).
- Chỉnh sửa: Rà soát từng con số trong bảng của `REPORT.md` và `SLIDES.md` khớp chính xác với tệp `results/summary_scaling.csv`, `results/summary_phases.csv`, `results/summary_compiler_flags.csv`; ghi rõ nguồn và giấy phép CC0 của hàm băm `SplitMix64`.
- Kiểm chứng: Chạy `python scripts/export_docs.py` kiểm tra tính hợp lệ cú pháp XML (`ElementTree.fromstring`) trên mọi thành phần bên trong tệp `.docx` và `.pptx`, đồng thời chạy lại `build/test_dot_product.exe data` đảm bảo toàn bộ kiểm thử vẫn đạt `[PASS]`.
- Commit/issue liên quan: `169cb5d` (`docs: finalize README, report, slides, DOCX/PPTX exports, and AI_USAGE`)

### 9
- Thời gian: 2026-12-08 21:44 - 21:47 (UTC+7)
- Công cụ/mô hình: Google Antigravity IDE (mô hình Gemini)
- Mục đích: Tích hợp toàn bộ lịch sử 8 commits của bài toán Tích vô hướng 2 Vector (`dot_product_openmp`) vào thư mục `A1_Dot_Product/` trên nhánh `feature/nxb` của kho Git nhóm (`Boneman23/Attacking-password-by-Bruteforce`), thay thế mục gitlink lỗi `mode 160000` trước đó bằng cây thư mục thật (`mode 040000`).
- Prompt hoặc tóm tắt prompt: Đồng bộ nhánh `feature/nxb` với `origin/main`, gỡ bỏ mục gitlink rỗng `A1_Dot_Product`, tái hiện đầy đủ 8 commits phát triển cuốn chiếu vào `A1_Dot_Product/`, đồng bộ đường dẫn trong `README.md` và `AI_USAGE.docx` mà không làm ảnh hưởng đến mã nguồn Brute-Force ở thư mục gốc.
- Kết quả: Cây thư mục `A1_Dot_Product/` chứa đủ 42 tệp được theo dõi cùng lịch sử 8 commits phát triển tách bạch trên nhánh `feature/nxb`.
- Phần đã sử dụng: Quy trình tách gitlink `160000`, replay lần lượt 8 commits và cập nhật tài liệu đường dẫn theo repo nhóm.
- Chỉnh sửa: Giữ nguyên toàn bộ mã nguồn, kết quả thực nghiệm, biểu đồ và chỉ cập nhật tham chiếu tên thư mục `dot_product_openmp/` thành `A1_Dot_Product/` trong `README.md` cùng mục nhật ký số 9 trong `AI_USAGE.md` / `AI_USAGE.docx`.
- Kiểm chứng: Xác nhận `git ls-tree HEAD A1_Dot_Product` trả về `040000 tree`, `git diff --stat origin/main..HEAD` chỉ thay đổi trong phạm vi `A1_Dot_Product/`, và chạy lại bộ kiểm thử đơn vị với `A1_Dot_Product/data` đạt `[PASS]`.
- Commit/issue liên quan: Branch `feature/nxb` (`docs(A1_Dot_Product): align directory paths for group repository integration`)

## Tuyên bố
Chịu trách nhiệm về tính đúng đắn, bản quyền, số liệu thực nghiệm và mọi nội dung đã nộp.
