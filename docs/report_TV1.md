---
title: "Parallel Password Brute Force Simulator — Phần của TV1 (Chương 1–2)"
author: "Nguyễn Hồng Nhung (Thành viên 1)"
lang: vi
---

# Chương 1. Giới thiệu

## 1.1. Bài toán

Project mô phỏng việc tìm một **mật khẩu mục tiêu** (target) trong một
không gian chuỗi hữu hạn bằng phương pháp **brute force** (vét cạn). Cho một
tập ký tự (charset) gồm $C$ ký tự và một độ dài cố định $L$, không gian tìm
kiếm là *tất cả* các chuỗi độ dài $L$ ghép từ charset. Chương trình lần lượt
sinh từng ứng viên và so sánh với target cho tới khi xác định được kết quả.

Nhóm cài đặt bài toán theo hai cách — **tuần tự** (sequential) và **song
song** bằng OpenMP — rồi đo thời gian, số phép thử và đánh giá mức cải thiện
hiệu năng. Phần tuần tự do TV1 phụ trách, đóng vai trò **baseline** để TV2
đối chiếu tính đúng đắn và TV3 dùng tính Speedup.

## 1.2. Động cơ

Brute force là ví dụ điển hình của bài toán **"song song dữ liệu"**: các ứng
viên độc lập nhau, mỗi ứng viên được kiểm tra bằng cùng một thao tác. Nhờ đó
nó rất thích hợp để minh hoạ việc chia một vòng lặp lớn cho nhiều thread,
quan sát race condition và đo đạc Speedup — đúng trọng tâm môn Tính toán song
song. Về mặt baseline tuần tự, bài toán còn cho thấy rõ chi phí tăng theo cấp
số nhân khi độ dài mật khẩu tăng, làm nổi bật lý do cần song song hoá.

## 1.3. Mục tiêu

- Biểu diễn không gian tìm kiếm hữu hạn bằng **chỉ số nguyên**.
- Cài đặt và kiểm chứng một thuật toán **tuần tự đúng đắn** làm chuẩn so sánh.
- Bảo đảm baseline chạy ở chế độ **exhaustive** (vét cạn đủ $N$ ứng viên) để
  mọi thuật toán và mọi cách lập lịch đều có `attempts = N`, phục vụ so sánh
  hiệu năng công bằng.
- Cung cấp giao diện ổn định (`generator`, `sequential`) để TV2/TV3 tích hợp.

## 1.4. Phạm vi và giới hạn

Project **chỉ** sinh chuỗi ứng viên từ charset và độ dài cố định, chạy
brute force tuần tự/song song trên **dữ liệu giả lập do nhóm tự tạo**, và đo
hiệu năng cục bộ. Project **không** tấn công tài khoản, website hay hệ thống
thật, không thu thập hoặc dùng mật khẩu của người khác, không làm dictionary
attack, GPU hay distributed cracking. Mọi thử nghiệm chạy cục bộ, không kết
nối tới dịch vụ đăng nhập nào.

# Chương 2. Cơ sở lý thuyết (phần tuần tự)

## 2.1. Mô hình không gian tìm kiếm

Với charset có $C$ ký tự và độ dài $L$, số ứng viên là

$$ N = C^{L}. $$

Mỗi ứng viên được gán một **chỉ số nguyên** $i \in [0,\, N-1]$. Việc đánh số
này cho phép chia công việc chỉ bằng cách chia miền chỉ số — nền tảng để TV2
song song hoá về sau. Quy ước thứ tự: **ký tự cuối chuỗi thay đổi nhanh
nhất** (giống số đếm cơ số $C$); mọi module phải dùng chung quy ước này.

Ví dụ charset `"0123456789"` ($C=10$), $L=3$ thì $N=1000$; chỉ số $0$ ứng với
`"000"`, $7 \to$ `"007"`, $42 \to$ `"042"`, $999 \to$ `"999"`.

## 2.2. Ánh xạ chỉ số nguyên thành chuỗi ứng viên

Đây là hàm `generate_password`. Xem $i$ như một số viết ở **cơ số $C$**: lấy
phần dư $i \bmod C$ để chọn ký tự ở vị trí *cuối*, rồi chia $i$ cho $C$ và lùi
dần về đầu, điền đủ $L$ vị trí (kể cả các "chữ số 0" ở đầu).

```
generate_password(index, charset, L):
    C = strlen(charset)
    out[L] = '\0'
    for pos = L-1 downto 0:
        out[pos] = charset[index % C]
        index = index / C
    if index != 0:            # đã rút đủ L chữ số mà vẫn còn dư
        return 0              # => index >= C^L: nằm NGOÀI không gian
    return 1
```

