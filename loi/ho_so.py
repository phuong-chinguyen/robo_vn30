"""Hồ sơ nhà đầu tư hai trục (đề cương mục 3.1, Bảng 3)."""
from __future__ import annotations

from dataclasses import dataclass

TEN_HO_SO = {0: "Tạm dừng", 1: "Thận trọng", 2: "Cân bằng", 3: "Tăng trưởng"}
DONG_TIEN = {0: "Có thể phải rút vốn đầu tư để chi", 1: "Đủ chi nhưng gần hòa vốn",
             2: "Có thặng dư biến động", 3: "Có thặng dư ổn định"}
PHAN_UNG = {1: "Rút phần lớn vốn", 2: "Giữ và rà lại mục tiêu", 3: "Tiếp tục theo kế hoạch"}


@dataclass
class TraLoi:
    thang_can_von: float     # câu 1: bao nhiêu tháng nữa cần dùng vốn
    du_phong_thang: float    # câu 2: quỹ dự phòng đủ chi thiết yếu bao nhiêu tháng
    dong_tien: int           # câu 3: 0..3 theo DONG_TIEN
    lo_chap_nhan: float      # câu 4: mức lỗ chấp nhận trong một tháng, số thập phân (0.12 là 12%)
    phan_ung: int            # câu 5: 1..3 theo PHAN_UNG


def diem_cau_1(thang: float) -> int:
    return 0 if thang < 12 else 1 if thang < 36 else 2 if thang < 60 else 3


def diem_cau_2(thang: float) -> int:
    return 0 if thang < 3 else 1 if thang < 4 else 2 if thang < 6 else 3


def diem_cau_4(lo: float) -> int:
    return 0 if lo <= 0 else 1 if lo < 0.10 else 2 if lo < 0.20 else 3


def xep_ho_so(tl: TraLoi) -> dict:
    d = {"Câu 1. Thời hạn cần vốn": diem_cau_1(tl.thang_can_von),
         "Câu 2. Quỹ dự phòng": diem_cau_2(tl.du_phong_thang),
         "Câu 3. Dòng tiền": int(tl.dong_tien),
         "Câu 4. Mức lỗ chấp nhận": diem_cau_4(tl.lo_chap_nhan),
         "Câu 5. Phản ứng khi giảm 15%": int(tl.phan_ung)}
    cau = list(d)
    tai_chinh = min(d[c] for c in cau[:3])
    san_sang = min(d[c] for c in cau[3:])
    diem = min(tai_chinh, san_sang)
    quyet_dinh = [c for c in cau if d[c] == diem]
    return {"diem_tung_cau": d, "tai_chinh": tai_chinh, "san_sang": san_sang, "diem": diem,
            "ho_so": TEN_HO_SO[diem], "cau_quyet_dinh": quyet_dinh}
