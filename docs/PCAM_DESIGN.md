# Thiết kế Song song theo Quy trình PCAM — Parallel Password Brute Force Simulator (A2)

**Học phần:** Tính toán song song (`MI4364`) — **Mã lớp:** `174399` — Khoa Toán - Tin, Đại học Bách khoa Hà Nội  
**Công nghệ:** C11, OpenMP 5.1/5.2, hàm băm MD5 (RFC 1321 tự cài đặt)

---

## 1. Phát biểu bài toán

Cho trước giá trị băm mục tiêu `target_hash = MD5(mật khẩu gốc)` dài **16 byte** (128 bit), tập ký tự `charset` gồm `C` ký tự phân biệt và độ dài mật khẩu cố định `L` (`1 <= L <= 64`). Không gian tìm kiếm gồm đúng `N = C^L` ứng viên, được đánh số duy nhất bởi chỉ số nguyên không dấu 64-bit `i ∈ [0, N - 1]` theo thứ tự cơ số `C` (ký tự cuối thay đổi nhanh nhất).

Mục tiêu của chế độ **exhaustive baseline**: duyệt toàn bộ `i = 0 .. N - 1`, sinh chuỗi `candidate(i)`, tính `MD5(candidate(i))`, so khớp 16 byte với `target_hash` (`memcmp`), đếm đủ `attempts = N` và ghi nhận chỉ số nhỏ nhất khớp (`found_index`). Việc luôn duyệt hết `N` ứng viên đảm bảo so sánh công bằng tốc độ giữa bản tuần tự, song song `static` và song song `dynamic`.

---

## 2. Thiết kế bốn bước theo quy trình PCAM (Ian Foster)

### 2.1. Partitioning (Phân hoạch)
- Phân rã **theo miền dữ liệu (Domain Decomposition)** thành `N = C^L` tác vụ hạt mịn độc lập `t_i`, mỗi tác vụ ứng với một chỉ số `i ∈ [0, N - 1]`.
- Mỗi tác vụ `t_i` thực hiện ba bước khép kín:
  1. Ánh xạ cơ số `C`: `generate_password(i, charset, L, candidate)` — độ phức tạp `O(L)`.
  2. Băm mật khẩu: `password_hash(candidate, digest)` (MD5, 1 khối 64 byte vì `L < 56` ở thực nghiệm) — độ phức tạp `O(L)`.
  3. So khớp 16 byte: `memcmp(digest, target_hash, 16) == 0` — độ phức tạp `O(1)`.
- **Tính đồng đều:** Mọi ứng viên có cùng độ dài `L` nên chi phí tính toán mỗi tác vụ gần như đồng nhất tuyệt đối.

### 2.2. Communication (Truyền thông / Giao tiếp)
- **Đọc dữ liệu cấu hình:** `charset`, `target_hash`, `password_length`, `total` chỉ đọc (`shared read-only`), không phát sinh giao tiếp ghi hay xung đột cache line.
- **Giữa các tác vụ:** Không tồn tại phụ thuộc dữ liệu giữa hai ứng viên `i != j`.
- **Tổng hợp kết quả:** Thuộc mẫu **truyền thông tập thể — rút gọn (Collective Reduction)**:
  - `reduction(+:attempts)`: mỗi luồng cộng dồn vào bản sao cục bộ rồi cộng gộp ở cuối vùng song song, triệt tiêu lỗi *lost update*.
  - `reduction(min:found_index)`: khởi tạo `UINT64_MAX`, tự chọn chỉ số nhỏ nhất khớp mà không cần `critical`/`atomic`.

### 2.3. Agglomeration (Tích tụ)
- Gom các chỉ số liên tiếp thành các khối (*chunk*) thay vì điều phối từng chỉ số lẻ nhằm giảm chi phí đồng bộ hàng đợi công việc.
- Hai chiến lược được hiện thực bằng `omp_set_schedule()` + `schedule(runtime)`:
  - `static`: chia trước `N` ứng viên thành `P` đoạn liên tiếp bằng nhau (`~N/P` ứng viên/luồng) — chi phí điều phối tối thiểu.
  - `dynamic(chunk_size)`: khảo sát `chunk_size ∈ {1, 16, 64, 256}` để định lượng trực tiếp chi phí đồng bộ hàng đợi công việc.
