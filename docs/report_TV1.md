---
title: "Parallel Password Brute Force Simulator — Phần của TV1 (Chương 1–2)"
author: "Nguyễn Thanh Cương (Thành viên 1)"
lang: vi
---

# Chương 1. Giới thiệu

## 1.1. Bài toán

Project mô phỏng việc **bẻ khoá một mật khẩu** bằng phương pháp **brute force**
(vét cạn), theo đúng tình huống thực tế: ta **không biết mật khẩu rõ**, chỉ biết
**giá trị băm** của nó. Cụ thể, cho trước `target_hash = MD5(mật khẩu gốc)`, một
tập ký tự (charset) gồm $C$ ký tự và một độ dài cố định $L$. Không gian tìm kiếm
là *tất cả* các chuỗi độ dài $L$ ghép từ charset. Chương trình lần lượt sinh từng
ứng viên, tính $\text{MD5}$ của ứng viên và **so khớp với `target_hash`**; khi
trùng thì ứng viên đó chính là mật khẩu cần tìm.

Dùng hàm băm phản ánh đúng bài toán tấn công mật khẩu thực tế: hệ thống chỉ lưu
**hash** chứ không lưu mật khẩu rõ, nên kẻ tấn công cũng chỉ có hash và phải dò
ngược. Nhóm cài đặt bài toán theo hai cách — **tuần tự** (sequential) và **song
song** bằng OpenMP — rồi đo thời gian, số phép thử và đánh giá mức cải thiện hiệu
năng. Phần tuần tự do TV1 phụ trách, đóng vai trò **baseline** để TV2 đối chiếu
tính đúng đắn và TV3 dùng tính Speedup.

## 1.2. Động cơ

Brute force là ví dụ điển hình của bài toán **"song song dữ liệu"**: các ứng
viên độc lập nhau, mỗi ứng viên được kiểm tra bằng cùng một thao tác (băm rồi so
khớp). Nhờ đó nó rất thích hợp để minh hoạ việc chia một vòng lặp lớn cho nhiều
thread, quan sát race condition và đo đạc Speedup — đúng trọng tâm môn Tính toán
song song. Về mặt baseline tuần tự, bài toán còn cho thấy rõ chi phí tăng theo
cấp số nhân khi độ dài mật khẩu tăng, làm nổi bật lý do cần song song hoá.

## 1.3. Mục tiêu

- Biểu diễn không gian tìm kiếm hữu hạn bằng **chỉ số nguyên**.
- Dùng **một hàm băm MD5 chung** (`password_hash`) cho mọi module; brute-force
  chỉ thao tác trên hash, không đụng tới mật khẩu rõ.
- Cài đặt và kiểm chứng một thuật toán **tuần tự đúng đắn** làm chuẩn so sánh.
- Bảo đảm baseline chạy ở chế độ **exhaustive** (vét cạn đủ $N$ ứng viên) để
  mọi thuật toán và mọi cách lập lịch đều có `attempts = N`, phục vụ so sánh
  hiệu năng công bằng.
- Cung cấp giao diện ổn định (`generator`, `sequential`, `hash`) để TV2/TV3
  tích hợp.

## 1.4. Phạm vi và giới hạn

Project **chỉ** sinh chuỗi ứng viên từ charset và độ dài cố định, chạy brute
force tuần tự/song song trên **dữ liệu giả lập do nhóm tự tạo** (mật khẩu gốc và
`target_hash` do nhóm tự sinh), và đo hiệu năng cục bộ. Project **không** tấn
công tài khoản, website hay hệ thống thật, không thu thập hoặc dùng mật khẩu của
người khác, không làm dictionary attack, GPU hay distributed cracking. Mọi thử
nghiệm chạy cục bộ, không kết nối tới dịch vụ đăng nhập nào.

# Chương 2. Cơ sở lý thuyết (phần tuần tự)

## 2.1. Mô hình không gian tìm kiếm

