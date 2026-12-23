# UDM_10 — Upload nhiều file (Multi-File Upload)

Đồ án môn học **Lập trình Mạng** — Nhóm **`NET_262702309_11`**

---

## 1. Thông tin nhóm & Phân công công việc

- **Mã nhóm:** `NET_262702309_11`
- **Mã đề tài:** `UDM_10` — Upload nhiều file
- **Repository:** `UDM_10-MultiFileUpload`
- **Công nghệ:** Python (TCP Socket, Multi-threading, Desktop GUI)
- **Giới hạn đồng thời công bố:** Tối đa **3 file upload song song** từ Client (`MAX_CONCURRENT_UPLOADS = 3`), các file còn lại được xếp trong hàng đợi (Queue).

| Thành viên                      | Vai trò                          | Branch                       | File phụ trách                                                                               |
| :------------------------------ | :------------------------------- | :--------------------------- | :------------------------------------------------------------------------------------------- |
| **TV 1 — Hồ Tuấn Khang**        | Leader, Shared Protocol & Config | `feat/khang-shared-protocol` | `Code/Shared/protocol.py`, `Code/Shared/config_loader.py`, `config.json`, `requirements.txt` |
| **TV 2 — Đinh Quang Huy**       | Server Core & File Receiver      | `feat/trung-server-core`     | `Code/Server/server.py`, `Code/Server/handler.py`                                            |
| **TV 3 — Huỳnh Thanh Nhân**     | Server Rules, Log & Validation   | `feat/nhan-server-rules-log` | `Code/Server/rules.py`, `Code/Server/logger.py`                                              |
| **TV 4 — Đinh Chí Trung**       | Client Network & Upload Queue    | `feat/tv4-client-uploader`   | `Code/Client/task_model.py`, `Code/Client/uploader.py`                                       |
| **TV 5 — Le Nguyễn Hoàng Phát** | Client GUI (Drag & Drop)         | `feat/tv5-client-gui`        | `Code/Client/widgets.py`, `Code/Client/client_gui.py`                                        |
| **TV 6 — Võ Hoàng Hoài**        | Tests, Stress Test & Tài liệu    | `test/tv6-stress-and-docs`   | `Code/Tests/*`, `DOCX/`, `PPTX/`, `Extra/`                                                   |

---

## 2. Tính năng chính (bám sát yêu cầu UDM_10)

- **Kéo thả nhiều file:** Hỗ trợ kéo thả một hoặc nhiều file vào khu vực upload trên giao diện Desktop GUI (và nút chọn file).
- **Trạng thái riêng từng file:** Hiển thị rõ 4 trạng thái _Chờ (Pending)_, _Đang tải (Uploading)_, _Hoàn tất (Completed)_, _Lỗi (Failed)_.
- **Tiến trình & Tốc độ:** Hiển thị thanh progress bar (`%`) và tốc độ upload (`KB/s` hoặc `MB/s`) riêng cho từng file.
- **Hàng đợi & Giới hạn đồng thời:** Sử dụng `ThreadPoolExecutor(max_workers=3)` để upload tối đa 3 file cùng lúc.
- **Cô lập lỗi:** Lỗi ở 1 file (rớt mạng, quá dung lượng, file bị xóa...) không làm dừng các file còn lại.
- **Xử lý trùng tên trên Server:** Hỗ trợ 3 quy tắc `rename` (mặc định — đổi thành `file (1).ext`), `overwrite` (ghi đè), và `skip` (bỏ qua).
- **Phạm vi loại trừ:** Không triển khai Pause/Resume để tránh trùng phạm vi với đề tài `UDM_12`.

---

## 3. Kiến trúc & Giao thức mạng

- **Mô hình:** Client–Server qua **TCP Socket** (giao tiếp qua 2 tiến trình riêng biệt hoặc 2 máy trong cùng mạng LAN).
- **Cấu trúc message (Framing):** Header độ dài cố định 4 bytes (`struct.pack('!I', length)`) + **JSON Metadata** + luồng **Binary Chunks (64 KB)**.
- **Kiểm tra toàn vẹn dữ liệu:** File đang upload dở được lưu tạm dạng `.part`. Sau khi nhận đủ byte, Server đối chiếu mã **SHA-256**; nếu khớp mới đổi tên thành file chính thức, nếu lệch sẽ xóa file `.part` và trả mã lỗi.
- **Cấu hình linh hoạt:** IP, Port, kích thước chunk, số luồng tối đa, thư mục lưu

