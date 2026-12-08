# Thiết kế Song song theo Quy trình PCAM: Bài toán Tích vô hướng 2 Vector

## 1. Phát biểu Bài toán & Phân tích Đặc trưng Tính toán

Cho hai vector thực $\mathbf{a} = (a_0, a_1, \dots, a_{N-1})$ và $\mathbf{b} = (b_0, b_1, \dots, b_{N-1})$ với $\mathbf{a}, \mathbf{b} \in \mathbb{R}^N$. Cần tính tích vô hướng (dot product / inner product):

$$s = \mathbf{a} \cdot \mathbf{b} = \sum_{i=0}^{N-1} a_i \cdot b_i$$

### Đặc trưng khối lượng tính toán và bộ nhớ (kiểu `double` 64-bit IEEE-754)
- **Số phép toán dấu phẩy động**: $N$ phép nhân + $(N - 1) \approx N$ phép cộng $\Rightarrow W = 2N$ FLOPs.
- **Lưu lượng đọc bộ nhớ tối thiểu**: Đọc $N$ phần tử của $\mathbf{a}$ và $N$ phần tử của $\mathbf{b}$ $\Rightarrow Q = 2N \times 8 = 16N$ Bytes.
- **Cường độ số học (Arithmetic Intensity)**:
  $$I = \frac{W}{Q} = \frac{2N}{16N} = 0.125 \text{ FLOP/Byte}$$

Theo **Mô hình Roofline**, với cường độ số học thấp ($0.125 \text{ FLOP/Byte}$):
- Khi $16N$ nhỏ hơn dung lượng L2/L3 Cache (ví dụ L3 = 24 MiB trên Intel Core Ultra 7 155H, tức $N \lesssim 1.5 \times 10^6$), băng thông cache rất lớn nên tốc độ tăng gần tuyến tính theo số nhân tính toán ( sau khi bù đắp chi phí tạo/đồng bộ luồng OpenMP).
- Khi $16N$ vượt xa L3 Cache ($N = 10^7, 10^8$), dữ liệu phải nạp từ DRAM nên hiệu năng toàn hệ thống sẽ tiệm cận **ngưỡng bão hòa băng thông bộ nhớ chính (Memory-Bandwidth Bound)**.

---

## 2. Thiết kế Chi tiết Bốn Giai đoạn PCAM (Ian Foster)

### Giai đoạn 1: Phân chia / Phân hoạch (Partitioning)
- **Chiến lược lựa chọn**: **Phân rã theo miền dữ liệu (Domain Decomposition)** thay vì phân rã theo chức năng (Functional Decomposition), do thao tác tính toán đồng nhất trên mọi chỉ số $i \in [0, N-1]$ và kích thước dữ liệu $N$ rất lớn.
- **Xác định tác vụ mịn (Fine-grained tasks)**:
  - Chia miền chỉ số $\{0, 1, \dots, N-1\}$ thành $N$ tác vụ cơ sở $t_i$.
  - Tác vụ $t_i$ đọc cặp $(a_i, b_i)$, tính tích riêng $p_i = a_i \cdot b_i$ và đóng góp $p_i$ vào tổng kết quả $s$.
- **Kiểm tra điều kiện phân hoạch của Ian Foster**:
  1. Số lượng tác vụ mịn $N$ ($10^5 \div 10^8$) lớn hơn nhiều bậc độ lớn so với số luồng xử lý $P$ ($1 \div 22$).
  2. Tránh tính toán dư thừa và lưu trữ dư thừa.
  3. Các tác vụ cơ sở có khối lượng công việc hoàn toàn bằng nhau (1 nhân + 1 cộng).
- **Phân tích sự phụ thuộc dữ liệu (Data Dependence)**:
  - Phép nhân $p_i = a_i \cdot b_i$ không có phụ thuộc vòng lặp (*no loop-carried dependence*).
  - Phép tích lũy `s += p_i` tạo phụ thuộc dữ liệu trên biến tổng `s`. Tuy nhiên do phép cộng có tính kết hợp toán học, có thể tách thành các tổng riêng độc lập trên từng tập con chỉ số rồi tổng hợp cuối cùng (*associative reduction*).
  - *Lưu ý số học dấu phẩy động*: Trong chuẩn IEEE-754, $(x + y) + z \neq x + (y + z)$ do làm tròn ở bit cuối (ULP). Thiết kế bổ sung phiên bản tuần tự **Kahan Compensated Summation** làm chuẩn đối chiếu để định lượng sai số tương đối $|\hat{s} - s_{\text{ref}}| / |s_{\text{ref}}|$.

