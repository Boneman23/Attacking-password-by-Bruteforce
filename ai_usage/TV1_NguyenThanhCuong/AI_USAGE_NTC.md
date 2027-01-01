# Công khai Sử dụng Trí tuệ Nhân tạo và Minh chứng (Cá nhân — TV1)

Tài liệu này ghi nhận **trung thực, độc lập phần việc cá nhân** của **Nguyễn Thanh Cương** về việc sử dụng công cụ AI và hệ thống minh chứng kiểm chứng kèm theo trong học phần **Tính toán song song (`MI4364`)**, tuân thủ đầy đủ quy định tại **mục B.2 (*Sử dụng AI có trách nhiệm*)**.

| Thông tin | Chi tiết |
| :--- | :--- |
| **Họ và tên** | **Nguyễn Thanh Cương** |
| **MSSV** | `202418857` |
| **Vai trò trong nhóm** | **TV1** — Hợp đồng API chung (`common.h`), module sinh mật khẩu (Generator), hàm băm MD5 (RFC 1321), baseline tuần tự (Sequential), kiểm thử Generator & Sequential, báo cáo Chương 1–2 |
| **Tài khoản Git / Nhánh** | `cuonghoctoantin69` — nhánh `feature/ntc` |
| **Kho mã nguồn** | https://github.com/Boneman23/Attacking-password-by-Bruteforce |
| **Học phần / Mã lớp** | Tính toán song song (`MI4364`) — Mã lớp: `174399` — Học kỳ: `2026.1` |
| **Giảng viên hướng dẫn** | TS. Vũ Thành Nam — Khoa Toán - Tin, Đại học Bách khoa Hà Nội |
| **Đề tài** | A2 (Chủ đề 09): *Tấn công mật khẩu bằng phương pháp Brute Force song song (C11 + OpenMP)* |
| **Tài liệu liên quan khác** | Báo cáo tổng hợp AI: [AI_USAGE_BaoCao.md](../AI_USAGE_BaoCao.md) · Nhật ký chung của nhóm: [AI_USAGE.md](../../AI_USAGE.md) |

---

## Giải thích nhanh: "Minh chứng" sử dụng AI gồm những gì?

Theo mục B.2 của đề cương học phần, việc **minh chứng** không chỉ là chụp màn hình chat với AI mà cần chứng minh được **3 điều**: *(1) có lịch sử phát triển thật của cá nhân*, *(2) mã nguồn/tài liệu đã được kiểm thử và rà soát*, và *(3) kết quả chạy được đo/kiểm trên máy thật*. Tài liệu này gom đủ **4 nhóm minh chứng** cụ thể ở Phần II:

1. **Minh chứng Git:** Lịch sử commit/PR theo từng mốc của tài khoản `cuonghoctoantin69` (chứng minh phát triển nhiều đợt, không dồn 1 commit cuối).
2. **Minh chứng biên dịch & kiểm thử thật:** Log chạy thực tế bộ kiểm thử `test_generator` (**24/24 PASS**) và `test_sequential` (**14/14 PASS**).
3. **Minh chứng thiết kế mã nguồn:** Các điểm kỹ thuật tự rà soát — chống tràn `uint64_t` khi tính `C^L`, phát hiện index ngoài miền không cần tính `C^L`, MD5 chuẩn RFC 1321.
4. **Minh chứng phiên tương tác AI:** Trích yếu các phiên trao đổi phản biện kỹ thuật kèm **ảnh chụp màn hình hội thoại thực tế**.

---

## Phần I. Nhật ký sử dụng AI (theo đúng mẫu mục B.2)