**Điểm thiết kế đáng chú ý:** có thể phát hiện `index` vượt miền *mà không
cần tính* $C^L$ (vốn dễ tràn `uint64_t`). Sau khi rút đủ $L$ chữ số, nếu phần
còn lại khác $0$ thì chắc chắn $index \ge C^L$. Cách này vừa tránh tràn, vừa
nhận diện biên chính xác.

## 2.3. Tính kích thước không gian và chống tràn

Hàm `calculate_search_space` tính $C^{L}$ nhưng phải **kiểm tra tràn
`uint64_t` trước mỗi phép nhân**: trước khi nhân `total *= C`, nếu
$total > \dfrac{\text{UINT64\_MAX}}{C}$ thì phép nhân sẽ tràn, hàm trả về lỗi.
Nhờ đó chương trình không âm thầm chạy với $N$ sai. Ví dụ $62^{10}$ còn vừa
`uint64_t`, nhưng $62^{11}$ tràn và bị phát hiện.

## 2.4. Giả mã Sequential Brute Force

Baseline **exhaustive**: duyệt hết không gian kể cả khi đã gặp target (để
`attempts = N` cho so sánh công bằng), chỉ ghi lại chỉ số khớp đầu tiên.

```
run_sequential(config):
    validate(config)                 # charset, target, độ dài, tràn N
    total = C ^ L
    attempts = 0
    found = 0; found_index = UINT64_MAX
    t0 = now()
    for index = 0 .. total-1:
        candidate = generate_password(index)
        attempts += 1
        if candidate == target and not found:
            found = 1
            found_index = index       # tiếp tục duyệt hết (exhaustive)
    elapsed = now() - t0
    return { attempts, found, found_index, elapsed }
```

## 2.5. Phân tích độ phức tạp

- **Số ứng viên:** tối đa $N = C^{L}$ (chế độ exhaustive luôn đúng bằng $N$).
- **Thời gian:** mỗi ứng viên cần sinh chuỗi $O(L)$ và so sánh chuỗi $O(L)$,
  nên tổng quát là
  $$ T = O\!\left(L \cdot C^{L}\right). $$
  Thời gian tăng theo **cấp số nhân** với $L$ — đây chính là lý do cần song
  song hoá, dù song song chỉ giảm được theo hằng số (số thread), không đổi
  được bản chất mũ.
- **Bộ nhớ phụ trợ:** chỉ cần một vùng đệm chuỗi ứng viên kích thước
  $L+1$, tức $O(L)$. Không cấp phát theo $N$.

## 2.6. Kiểm thử và xác nhận tính đúng đắn

Hai bộ test độc lập (`test_generator.c`, `test_sequential.c`) được viết theo
kiểu tự kiểm, in `PASS/FAIL` và trả mã thoát. Kết quả: **Generator 24/24,
Sequential 10/10**.

**Generator** — các ca kiểm thử chính:

| Ca kiểm thử | Mong đợi |
|---|---|
| $10^3,\ 2^{10},\ 1^5,\ 62^{10}$ | tính đúng $N$ |
| $62^{11}$, tham số $\le 0$, `total` NULL | phát hiện tràn / lỗi → trả $0$ |
| `index` 0, 7, 42, 999 với `"0123456789"`, $L=3$ | `"000","007","042","999"` |
| `index` 1000 (tức $10^3$), `index` 2 với `"ab"` ($L=1$) | ngoài miền → trả $0$ |
| duyệt đủ `"abc"` với $L=2$ (9 chuỗi) | ánh xạ đúng toàn bộ, thứ tự cơ số |
| charset một ký tự `"x"`, $L=4$ | chỉ `index 0 → "xxxx"` hợp lệ |

**Sequential** — các ca kiểm thử chính:

| Ca kiểm thử | Mong đợi |
|---|---|
| target `"000"` (đầu) | `found=1, found_index=0, attempts=1000` |
| target `"042"` (giữa) | `found=1, found_index=42, attempts=1000` |
| target `"999"` (cuối) | `found=1, found_index=999, attempts=1000` |
| target `"00a"` (ngoài charset) | `found=0, found_index=UINT64_MAX, attempts=1000` |
| `"ab"`, $L=4$, target `"bbbb"` | `found_index=15, attempts=16` |
| target sai độ dài / charset trùng / rỗng / config NULL | `attempts=0` (báo lỗi) |

**Nhận xét quan trọng (bất biến của baseline):** vì không gian là *đầy đủ*
(mọi chuỗi độ dài $L$ trên charset đều được sinh ra), một target **hợp lệ**
luôn được tìm thấy. Trường hợp `found = 0` với `attempts = N` chỉ xảy ra khi
target đúng độ dài nhưng chứa ký tự ngoài charset (nằm ngoài không gian);
còn cấu hình sai bị tách riêng bằng quy ước `attempts = 0`. Trong chế độ
exhaustive, thời gian và `attempts` **không** phụ thuộc vị trí target — đúng
yêu cầu để TV3 tính Speedup công bằng.