### Giai đoạn 2: Truyền thông / Giao tiếp (Communication)
Trên mô hình **Bộ nhớ chia sẻ (Shared Memory - OpenMP)**:
- **Truyền thông đọc dữ liệu**: Các mảng `a[]`, `b[]` là chỉ-đọc (`const double*`), không phát sinh xung đột ghi hay vô hiệu hóa cache line (*cache invalidation*) giữa các luồng.
- **Truyền thông tổng hợp kết quả**: Thuộc mẫu **Truyền thông tập thể - Rút gọn (Collective Communication - Reduction)** để gom các giá trị tích riêng về một biến vô hướng `s`.
- **Phân tích 3 mô hình giao tiếp/đồng bộ trên bộ nhớ chia sẻ**:
  1. **Đồng bộ mịn từng phần tử (`omp_atomic`)**: Mỗi tác vụ $t_i$ cập nhật trực tiếp biến chia sẻ `s` bằng chỉ thị `#pragma omp atomic`. Gây ra $N$ giao dịch khóa bus/cache-line bouncing $\Rightarrow$ tuần tự hóa truy cập bộ nhớ, tốc độ chậm hơn cả bản tuần tự.
  2. **Mảng chia sẻ theo luồng (`partial[tid]`)**: Mỗi luồng $tid \in [0, P-1]$ ghi liên tục vào `partial[tid]`. Dù không có *data race* về mặt logic (mỗi luồng một ô nhớ riêng), nhưng do `sizeof(double) = 8` bytes trong khi kích thước **Cache Line = 64 bytes**, 8 luồng liên tiếp sẽ cùng ghi vào một cache line duy nhất $\Rightarrow$ gây **False Sharing** (giao thức MESI liên tục vô hiệu hóa cache L1/L2 của các nhân khác).
  3. **Biến cục bộ riêng & Cây rút gọn (`reduction(+:sum)` hoặc `alignas(64)` Padding)**: Mỗi luồng tích lũy trên thanh ghi riêng `local_sum` trong suốt vòng lặp và chỉ thực hiện giao tiếp tập thể **1 lần duy nhất** ở cuối vùng song song với chi phí $O(P)$ hoặc $O(\log_2 P)$.

### Giai đoạn 3: Tích tụ (Agglomeration)
- **Gom cụm tác vụ**: Gộp $N$ tác vụ mịn thành $P$ tác vụ hạt thô (hoặc các lô `chunk` liên tiếp kích thước $C \gg 1$), trong đó mỗi tác vụ hạt thô xử lý một đoạn chỉ số liên tục $[L_k, R_k)$:
  $$s_k = \sum_{i = L_k}^{R_k - 1} a_i \cdot b_i, \qquad s = \sum_{k=0}^{P-1} s_k$$
- **Đánh giá hiệu quả Tích tụ**:
  - **Giảm tỷ lệ Giao tiếp / Tính toán**: Số thao tác đồng bộ giảm từ $N$ xuống $P$ (giảm $10^4 \div 10^7$ lần).
  - **Tối ưu tính địa phương không gian (Spatial Locality)**: Truy cập tuần tự vùng nhớ liền kề giúp mỗi lần nạp cache line 64 bytes phục vụ trọn vẹn 8 phần tử `double`, đồng thời kích hoạt bộ nạp trước phần cứng (*Hardware Stream Prefetcher*).
  - **Tích tụ mức SIMD (Data-level Parallelism)**: Bên trong mỗi khối liên tiếp của một luồng, gộp nhóm 4 phần tử `double` (256-bit AVX2/FMA) bằng `#pragma omp simd reduction(+:sum) aligned(a,b:64)`, giúp tăng thông lượng tính toán trong L1/L2/L3 cache.

### Giai đoạn 4: Ánh xạ (Mapping) & Cân bằng tải (Load Balancing)
- **Đặc thù phần cứng đích**: Bộ xử lý **Intel Core Ultra 7 155H** có kiến trúc đa nhân **không đồng nhất (Heterogeneous / Hybrid Architecture)** gồm:
  - 6 nhân hiệu năng cao (**P-cores**, hỗ trợ Hyper-Threading $\rightarrow$ 12 luồng logic).
  - 8 nhân tiết kiệm năng lượng (**E-cores** $\rightarrow$ 8 luồng logic).
  - 2 nhân tiết kiệm năng lượng công suất cực thấp (**LP E-cores** $\rightarrow$ 2 luồng logic).
  - Tổng cộng: **16 nhân vật lý, 22 luồng logic**.
- **Chiến lược Ánh xạ được khảo sát**:
  1. **Static Mapping (`schedule(static)`)**: Chia trước miền $[0, N)$ thành $P$ đoạn bằng nhau ($\approx N/P$ phần tử/luồng).
     - *Ưu điểm*: Chi phí điều phối runtime thấp nhất; bảo toàn tốt nhất tính địa phương cache qua nhiều lần lặp.
     - *Nhược điểm tiềm năng*: Khi $P$ vượt quá số P-cores (ví dụ $P = 16, 22$), các luồng ánh xạ vào E-core / LP E-core có xung nhịp thấp hơn sẽ hoàn thành đoạn $N/P$ chậm hơn P-core, gây thời gian chờ tại rào chắn cuối vòng lặp (*barrier wait*).
  2. **Dynamic Mapping (`schedule(dynamic, 65536)`)**: Chia miền dữ liệu thành các lô 65,536 phần tử (~1 MiB dữ liệu cho cặp `a, b`), luồng nào tính xong trước sẽ lấy lô tiếp theo.
     - *Ưu điểm*: Tự động cân bằng tải theo tốc độ thực tế của P-core và E-core.
     - *Nhược điểm*: Phát sinh chi phí đồng bộ lấy chỉ số lô và giảm nhẹ khả năng tái sử dụng cache giữa các lần gọi.
  3. **Guided Mapping (`schedule(guided, 4096)`)**: Bắt đầu bằng kích thước lô lớn ($\propto \text{phần còn lại} / P$) để giảm chi phí điều phối, sau đó thu nhỏ dần về cuối để cân bằng thời điểm kết thúc của các luồng (cân bằng giữa Static và Dynamic).