### 1
- **Thời gian:** `2026-12-02` (khớp commit `cd27a02` / PR #2 `f45e6a2` — `2026-12-02 22:28:23 +0700`) và rà soát bổ sung `2026-12-31`
- **Người sử dụng:** Nguyễn Thanh Cương (`202418857` — `cuonghoctoantin69`)
- **Công cụ/mô hình:** Google Antigravity IDE / Claude
- **Mục đích:** Phản biện thiết kế `include/common.h` (`SearchConfig`, `Result`), rà soát logic chống tràn `uint64_t` và ánh xạ `index → chuỗi` cơ số `C` trong `src/generator.c`, cũng như xử lý biên dịch `-std=c11` ở `src/sequential.c`.
- **Prompt hoặc tóm tắt prompt:**
  1. *Trao đổi về `common.h`:* Đưa cấu trúc `SearchConfig` (chỉ giữ `target_hash[16]`) và `Result` (`attempts`, `found_index`, `elapsed_time`, `found`), nhờ kiểm tra: (1) dùng `uint64_t` với `UINT64_MAX` làm giá trị không tìm thấy có ổn không; (2) quy ước `attempts == 0` (lỗi cấu hình) để phân biệt với `attempts == N, found == 0` (duyệt hết không thấy) có dễ gây nhầm cho module song song gọi sau này không.
  2. *Trao đổi về `generator.c` & `sequential.c`:* Nhờ check lại logic `result > UINT64_MAX / base` trước mỗi phép nhân, cách kiểm tra `idx != 0` sau vòng lặp rút `L` chữ số để phát hiện `index >= C^L`, cách dùng mảng `seen[256]` với `(unsigned char)` bắt ký tự trùng trong `charset`, và macro `_POSIX_C_SOURCE` khi dùng `clock_gettime(CLOCK_MONOTONIC, ...)` dưới `-std=c11`.
- **Kết quả:**
  - Xác nhận `UINT64_MAX` là giá trị đơn vị phù hợp cho `reduction(min: found_index)` trong OpenMP và không trùng index hợp lệ (`N <= UINT64_MAX` ⇒ index tối đa `UINT64_MAX - 1`).
  - Cảnh báo điểm dễ nhầm: caller chỉ kiểm tra `!res.found` mà quên kiểm tra `res.attempts == 0` sẽ báo nhầm lỗi config thành "không tìm thấy"; cần thống nhất xử lý `num_threads <= 0` giữa bản tuần tự và song song.
  - Xác nhận điều kiện chống tràn, phát hiện ngoài miền qua `idx != 0`, và cần `#define _POSIX_C_SOURCE 199309L` cho `clock_gettime` khi biên dịch `-std=c11` không có `-fopenmp`.
- **Phần đã sử dụng:** Các lưu ý phản biện cho quy ước `attempts == 0`, chú thích hợp đồng trong `common.h`, và chi tiết `#define _POSIX_C_SOURCE 199309L` trong `sequential.c`.
- **Chỉnh sửa của cá nhân:** Tự viết toàn bộ `src/generator.c`, `src/sequential.c`, `include/generator.h`, `include/sequential.h`; bám quy ước nhóm (không tự đổi tên trường trong `common.h` vì là file sở hữu chung); tự viết bộ test `tests/test_generator.c`, `tests/test_sequential.c`.
- **Kiểm chứng:** Biên dịch sạch với `-Wall -Wextra -std=c11`; chạy `test_generator` (24/24 PASS) và `test_sequential` (14/14 PASS); đối chiếu kết quả `generate_password` với ví dụ tính tay.
- **Commit/PR liên quan:** Commit `cd27a02` (`Add files via upload`) — Pull Request #2 (`f45e6a2`).

### 2
- **Thời gian:** `2026-12-06` (khớp commit `a75486e` / PR #6 `3899e76` — `2026-12-06 11:19:35 +0700`) và rà soát bổ sung `2026-12-31`
- **Người sử dụng:** Nguyễn Thanh Cương (`202418857` — `cuonghoctoantin69`)
- **Công cụ/mô hình:** Google Antigravity IDE / Claude
- **Mục đích:** Đối chiếu các lỗi dễ gặp khi tự cài đặt **MD5 chuẩn RFC 1321** (`include/hash.h`, `src/hash.c`), chuyển baseline tuần tự sang mô hình dò theo `target_hash` 16 byte và rà soát bổ sung các test case biên cho `generator` & `sequential`.
- **Prompt hoặc tóm tắt prompt:**
  1. *Trao đổi về MD5 RFC 1321:* Hỏi các lỗi hay gặp khi tự cài MD5 bằng C thuần (padding byte `0x80`, ngưỡng độ dài 55/56 byte, độ dài bit 64-bit little-endian, endianness) và xin bộ test vector chuẩn RFC 1321 để đối chiếu.
  2. *Review test case biên:* Trình bày các test cơ bản đã viết xong cho `generator` và `sequential`, nhờ đóng vai người review gợi ý thêm các ca biên dễ sót khi chạy exhaustive (tràn không gian `62^11`, mật khẩu ngoài `charset`, `charset` trùng ký tự, `found_index == 0` vs `found_index == total - 1`).
- **Kết quả:**
  - Nhắc kiểm tra ngưỡng padding 55 vs 56 byte và đầu vào `NULL` (coi như chuỗi rỗng `""` theo contract `hash.h`).
  - Gợi ý bổ sung các ca biên: cặp `62^10` (PASS) vs `62^11` (tràn), `2^63` vs `2^64`, `index == C^L` và `UINT64_MAX`, `charset` 1 ký tự, kiểm tra bất biến `attempts == total` ngay cả khi `found_index == 0`, `found_index == total - 1` (tránh off-by-one), và phân biệt `attempts == total, found == 0` (không thấy) với `attempts == 0` (lỗi cấu hình).
- **Phần đã sử dụng:** Danh sách test vector chuẩn RFC 1321 để đối chiếu và các ca kiểm thử biên gợi ý để tự viết bổ sung vào bộ test.
- **Chỉnh sửa của cá nhân:** Tự hoàn thiện `src/hash.c` (108 dòng) đối chiếu RFC 1321; cập nhật `sequential.c` dò theo `memcmp(digest, config->target_hash, MD5_DIGEST_LEN)`; tự cài đặt toàn bộ các test case biên vào `tests/test_generator.c` và `tests/test_sequential.c`.
- **Kiểm chứng:** Băm thử các chuỗi chuẩn RFC 1321 (chuỗi rỗng, `"a"`, `"abc"`, chuỗi 56 byte...) và chạy lại `test_generator` (24/24 PASS), `test_sequential` (14/14 PASS) sau khi chuyển sang mô hình hash.
- **Commit/PR liên quan:** Commit `a75486e` (`Add files via upload`) — Pull Request #6 (`3899e76`).

### 3
- **Thời gian:** `2026-12-06` (cùng đợt PR #6)
- **Người sử dụng:** Nguyễn Thanh Cương (`202418857` — `cuonghoctoantin69`)
- **Công cụ/mô hình:** Google Antigravity IDE / Claude
- **Mục đích:** Viết **báo cáo Chương 1–2** phần TV1 (`docs/report_TV1.md`, `docs/BaoCao_TV1_Chuong1-2.docx`) — trình bày thuật toán sinh mật khẩu, baseline tuần tự, mô hình băm và kết quả kiểm thử.
- **Prompt hoặc tóm tắt prompt:** Nhờ rà soát bố cục và diễn đạt phần mô tả thuật toán Generator/Sequential, cách trình bày ví dụ `index → chuỗi` và bảng ca kiểm thử.
- **Kết quả:** Góp ý dàn ý chương, cách diễn giải chống tràn và phát hiện ngoài miền cho dễ đọc.
- **Phần đã sử dụng:** Gợi ý bố cục trình bày; nội dung kỹ thuật và số liệu do cá nhân tự viết/đo.
- **Chỉnh sửa của cá nhân:** Tự viết toàn bộ nội dung báo cáo bám đúng code của mình; chèn ví dụ và kết quả test thật.
- **Kiểm chứng:** Đối chiếu mô tả trong báo cáo với code `generator.c`/`sequential.c` và log kiểm thử để đảm bảo khớp.
- **Commit/PR liên quan:** Commit `a75486e` (`docs/report_TV1.md`, `docs/BaoCao_TV1_Chuong1-2.docx`) — Pull Request #6 (`3899e76`).

### 4
- **Thời gian:** `2026-12-31` (giai đoạn tổng hợp & chuẩn bị bảo vệ đồ án)
- **Người sử dụng:** Nguyễn Thanh Cương (`202418857` — `cuonghoctoantin69`)
- **Công cụ/mô hình:** Claude
- **Mục đích:** Đào sâu bản chất toán học, phân tích chi phí hiệu năng và chuẩn bị trả lời các câu hỏi phản biện của giảng viên đối với hàm `generate_password` (`src/generator.c`).
- **Prompt hoặc tóm tắt prompt:** Gửi mã nguồn hoàn chỉnh của `generate_password` đã pass unit test, nhờ phân tích 3 điểm: (1) chứng minh toán học vì sao `idx != 0` sau `L` bước chia lấy dư tương đương `index >= C^L` kể cả khi `C^L` tràn `uint64_t`; (2) chi phí của `strlen(charset)` và `% base`, `/ base` trong vòng lặp nóng cùng hướng tối ưu; (3) các trường hợp đặc biệt như `charset_size == 1`.
- **Kết quả:**
  - Chứng minh qua bổ đề chia nguyên gộp được: `idx_cuối = floor(index / C^L)`, nên `idx_cuối == 0 ⇔ index < C^L` đúng tuyệt đối không cần dựng `C^L`.
  - Chỉ ra điểm có thể tối ưu nếu cần: hoist `strlen(charset)` ra ngoài vòng lặp; chuyển sang kiểu odometer (nhưng đánh đổi tính độc lập index khi chia khối song song); đồng thời nhấn mạnh chi phí băm MD5 áp đảo chi phí sinh chuỗi.
  - Phân tích tường minh trường hợp suy biến `charset_size == 1` (`index == 0` ra `"aaa...a"`, `index >= 1` trả `0`) và tiền điều kiện buffer `out` dài `password_length + 1`.
- **Phần đã sử dụng:** Hệ thống lập luận toán học và đánh đổi thiết kế (`index → chuỗi` độc lập phục vụ song song hóa) để trình bày trong phần hỏi đáp bảo vệ đồ án.
- **Chỉnh sửa của cá nhân:** Giữ nguyên mã nguồn `src/generator.c` đã kiểm thử ổn định (`test_generator` 24/24 PASS) và tổng hợp ý chính vào phần chuẩn bị thuyết trình/báo cáo.
- **Kiểm chứng:** Đối chiếu trực tiếp từng trường hợp (`charset_size == 1`, `index == 0`, `index >= C^L`, `MAX_PASSWORD_LENGTH = 64`) với các ca test đang chạy trong `tests/test_generator.c`.
- **Commit/PR liên quan:** Phiên tổng hợp hoàn thiện hồ sơ nộp bài cuối kỳ.

---

## Phần II. Hệ thống Minh chứng xác thực

### Minh chứng 1 — Lịch sử phát triển trên Git (tài khoản `cuonghoctoantin69`)

Phần việc cá nhân của **Nguyễn Thanh Cương** được phát triển qua **2 đợt** (PR #2 và PR #6) trên tài khoản Git riêng (`cuonghoctoantin69`), nhánh `feature/ntc`:

| STT | Mã commit | Thời gian (UTC+7) | PR / Loại | Thông điệp | Phạm vi tệp chính |
| :---: | :---: | :--- | :---: | :--- | :--- |
| 1 | `cd27a02` | `2026-12-02 22:28:23` | PR #2 (`f45e6a2`) | `Add files via upload` | `include/common.h`, `include/generator.h`, `include/sequential.h`, `src/generator.c`, `src/sequential.c`, `tests/test_generator.c`, `tests/test_sequential.c`, `README_TV1.md`, `docs/report_TV1.md`, `docs/BaoCao_TV1_Chuong1-2.docx` |
| 2 | `a75486e` | `2026-12-06 11:19:35` | PR #6 (`3899e76`) | `Add files via upload` | `include/hash.h`, `src/hash.c` (MD5 RFC 1321), `include/common.h` (thêm `target_hash`), `src/sequential.c` (dò theo MD5), `tests/test_sequential.c` (mở rộng), `docs/report_TV1.md`, `docs/BaoCao_TV1_Chuong1-2.docx` |

> **Lệnh tái lập kiểm tra trên Git:**
> ```bash
> git log --author="cuonghoctoantin69" --date=iso --format="%h | %ad | %s"
> ```

### Minh chứng 2 — Log kiểm thử thật (Generator 24/24, Sequential 14/14)

Kết quả chạy bộ kiểm thử của TV1 (biên dịch với `-Wall -Wextra -std=c11`):

```text
=== TEST GENERATOR (TV1) ===
-- calculate_search_space
-- generate_password: vi du trong tai lieu
-- generate_password: bien va ngoai mien
-- generate_password: duyet du khong gian abc^2
----------------------------
PASS = 24, FAIL = 0

=== TEST SEQUENTIAL (TV1) ===
-- mat khau o dau / giua / cuoi (do qua MD5)
-- hash khong co ung vien nao khop
-- khong gian nho ab^4
-- MD5 tat dinh, phan biet dau vao, dung chuan
-- cau hinh loi -> attempts 0
-----------------------------
PASS = 14, FAIL = 0
```

> **Tái lập:** biên dịch và chạy `test_generator` và `test_sequential` (qua `Makefile`/`scripts/build.ps1`).

### Minh chứng 3 — Các điểm thiết kế mã nguồn tự rà soát

- **Chống tràn `uint64_t` khi tính `C^L`** (`calculate_search_space`): kiểm tra `result > UINT64_MAX / base` **trước** mỗi phép nhân → trả `0` nếu sắp tràn, không để kết quả sai âm thầm.
- **Phát hiện index ngoài miền không cần tính `C^L`** (`generate_password`): rút `L` chữ số theo cơ số `C`; nếu phần dư `idx != 0` sau vòng lặp thì `index ≥ C^L` → trả `0`. Tránh phải tính `C^L` (vốn có thể tràn).
- **Hợp đồng chung bất biến** (`common.h`): TV1 chỉ hiện thực đúng bản thống nhất (`SearchConfig` với `target_hash[16]`, `Result` với `found_index = UINT64_MAX` khi không thấy), **không tự đổi tên trường/kiểu**.
- **MD5 chuẩn RFC 1321** (`hash.c`): rà từng hằng số và vòng biến đổi theo chuẩn; brute-force chỉ biết `target_hash`, không biết mật khẩu rõ.

### Minh chứng 4 — Ảnh chụp màn hình phiên trao đổi kỹ thuật với AI

#### Phiên 1 — Phản biện thiết kế `common.h` (`UINT64_MAX` & quy ước `attempts == 0`)

![Phản biện thiết kế common.h — Phần 1: uint64_t và UINT64_MAX](images/01_common_h_1.jpg)

![Phản biện thiết kế common.h — Phần 2: quy ước attempts == 0](images/02_common_h_2.jpg)

#### Phiên 2 — Review & bổ sung test case biên (`generator`, `hash`, `sequential`)

![Review test case biên — Phần 1: generator](images/03_test_generator.jpg)

![Review test case biên — Phần 2: hash và sequential](images/04_test_hash_sequential.jpg)

#### Phiên 3 (Claude) — Phân tích toán học & hiệu năng `generate_password` (`src/generator.c`)

![Phân tích toán học idx != 0 trong generate_password — Claude](images/05_claude_math.jpg)

![Phân tích hiệu năng và trường hợp biên charset_size == 1 — Claude](images/06_claude_perf.png)

---

## Phần III. Tuyên bố liêm chính học thuật

Tôi — **Nguyễn Thanh Cương** (MSSV: `202418857`, tài khoản Git: `cuonghoctoantin69`) — cam kết:
1. Khai báo **trung thực, đầy đủ** việc sử dụng công cụ AI trong phần việc cá nhân của mình theo đúng mục B.2 của học phần **MI4364**.
2. **Không** sử dụng AI để tạo số liệu, log kiểm thử hay trích dẫn giả; toàn bộ log kiểm thử ở Phần II được chạy thực tế từ mã nguồn của cá nhân.
3. Hiểu rõ, tự kiểm thử và rà soát mã nguồn (chống tràn, phát hiện ngoài miền, MD5 chuẩn) và **chịu hoàn toàn trách nhiệm** về tính đúng đắn, bản quyền và mọi nội dung đã nộp.

*Hà Nội, ngày 31 tháng 12 năm 2026*
**Sinh viên thực hiện**
*(Ký và ghi rõ họ tên)*
**Nguyễn Thanh Cương** (`202418857`)
