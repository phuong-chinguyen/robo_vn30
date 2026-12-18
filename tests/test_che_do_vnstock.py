"""Chạy thử chế độ vnstock trên bộ CSV giả lập (không phải dữ liệu thật) để kiểm đường đi của mã."""
import copy
import os

import numpy as np
import pandas as pd
import pytest

from loi.chien_luoc import cham_diem
from loi.danh_muc import tu_van
from loi.du_lieu import doc_cau_hinh, nap_vnstock
from loi.kiem_thu import chay, chi_tieu

MA = ["AAA", "BBB", "CCC", "DDD", "EEE", "VCB", "BID", "CTG"]


@pytest.fixture(scope="module")
def dl_gia_lap(tmp_path_factory):
    d = tmp_path_factory.mktemp("vnstock")
    rng = np.random.default_rng(4031)
    thang = pd.period_range("2016-01", "2021-06", freq="M")
    gia, tk = [], []
    for i, m in enumerate(MA):
        p = 20_000 * np.cumprod(1 + rng.normal(0.01 + 0.002 * i, 0.06, len(thang)))
        for k, t in enumerate(thang):
            gia.append({"Ma": m, "Thang": str(t), "Gia_dc_dau": p[k] * 0.99, "Gia_dc_cuoi": p[k], "Gia_tho_cuoi": p[k]})
            tk.append({"Ma": m, "Thang": str(t), "So_phien_gd": 20, "Gtgd_trung_vi_ty": 50 + i})
    pd.DataFrame(gia).to_csv(d / "gia_thang.csv", index=False)
    pd.DataFrame(tk).to_csv(d / "thanh_khoan.csv", index=False)
    v = 600 * np.cumprod(1 + rng.normal(0.008, 0.04, len(thang)))
    pd.DataFrame({"Thang": [str(t) for t in thang], "VNINDEX": v}).to_csv(d / "chi_so.csv", index=False)
    pd.DataFrame({"Thang": [str(t) for t in thang], "Rf_nam": 3.0}).to_csv(d / "rf.csv", index=False)
    bc = []
    for i, m in enumerate(MA):
        for q in pd.period_range("2015Q1", "2021Q1", freq="Q"):
            bc.append({"Ma": m, "Nam": q.year, "Quy": q.quarter, "LNST": 1e11 * (1 + 0.05 * i) * (1.03 ** (q.ordinal % 40)),
                       "VCSH": 2e12 * (1 + 0.1 * i), "TongTS": 1e13, "NoVay": 1e12 * (i % 3), "SoCP": 1e8})
    pd.DataFrame(bc).to_csv(d / "bctc_quy.csv", index=False)
    cfg = copy.deepcopy(doc_cau_hinh())
    cfg["che_do"] = "vnstock"
    cfg["du_lieu"]["thu_muc_vnstock"] = str(d)
    cfg["ro_vn30"] = MA
    cfg["ngan_hang"] = ["VCB", "BID", "CTG"]
    cfg["nganh"] = {"Ngân hàng": ["VCB", "BID", "CTG"], "Khác": MA[:5]}
    return cfg, nap_vnstock(cfg)


def test_cham_du_ba_nhom(dl_gia_lap):
    cfg, dl = dl_gia_lap
    B = cham_diem(dl, cfg, "2020-12")
    co = B[B.DiemTong.notna()]
    assert len(co) == len(MA)
    assert co.DiemChatLuong.notna().all() and co.DiemDinhGia.notna().all()
    assert (co.GhiChuDiem == "").all()
    assert set(B.loc[["VCB", "BID", "CTG"], "Nhom"]) == {"Ngân hàng"}


def test_tu_van_va_kiem_thu(dl_gia_lap):
    cfg, dl = dl_gia_lap
    kq = tu_van(dl, cfg, "2020-12", "Tăng trưởng", 0.2, 100_000_000)
    assert kq["tien_mat"] >= 0
    df = chay(dl, cfg, "Cân bằng", "B2", "2019-01", "2020-12", 100_000_000)
    ct = chi_tieu(df, 100_000_000)
    assert ct["SoThang"] == 24 and np.isfinite(ct["LoiSuatLuyKe"])
    # H tháng m = phiên đầu m tới phiên đầu m+1
    g = pd.read_csv(os.path.join(cfg["du_lieu"]["thu_muc_vnstock"], "gia_thang.csv"))
    a = g[(g.Ma == "AAA") & (g.Thang.isin(["2020-05", "2020-06"]))].Gia_dc_dau.values
    assert dl.H.loc["2020-05", "AAA"] == pytest.approx(a[1] / a[0] - 1)