- Bộ đệm cục bộ `candidate[MAX_PASSWORD_LENGTH + 1]` và `digest[MD5_DIGEST_LEN]` được khai báo **bên trong thân vòng lặp** để nằm trên stack/thanh ghi riêng của từng luồng, tránh hoàn toàn *false sharing*.

### 2.4. Mapping (Ánh xạ)
- Ánh xạ các nhóm tác vụ lên `P` luồng OpenMP thông qua `num_threads(config->num_threads)`.
- Thực nghiệm đối chứng trên **02 kiến trúc CPU lai (Hybrid x86-64)** khác nhau:
  - **Máy 1 (Laptop 1):** Intel Core i5-12450HX (4 P-cores + 4 E-cores = 8 lõi vật lý, 12 luồng logic), Clang 23.1.4 / LLVM `libomp` 5.1, `P ∈ {1, 2, 4, 6, 8, 12}`.
  - **Máy 2 (Laptop 2):** Intel Core Ultra 7 155H (6 P-cores + 8 E-cores + 2 LP E-cores = 16 lõi vật lý, 22 luồng logic), GCC 16.2.0 / GNU `libgomp` 5.2, `P ∈ {1, 2, 4, 8, 16, 22}`.

---

## 3. Phân loại dữ liệu & Phòng chống Race Condition

| Biến / Vùng nhớ | Phạm vi OpenMP | Mục đích & Lý do an toàn luồng |
| :--- | :--- | :--- |
| `charset`, `config->target_hash`, `password_length`, `total` | `shared` (chỉ đọc) | Không luồng nào ghi thay đổi trong vùng song song |
| `index` | `private` (ngầm định) | Biến điều khiển vòng lặp OpenMP `parallel for` |
| `candidate[65]`, `digest[16]` | `private` (cục bộ vòng lặp) | Cấp phát trên stack riêng của từng luồng |
| `attempts` | `reduction(+)` | Tránh *lost update* do nhiều luồng cùng tăng |
| `found_index` | `reduction(min)` | Lấy chỉ số khớp nhỏ nhất tất định, không cần `critical` |

---

## 4. Kết luận thực nghiệm về Static vs. Dynamic

Dữ liệu đo thực tế tại `N = 10^8, P = 4` (5 lần đo/cấu hình, xem `results/summary_metrics.csv` và `results/laptop2/summary_metrics.csv`):

| Chiến lược | Máy 1 (LLVM `libomp`) | Máy 2 (GNU `libgomp`) | Nhận xét |
| :--- | ---: | ---: | :--- |
| `static` | `4.681 s` | `5.204 s` | Ổn định, overhead rất thấp |
| `dynamic (chunk=1)` | `5.835 s` (+24.7%) | **`23.935 s` (+359.9%)** | Overhead hàng đợi `10^8` lần cực lớn, đặc biệt nghiêm trọng trên GNU `libgomp` |
| `dynamic (chunk=16)` | `4.627 s` | `6.036 s` | Giảm mạnh chi phí điều phối |
| `dynamic (chunk=64)` | `4.562 s` | `5.012 s` | Ngang hoặc nhanh nhẹ hơn `static` |
| `dynamic (chunk=256)` | **`4.496 s`** | **`5.003 s`** | Cân bằng tải P-core/E-core nhẹ với chi phí điều phối không đáng kể |

Với bài toán brute-force vét cạn độ dài cố định `L`, **`static` là lựa chọn mặc định tối ưu về độ đơn giản và hiệu năng**; nếu cần cân bằng tải trên CPU hybrid, chỉ nên dùng `dynamic` khi `chunk_size >= 64..256`.
