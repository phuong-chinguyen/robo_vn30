"""Kiểm dữ liệu và bảng độ phủ (đề cương mục 2.2)."""
from __future__ import annotations

import pandas as pd


def kiem_loi_suat(R: pd.DataFrame, ds_ma: list[str], nguong_bat_thuong: float = 1.0) -> list[str]:
    canh_bao = []
    thieu = [m for m in ds_ma if m not in R.columns]
    if thieu:
        canh_bao.append(f"{len(thieu)} mã không có trong dữ liệu lợi suất: {', '.join(thieu)}.")
    co = [m for m in ds_ma if m in R.columns]
    X = R[co]
    lon = (X.abs() > nguong_bat_thuong).sum()
    for m, k in lon[lon > 0].items():
        canh_bao.append(f"{m}: {k} tháng lợi suất vượt ±{nguong_bat_thuong:.0%}, cần kiểm chia tách hoặc lỗi dữ liệu.")
    khong = (X == 0).mean()
    for m, p in khong[khong > 0.10].items():
        canh_bao.append(f"{m}: {p:.0%} số tháng lợi suất bằng 0, có thể ít giao dịch.")
    return canh_bao


def bang_do_phu(R: pd.DataFrame, ro: list[str], cua_so: int, thang: list) -> pd.DataFrame:
    """Mỗi tháng: số mã trong rổ, số mã có giá tháng đó, số mã đủ cửa sổ ước lượng rủi ro."""
    hang = []
    for t in thang:
        t = pd.Period(t, "M")
        co = [m for m in ro if m in R.columns]
        W = R.loc[:t, co].tail(cua_so)
        du = int((W.notna().sum() == cua_so).sum()) if len(W) == cua_so else 0
        co_gia = int(R.loc[t, co].notna().sum()) if t in R.index else 0
        hang.append({"Thang": str(t), "So_ma_ro": len(ro), "Co_trong_du_lieu": len(co),
                     "Co_gia_thang": co_gia, "Du_cua_so": du})
    return pd.DataFrame(hang)


def kiem_moc_thi_truong(V: pd.Series, rf: pd.Series) -> dict:
    """Các mốc của tệp học phần dùng để kiểm cách đọc dữ liệu."""
    out = {}
    if pd.Period("2020-12", "M") in V.index:
        out["Rm_12_2020"] = V.loc["2020-12"] / V.loc["2020-11"] - 1
        out["Rm_nam_2020"] = V.loc["2020-12"] / V.loc["2019-12"] - 1
    if pd.Period("2020-12", "M") in rf.index:
        out["Rf_12_2020"] = rf.loc["2020-12"]
    return out
