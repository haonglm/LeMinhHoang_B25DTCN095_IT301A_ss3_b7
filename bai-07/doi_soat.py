"""Nghiệp vụ đối soát giao dịch cuối ngày giữa hệ thống cổng thanh toán VNPAY và sao kê ngân hàng.

Mỗi giao dịch là một list: [mã giao dịch, số tiền (đồng)]. Trong mỗi sổ, mã không trùng nhau;
thứ tự trong sổ là thứ tự ghi nhận, không xếp theo mã.
"""
import timeit

SAMPLE_SYSTEM = [["VP1001", 150000], ["VP1002", 2300000], ["VP1003", 89000], ["VP1005", 560000], ["VP1006", 1200000]]
SAMPLE_BANK = [["VP1006", 1200000], ["VP1001", 150000], ["VP1003", 98000], ["VP1004", 45000], ["VP1002", 2300000]]


def make_books():
    """Có sẵn. Trả về (bản sao sổ hệ thống, bản sao sao kê ngân hàng)."""
    return [tx[:] for tx in SAMPLE_SYSTEM], [tx[:] for tx in SAMPLE_BANK]


def make_big_books(n):
    """Có sẵn. Hai sổ giả lập khoảng n giao dịch, có vài giao dịch thiếu và lệch tiền, thứ tự xáo trộn."""
    system = [[f"VP{(k * 7919) % (n + 17):07d}", 10000 + k] for k in range(n)]
    bank = [[code, amount + (1 if k % 97 == 0 else 0)] for k, (code, amount) in enumerate(system) if k % 50]
    bank.reverse()
    return system, bank


def money(amount):
    """Có sẵn. 2300000 -> "2.300.000đ"."""
    return f"{amount:,}".replace(",", ".") + "đ"


def _is_valid_code(text):
    """Kiểm tra mã giao dịch gồm 'VP' và ít nhất 4 chữ số."""
    if not isinstance(text, str):
        return False
    cleaned = text.strip().upper()
    if not cleaned.startswith("VP"):
        return False
    digits = cleaned[2:]
    return len(digits) >= 4 and digits.isdigit()


def _parse_positive_int(text):
    """Chuyển chuỗi số nguyên dương thành int; trả về None nếu không hợp lệ."""
    if not isinstance(text, str):
        return None
    cleaned = text.strip()
    if cleaned.startswith("+"):
        cleaned = cleaned[1:]
    if not cleaned.isdigit():
        return None
    value = int(cleaned)
    return value if value > 0 else None


def _find_linear(book, target_code):
    """Dò tuyến tính trong sổ; trả về (tim_thay, so_tien)."""
    for code, amount in book:
        if code == target_code:
            return True, amount
    return False, 0


def add_tx(book, code_text, amount_text):
    """Thêm giao dịch vào cuối sổ, trả về giao dịch. Lỗi (sổ giữ nguyên):
    "Mã giao dịch phải gồm VP và 4 chữ số trở lên", "Mã <MÃ> đã có trong sổ", "Số tiền phải là số nguyên dương"."""
    if not _is_valid_code(code_text):
        raise ValueError("Mã giao dịch phải gồm VP và 4 chữ số trở lên")

    code = code_text.strip().upper()
    found, _ = _find_linear(book, code)
    if found:
        raise ValueError(f"Mã {code} đã có trong sổ")

    amount = _parse_positive_int(amount_text)
    if amount is None:
        raise ValueError("Số tiền phải là số nguyên dương")

    new_tx = [code, amount]
    book.append(new_tx)
    return new_tx


def summary(book):
    """(số giao dịch, tổng tiền)."""
    count = 0
    total = 0
    for _, amount in book:
        count += 1
        total += amount
    return count, total


def reconcile_v1(system, bank):
    """Giải pháp 1. Trả về bộ (mã chỉ có ở hệ thống, mã chỉ có ở ngân hàng, list bộ (mã, tiền hệ thống, tiền ngân hàng)
    của các giao dịch lệch tiền); ba list đều xếp tăng dần theo mã; không làm đổi system, bank."""
    only_system = []
    mismatched = []

    for code, sys_amount in system:
        found, bank_amount = _find_linear(bank, code)
        if not found:
            only_system.append(code)
        elif sys_amount != bank_amount:
            mismatched.append((code, sys_amount, bank_amount))

    only_bank = []
    for code, _ in bank:
        found, _ = _find_linear(system, code)
        if not found:
            only_bank.append(code)

    only_system.sort()
    only_bank.sort()
    mismatched.sort(key=lambda item: item[0])
    return only_system, only_bank, mismatched


def _binary_search(sorted_pairs, target_code):
    """Tìm kiếm nhị phân trên list (code, amount) đã sắp xếp tăng dần theo code."""
    low = 0
    high = len(sorted_pairs) - 1
    while low <= high:
        mid = (low + high) // 2
        mid_code = sorted_pairs[mid][0]
        if mid_code == target_code:
            return True, sorted_pairs[mid][1]
        if mid_code < target_code:
            low = mid + 1
        else:
            high = mid - 1
    return False, 0


def reconcile_v2(system, bank):
    """Giải pháp 2: cùng đầu ra với reconcile_v1, cách làm khác và nhanh hơn rõ rệt khi sổ lớn."""
    # Sắp xếp bản sao riêng để không làm đổi system và bank gốc
    sys_sorted = sorted((tx[0], tx[1]) for tx in system)
    bank_sorted = sorted((tx[0], tx[1]) for tx in bank)

    only_system = []
    mismatched = []
    for code, sys_amount in sys_sorted:
        found, bank_amount = _binary_search(bank_sorted, code)
        if not found:
            only_system.append(code)
        elif sys_amount != bank_amount:
            mismatched.append((code, sys_amount, bank_amount))

    only_bank = []
    for code, _ in bank_sorted:
        found, _ = _binary_search(sys_sorted, code)
        if not found:
            only_bank.append(code)

    return only_system, only_bank, mismatched


def benchmark(sizes, number=1):
    """Với từng n trong sizes, trên make_big_books(n): đo bằng timeit thời gian một lần reconcile_v1 và reconcile_v2 (ms).
    Trả về list bộ (n, ms giải pháp 1, ms giải pháp 2)."""
    rows = []
    for n in sizes:
        sys_big, bank_big = make_big_books(n)
        t1 = timeit.timeit(lambda s=sys_big, b=bank_big: reconcile_v1(s, b), number=number)
        t2 = timeit.timeit(lambda s=sys_big, b=bank_big: reconcile_v2(s, b), number=number)
        rows.append((n, (t1 / number) * 1000, (t2 / number) * 1000))
    return rows