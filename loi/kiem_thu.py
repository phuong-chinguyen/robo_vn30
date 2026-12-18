"""Kiểm thử cuốn chiếu B0-B3, chỉ tiêu và hậu kiểm VaR (đề cương mục 4.1-4.3).

Tín hiệu cuối tháng t chỉ dùng dữ liệu tới t. Danh mục được tái lập rồi nắm giữ trong kỳ H[t+1].
Chi phí: phí mua trên phần mua thêm, phí bán và thuế bán trên phần bán ra, tính trên NAV trước tái lập.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .chien_luoc import cham_diem
from .danh_muc import kich_ban, muc_tieu, tom_tat

PHUONG_AN = ["B0", "B1", "B2", "B3"]


def chay(dl, cfg: dict, ho_so: str, phuong_an: str, bat_dau: str, ket_thuc: str, von: float,
         bang_diem: dict | None = None) -> pd.DataFrame:
    phi, thue = cfg["chi_phi"]["phi"], cfg["chi_phi"]["thue_ban"]
    bang_diem = {} if bang_diem is None else bang_diem
    nav, w_cu, hang = von, pd.Series(dtype=float), []
    for m in pd.period_range(bat_dau, ket_thuc, freq="M"):
        t = m - 1
        if t not in bang_diem:
            bang_diem[t] = cham_diem(dl, cfg, t)
        mt = muc_tieu(dl, cfg, t, ho_so, phuong_an, bang_diem[t])
        w = mt["w"][mt["w"] > 0]
        tat_ca = w.index.union(w_cu.index)
        d = w.reindex(tat_ca, fill_value=0) - w_cu.reindex(tat_ca, fill_value=0)
        mua, ban = float(d[d > 0].sum()), float(-d[d < 0].sum())
        chi_phi = mua * phi + ban * (phi + thue)
        nav_sau = nav * (1 - chi_phi)
        rf = float(dl.rf.loc[:t].iloc[-1])
        r = dl.H.loc[m, w.index].astype(float) if len(w) else pd.Series(dtype=float)
        thieu = list(r[r.isna()].index)
        r = r.fillna(0.0)
        tien_mat = 1 - w.sum()
        tong = float((w * (1 + r)).sum() + tien_mat * (1 + rf))
        nav_cuoi = nav_sau * tong
        hang.append({"Thang": str(m), "NAV": nav_cuoi, "LoiSuat": nav_cuoi / nav - 1, "Rf": rf,
                     "VNIndex": float(dl.V.loc[m] / dl.V.loc[t] - 1), "TyTrongCP": float(w.sum()),
                     "SoMa": int(len(w)), "DanhMuc": " ".join(f"{k}:{v:.1%}" for k, v in w.items()),
                     "ChiPhi_dong": nav * chi_phi, "VongQuay": mua + ban, "TrenMA10": mt["tren_MA10"],
                     "Co": "; ".join(x for x in [mt.get("co", ""), f"thiếu lợi suất {thieu}" if thieu else ""] if x)})
        w_cu = (w * (1 + r) / tong) if len(w) else pd.Series(dtype=float)
        nav = nav_cuoi
    return pd.DataFrame(hang)


def chi_tieu(df: pd.DataFrame, von: float) -> dict:
    if df.empty:
        return {}
    r, rf = df.LoiSuat, df.Rf
    n = len(df)
    nav = pd.concat([pd.Series([von]), df.NAV], ignore_index=True)
    mdd = float((nav / nav.cummax() - 1).min())
    ex = r - rf
    sd = ex.std(ddof=1)
    return {"SoThang": n, "LoiSuatLuyKe": float(df.NAV.iloc[-1] / von - 1),
            "LoiSuatNam": float((df.NAV.iloc[-1] / von) ** (12 / n) - 1),
            "BienDongNam": float(r.std(ddof=1) * np.sqrt(12)),
            "Sharpe": float(ex.mean() / sd * np.sqrt(12)) if sd > 0 else np.nan,
            "SutGiamToiDa": mdd, "TongChiPhi_dong": float(df.ChiPhi_dong.sum()),
            "VongQuayTB": float(df.VongQuay.mean()), "TyTrongCP_TB": float(df.TyTrongCP.mean()),
            "ThangToanTienMat": int((df.SoMa == 0).sum()),
            "VNIndexLuyKe": float((1 + df.VNIndex).prod() - 1)}


def hau_kiem_var(dl, cfg: dict, ho_so: str, phuong_an: str, bat_dau: str, ket_thuc: str,
                 bang_diem: dict | None = None) -> pd.DataFrame:
    """So VaR công bố tại tín hiệu t với lỗ của danh mục mới giữ trong tháng t+1, cùng quy ước chi phí."""
    phi, cs = cfg["chi_phi"]["phi"], cfg["cua_so_thang"]
    bang_diem = {} if bang_diem is None else bang_diem
    hang = []
    for m in pd.period_range(bat_dau, ket_thuc, freq="M"):
        t = m - 1
        if t not in bang_diem:
            bang_diem[t] = cham_diem(dl, cfg, t)
        w = muc_tieu(dl, cfg, t, ho_so, phuong_an, bang_diem[t])["w"]
        w = w[w > 0]
        if w.empty:
            continue
        rf = float(dl.rf.loc[:t].iloc[-1])
        v = tom_tat(kich_ban(dl.R_kb, w, t, cs, rf, phi), 1.0)["VaR95"]
        c = phi * w.sum()
        thuc = float((w * dl.R_kb.loc[m, w.index].fillna(0)).sum() + (1 - w.sum() - c) * rf - c)
        hang.append({"TinHieu": str(t), "VaR95": v, "LoiSuatThucTe": thuc, "Vuot": thuc < -v})
    return pd.DataFrame(hang)
