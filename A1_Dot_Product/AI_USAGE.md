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
- Commit/issue liên quan: Commit 1 (`chore: initialize repository structure, PCAM design doc, and AI_USAGE log`)

## Tuyên bố
Chịu trách nhiệm về tính đúng đắn, bản quyền, số liệu thực nghiệm và mọi nội dung đã nộp.