Với charset có $C$ ký tự và độ dài $L$, số ứng viên là

$$ N = C^{L}. $$

Mỗi ứng viên được gán một **chỉ số nguyên** $i \in [0,\, N-1]$. Việc đánh số này
cho phép chia công việc chỉ bằng cách chia miền chỉ số — nền tảng để TV2 song
song hoá về sau. Quy ước thứ tự: **ký tự cuối chuỗi thay đổi nhanh nhất** (giống
số đếm cơ số $C$); mọi module phải dùng chung quy ước này.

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

**Điểm thiết kế đáng chú ý:** có thể phát hiện `index` vượt miền *mà không cần
tính* $C^L$ (vốn dễ tràn `uint64_t`). Sau khi rút đủ $L$ chữ số, nếu phần còn
lại khác $0$ thì chắc chắn $index \ge C^L$. Cách này vừa tránh tràn, vừa nhận
diện biên chính xác.

## 2.3. Tính kích thước không gian và chống tràn

Hàm `calculate_search_space` tính $C^{L}$ nhưng phải **kiểm tra tràn `uint64_t`
trước mỗi phép nhân**: trước khi nhân `total *= C`, nếu
$total > \dfrac{\text{UINT64\_MAX}}{C}$ thì phép nhân sẽ tràn, hàm trả về lỗi.
Nhờ đó chương trình không âm thầm chạy với $N$ sai. Ví dụ $62^{10}$ còn vừa
`uint64_t`, nhưng $62^{11}$ tràn và bị phát hiện.

## 2.4. Hàm băm MD5 và điều kiện khớp

Vì bài toán xuất phát từ một **giá trị băm** chứ không phải mật khẩu rõ, nhóm
dùng **MD5** (RFC 1321, digest 16 byte) làm hàm băm chung `password_hash` cho
cả module tuần tự lẫn song song. Nếu hai module dùng hàm băm khác nhau thì hash
của ứng viên sẽ không bao giờ khớp `target_hash`, nên quy ước **một hàm băm
duy nhất** là bắt buộc.

Điều kiện "tìm thấy" của một ứng viên là

$$ \text{MD5}(candidate) = target\_hash. $$

So khớp thực hiện trên **16 byte digest** (bằng `memcmp`), **không** so sánh
chuỗi mật khẩu rõ. Có thể thay MD5 bằng SHA-256 chỉ bằng cách đổi **một nơi
duy nhất** là thân hàm `password_hash` (và độ dài digest tương ứng).

## 2.5. Giả mã Sequential Brute Force

Baseline **exhaustive**: duyệt hết không gian kể cả khi đã gặp kết quả (để
`attempts = N` cho so sánh công bằng), chỉ ghi lại chỉ số khớp đầu tiên.

```
run_sequential(config):
    validate(config)                 # charset hợp lệ, độ dài L, tràn N
    total = C ^ L
    attempts = 0
    found = 0; found_index = UINT64_MAX
    t0 = now()
    for index = 0 .. total-1:
        candidate = generate_password(index)
        attempts += 1
        if MD5(candidate) == target_hash and not found:
            found = 1
            found_index = index       # tiếp tục duyệt hết (exhaustive)
    elapsed = now() - t0
    return { attempts, found, found_index, elapsed }
```

Lưu ý: ở mô hình băm, cấu hình **không còn chứa mật khẩu rõ** (chỉ có
`target_hash`), nên bước `validate` không kiểm tra "độ dài target" nữa — chỉ
kiểm charset (rỗng/trùng ký tự), con trỏ NULL, `password_length` hợp lệ và
chống tràn $N$.

## 2.6. Phân tích độ phức tạp