---

## 4. Cấu trúc thư mục dự án

```text
UDM_10-MultiFileUpload/
├── Code/
│   ├── Shared/                  # TV 1 - Khang
│   │   ├── protocol.py          # TCP framing 4-byte + JSON, SHA-256, mã lỗi & constants
│   │   └── config_loader.py     # Hàm đọc cấu hình từ config.json
│   ├── Server/                  # TV 2 - Chitrung & TV 3 - Thanh Nhãn
│   │   ├── config.json          # IP, Port, upload_dir, max_file_size, timeout
│   │   ├── server.py            # TCP Server đa luồng, SO_REUSEADDR, dọn .part rác
│   │   ├── handler.py           # Nhận chunk 64 KB, lưu .part, đối chiếu SHA-256
│   │   ├── rules.py             # Validate metadata, xử lý trùng tên (rename/overwrite/skip)
│   │   └── logger.py            # Ghi log sự kiện ra console & file .log
│   ├── Client/                  # TV 4 & TV 5
│   │   ├── config.json          # IP, Port mặc định, MAX_CONCURRENT_UPLOADS = 3
│   │   ├── task_model.py        # Model trạng thái file (Chờ/Đang tải/Xong/Lỗi, %, tốc độ)
│   │   ├── uploader.py          # Queue, ThreadPoolExecutor(3), check_connection(), cô lập lỗi
│   │   ├── widgets.py           # Component giao diện (item file, progress bar, badge)
│   │   └── client_gui.py        # Cửa sổ GUI chính kéo thả nhiều file
│   └── Tests/                   # TV 6 (Kiểm thử toàn diện)
│       ├── gen_files.py         # Sinh file test nhiều kích thước (nhỏ, vừa, lớn)
│       ├── test_protocol.py     # Test đóng/mở gói JSON header, chặn độ dài rác, path traversal
│       ├── test_upload.py       # Test upload nhiều file, queue, trùng tên, cô lập lỗi & mất kết nối
│       ├── test_file_integrity.py # Test đối chiếu SHA-256 & đảm bảo file lỗi (.part) bị xóa
│       └── stress_test.py       # Stress/Performance Test ở >= 2 mức tải (MB/s, CPU/RAM)
├── DOCX/                        # Báo cáo Word (.docx, tối đa 15 trang)
├── PPTX/                        # Slide thuyết trình (.pptx)
├── Extra/                       # Ảnh, log kết quả test & stress test làm bằng chứng
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 5. Yêu cầu môi trường & Hướng dẫn chạy

### Yêu cầu môi trường

- **Python:** 3.10 trở lên
- Cài đặt các thư viện cần thiết:
  ```bash
  pip install -r requirements.txt
  ```

### Chạy ứng dụng

1. **Khởi động Server:**
   ```bash
   python Code/Server/server.py
   ```
2. **Khởi động Client (GUI):**
   ```bash
   python Code/Client/client_gui.py
   ```
3. _(Tùy chọn)_ Chỉnh sửa IP, Port, thư mục lưu trữ trong `Code/Server/config.json` và `Code/Client/config.json`.

### Chạy kiểm thử (Tests)

```bash
pytest Code/Tests/
```

Chạy stress test (≥ 2 mức tải):

```bash
python Code/Tests/stress_test.py
```

---

## 6. Quy trình làm việc GitHub

- Không push code trực tiếp lên nhánh `main`.
- Trước khi bắt đầu tính năng mới:
  ```bash
  git checkout main
  git pull origin main
  git checkout -b <ten-branch-cua-ban>
  ```
- Commit bằng tài khoản GitHub cá nhân với tiền tố rõ nghĩa (`feat:`, `fix:`, `test:`, `docs:`, `chore:`).
- Tạo **Pull Request** để Leader (`TunKhanggHo`) review và merge vào `main`.

---

## 7. Video Demo & Báo cáo

- **Link video demo / báo cáo:** _(Cập nhật link Google Drive hoặc YouTube tại đây)_
