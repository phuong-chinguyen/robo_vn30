"""Khâu 1-2: đọc dữ liệu và chuẩn hoá về cùng một khuôn.

Mọi bảng lợi suất có index là tháng (pandas Period 'M'), cột là mã cổ phiếu.
  R    : lợi suất từ đóng cửa cuối tháng trước tới đóng cửa cuối tháng (dùng cho động lượng, cửa sổ 36 tháng).
  R_kb : lợi suất dùng cho kịch bản và VaR (phiên đầu tới phiên cuối tháng, theo đề cương mục 3.4).
  H    : lợi suất của kỳ nắm giữ sau tín hiệu: H[m] là lợi suất từ lúc tái lập (sau tín hiệu cuối tháng m-1)
         tới lúc tái lập kế tiếp. Ở chế độ học phần chỉ có lợi suất tháng nên R = R_kb = H.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import yaml

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET_RI = {"HOSE": "Ri HOSE - 277 mã", "HNX": "Ri HNX - 294 mã", "UPCOM": "Ri UPCOM - 213 mã"}


def duong_dan(p: str) -> str:
    return p if os.path.isabs(p) else os.path.join(GOC, p)


def doc_cau_hinh(p: str = "cau_hinh.yaml") -> dict:
    with open(duong_dan(p), encoding="utf-8") as f:
        return yaml.safe_load(f)


@dataclass
class DuLieu:
    che_do: str
    R: pd.DataFrame
    R_kb: pd.DataFrame
    H: pd.DataFrame
    V: pd.Series                      # VN-Index đóng cửa cuối tháng
    rf: pd.Series                     # lãi suất phi rủi ro theo tháng (số thập phân)
    san: pd.Series = field(default_factory=pd.Series)
    gia: pd.DataFrame | None = None   # giá thô cuối tháng (đồng), hàng tháng, cột mã
    gia_tham_chieu: pd.Series | None = None  # giá tham chiếu (đồng) để quy ra cổ phiếu
    bctc: pd.DataFrame | None = None
    thanh_khoan: pd.DataFrame | None = None
    nganh: dict = field(default_factory=dict)
    rm_tep: pd.Series | None = None   # cột Rm ghi sẵn trong tệp (chỉ để đối chiếu)
    nhat_ky: list = field(default_factory=list)

    @property
    def rm(self) -> pd.Series:
        """Lợi suất VN-Index tính lại từ hai mức đóng cửa cuối tháng liên tiếp."""
        return self.V.pct_change().dropna()


# ---------- Tệp học phần ----------
def _cot_phai(path, sheet, c_ngay, c_gt, dong_dau):
    v = pd.read_excel(path, sheet_name=sheet, header=None).iloc[dong_dau:, [c_ngay, c_gt]].dropna()
    v.columns = ["d", "x"]
    v["d"] = pd.to_datetime(v["d"], errors="coerce")
    v = v.dropna(subset=["d"])
    return pd.Series(v.x.astype(float).values, index=v.d.dt.to_period("M")).sort_index()


def doc_loi_suat_hoc_phan(path: str):
    phan, san = [], {}
    for ten_san, sh in SHEET_RI.items():
        v = pd.read_excel(path, sheet_name=sh, index_col=0)
        v.index = pd.to_datetime(v.index).to_period("M")
        v.columns = [str(c).strip().upper() for c in v.columns]
        for c in v.columns:
            san.setdefault(c, ten_san)
        phan.append(v.sort_index())
    R = pd.concat(phan, axis=1)
    R = R.loc[:, ~R.columns.duplicated()].astype(float)
    return R, pd.Series(san)


def doc_thi_truong_hoc_phan(path: str):
    v = pd.read_excel(path, sheet_name="Rm VN-Index", header=None).iloc[2:, [0, 1]].dropna()
    thang = pd.to_datetime(v[0]).dt.to_period("M")
    V = v[1].astype(float).groupby(thang).last()
    rf_nam = _cot_phai(path, "Rf VN bond 10 y", 6, 7, 3)          # lợi suất TPCP 10 năm bình quân tháng, %/năm
    rf = rf_nam / 100 / 12                                          # quy ước học phần: chia 12
    rm_tep = _cot_phai(path, "Rm VN-Index", 7, 8, 3)
    return V, rf, rm_tep


def doc_gia_tham_chieu(path: str) -> pd.Series | None:
    p = duong_dan(path)
    if not os.path.exists(p):
        return None
    g = pd.read_csv(p, encoding="utf-8")
    g["Ma"] = g["Ma"].astype(str).str.upper().str.strip()
    return g.set_index("Ma")["Gia_nghin_dong"].astype(float) * 1000


def nap_hoc_phan(cfg: dict) -> DuLieu:
    p = duong_dan(cfg["du_lieu"]["tep_hoc_phan"])
    R, san = doc_loi_suat_hoc_phan(p)
    V, rf, rm_tep = doc_thi_truong_hoc_phan(p)
    nganh = {m: n for n, ds in cfg.get("nganh", {}).items() for m in ds}
    dl = DuLieu("hoc_phan", R, R, R, V, rf, san=san, nganh=nganh, rm_tep=rm_tep,
                gia_tham_chieu=doc_gia_tham_chieu(cfg["du_lieu"]["gia_tham_chieu"]))
    dl.nhat_ky.append(f"Nạp tệp học phần: {R.shape[0]} tháng x {R.shape[1]} mã, {R.index.min()} tới {R.index.max()}.")
    dl.nhat_ky.append("Chế độ học phần: không có giá ngày, BCTC và thanh khoản; chỉ chấm được nhóm động lượng. "
                      "Giá tham chiếu là giá giả định của học phần.")
    return dl


# ---------- Dữ liệu vnstock đã kéo về (xem du_lieu/keo_vnstock.py) ----------
def nap_vnstock(cfg: dict) -> DuLieu:
    tm = duong_dan(cfg["du_lieu"]["thu_muc_vnstock"])
    g = pd.read_csv(os.path.join(tm, "gia_thang.csv"), encoding="utf-8")
    g["Thang"] = pd.PeriodIndex(g["Thang"], freq="M")
    bang = lambda cot: g.pivot(index="Thang", columns="Ma", values=cot).sort_index()
    dau, cuoi, tho = bang("Gia_dc_dau"), bang("Gia_dc_cuoi"), bang("Gia_tho_cuoi")
    R = cuoi.pct_change(fill_method=None)
    R_kb = cuoi / dau - 1
    H = dau.shift(-1) / dau - 1                                     # H[m]: phiên đầu tháng m -> phiên đầu tháng m+1
    cs = pd.read_csv(os.path.join(tm, "chi_so.csv"), encoding="utf-8")
    V = pd.Series(cs["VNINDEX"].values, index=pd.PeriodIndex(cs["Thang"], freq="M")).sort_index()
    rfd = pd.read_csv(os.path.join(tm, "rf.csv"), encoding="utf-8")
    rf = pd.Series(rfd["Rf_nam"].values / 100 / 12, index=pd.PeriodIndex(rfd["Thang"], freq="M")).sort_index()
    # Nối Rf học phần cho giai đoạn tới 2020 nếu tệp vnstock thiếu
    try:
        _, rf_hp, _ = doc_thi_truong_hoc_phan(duong_dan(cfg["du_lieu"]["tep_hoc_phan"]))
        rf = rf.combine_first(rf_hp)
    except Exception:
        pass
    bctc = pd.read_csv(os.path.join(tm, "bctc_quy.csv"), encoding="utf-8")
    tk = pd.read_csv(os.path.join(tm, "thanh_khoan.csv"), encoding="utf-8")
    tk["Thang"] = pd.PeriodIndex(tk["Thang"], freq="M")
    nganh = {m: n for n, ds in cfg.get("nganh", {}).items() for m in ds}
    pn = os.path.join(tm, "nganh.csv")
    if os.path.exists(pn):
        nganh.update(pd.read_csv(pn, encoding="utf-8").set_index("Ma")["Nganh"].to_dict())
    dl = DuLieu("vnstock", R, R_kb, H, V, rf, gia=tho, bctc=bctc, thanh_khoan=tk, nganh=nganh,
                gia_tham_chieu=tho.ffill().iloc[-1])
    dl.nhat_ky.append(f"Nạp dữ liệu vnstock: {R.shape[1]} mã, {R.index.min()} tới {R.index.max()}.")
    return dl


def nap(cfg: dict) -> DuLieu:
    return nap_vnstock(cfg) if cfg.get("che_do") == "vnstock" else nap_hoc_phan(cfg)
