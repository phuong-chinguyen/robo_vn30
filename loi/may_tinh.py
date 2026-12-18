"""Máy tính lãi/lỗ một giao dịch (đề cương mục 3.5)."""
from __future__ import annotations

import math


def lai_lo(von: float, gia_mua: float, gia_ban: float, co_tuc: float = 0.0, phi: float = 0.0015,
           thue_ban: float = 0.001, thue_co_tuc: float = 0.05, lo: int = 100, cho_phep_le: bool = False,
           so_cp: int | None = None) -> dict:
    """Lãi ròng = Q.Pb.(1 - phí - thuế bán) + Q.D.(1 - thuế cổ tức) - Q.Pm.(1 + phí)."""
    if so_cp is None:
        q = math.floor(von / (gia_mua * (1 + phi)) + 1e-9)
        so_cp = q if cho_phep_le else (q // lo) * lo
    chi_mua = so_cp * gia_mua * (1 + phi)
    if chi_mua > von + 1e-6:
        raise ValueError("Số cổ phiếu vượt vốn.")
    tien_ban = so_cp * gia_ban * (1 - phi - thue_ban)
    co_tuc_rong = so_cp * co_tuc * (1 - thue_co_tuc)
    lai = tien_ban + co_tuc_rong - chi_mua
    return {"SoCP": so_cp, "LoChan": (so_cp // lo) * lo, "LeLo": so_cp % lo, "ChiMua": chi_mua,
            "TienMatConLai": von - chi_mua, "TienBan": tien_ban, "CoTucRong": co_tuc_rong, "LaiRong": lai,
            "TySuatTrenGiaiNgan": lai / chi_mua if chi_mua else 0.0, "TySuatTrenTongVon": lai / von}