- **Số ứng viên:** tối đa $N = C^{L}$ (chế độ exhaustive luôn đúng bằng $N$).
- **Thời gian:** mỗi ứng viên cần sinh chuỗi $O(L)$, tính $\text{MD5}$ $O(L)$
  (MD5 xử lý theo khối, tỉ lệ độ dài chuỗi) và so khớp digest $O(1)$ (16 byte
  cố định), nên tổng quát là
  $$ T = O\!\left(L \cdot C^{L}\right). $$
  Việc băm làm **hằng số** chi phí mỗi ứng viên lớn hơn so với so chuỗi, nhưng
  **không đổi bậc**. Thời gian vẫn tăng theo **cấp số nhân** với $L$ — đây chính
  là lý do cần song song hoá, dù song song chỉ giảm được theo hằng số (số
  thread), không đổi được bản chất mũ.
- **Bộ nhớ phụ trợ:** một vùng đệm chuỗi ứng viên kích thước $L+1$ và một digest
  16 byte, tức $O(L)$. Không cấp phát theo $N$.

## 2.7. Kiểm thử và xác nhận tính đúng đắn

Hai bộ test độc lập (`test_generator.c`, `test_sequential.c`) được viết theo
kiểu tự kiểm, in `PASS/FAIL` và trả mã thoát. Kết quả: **Generator 24/24,
Sequential 14/14**.

**Generator** — các ca kiểm thử chính:

| Ca kiểm thử | Mong đợi |
|---|---|
| $10^3,\ 2^{10},\ 1^5,\ 62^{10}$ | tính đúng $N$ |
| $62^{11}$, tham số $\le 0$, `total` NULL | phát hiện tràn / lỗi → trả $0$ |
| `index` 0, 7, 42, 999 với `"0123456789"`, $L=3$ | `"000","007","042","999"` |
| `index` 1000 (tức $10^3$), `index` 2 với `"ab"` ($L=1$) | ngoài miền → trả $0$ |
| duyệt đủ `"abc"` với $L=2$ (9 chuỗi) | ánh xạ đúng toàn bộ, thứ tự cơ số |
| charset một ký tự `"x"`, $L=4$ | chỉ `index 0 → "xxxx"` hợp lệ |

**Sequential** — các ca kiểm thử chính (target là **MD5 của mật khẩu gốc**):

| Ca kiểm thử | Mong đợi |
|---|---|
| `MD5("000")` (đầu) | `found=1, found_index=0, attempts=1000` |
| `MD5("042")` (giữa) | `found=1, found_index=42, attempts=1000` |
| `MD5("999")` (cuối) | `found=1, found_index=999, attempts=1000` |
| `MD5("00a")` (mật khẩu ngoài charset) | `found=0, found_index=UINT64_MAX, attempts=1000` |
| `"ab"`, $L=4$, `MD5("bbbb")` | `found_index=15, attempts=16` |
| charset trùng / rỗng / `password_length=0` / config NULL | `attempts=0` (báo lỗi) |

**Hàm băm** còn được kiểm riêng: tất định (cùng đầu vào → cùng hash), nhạy đầu
vào, và khớp vector chuẩn RFC 1321: `MD5("abc") = 900150983cd24fb0d6963f7d28e17f72`,
`MD5("") = d41d8cd98f00b204e9800998ecf8427e`.

**Nhận xét quan trọng (bất biến của baseline):** vì không gian là *đầy đủ* (mọi
chuỗi độ dài $L$ trên charset đều được sinh ra), nếu mật khẩu gốc **nằm trong**
charset thì chắc chắn có đúng một ứng viên băm ra `target_hash` và được tìm
thấy. Trường hợp `found = 0` với `attempts = N` chỉ xảy ra khi mật khẩu gốc chứa
ký tự **ngoài charset** (nằm ngoài không gian); còn cấu hình sai bị tách riêng
bằng quy ước `attempts = 0`. (Về lý thuyết MD5 có thể đụng độ, nhưng với không
gian nhỏ dùng để kiểm thử, xác suất này không đáng kể.) Trong chế độ exhaustive,
thời gian và `attempts` **không** phụ thuộc vị trí kết quả — đúng yêu cầu để TV3
tính Speedup công bằng.
