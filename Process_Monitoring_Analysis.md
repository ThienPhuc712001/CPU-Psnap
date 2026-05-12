# Phân tích Chi tiết: Tích hợp Giám sát Tiến trình (Process Monitoring)

Việc tích hợp tính năng giám sát tiến trình (Process Monitoring) sẽ biến **System Monitor Dashboard** thành một công cụ mạnh mẽ hơn, cho phép người dùng xác định và quản lý các ứng dụng hoặc dịch vụ đang tiêu thụ tài nguyên hệ thống. Dưới đây là phân tích chi tiết về các khía cạnh kỹ thuật và thiết kế.

## 1. Cơ sở Kỹ thuật (Technical Foundation)

Thư viện `psutil` tiếp tục là công cụ chính để thu thập thông tin về các tiến trình đang chạy trên hệ thống.

### Các hàm cốt lõi của `psutil` cho tiến trình:
- `psutil.process_iter()`: Trả về một trình lặp (iterator) tạo ra các đối tượng `Process` cho tất cả các tiến trình đang chạy trên hệ thống. Mỗi đối tượng `Process` cung cấp nhiều phương thức để lấy thông tin chi tiết.
- `Process.name()`: Tên của tiến trình (ví dụ: `chrome.exe`, `python.exe`).
- `Process.pid()`: ID của tiến trình.
- `Process.cpu_percent(interval=None)`: Mức sử dụng CPU của tiến trình dưới dạng phần trăm. Khi `interval=None`, nó sẽ tính toán mức sử dụng CPU kể từ lần gọi cuối cùng.
- `Process.memory_info()`: Thông tin về bộ nhớ của tiến trình, bao gồm `rss` (Resident Set Size - bộ nhớ vật lý đang sử dụng) và `vms` (Virtual Memory Size - tổng bộ nhớ ảo).
- `Process.io_counters()`: Thống kê I/O của tiến trình (số byte đọc/ghi).
- `Process.status()`: Trạng thái hiện tại của tiến trình (ví dụ: `running`, `sleeping`).

### Thuật toán thu thập và sắp xếp:
1. **Lặp qua các tiến trình**: Sử dụng `psutil.process_iter()` để lấy danh sách tất cả các tiến trình.
2. **Thu thập dữ liệu**: Với mỗi tiến trình, lấy các thông tin cần thiết như tên, PID, mức sử dụng CPU, mức sử dụng RAM.
3. **Tính toán CPU Usage**: Để có được mức sử dụng CPU chính xác cho từng tiến trình, cần gọi `process.cpu_percent(interval=None)` hai lần liên tiếp với một khoảng thời gian ngắn giữa chúng (hoặc dựa vào khoảng thời gian cập nhật của UI).
4. **Sắp xếp**: Sắp xếp danh sách các tiến trình theo mức sử dụng CPU hoặc RAM giảm dần để hiển thị các tiến trình "ngốn" tài nguyên nhất ở đầu.

## 2. Các Chỉ số Cần Hiển thị (Metrics to Display)

Một thẻ (Card) Giám sát Tiến trình nên hiển thị một bảng hoặc danh sách các tiến trình với các cột sau:

| Cột | Mô tả | Đơn vị hiển thị lý tưởng |
| :--- | :--- | :--- |
| **Process Name** | Tên của ứng dụng hoặc dịch vụ | Văn bản |
| **PID** | Process ID (Mã định danh duy nhất) | Số nguyên |
| **CPU %** | Phần trăm sử dụng CPU hiện tại | % |
| **Memory (MB)** | Lượng bộ nhớ vật lý đang sử dụng | MB |
| **Status** | Trạng thái của tiến trình (Running, Sleeping, etc.) | Văn bản |

## 3. Thách thức & Giải pháp (Challenges & Solutions)

### Thách thức 1: Hiệu suất khi thu thập dữ liệu
- **Vấn đề**: Việc lặp qua hàng trăm tiến trình và thu thập chi tiết cho mỗi tiến trình có thể tốn tài nguyên và làm chậm ứng dụng, đặc biệt nếu tần suất cập nhật cao.
- **Giải pháp**: 
    - **Giới hạn số lượng hiển thị**: Chỉ hiển thị Top N tiến trình (ví dụ: Top 10 hoặc 20) theo mức sử dụng CPU/RAM.
    - **Tối ưu hóa việc gọi `cpu_percent`**: Gọi `cpu_percent(interval=None)` một lần duy nhất cho mỗi tiến trình trong mỗi chu kỳ cập nhật UI. `psutil` sẽ tự động tính toán sự khác biệt kể từ lần gọi trước.
    - **Đa luồng (Multithreading)**: Thực hiện việc thu thập dữ liệu tiến trình trong một luồng riêng biệt để không làm gián đoạn luồng giao diện người dùng chính.

### Thách thức 2: Quyền truy cập (Permissions)
- **Vấn đề**: Một số tiến trình hệ thống có thể yêu cầu quyền quản trị để truy cập đầy đủ thông tin, hoặc thậm chí không thể truy cập được.
- **Giải pháp**: 
    - **Xử lý ngoại lệ**: Sử dụng khối `try-except` khi truy cập các thuộc tính của đối tượng `Process` để tránh lỗi và bỏ qua các tiến trình không thể truy cập.
    - **Thông báo cho người dùng**: Nếu ứng dụng không chạy với quyền quản trị, có thể hiển thị thông báo rằng một số thông tin tiến trình có thể bị hạn chế.

### Thách thức 3: Giao diện hiển thị (UI Presentation)
- **Vấn đề**: Hiển thị một danh sách động các tiến trình với nhiều cột đòi hỏi một widget phù hợp trong PySide6.
- **Giải pháp**: Sử dụng `QTableWidget` hoặc `QListWidget` kết hợp với `QTimer` để cập nhật dữ liệu định kỳ. `QTableWidget` sẽ là lựa chọn tốt nhất cho việc hiển thị dữ liệu dạng bảng.

## 4. Kế hoạch Triển khai (Implementation Plan)

1. **Cập nhật `monitor_logic.py`**:
   - Thêm hàm `get_process_info()` để lấy danh sách các tiến trình, thu thập dữ liệu CPU, RAM, tên, PID và trạng thái, sau đó sắp xếp theo mức sử dụng CPU.
   - Bổ sung dữ liệu tiến trình vào hàm `get_all_stats()`.

2. **Cập nhật `main.py`**:
   - Tạo một `MetricCard` mới cho Process Monitoring.
   - Sử dụng `QTableWidget` để hiển thị danh sách các tiến trình với các cột đã định nghĩa.
   - Cập nhật hàm `update_stats()` để lấy dữ liệu tiến trình và điền vào `QTableWidget`.
   - Đảm bảo `QTableWidget` có thể sắp xếp được theo cột khi người dùng nhấp vào tiêu đề cột.

---
*Bản phân tích này cung cấp một lộ trình rõ ràng để tích hợp tính năng giám sát tiến trình. Bước tiếp theo sẽ là triển khai các thay đổi này vào mã nguồn của ứng dụng.*
