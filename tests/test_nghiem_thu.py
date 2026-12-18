"""Bộ kiểm nghiệm thu. Mốc lấy từ slide Buổi 5 và đề cương mục 4.4-4.5. Không sửa con số mốc để bài kiểm qua."""
import copy

import numpy as np
import pandas as pd
import pytest

from loi.chien_luoc import cham_diem, chi_tieu_bctc, diem_phan_vi, dong_luong
from loi.danh_muc import muc_tieu, quy_ra_co_phieu, tu_van, var95
from loi.du_lieu import doc_cau_hinh, nap
from loi.ho_so import TraLoi, xep_ho_so
from loi.kiem_dl import kiem_moc_thi_truong
from loi.may_tinh import lai_lo
from loi.moc_hoc_phan import gia_tren_dinh, ma10, rs_demo, so_thang_M_tat


@pytest.fixture(scope="module")
def cfg():
    return doc_cau_hinh()


@pytest.fixture(scope="module")
def dl(cfg):
    return nap(cfg)


# ---------- 1. Đọc dữ liệu học phần ----------
def test_doc_ri_rm_rf(dl):
    assert dl.R.shape == (60, 784)
    assert dl.R.index.is_monotonic_increasing
    assert dl.R.loc["2020-12", "ACB"] == pytest.approx(0.0293, abs=1e-4)
    moc = kiem_moc_thi_truong(dl.V, dl.rf)
    assert moc["Rm_12_2020"] == pytest.approx(0.1005, abs=5e-4)
    assert moc["Rm_nam_2020"] == pytest.approx(0.149, abs=5e-4)
    assert moc["Rf_12_2020"] == pytest.approx(0.00196, abs=1e-5)
    assert dl.rm_tep.loc["2020-12"] == pytest.approx(0.0942, abs=5e-4)   # cột Rm ghi sẵn theo quy ước khác


# ---------- 2. Chỉ báo giá của bài giảng ----------
def test_moc_acb_12_2020(dl):
    assert rs_demo(dl.R, "2020-12")["ACB"] == 59
    assert gia_tren_dinh(dl.R, "2020-12")["ACB"] == pytest.approx(0.923, abs=5e-4)
    assert ma10(dl.V, "2020-12") == pytest.approx(873.89, abs=0.01)
    assert dl.V.loc["2020-12"] == pytest.approx(1103.87)


def test_moc_3_2020_va_cong_tac_M(dl):
    assert dl.V.loc["2020-03"] == pytest.approx(662.5, abs=0.1)
    assert ma10(dl.V, "2020-03") == pytest.approx(933.4, abs=0.1)
    assert rs_demo(dl.R, "2020-03")["ACB"] == 25
    assert gia_tren_dinh(dl.R, "2020-03")["ACB"] == pytest.approx(0.62, abs=0.005)
    assert so_thang_M_tat(dl.V) == 18


# ---------- 3. Hồ sơ A, B, C, D (Bảng 10) ----------
@pytest.mark.parametrize("thang,du_phong,lo,phan_ung,ky_vong", [
    (24, 6, 0.20, 3, "Thận trọng"),
    (48, 5, 0.12, 2, "Cân bằng"),
    (96, 6, 0.20, 3, "Tăng trưởng"),
    (8, 6, 0.20, 3, "Tạm dừng"),
])
def test_ho_so(thang, du_phong, lo, phan_ung, ky_vong):
    kq = xep_ho_so(TraLoi(thang, du_phong, 3, lo, phan_ung))
    assert kq["ho_so"] == ky_vong
    if ky_vong == "Tạm dừng":
        assert kq["cau_quyet_dinh"] == ["Câu 1. Thời hạn cần vốn"]


# ---------- 4. Máy tính giao dịch (mục 4.4) ----------
def test_may_tinh_lo_chan():
    a = lai_lo(100_000_000, 50_000, 52_000, co_tuc=500)
    assert a["SoCP"] == 1900
    assert a["ChiMua"] == pytest.approx(95_142_500)
    assert a["TienMatConLai"] == pytest.approx(4_857_500)
    assert a["LaiRong"] == pytest.approx(4_313_000)
    assert a["TySuatTrenTongVon"] == pytest.approx(0.04313)
    b = lai_lo(100_000_000, 50_000, 48_000, co_tuc=500)
    assert b["LaiRong"] == pytest.approx(-3_268_000)


def test_lo_le_fpt_vnm_mwg():
    gia = pd.Series({"FPT": 46_300, "VNM": 54_000, "MWG": 69_700})
    w = pd.Series(0.10 / 3, index=gia.index)
    chan, _ = quy_ra_co_phieu(w, gia, 100_000_000, 0.0015, 100, cho_phep_le=False)
    assert (chan.SoCP == 0).all()
    le, tien = quy_ra_co_phieu(w, gia, 100_000_000, 0.0015, 100, cho_phep_le=True)
    assert le.SoCP.tolist() == [71, 61, 47]
    assert (le.GiaTri + le.PhiMua).sum() == pytest.approx(9_871_986, abs=1)
    assert tien >= 0


# ---------- 5. Điểm phân vị ----------
def test_diem_phan_vi():
    s = diem_phan_vi(pd.Series({"A": 3.0, "B": 2.0, "C": 1.0}), cao_la_tot=True)
    assert s.tolist() == [100, 50, 0]
    s = diem_phan_vi(pd.Series({"A": 1.0, "B": 1.0, "C": 3.0}), cao_la_tot=False)
    assert s["A"] == s["B"] == 75 and s["C"] == 0
    assert diem_phan_vi(pd.Series({"A": 1.0}), True).isna().all()


