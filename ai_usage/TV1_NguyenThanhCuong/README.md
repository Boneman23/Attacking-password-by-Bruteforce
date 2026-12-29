# AI_USAGE & Minh chứng cá nhân — TV1 (Nguyễn Thanh Cương)

- **Họ và tên:** Nguyễn Thanh Cương
- **MSSV:** `202418857`
- **Tài khoản Git:** `cuonghoctoantin69` (nhánh `feature/ntc`)
- **Phạm vi đảm nhận chính (A2):**
  - Thiết kế hợp đồng API chung (`include/common.h`) — chuyển sang mô hình `target_hash` MD5 16 byte.
  - Module sinh mật khẩu (`include/generator.h`, `src/generator.c`) chống tràn `uint64_t`.
  - Hàm băm MD5 chuẩn RFC 1321 (`include/hash.h`, `src/hash.c`).
  - Baseline tuần tự (`include/sequential.h`, `src/sequential.c`).
  - Bộ kiểm thử `tests/test_generator.c` (24/24 PASS) và `tests/test_sequential.c` (14/14 PASS).
  - Các PR liên quan: **PR #2** (`cd27a02` / `f45e6a2`), **PR #6** (`a75486e` / `3899e76`).

## Hướng dẫn bổ sung
Đặt tệp khai báo sử dụng AI cá nhân (`AI_USAGE_NTC.md` / `AI_USAGE_NTC.docx`) và minh chứng kèm theo (nếu có dùng AI: công cụ, thời gian, prompt chính, phần tiếp nhận/chỉnh sửa, cách kiểm chứng, ảnh chụp màn hình hoặc link chat; nếu tự làm hoàn toàn thì ghi rõ `"Không sử dụng AI"`) vào thư mục này.
