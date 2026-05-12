# Phân tích Chi tiết: Tích hợp Giám sát Mạng (Network Monitoring)

Việc bổ sung tính năng giám sát mạng vào **System Monitor Dashboard** là một bước nâng cấp quan trọng, giúp người dùng kiểm soát được băng thông internet và phát hiện các bất thường về mạng. Dưới đây là phân tích chi tiết về mặt kỹ thuật và thiết kế.

## 1. Cơ sở Kỹ thuật (Technical Foundation)

Thư viện `psutil` (đã được cài đặt trong dự án) cung cấp các hàm mạnh mẽ để tương tác với phần cứng mạng của hệ điều hành.

### Các hàm cốt lõi:
- `psutil.net_io_counters()`: Trả về các thống kê I/O mạng trên toàn hệ thống dưới dạng một tuple có tên (named tuple).
  - `bytes_sent`: Tổng số byte đã gửi đi kể từ khi khởi động hệ thống.
  - `bytes_recv`: Tổng số byte đã nhận về kể từ khi khởi động hệ thống.
  - `packets_sent`, `packets_recv`: Số lượng gói tin đã gửi/nhận.
  - `errin`, `errout`: Số lượng lỗi khi nhận/gửi.
  - `dropin`, `dropout`: Số lượng gói tin bị rớt.

### Thuật toán tính Tốc độ Mạng (Network Speed):
Hệ điều hành không cung cấp sẵn "tốc độ mạng hiện tại". Thay vào đó, nó chỉ cung cấp "tổng số byte đã truyền". Do đó, ứng dụng phải tự tính toán tốc độ dựa trên đạo hàm theo thời gian:

1. **Bước 1 (Khởi tạo)**: Ghi nhận tổng số byte tại thời điểm $t_1$ ($Bytes_{t1}$).
2. **Bước 2 (Cập nhật)**: Sau một khoảng thời gian $\Delta t$ (ví dụ: 1 giây hoặc 2 giây theo chu kỳ cập nhật của UI), lấy tổng số byte mới tại thời điểm $t_2$ ($Bytes_{t2}$).
3. **Bước 3 (Tính toán)**: 
   $$ \text{Tốc độ} = \frac{Bytes_{t2} - Bytes_{t1}}{\Delta t} $$
4. **Bước 4 (Lặp lại)**: Gán $Bytes_{t1} = Bytes_{t2}$ và $t_1 = t_2$ cho chu kỳ tiếp theo.

## 2. Các Chỉ số Cần Hiển thị (Metrics to Display)

Để giao diện trực quan và hữu ích nhất, thẻ (Card) Giám sát Mạng nên bao gồm các thông tin sau:

| Chỉ số | Ý nghĩa | Đơn vị hiển thị lý tưởng |
| :--- | :--- | :--- |
| **Download Speed** | Tốc độ tải dữ liệu về máy hiện tại | KB/s hoặc MB/s |
| **Upload Speed** | Tốc độ đẩy dữ liệu lên mạng hiện tại | KB/s hoặc MB/s |
| **Total Downloaded** | Tổng dung lượng đã tải về từ lúc bật máy | MB hoặc GB |
| **Total Uploaded** | Tổng dung lượng đã tải lên từ lúc bật máy | MB hoặc GB |

## 3. Thách thức & Giải pháp (Challenges & Solutions)

### Thách thức 1: Xử lý Đơn vị (Unit Conversion)
- **Vấn đề**: Dữ liệu trả về từ `psutil` luôn ở dạng Byte. Nếu hiển thị số quá lớn (ví dụ: 15432109 Bytes) sẽ gây rối mắt.
- **Giải pháp**: Xây dựng một hàm tiện ích (utility function) để tự động chuyển đổi định dạng (format) sang KB, MB, hoặc GB tùy thuộc vào độ lớn của giá trị.

### Thách thức 2: Đồng bộ Thời gian (Time Synchronization)
- **Vấn đề**: Giao diện UI cập nhật mỗi 2 giây (`QTimer` đang set 2000ms). Nếu máy tính bị lag, khoảng thời gian thực tế giữa 2 lần gọi hàm có thể là 2.1s hoặc 2.5s, dẫn đến tính toán tốc độ bị sai lệch nếu mặc định chia cho 2.
- **Giải pháp**: Sử dụng `time.time()` để đo chính xác khoảng thời gian $\Delta t$ thực tế đã trôi qua giữa 2 lần cập nhật, đảm bảo tốc độ tính ra luôn chính xác tuyệt đối.

## 4. Kế hoạch Triển khai (Implementation Plan)

1. **Cập nhật `monitor_logic.py`**:
   - Thêm các biến instance `self.last_net_io` và `self.last_net_time` vào hàm `__init__`.
   - Viết hàm `get_network_info()` thực hiện logic tính toán tốc độ và cập nhật trạng thái.
   - Bổ sung dữ liệu mạng vào hàm `get_all_stats()`.

2. **Cập nhật `main.py`**:
   - Tạo một `MetricCard` mới cho Network.
   - Thêm các `QLabel` để hiển thị tốc độ Upload/Download với màu sắc nổi bật (ví dụ: Xanh lá cho Download, Cam cho Upload).
   - Cập nhật hàm `update_stats()` để lấy dữ liệu mạng và hiển thị lên UI.

---
*Bản phân tích này cung cấp nền tảng vững chắc để tiến hành viết mã. Bước tiếp theo, hệ thống sẽ tự động áp dụng các thay đổi này vào mã nguồn của bạn.*
