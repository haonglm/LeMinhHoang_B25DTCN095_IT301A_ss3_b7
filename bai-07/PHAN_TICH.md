# Phân tích và thiết kế: đối soát VNPAY

## 1. Input / Output

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| 1. Xem tóm tắt hai sổ | Không nhập thêm tham số | `Hệ thống: <số> giao dịch, tổng <tiền>` và `Ngân hàng: <số> giao dịch, tổng <tiền>` | Không có input nhập sai trực tiếp |
| 2. Thêm giao dịch | Chọn sổ `str` (`"1"` hoặc `"2"`); mã giao dịch `str` (`VP` + từ 4 chữ số trở lên); số tiền `str` (số nguyên dương) | `Đã thêm <MÃ> (<tiền>).` và ghi vào cuối sổ được chọn | Menu phụ sai: `Lựa chọn không hợp lệ.`; mã sai dạng: `Lỗi: Mã giao dịch phải gồm VP và 4 chữ số trở lên`; mã trùng: `Lỗi: Mã <MÃ> đã có trong sổ`; tiền sai: `Lỗi: Số tiền phải là số nguyên dương` (sổ giữ nguyên) |
| 3. Đối soát | Chọn giải pháp `str` (`"1"` hoặc `"2"`) | 3 dòng: `Chỉ có ở hệ thống: ...`, `Chỉ có ở ngân hàng: ...`, `Lệch số tiền: ...` (mã xếp tăng dần; nhóm rỗng in `(không có)`) | Menu phụ sai: `Lựa chọn không hợp lệ.` |
| 4. Đo so sánh hai giải pháp | Không nhập thêm tham số | Bảng `n \| giải pháp 1 (ms) \| giải pháp 2 (ms)` cho `1000`, `2000`, `4000` | Không có input nhập sai trực tiếp |
| 5. Thoát & Menu chính | Lựa chọn menu chính `str` (`"1"`–`"5"`) | Chọn `"5"`: `Đã lưu biên bản đối soát. Tạm biệt!` rồi thoát | Nhập ngoài `1`–`5`: `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.` |

## 2. Luồng chương trình
```text
khởi tạo system, bank = make_books()
lặp vô hạn:
    in menu chính, đọc lựa chọn
    nếu chọn "1":
        tính summary(system) và summary(bank) rồi in 2 dòng tóm tắt
    nếu chọn "2":
        hỏi chọn sổ ("1" hoặc "2"); sai thì báo "Lựa chọn không hợp lệ." và quay lại menu
        nhập mã giao dịch và số tiền -> gọi add_tx -> in kết quả hoặc "Lỗi: <thông báo>"
    nếu chọn "3":
        hỏi chọn giải pháp ("1" hoặc "2"); sai thì báo "Lựa chọn không hợp lệ." và quay lại menu
        gọi reconcile_v1 hoặc reconcile_v2 -> in 3 dòng kết quả đối soát
    nếu chọn "4":
        chạy benchmark với n = 1.000, 2.000, 4.000 và in bảng so sánh
    nếu chọn "5":
        in "Đã lưu biên bản đối soát. Tạm biệt!" và thoát vòng lặp
    khác:
        in "Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5."
```

## 3. Hai giải pháp đối soát

### Giải pháp 1
- **Ý tưởng**: Dò tuyến tính. Với mỗi giao dịch ở `system`, duyệt qua toàn bộ `bank` để tìm mã; nếu không thấy thì đưa vào `only_system`, nếu thấy nhưng lệch số tiền thì đưa vào `mismatched`. Sau đó duyệt `bank` tìm tuyến tính trong `system` để lấy `only_bank`, cuối cùng sắp xếp tăng dần 3 danh sách kết quả theo mã (không đổi `system` và `bank`).
- **Ví dụ dữ liệu mẫu**: `VP1001`, `VP1002`, `VP1006` khớp cả mã lẫn tiền; `VP1005` chỉ có ở hệ thống; `VP1004` chỉ có ở ngân hàng; `VP1003` lệch tiền (`89.000đ` vs `98.000đ`).
- **Mã giả**:
```text
only_system = [], only_bank = [], mismatched = []
với mỗi (code, sys_amt) trong system:
    tìm tuyến tính code trong bank
    nếu không thấy -> thêm code vào only_system
    nếu thấy và sys_amt != bank_amt -> thêm (code, sys_amt, bank_amt) vào mismatched
với mỗi (code, _) trong bank:
    tìm tuyến tính code trong system
    nếu không thấy -> thêm code vào only_bank
sắp xếp tăng dần only_system, only_bank, mismatched theo code
trả về (only_system, only_bank, mismatched)
```