# ---------- 6. Không nhìn trước ----------
def test_khong_nhin_truoc(dl, cfg):
    t = "2019-12"
    goc = muc_tieu(dl, cfg, t, "Cân bằng", "B2")["w"]
    dl2 = copy.copy(dl)
    R2 = dl.R.copy()
    R2.loc["2020-01":] = R2.loc["2020-01":] * -3 + 0.5
    dl2.R = dl2.R_kb = dl2.H = R2
    sau = muc_tieu(dl2, cfg, t, "Cân bằng", "B2")["w"]
    pd.testing.assert_series_equal(goc, sau)


def test_dong_luong_12_1(dl):
    t = pd.Period("2020-12", "M")
    ky_vong = (1 + dl.R.loc["2020-01":"2020-11", "FPT"]).prod() - 1
    assert dong_luong(dl.R[["FPT"]], t)["FPT"] == pytest.approx(ky_vong)


# ---------- 7. Độ trễ BCTC (mục 2.2) ----------
def test_do_tre_bctc(cfg):
    hang = []
    for i, (n, q) in enumerate([(2019, 3), (2019, 4), (2020, 1), (2020, 2), (2020, 3), (2020, 4)]):
        hang.append({"Ma": "XYZ", "Nam": n, "Quy": q, "LNST": 100 + 10 * i, "VCSH": 1000, "TongTS": 5000,
                     "NoVay": 500, "SoCP": 100})
    b = pd.DataFrame(hang)
    gia = pd.Series({"XYZ": 50.0})
    tre = cfg["do_tre_bctc"]
    assert chi_tieu_bctc(b, pd.Period("2020-10", "M"), gia, tre).empty            # Q3/2020 chưa tới 14/11
    assert chi_tieu_bctc(b, pd.Period("2020-11", "M"), gia, tre).loc["XYZ", "KyBCTC"] == "Q3/2020"
    assert chi_tieu_bctc(b, pd.Period("2021-02", "M"), gia, tre).loc["XYZ", "KyBCTC"] == "Q3/2020"
    assert chi_tieu_bctc(b, pd.Period("2021-03", "M"), gia, tre).loc["XYZ", "KyBCTC"] == "Q4/2020"
    r = chi_tieu_bctc(b, pd.Period("2020-11", "M"), gia, tre).loc["XYZ"]
    assert r.ROE == pytest.approx((110 + 120 + 130 + 140) / 1000)
    assert r.TangTruong == pytest.approx(140 / 100 - 1)


# ---------- 8. Ràng buộc danh mục ----------
@pytest.mark.parametrize("ho_so", ["Thận trọng", "Cân bằng", "Tăng trưởng"])
@pytest.mark.parametrize("pa", ["B0", "B1", "B2", "B3"])
def test_rang_buoc(dl, cfg, ho_so, pa):
    hs = cfg["ho_so"][ho_so]
    for t in ["2020-03", "2020-12"]:
        w = muc_tieu(dl, cfg, t, ho_so, pa)["w"]
        assert (w >= -1e-12).all() and (w <= hs["tran_ma"] + 1e-9).all()
        assert w.sum() <= hs["tran_cp"] + 1e-9
        if pa in ("B2", "B3"):
            assert var95(dl.R_kb, w, t, cfg["cua_so_thang"], float(dl.rf.loc[t]), cfg["chi_phi"]["phi"]) \
                <= hs["tran_var"] + 1e-9


def test_ma10_ha_tran(dl, cfg):
    w = muc_tieu(dl, cfg, "2020-03", "Cân bằng", "B2")
    assert not w["tren_MA10"]
    assert w["w"].sum() <= 0.25 + 1e-9


def test_b3_cung_tong_b2(dl, cfg):
    w2 = muc_tieu(dl, cfg, "2020-12", "Tăng trưởng", "B2")["w"]
    w3 = muc_tieu(dl, cfg, "2020-12", "Tăng trưởng", "B3")["w"]
    assert w3.sum() == pytest.approx(w2.sum(), abs=1e-6)


# ---------- 9. Tư vấn: ngành, tạm dừng, tham số không viết cứng ----------
def test_tu_van_nganh_mot_ma(dl, cfg):
    kq = tu_van(dl, cfg, "2020-12", "Cân bằng", 0.12, 100_000_000, nganh="Công nghệ")
    dm = kq["danh_muc"]
    assert list(dm.index) == ["FPT"]
    assert dm.TyTrongThuc.iloc[0] <= 0.15 + 1e-9
    assert kq["tien_mat"] + dm.GiaTri.sum() + dm.PhiMua.sum() == pytest.approx(100_000_000)


def test_tu_van_tam_dung(dl, cfg):
    kq = tu_van(dl, cfg, "2020-12", "Tạm dừng", 0.2, 100_000_000)
    assert kq["danh_muc"].empty and kq["tien_mat"] == 100_000_000


def test_doi_tham_so_thi_ket_qua_doi(dl, cfg):
    c2 = copy.deepcopy(cfg)
    c2["ho_so"]["Cân bằng"]["tran_cp"] = 0.30
    a = muc_tieu(dl, cfg, "2020-12", "Cân bằng", "B1")["w"].sum()
    b = muc_tieu(dl, c2, "2020-12", "Cân bằng", "B1")["w"].sum()
    assert a != b


def test_tu_van_khong_vuot_von_va_var(dl, cfg):
    kq = tu_van(dl, cfg, "2020-12", "Tăng trưởng", 0.20, 100_000_000)
    dm = kq["danh_muc"]
    assert kq["tien_mat"] >= 0
    assert kq["kich_ban"]["VaR95"] <= cfg["ho_so"]["Tăng trưởng"]["tran_var"] + 1e-9
    assert len(dm) >= 3
