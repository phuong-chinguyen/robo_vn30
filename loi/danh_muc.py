"""Khâu 6: tỷ trọng, VaR, kịch bản, số cổ phiếu (đề cương mục 3.3-3.4) và bốn phương án B0-B3 (mục 4.2)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.covariance import ledoit_wolf

from .chien_luoc import cham_diem, ly_do_chon, thi_truong


# ---------- Kịch bản một tháng và VaR ----------
def kich_ban(R_kb: pd.DataFrame, w: pd.Series, t, cua_so: int, rf_t: float, phi: float) -> pd.Series:
    """Lợi suất kịch bản trên tổng vốn: sum(w_i r_i) + (1 - sum w - c) Rf - c, với c = phí mua / tổng vốn."""
    t = pd.Period(t, "M")
    w = w[w > 0]
    if w.empty:
        idx = R_kb.loc[:t].tail(cua_so).index
        return pd.Series(rf_t, index=idx)
    W = R_kb.loc[:t, list(w.index)].tail(cua_so).fillna(0.0)
    c = phi * w.sum()
    return pd.Series(W.values @ w.values + (1 - w.sum() - c) * rf_t - c, index=W.index)


def tom_tat(sc: pd.Series, von: float) -> dict:
    q = lambda p: float(np.quantile(sc.values, p, method="linear"))
    p5 = q(0.05)
    return {"VaR95": max(0.0, -p5), "VaR95_dong": max(0.0, -p5) * von, "P5": p5,
            "P10": q(0.10), "P50": q(0.50), "P90": q(0.90), "TrungBinh": float(sc.mean()),
            "TyLeAm": float((sc < 0).mean()), "SoKichBan": int(len(sc))}


def var95(R_kb, w, t, cua_so, rf_t, phi) -> float:
    return tom_tat(kich_ban(R_kb, w, t, cua_so, rf_t, phi), 1.0)["VaR95"]


# ---------- Số cổ phiếu ----------
def quy_ra_co_phieu(w: pd.Series, gia: pd.Series, von: float, phi: float, lo: int = 100,
                    cho_phep_le: bool = True) -> tuple[pd.DataFrame, float]:
    hang = []
    for m, wi in w.items():
        p = float(gia.get(m, np.nan))
        if not (p > 0) or wi <= 0:
            q = 0
        else:
            q = math.floor(von * wi / (p * (1 + phi)) + 1e-9)
            if not cho_phep_le:
                q = (q // lo) * lo
        gt = q * (p if p > 0 else 0)
        hang.append({"Ma": m, "Gia": p, "TyTrongMucTieu": wi, "SoCP": q, "LoChan": (q // lo) * lo,
                     "LeLo": q % lo, "GiaTri": gt, "PhiMua": gt * phi, "TyTrongThuc": gt / von})
    bang = pd.DataFrame(hang).set_index("Ma") if hang else pd.DataFrame(
        columns=["Gia", "TyTrongMucTieu", "SoCP", "LoChan", "LeLo", "GiaTri", "PhiMua", "TyTrongThuc"])
    tien_mat = von - bang.GiaTri.sum() - bang.PhiMua.sum()
    return bang, float(tien_mat)


# ---------- Tỷ trọng ----------
def chia_deu(ds: list[str], ngan_sach: float, tran_ma: float) -> pd.Series:
    if not ds:
        return pd.Series(dtype=float)
    return pd.Series(min(ngan_sach / len(ds), tran_ma), index=ds)


def ha_theo_var(w, R_kb, t, cua_so, rf_t, phi, ngan_sach_var, buoc=0.01):
    """Hạ đồng tỷ lệ giải ngân trên lưới bước 1 điểm phần trăm, giữ mức cao nhất đạt VaR."""
    for k in np.arange(1.0, -1e-9, -buoc):
        wk = w * k
        if var95(R_kb, wk, t, cua_so, rf_t, phi) <= ngan_sach_var + 1e-12:
            return wk, float(k)
    return w * 0, 0.0


def phuong_sai_toi_thieu(R: pd.DataFrame, ds: list[str], t, cua_so: int, tong: float, tran_ma: float):
    X = R.loc[:pd.Period(t, "M"), ds].tail(cua_so).values
    S, _ = ledoit_wolf(X, assume_centered=False)
    n = len(ds)
    if n == 0 or n * tran_ma < tong - 1e-9:
        return None
    x0 = np.full(n, tong / n)
    r = minimize(lambda w: w @ S @ w, x0, jac=lambda w: 2 * S @ w, method="SLSQP",
                 bounds=[(0, tran_ma)] * n, constraints=({"type": "eq", "fun": lambda w: w.sum() - tong},),
                 options={"ftol": 1e-12, "maxiter": 500})
    if not r.success:
        return None
    w = np.clip(r.x, 0, tran_ma)
    w[w < 1e-6] = 0
    if w.sum() > 0:
        w = w * tong / w.sum()
    return pd.Series(w, index=ds)


def ngan_sach_cp(cfg, ho_so: str, tren_ma10: bool, ap_ma10: bool = True) -> float:
    tran = cfg["ho_so"][ho_so]["tran_cp"]
    return tran if (tren_ma10 or not ap_ma10) else tran * cfg["ma10"]["he_so_khi_duoi"]


def muc_tieu(dl, cfg: dict, t, ho_so: str, phuong_an: str, B: pd.DataFrame | None = None) -> dict:
    """Tỷ trọng mục tiêu trên NAV tại tín hiệu t cho B0, B1, B2, B3 (trước làm tròn số cổ phiếu)."""
    t = pd.Period(t, "M")
    B = cham_diem(dl, cfg, t) if B is None else B
    hs = cfg["ho_so"][ho_so]
    tt = thi_truong(dl.V, t, cfg["ma10"]["so_thang"])
    rf_t, phi, cs = float(dl.rf.loc[:t].iloc[-1]), cfg["chi_phi"]["phi"], cfg["cua_so_thang"]
    n_min, n_max = cfg["so_ma"]["toi_thieu_toan_ro"], cfg["so_ma"]["toi_da"]
    info = {"tren_MA10": tt["tren_MA10"], "co": ""}
    if phuong_an == "B0":
        ds = list(B[B.DuDieuKien & B.DiemTong.notna()].index)
        return {"w": chia_deu(ds, hs["tran_cp"], hs["tran_ma"]), **info}
    ung_vien = list(B[B.DiemTong.notna()].index[:n_max])
    if len(ung_vien) < n_min:
        return {"w": pd.Series(dtype=float), **info, "co": "dưới 3 mã đủ điều kiện"}
    if phuong_an == "B1":
        return {"w": chia_deu(ung_vien, hs["tran_cp"], hs["tran_ma"]), **info}
    ns = ngan_sach_cp(cfg, ho_so, tt["tren_MA10"])
    w2, k = ha_theo_var(chia_deu(ung_vien, ns, hs["tran_ma"]), dl.R_kb, t, cs, rf_t, phi, hs["tran_var"],
                        cfg["buoc_luoi_var"])
    if phuong_an == "B2":
        return {"w": w2, "he_so_giai_ngan": k, **info}
    # B3: cùng tập mã, cùng tổng tỷ trọng và trần với B2, tối thiểu phương sai Ledoit-Wolf
    if w2.sum() <= 0:
        return {"w": w2, **info, "co": "B2 giữ tiền mặt"}
    w3 = phuong_sai_toi_thieu(dl.R, ung_vien, t, cs, float(w2.sum()), hs["tran_ma"])
    if w3 is None:
        return {"w": w2, **info, "co": "bộ giải lỗi, dùng B2"}
    if var95(dl.R_kb, w3, t, cs, rf_t, phi) > hs["tran_var"] + 1e-12:
        return {"w": w2, **info, "co": "vượt VaR, dùng B2"}
    if (w3 > 0).sum() < n_min:
        return {"w": w2, **info, "co": "ít hơn 3 mã, dùng B2"}
    return {"w": w3, **info}


# ---------- Tư vấn cho một người dùng ----------
def tu_van(dl, cfg: dict, t, ho_so: str, lo_chap_nhan: float, von: float, nganh: str | None = None,
           cho_phep_le: bool | None = None, gia: pd.Series | None = None, muc_tieu_thang: float | None = None) -> dict:
    t = pd.Period(t, "M")
    B = cham_diem(dl, cfg, t)
    tt = thi_truong(dl.V, t, cfg["ma10"]["so_thang"])
    kq = {"thang": str(t), "ho_so": ho_so, "thi_truong": tt, "bang_diem": B, "von": von, "nganh": nganh,
          "canh_bao": [], "danh_muc": pd.DataFrame(), "tien_mat": von}
    if ho_so == "Tạm dừng":
        kq["canh_bao"].append("Hồ sơ tạm dừng: chưa tư vấn cổ phiếu. Vẫn có thể tra cứu mã và dùng máy tính giao dịch.")
        return kq
    hs = cfg["ho_so"][ho_so]
    phi, cs = cfg["chi_phi"]["phi"], cfg["cua_so_thang"]
    rf_t = float(dl.rf.loc[:t].iloc[-1])
    le = cfg["cho_phep_lo_le"] if cho_phep_le is None else cho_phep_le
    gia = dl.gia_tham_chieu if gia is None else gia
    ns_var = min(hs["tran_var"], lo_chap_nhan) if lo_chap_nhan > 0 else 0.0
    ns_cp = ngan_sach_cp(cfg, ho_so, tt["tren_MA10"])
    kq.update(ngan_sach_cp=ns_cp, ngan_sach_var=ns_var)
    if not tt["tren_MA10"]:
        kq["canh_bao"].append(f"VN-Index {tt['V']:,.2f} không cao hơn MA10 {tt['MA10']:,.2f}: trần cổ phiếu giảm còn {ns_cp:.0%}.")

    ung = B[B.DiemTong.notna()]
    n_min = cfg["so_ma"]["toi_thieu_toan_ro"]
    if nganh:
        ung = ung[ung.Nganh == nganh]
        n_min = cfg["so_ma"]["toi_thieu_nganh"]
    ung = ung.head(cfg["so_ma"]["toi_da"])
    kq["danh_sach_theo_doi"] = B.head(10)
    if len(ung) < n_min:
        kq["canh_bao"].append(f"Chỉ có {len(ung)} mã đủ điều kiện{' trong ngành ' + nganh if nganh else ''}, "
                              f"cần ít nhất {n_min}: giữ tiền mặt.")
        return kq
    w0 = chia_deu(list(ung.index), ns_cp, hs["tran_ma"])

    chon = None
    for k in np.arange(1.0, -1e-9, -cfg["buoc_luoi_var"]):
        wk = w0 * k
        if gia is not None:
            bang, tm = quy_ra_co_phieu(wk, gia, von, phi, cfg["lo"], le)
            w_thuc = bang.TyTrongThuc
        else:
            bang, tm, w_thuc = None, von * (1 - wk.sum()), wk
        if var95(dl.R_kb, w_thuc, t, cs, rf_t, phi) <= ns_var + 1e-12:
            chon = (k, bang, tm, w_thuc)
            break
    k, bang, tm, w_thuc = chon if chon else (0.0, None, von, w0 * 0)
    so_mua = int((w_thuc > 0).sum())
    kq["he_so_giai_ngan"] = float(k)
    if k < 1:
        kq["canh_bao"].append(f"Hạ giải ngân còn {k:.0%} mức ban đầu để VaR 95% không vượt {ns_var:.1%} vốn.")
    if so_mua < n_min:
        kq["canh_bao"].append(f"Sau khi quy ra cổ phiếu chỉ mua được {so_mua} mã (cần {n_min}): giữ tiền mặt.")
        return kq
    if nganh and so_mua <= 2:
        kq["canh_bao"].append(f"Danh mục tập trung vào {so_mua} mã của ngành {nganh}.")
    if bang is not None:
        bang = bang.join(ung[["Nganh", "DiemTong"]])
        bang["LyDo"] = [ly_do_chon(ung.loc[m]) for m in bang.index]
        kq["danh_muc"], kq["tien_mat"] = bang, tm
    sc = kich_ban(dl.R_kb, w_thuc, t, cs, rf_t, phi)
    kq["kich_ban"] = tom_tat(sc, von)
    kq["chuoi_kich_ban"] = sc
    if muc_tieu_thang is not None and muc_tieu_thang > kq["kich_ban"]["P50"]:
        kq["canh_bao"].append(f"Mục tiêu {muc_tieu_thang:.1%}/tháng cao hơn kịch bản cơ sở {kq['kich_ban']['P50']:.1%}: "
                              "nên rà lại kỳ vọng. Trần theo bảng hỏi vẫn giữ nguyên.")
    return kq