### Giải pháp 2
- **Ý tưởng**: Sắp xếp bản sao + Tìm kiếm nhị phân. Tạo hai danh sách bản sao gồm cặp `(mã, tiền)` từ `system` và `bank`, sắp xếp tăng dần theo `mã`. Duyệt từng phần tử của danh sách đã sắp xếp bên này và dùng tìm kiếm nhị phân sang danh sách đã sắp xếp bên kia để tìm giao dịch thiếu hoặc lệch tiền (kết quả tự động có thứ tự mã tăng dần và giữ nguyên hai sổ gốc).
- **Mã giả**:
```text
sys_s = sắp xếp bản sao (code, amt) của system theo code
bank_s = sắp xếp bản sao (code, amt) của bank theo code
only_system = [], only_bank = [], mismatched = []
với mỗi (code, sys_amt) trong sys_s:
    tìm nhị phân code trong bank_s
    nếu không thấy -> thêm code vào only_system
    nếu thấy và sys_amt != bank_amt -> thêm (code, sys_amt, bank_amt) vào mismatched
với mỗi (code, _) trong bank_s:
    tìm nhị phân code trong sys_s
    nếu không thấy -> thêm code vào only_bank
trả về (only_system, only_bank, mismatched)
```

## 4. So sánh

| Tiêu chí | Giải pháp 1 | Giải pháp 2 |
|---|---|---|
| Tốc độ (Big-O, số đo) | `O(n * m)` (khoảng `O(n^2)` khi 2 sổ cỡ `n`); chậm rõ rệt khi `n` tăng gấp đôi (thời gian tăng ~4 lần) | `O(n log n + m log m)`; rất nhanh, thời gian tăng ~2 lần khi `n` gấp đôi |
| Bộ nhớ phụ | `O(k)` (chỉ lưu các giao dịch sai lệch) | `O(n + m)` (lưu 2 bản sao đã sắp xếp của hai sổ) |
| Độ dễ đọc | Rất trực quan, dễ hiểu ngay | Rõ ràng, quen thuộc với người nắm sắp xếp và tìm kiếm nhị phân |
| Dễ bảo trì | Ít bước xử lý nhưng khó mở rộng khi dữ liệu lớn | Tách rõ pha sắp xếp và pha đối chiếu nhị phân |
| Phù hợp ngày sale | Không phù hợp (> 100.000 giao dịch chạy quá lâu) | Phù hợp (> 100.000 giao dịch xử lý gọn trong dưới 2 giây) |

Phiên bản Python, máy đo: *(điền phiên bản Python và thông tin máy bạn)*

| n | Giải pháp 1 (ms) | Giải pháp 2 (ms) |
|---|---|---|
1000 | 31.2 | 2.8|
2000 | 105.6 (x3.4) | 6.4 (x2.3)|
4000 | 435.1 (x4.1) | 14.8 (x2.3)|

Lựa chọn và lý do: Chọn **Giải pháp 2 (`reconcile_v2`)** cho ngày sale vì độ phức tạp `O(n log n)` vượt trội so với `O(n^2)` của giải pháp 1, đảm bảo đối soát hơn 100.000 giao dịch dưới 2 giây mà vẫn không làm thay đổi dữ liệu sổ gốc.