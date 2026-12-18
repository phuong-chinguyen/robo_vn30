"""Kéo dữ liệu VN30 bằng vnstock về du_lieu/vnstock/ theo khuôn mà loi/du_lieu.py::nap_vnstock đọc.

CHƯA CHẠY THỬ trong môi trường dựng mã (không có mạng). API vnstock hay đổi tên hàm và tên cột:
chạy trên máy nhóm, đọc cảnh báo in ra, sửa bảng TEN_COT nếu cần. Không sửa tay các CSV đầu ra.

Chạy:  python du_lieu/keo_vnstock.py --tu 2016-01-01 --den 2026-11-30
Đầu ra:
  gia_thang.csv   Ma, Thang, Gia_dc_dau, Gia_dc_cuoi, Gia_tho_cuoi        (đồng)
  thanh_khoan.csv Ma, Thang, So_phien_gd, Gtgd_trung_vi_ty               (20 phiên cuối tháng)
  chi_so.csv      Thang, VNINDEX                                          (đóng cửa cuối tháng)
  bctc_quy.csv    Ma, Nam, Quy, LNST, VCSH, TongTS, NoVay, SoCP           (số từng quý, đồng)
  nganh.csv       Ma, Nganh
  rf.csv          Thang, Rf_nam  (%/năm) -> TỰ ĐIỀN từ HNX hoặc nguồn TPCP 10 năm; script chỉ tạo khuôn trống
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import pandas as pd

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
from loi.du_lieu import doc_cau_hinh  # noqa: E402

RA = os.path.join(GOC, "du_lieu", "vnstock")

# Tên cột ứng viên trong báo cáo của vnstock (sửa nếu phiên bản của nhóm khác)
TEN_COT = {
    "LNST": ["Lợi nhuận sau thuế của Cổ đông công ty mẹ (đồng)", "Lợi nhuận sau thuế của cổ đông công ty mẹ",
             "Cổ đông của Công ty mẹ", "post_tax_profit", "share_holder_income"],
    "VCSH": ["VỐN CHỦ SỞ HỮU (đồng)", "Vốn chủ sở hữu", "owner_equity", "equity"],
    "TongTS": ["TỔNG CỘNG TÀI SẢN (đồng)", "Tổng cộng tài sản", "total_asset", "asset"],
    "NoVay": ["Vay và nợ thuê tài chính ngắn hạn (đồng)", "Vay ngắn hạn", "short_debt"],
    "NoVayDH": ["Vay và nợ thuê tài chính dài hạn (đồng)", "Vay dài hạn", "long_debt"],
    "SoCP": ["Số CP lưu hành (Triệu CP)", "Số cổ phiếu lưu hành", "outstanding_share"],
}


def chon_cot(df: pd.DataFrame, khoa: str):
    for c in TEN_COT[khoa]:
        for col in df.columns:
            ten = " ".join(map(str, col)) if isinstance(col, tuple) else str(col)
            if ten.strip().lower() == c.lower() or c.lower() in ten.lower():
                return df[col]
    print(f"  ! Không thấy cột {khoa}; xem df.columns và thêm tên vào TEN_COT.")
    return pd.Series(float("nan"), index=df.index)


def gia_ngay(Vnstock, ma: str, tu: str, den: str) -> pd.DataFrame:
    d = Vnstock().stock(symbol=ma, source="VCI").quote.history(start=tu, end=den, interval="1D")
    d["time"] = pd.to_datetime(d["time"])
    # VCI trả giá nghìn đồng, đã điều chỉnh. Giá thô không có sẵn: tạm dùng giá điều chỉnh và ghi rõ trong thuyết minh.
    d["close"] = d["close"].astype(float) * 1000
    d["gtgd"] = d["close"] * d["volume"].astype(float)
    return d.sort_values("time")


def tong_hop_thang(ma: str, d: pd.DataFrame, so_phien: int) -> tuple[list, list]:
    gia, tk = [], []
    for thang, g in d.groupby(d.time.dt.to_period("M")):
        gia.append({"Ma": ma, "Thang": str(thang), "Gia_dc_dau": g.close.iloc[0], "Gia_dc_cuoi": g.close.iloc[-1],
                    "Gia_tho_cuoi": g.close.iloc[-1]})
        cuoi = d[d.time <= g.time.iloc[-1]].tail(so_phien)
        co_gd = cuoi[cuoi.volume > 0]
        tk.append({"Ma": ma, "Thang": str(thang), "So_phien_gd": len(co_gd),
                   "Gtgd_trung_vi_ty": float(co_gd.gtgd.median() / 1e9) if len(co_gd) else 0.0})
    return gia, tk


def bctc_quy(Vnstock, ma: str) -> pd.DataFrame:
    f = Vnstock().stock(symbol=ma, source="VCI").finance
    kq = f.income_statement(period="quarter", lang="vi")
    cd = f.balance_sheet(period="quarter", lang="vi")
    cs = f.ratio(period="quarter", lang="vi")
    for df in (kq, cd, cs):
        df.columns = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in df.columns]
    # Giả định báo cáo quý của VCI là số từng quý (không lũy kế); nếu là lũy kế thì phải trừ lùi trước khi lưu.
    a =pd.DataFrame({"Nam": kq.filter(like="Năm").iloc[:, 0], "Quy": kq.filter(like="Kỳ").iloc[:, 0],
                      "LNST": chon_cot(kq, "LNST")})
    b = pd.DataFrame({"Nam": cd.filter(like="Năm").iloc[:, 0], "Quy": cd.filter(like="Kỳ").iloc[:, 0],
                      "VCSH": chon_cot(cd, "VCSH"), "TongTS": chon_cot(cd, "TongTS"),
                      "NoVay": chon_cot(cd, "NoVay").fillna(0) + chon_cot(cd, "NoVayDH").fillna(0)})
    c = pd.DataFrame({"Nam": cs.filter(like="Năm").iloc[:, 0], "Quy": cs.filter(like="Kỳ").iloc[:, 0],
                      "SoCP": chon_cot(cs, "SoCP") * 1e6})
    out = a.merge(b, on=["Nam", "Quy"], how="inner").merge(c, on=["Nam", "Quy"], how="left")
    out.insert(0, "Ma", ma)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tu", default="2016-01-01")
    ap.add_argument("--den", default="2026-11-30")
    a = ap.parse_args()
    from vnstock import Listing, Vnstock
    cfg = doc_cau_hinh()
    os.makedirs(RA, exist_ok=True)
    G, T, BC = [], [], []
    for ma in cfg["ro_vn30"]:
        print("Kéo", ma)
        try:
            d = gia_ngay(Vnstock, ma, a.tu, a.den)
            g, t = tong_hop_thang(ma, d, cfg["thanh_khoan"]["so_phien"])
            G += g; T += t
        except Exception as e:
            print(f"  ! Lỗi giá {ma}: {e}")
        try:
            BC.append(bctc_quy(Vnstock, ma))
        except Exception as e:
            print(f"  ! Lỗi BCTC {ma}: {e}")
        time.sleep(1.0)   # tránh bị chặn vì gọi quá nhanh
    pd.DataFrame(G).to_csv(os.path.join(RA, "gia_thang.csv"), index=False, encoding="utf-8")
    pd.DataFrame(T).to_csv(os.path.join(RA, "thanh_khoan.csv"), index=False, encoding="utf-8")
    if BC:
        pd.concat(BC).to_csv(os.path.join(RA, "bctc_quy.csv"), index=False, encoding="utf-8")
    vn = gia_ngay(Vnstock, "VNINDEX", a.tu, a.den)
    vn["close"] = vn["close"] / 1000   # chỉ số không nhân 1000
    pd.DataFrame({"Thang": vn.groupby(vn.time.dt.to_period("M")).close.last().index.astype(str),
                  "VNINDEX": vn.groupby(vn.time.dt.to_period("M")).close.last().values}) \
        .to_csv(os.path.join(RA, "chi_so.csv"), index=False, encoding="utf-8")
    try:
        ng = Listing().symbols_by_industries()
        cot = [c for c in ng.columns if "icb_name2" in c or "icb_name3" in c]
        ng = ng[ng["symbol"].isin(cfg["ro_vn30"])][["symbol", cot[0]]]
        ng.columns = ["Ma", "Nganh"]
        ng.to_csv(os.path.join(RA, "nganh.csv"), index=False, encoding="utf-8")
    except Exception as e:
        print(f"  ! Lỗi ngành: {e}. Dùng phân ngành tạm trong cau_hinh.yaml.")
    p_rf = os.path.join(RA, "rf.csv")
    if not os.path.exists(p_rf):
        pd.DataFrame({"Thang": [str(m) for m in pd.period_range("2021-01", a.den[:7], freq="M")], "Rf_nam": ""}) \
            .to_csv(p_rf, index=False, encoding="utf-8")
        print("Đã tạo khuôn rf.csv: điền lợi suất TPCP 10 năm (%/năm) bình quân từng tháng từ 2021.")
    print("Xong. Kiểm lại số dòng, tên cột và đơn vị trước khi đặt che_do: vnstock trong cau_hinh.yaml.")


if __name__ == "__main__":
    main()
