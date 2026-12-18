"""Khâu 3-4: cổng dữ liệu, chỉ tiêu và điểm 40/30/30 (đề cương mục 3.2).

Chấm tháng t chỉ dùng dữ liệu có tới hết tháng t: lợi suất tới t, BCTC đã qua độ trễ công bố tại ngày cuối tháng t.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# ---------- Chỉ tiêu BCTC theo thời điểm ----------
def ngay_co_the_dung(nam: int, quy: int, tre: dict) -> pd.Timestamp:
    cuoi_quy = pd.Period(f"{int(nam)}Q{int(quy)}", "Q").end_time.normalize()
    if int(quy) == 4 and tre.get("quy4_theo_nam", True):
        return cuoi_quy + pd.Timedelta(days=tre["nam_ngay"])
    return cuoi_quy + pd.Timedelta(days=tre["quy_ngay"])


def chi_tieu_bctc(bctc: pd.DataFrame | None, t: pd.Period, gia_t: pd.Series, tre: dict) -> pd.DataFrame:
    """Trả bảng chỉ tiêu theo mã tại tháng t. Cột: ROE, ROA, TangTruong, NoVayVCSH, PE, PB, KyBCTC."""
    cot = ["ROE", "ROA", "TangTruong", "NoVayVCSH", "PE", "PB", "KyBCTC"]
    if bctc is None or bctc.empty:
        return pd.DataFrame(columns=cot)
    ngay = t.end_time.normalize()
    b = bctc.copy()
    b["NgayDung"] = [ngay_co_the_dung(n, q, tre) for n, q in zip(b.Nam, b.Quy)]
    b = b[b.NgayDung <= ngay]
    out = {}
    for ma, g in b.groupby("Ma"):
        g = g.sort_values(["Nam", "Quy"]).tail(5)
        if len(g) < 5:
            continue
        ky = [(int(n), int(q)) for n, q in zip(g.Nam, g.Quy)]
        lien_tuc = all(pd.Period(f"{a[0]}Q{a[1]}", "Q") + 1 == pd.Period(f"{b_[0]}Q{b_[1]}", "Q")
                       for a, b_ in zip(ky, ky[1:]))
        if not lien_tuc:
            continue
        cuoi, dau = g.iloc[-1], g.iloc[0]
        ln4 = g.LNST.iloc[1:].sum()
        vcsh_bq = (cuoi.VCSH + dau.VCSH) / 2
        ts_bq = (cuoi.TongTS + dau.TongTS) / 2
        eps = ln4 / cuoi.SoCP if cuoi.SoCP > 0 else np.nan
        bvps = cuoi.VCSH / cuoi.SoCP if cuoi.SoCP > 0 else np.nan
        p = gia_t.get(ma, np.nan)
        out[ma] = {
            "ROE": ln4 / vcsh_bq if vcsh_bq > 0 else np.nan,
            "ROA": ln4 / ts_bq if ts_bq > 0 else np.nan,
            "TangTruong": cuoi.LNST / dau.LNST - 1 if dau.LNST > 0 else np.nan,
            "NoVayVCSH": cuoi.NoVay / cuoi.VCSH if cuoi.VCSH > 0 else np.nan,
            "PE": p / eps if eps and eps > 0 else np.nan,
            "PB": p / bvps if bvps and bvps > 0 else np.nan,
            "KyBCTC": f"Q{ky[-1][1]}/{ky[-1][0]}",
        }
    return pd.DataFrame.from_dict(out, orient="index", columns=cot)


# ---------- Điểm phân vị ----------
def diem_phan_vi(s: pd.Series, cao_la_tot: bool, n_toi_thieu: int = 2) -> pd.Series:
    """Điểm = 100 x (n - hạng) / (n - 1), hạng 1 là tốt nhất, đồng hạng lấy hạng trung bình."""
    v = s.dropna()
    if len(v) < n_toi_thieu:
        return pd.Series(np.nan, index=s.index)
    hang = v.rank(ascending=not cao_la_tot, method="average")
    n = len(v)
    return (100 * (n - hang) / (n - 1)).reindex(s.index)


def dong_luong(R: pd.DataFrame, t: pd.Period, tu: int = 12, den: int = 1) -> pd.Series:
    """Lợi suất từ cuối tháng t-tu tới cuối tháng t-den."""
    W = R.loc[:t].iloc[-(tu + 1):]
    if len(W) < tu + 1:
        return pd.Series(np.nan, index=R.columns)
    W = W.iloc[1:len(W) - den] if den > 0 else W.iloc[1:]
    return (1 + W).prod(skipna=False) - 1


def thi_truong(V: pd.Series, t: pd.Period, k: int = 10) -> dict:
    s = V.loc[:t].tail(k)
    ma10 = float(s.mean())
    return {"V": float(V.loc[t]), "MA10": ma10, "tren_MA10": bool(len(s) == k and V.loc[t] > ma10)}


# ---------- Cổng dữ liệu và chấm điểm ----------
def cham_diem(dl, cfg: dict, t, ro: list[str] | None = None) -> pd.DataFrame:
    t = pd.Period(t, "M")
    ro = ro or cfg["ro_vn30"]
    ngan_hang, ngoai = set(cfg["ngan_hang"]), set(cfg["ngoai_pham_vi"])
    cs, tk_cfg = cfg["cua_so_thang"], cfg["thanh_khoan"]
    nmin = cfg.get("so_ma_toi_thieu_so_sanh", 2)

    hang = []
    for m in ro:
        nhom = "Ngoài phạm vi" if m in ngoai else "Ngân hàng" if m in ngan_hang else "Phi tài chính"
        ly_do = []
        if m not in dl.R.columns:
            ly_do.append("không có trong dữ liệu")
        else:
            W = dl.R.loc[:t, m].tail(cs)
            if len(W) < cs or W.isna().any():
                ly_do.append(f"chưa đủ {cs} tháng lợi suất")
        if m in ngoai:
            ly_do.append("công ty chứng khoán/bảo hiểm cần bộ chỉ tiêu riêng")
        gtgd = np.nan
        if dl.thanh_khoan is not None:
            r = dl.thanh_khoan[(dl.thanh_khoan.Ma == m) & (dl.thanh_khoan.Thang == t)]
            if r.empty:
                ly_do.append("thiếu dữ liệu thanh khoản")
            else:
                gtgd = float(r.Gtgd_trung_vi_ty.iloc[0])
                if r.So_phien_gd.iloc[0] < tk_cfg["phien_toi_thieu"] or gtgd < tk_cfg["gtgd_trung_vi_ty"]:
                    ly_do.append(f"thanh khoản dưới ngưỡng ({int(r.So_phien_gd.iloc[0])} phiên, {gtgd:.1f} tỷ)")
        hang.append({"Ma": m, "Nhom": nhom, "Nganh": dl.nganh.get(m, "Khác"), "GTGD_ty": gtgd,
                     "DuDieuKien": not ly_do, "LyDoLoai": "; ".join(ly_do)})
    B = pd.DataFrame(hang).set_index("Ma")

    # Chỉ tiêu
    co = [m for m in B.index if m in dl.R.columns]
    B["DongLuong"] = dong_luong(dl.R[co], t, cfg["dong_luong"]["tu_thang"], cfg["dong_luong"]["den_thang"]).reindex(B.index)
    gia_t = dl.gia.loc[:t].ffill().iloc[-1] if dl.gia is not None else pd.Series(dtype=float)
    ct = chi_tieu_bctc(dl.bctc, t, gia_t, cfg["do_tre_bctc"])
    B = B.join(ct)

    du = B[B.DuDieuKien]
    B["DiemDongLuong"] = diem_phan_vi(du.DongLuong, True, nmin).reindex(B.index)
    B["DiemChatLuong"] = np.nan
    B["DiemDinhGia"] = np.nan
    for nhom, chat, gia in [("Phi tài chính", [("ROE", True), ("TangTruong", True), ("NoVayVCSH", False)],
                             [("PE", False), ("PB", False)]),
                            ("Ngân hàng", [("ROE", True), ("ROA", True), ("TangTruong", True)], [("PB", False)])]:
        g = du[du.Nhom == nhom]
        if g.empty:
            continue
        cl = pd.concat([diem_phan_vi(g[c], h, nmin) for c, h in chat], axis=1).mean(axis=1, skipna=True)
        dg = pd.concat([diem_phan_vi(g[c], h, nmin) for c, h in gia], axis=1).mean(axis=1, skipna=True)
        B.loc[g.index, "DiemChatLuong"] = cl
        B.loc[g.index, "DiemDinhGia"] = dg

    w = cfg["trong_so"]
    cot = {"chat_luong": "DiemChatLuong", "dinh_gia": "DiemDinhGia", "dong_luong": "DiemDongLuong"}
    tong, ghi_chu = [], []
    for m, r in B.iterrows():
        co_nhom = {k: r[c] for k, c in cot.items() if pd.notna(r[c])}
        if not r.DuDieuKien or "dong_luong" not in co_nhom:
            tong.append(np.nan); ghi_chu.append(""); continue
        sw = sum(w[k] for k in co_nhom)
        tong.append(sum(w[k] * v for k, v in co_nhom.items()) / sw)
        thieu = [k for k in cot if k not in co_nhom]
        ghi_chu.append("thiếu nhóm " + ", ".join(thieu) + "; chia lại trọng số" if thieu else "")
    B["DiemTong"] = tong
    B["GhiChuDiem"] = ghi_chu
    B["_gt"] = B.GTGD_ty.fillna(-1)
    B = B.reset_index().sort_values(["DiemTong", "_gt", "Ma"], ascending=[False, False, True], na_position="last")
    return B.drop(columns="_gt").set_index("Ma")


def ly_do_chon(r: pd.Series) -> str:
    p = []
    if pd.notna(r.get("DongLuong")):
        p.append(f"động lượng 12-1 {r.DongLuong:+.1%} (điểm {r.DiemDongLuong:.0f})")
    if pd.notna(r.get("DiemChatLuong")):
        roe = f"ROE {r.ROE:.1%}, " if pd.notna(r.get("ROE")) else ""
        p.append(f"chất lượng: {roe}điểm {r.DiemChatLuong:.0f}")
    if pd.notna(r.get("DiemDinhGia")):
        pb = f"P/B {r.PB:.2f}, " if pd.notna(r.get("PB")) else ""
        p.append(f"định giá: {pb}điểm {r.DiemDinhGia:.0f}")
    s = "; ".join(p) + f". Điểm tổng {r.DiemTong:.0f}."
    return s + (f" ({r.GhiChuDiem})" if r.get("GhiChuDiem") else "")
