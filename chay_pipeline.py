"""Chạy một mạch: nạp dữ liệu -> kiểm dữ liệu -> chấm điểm -> tư vấn 4 hồ sơ mẫu -> kiểm thử B0-B3 -> hậu kiểm VaR.

Kết quả ghi vào ket_qua/, nhật ký vào nhat_ky/. Không sửa tệp dữ liệu gốc.
Chạy:  python chay_pipeline.py
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os

import pandas as pd

from loi.chien_luoc import cham_diem
from loi.danh_muc import tu_van
from loi.du_lieu import GOC, doc_cau_hinh, duong_dan, nap
from loi.ho_so import TraLoi, xep_ho_so
from loi.kiem_dl import bang_do_phu, kiem_loi_suat, kiem_moc_thi_truong
from loi.kiem_thu import PHUONG_AN, chay, chi_tieu, hau_kiem_var
from loi.moc_hoc_phan import cham_casi, gia_tren_dinh, ma10, rs_demo, so_thang_M_tat

HO_SO_MAU = {  # Bảng 10 của đề cương: cùng vốn 100 triệu
    "A - cần vốn sau 2 năm": TraLoi(24, 6, 3, 0.20, 3),
    "B - cần vốn sau 4 năm": TraLoi(48, 5, 3, 0.12, 2),
    "C - cần vốn sau 8 năm": TraLoi(96, 6, 3, 0.20, 3),
    "D - cần vốn sau 8 tháng": TraLoi(8, 6, 3, 0.20, 3),
}


def main(cau_hinh: str = "cau_hinh.yaml"):
    cfg = doc_cau_hinh(cau_hinh)
    kq_dir, nk_dir = os.path.join(GOC, "ket_qua"), os.path.join(GOC, "nhat_ky")
    os.makedirs(kq_dir, exist_ok=True)
    os.makedirs(nk_dir, exist_ok=True)
    nk_file = os.path.join(nk_dir, f"chay_{dt.datetime.now():%Y%m%d_%H%M%S}.log")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[logging.FileHandler(nk_file, encoding="utf-8"), logging.StreamHandler()], force=True)
    log = logging.getLogger("pipeline")
    log.info("Tham số: %s", json.dumps({k: cfg[k] for k in ["che_do", "cua_so_thang", "trong_so", "so_ma", "ho_so",
                                                             "ma10", "chi_phi", "do_tre_bctc", "von_mau"]},
                                        ensure_ascii=False))

    dl = nap(cfg)
    for d in dl.nhat_ky:
        log.info(d)
    ky = cfg["ky_kiem_dinh"][dl.che_do]
    von = cfg["von_mau"]
    t_cuoi = pd.Period(ky["ket_thuc"], "M")

    # Kiểm dữ liệu và độ phủ
    for c in kiem_loi_suat(dl.R, cfg["ro_vn30"]):
        log.info("Kiểm dữ liệu: %s", c)
    phu = bang_do_phu(dl.R, cfg["ro_vn30"], cfg["cua_so_thang"],
                      pd.period_range(pd.Period(ky["bat_dau"], "M") - 1, t_cuoi, freq="M"))
    phu.to_csv(os.path.join(kq_dir, "do_phu.csv"), index=False, encoding="utf-8-sig")
    log.info("Độ phủ tháng cuối: %s", phu.iloc[-1].to_dict())

    # Mốc học phần
    if dl.che_do == "hoc_phan":
        moc = kiem_moc_thi_truong(dl.V, dl.rf)
        moc.update({"RS_ACB_12_2020": float(rs_demo(dl.R, "2020-12")["ACB"]),
                    "GanDinh_ACB_12_2020": float(gia_tren_dinh(dl.R, "2020-12")["ACB"]),
                    "MA10_12_2020": ma10(dl.V, "2020-12"), "MA10_3_2020": ma10(dl.V, "2020-03"),
                    "RS_ACB_3_2020": float(rs_demo(dl.R, "2020-03")["ACB"]), "So_thang_M_tat": so_thang_M_tat(dl.V)})
        casi = cham_casi(duong_dan(cfg["du_lieu"]["tep_casi"]), cfg["casi"])
        if casi:
            moc.update({f"CASI_{k}": v for k, v in casi.items()})
        else:
            log.info("Chưa có tệp CASI trong du_lieu/: bỏ qua mốc CASI.")
        pd.Series(moc).to_csv(os.path.join(kq_dir, "moc_hoc_phan.csv"), header=["GiaTri"], encoding="utf-8-sig")
        log.info("Mốc học phần: %s", {k: round(float(v), 4) for k, v in moc.items() if v is not None})

    # Bảng điểm tháng cuối
    B = cham_diem(dl, cfg, t_cuoi)
    B.to_csv(os.path.join(kq_dir, f"bang_diem_{t_cuoi}.csv"), encoding="utf-8-sig")
    log.info("Tháng %s: %d mã qua cổng, %d mã có điểm.", t_cuoi, int(B.DuDieuKien.sum()), int(B.DiemTong.notna().sum()))

    # Tư vấn 4 hồ sơ mẫu
    hang = []
    for ten, tl in HO_SO_MAU.items():
        hs = xep_ho_so(tl)
        kq = tu_van(dl, cfg, t_cuoi, hs["ho_so"], tl.lo_chap_nhan, von)
        dm = kq["danh_muc"]
        hang.append({"HoSoMau": ten, "HoSo": hs["ho_so"], "CauQuyetDinh": "; ".join(hs["cau_quyet_dinh"]),
                     "TranCP": kq.get("ngan_sach_cp"), "SoMa": len(dm),
                     "DanhMuc": " ".join(f"{m}:{int(r.SoCP)}cp" for m, r in dm.iterrows()),
                     "TienMat": kq["tien_mat"], "VaR95_dong": kq.get("kich_ban", {}).get("VaR95_dong"),
                     "XauP10_dong": kq.get("kich_ban", {}).get("P10", float("nan")) * von,
                     "CoSoP50_dong": kq.get("kich_ban", {}).get("P50", float("nan")) * von,
                     "TotP90_dong": kq.get("kich_ban", {}).get("P90", float("nan")) * von,
                     "CanhBao": " | ".join(kq["canh_bao"])})
        if not dm.empty:
            dm.to_csv(os.path.join(kq_dir, f"danh_muc_{ten[0]}.csv"), encoding="utf-8-sig")
    tv = pd.DataFrame(hang)
    tv.to_csv(os.path.join(kq_dir, "tu_van_ho_so_mau.csv"), index=False, encoding="utf-8-sig")
    log.info("Tư vấn hồ sơ mẫu:\n%s", tv[["HoSoMau", "HoSo", "SoMa", "TienMat"]].to_string(index=False))

    # Kiểm thử B0-B3 theo từng hồ sơ
    bang_diem, tong = {}, []
    for ho_so in cfg["ho_so"]:
        for pa in PHUONG_AN:
            df = chay(dl, cfg, ho_so, pa, ky["bat_dau"], ky["ket_thuc"], von, bang_diem)
            df.to_csv(os.path.join(kq_dir, f"kiem_thu_{ho_so}_{pa}.csv"), index=False, encoding="utf-8-sig")
            for giai_doan, d in [("Toàn kỳ", df), ("Ngoài mẫu", df[df.Thang >= ky["ngoai_mau_tu"]])]:
                ct = chi_tieu(d.reset_index(drop=True), von if giai_doan == "Toàn kỳ" else
                              float(df[df.Thang < ky["ngoai_mau_tu"]].NAV.iloc[-1]))
                tong.append({"HoSo": ho_so, "PhuongAn": pa, "GiaiDoan": giai_doan, **ct,
                             "SoKyDungB2": int(df.Co.str.contains("dùng B2").sum()) if pa == "B3" else None})
        hk = hau_kiem_var(dl, cfg, ho_so, "B2", ky["bat_dau"], ky["ket_thuc"], bang_diem)
        hk.to_csv(os.path.join(kq_dir, f"hau_kiem_var_{ho_so}.csv"), index=False, encoding="utf-8-sig")
        log.info("Hậu kiểm VaR %s (B2): %d/%d tháng vượt.", ho_so, int(hk.Vuot.sum()), len(hk))
    # Tham chiếu thị trường: VN-Index (chỉ số giá, chưa gồm cổ tức và phí) trên cùng lịch
    ref = chay(dl, cfg, "Thận trọng", "B0", ky["bat_dau"], ky["ket_thuc"], von, bang_diem)[["Thang", "VNIndex", "Rf"]]
    ref = ref.assign(LoiSuat=ref.VNIndex, NAV=von * (1 + ref.VNIndex).cumprod(), ChiPhi_dong=0.0, VongQuay=0.0,
                     TyTrongCP=1.0, SoMa=1)
    for giai_doan, d in [("Toàn kỳ", ref), ("Ngoài mẫu", ref[ref.Thang >= ky["ngoai_mau_tu"]])]:
        v0 = von if giai_doan == "Toàn kỳ" else float(ref[ref.Thang < ky["ngoai_mau_tu"]].NAV.iloc[-1])
        tong.append({"HoSo": "Tham chiếu", "PhuongAn": "VN-Index", "GiaiDoan": giai_doan,
                     **chi_tieu(d.reset_index(drop=True), v0)})
    th = pd.DataFrame(tong)
    th.to_csv(os.path.join(kq_dir, "tong_hop_kiem_thu.csv"), index=False, encoding="utf-8-sig")
    log.info("Tổng hợp kiểm thử:\n%s", th[th.GiaiDoan == "Toàn kỳ"][
        ["HoSo", "PhuongAn", "LoiSuatLuyKe", "BienDongNam", "Sharpe", "SutGiamToiDa", "TyTrongCP_TB"]]
        .round(4).to_string(index=False))
    log.info("Xong. Nhật ký: %s", nk_file)
    return th


if __name__ == "__main__":
    main()
