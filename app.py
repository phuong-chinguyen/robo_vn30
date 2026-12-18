"""Giao diện Streamlit: Tư vấn | Sàng lọc và tra cứu | Kiểm định và phương pháp (đề cương mục 5.1).

Chạy:  streamlit run app.py
"""
from __future__ import annotations

import io

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from loi.chien_luoc import cham_diem, ly_do_chon, thi_truong
from loi.danh_muc import tu_van
from loi.du_lieu import doc_cau_hinh, nap
from loi.ho_so import DONG_TIEN, PHAN_UNG, TraLoi, xep_ho_so
from loi.kiem_thu import PHUONG_AN, chay, chi_tieu, hau_kiem_var
from loi.may_tinh import lai_lo

st.set_page_config(page_title="Robo-advisor VN30", layout="wide")
MIEN_TRU = ("Ứng dụng phục vụ học tập (MFF4031). Mọi giao dịch là mô phỏng, không phải khuyến nghị đầu tư. "
            "Kết quả quá khứ không bảo đảm kết quả tương lai.")


@st.cache_resource
def tai():
    cfg = doc_cau_hinh()
    return cfg, nap(cfg)


def dong(x: float) -> str:
    return f"{x:,.0f} đ".replace(",", ".")


def pt(x: float, k: int = 1) -> str:
    return "–" if pd.isna(x) else f"{x * 100:.{k}f}%".replace(".", ",")


cfg, dl = tai()
thang_co = [str(m) for m in dl.R.index[cfg["cua_so_thang"] - 1:]]

st.title("Robo-advisor VN30")
st.caption(f"Chế độ dữ liệu: **{'tệp học phần 2016–2020' if dl.che_do == 'hoc_phan' else 'vnstock'}**. "
           f"Rổ tham chiếu VN30 kỳ {cfg['ky_ro']}. " + MIEN_TRU)
if dl.che_do == "hoc_phan":
    st.info("Chế độ học phần: chỉ có lợi suất tháng, nên chỉ chấm được nhóm động lượng; nhóm chất lượng và định giá "
            "được chia lại trọng số. Giá dùng quy ra cổ phiếu là giá giả định của học phần.")

tab_tv, tab_sl, tab_kd = st.tabs(["Tư vấn", "Sàng lọc và tra cứu", "Kiểm định và phương pháp"])

# ======================= TƯ VẤN =======================
with tab_tv:
    c1, c2 = st.columns([1, 2])
    with c1:
        st.subheader("Bảng hỏi")
        von = st.number_input("Vốn đầu tư (đồng)", min_value=1_000_000, value=int(cfg["von_mau"]), step=1_000_000)
        q1 = st.number_input("1. Bao nhiêu tháng nữa cần dùng khoản vốn này?", 0, 600, 48)
        q2 = st.number_input("2. Quỹ dự phòng đủ chi thiết yếu bao nhiêu tháng?", 0.0, 120.0, 5.0, 0.5)
        q3 = st.selectbox("3. Dòng tiền sau chi thiết yếu", list(DONG_TIEN), index=3, format_func=DONG_TIEN.get)
        q4 = st.slider("4. Chấp nhận lỗ tối đa trong một tháng (%)", 0, 40, 12) / 100
        q5 = st.selectbox("5. Nếu danh mục giảm 15% trong tháng, bạn sẽ", list(PHAN_UNG), index=1,
                          format_func=PHAN_UNG.get)
        st.divider()
        nganh = st.selectbox("Ngành quan tâm", ["Toàn rổ"] + sorted(set(dl.nganh.values())))
        muc_tieu = st.number_input("Mục tiêu lợi suất một tháng (%)", 0.0, 20.0, 1.0, 0.1) / 100
        thang = st.selectbox("Tháng phát tín hiệu", thang_co, index=len(thang_co) - 1)
        le = st.toggle("Cho phép mua lô lẻ (1–99 cổ phiếu)", value=cfg["cho_phep_lo_le"])

    hs = xep_ho_so(TraLoi(q1, q2, q3, q4, q5))
    kq = tu_van(dl, cfg, thang, hs["ho_so"], q4, von, None if nganh == "Toàn rổ" else nganh, le,
                muc_tieu_thang=muc_tieu)
    with c2:
        st.subheader(f"Hồ sơ: {hs['ho_so']}")
        a, b, c = st.columns(3)
        a.metric("Khả năng tài chính", hs["tai_chinh"])
        b.metric("Sẵn sàng chịu rủi ro", hs["san_sang"])
        c.metric("Điểm hồ sơ (thấp hơn)", hs["diem"])
        st.caption("Câu quyết định: " + "; ".join(hs["cau_quyet_dinh"]))
        st.dataframe(pd.Series(hs["diem_tung_cau"], name="Điểm"), use_container_width=True)
        tt = kq["thi_truong"]
        st.write(f"VN-Index cuối {thang}: **{tt['V']:,.2f}**, MA10 **{tt['MA10']:,.2f}** → "
                 f"{'trên MA10' if tt['tren_MA10'] else 'không cao hơn MA10, trần cổ phiếu giảm một nửa'}.")
        for cb in kq["canh_bao"]:
            st.warning(cb)
        dm = kq["danh_muc"]
        if not dm.empty:
            x = dm.reset_index()[["Ma", "Nganh", "Gia", "SoCP", "LoChan", "LeLo", "GiaTri", "PhiMua",
                                   "TyTrongMucTieu", "TyTrongThuc", "LyDo"]]
            x.columns = ["Mã", "Ngành", "Giá tham chiếu", "Số CP", "Lô chẵn", "Lô lẻ", "Giá trị", "Phí mua",
                         "Tỷ trọng mục tiêu", "Tỷ trọng thực", "Lý do chọn"]
            st.dataframe(x.style.format({"Giá tham chiếu": dong, "Giá trị": dong, "Phí mua": dong,
                                         "Tỷ trọng mục tiêu": pt, "Tỷ trọng thực": pt}), use_container_width=True)
            ks = kq["kich_ban"]
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Tiền mặt còn lại", dong(kq["tien_mat"]))
            m2.metric("VaR 95% một tháng", dong(ks["VaR95_dong"]), help=f"Ngân sách VaR {pt(kq['ngan_sach_var'])} vốn")
            m3.metric("Tỷ lệ kịch bản lỗ", pt(ks["TyLeAm"], 0))
            m4.metric("Số kịch bản", ks["SoKichBan"])
            st.table(pd.DataFrame({"Kịch bản": ["Xấu (P10)", "Cơ sở (P50)", "Tốt (P90)"],
                                   "Lợi suất trên tổng vốn": [pt(ks["P10"], 2), pt(ks["P50"], 2), pt(ks["P90"], 2)],
                                   "Lãi/lỗ": [dong(ks["P10"] * von), dong(ks["P50"] * von), dong(ks["P90"] * von)]}))
            st.caption("Kịch bản ghép lợi suất cùng tháng lịch sử của các mã trong 36 tháng gần nhất, sau phí mua; "
                       "VaR 95% là phân vị 5% của lợi suất danh mục. Lỗ thực tế có thể lớn hơn VaR.")
            buf = io.BytesIO()
            x.to_csv(buf, index=False, encoding="utf-8-sig")
            st.download_button("Tải bảng lệnh mua (CSV)", buf.getvalue(), f"lenh_mua_{thang}.csv", "text/csv")
        elif hs["ho_so"] != "Tạm dừng":
            st.write("Không có danh mục khả thi ở tháng này. Danh sách theo dõi:")
        if "danh_sach_theo_doi" in kq and dm.empty:
            st.dataframe(kq["danh_sach_theo_doi"][["Nganh", "DongLuong", "DiemTong", "LyDoLoai"]],
                         use_container_width=True)

# ======================= SÀNG LỌC VÀ TRA CỨU =======================
with tab_sl:
    t2 = st.selectbox("Tháng", thang_co, index=len(thang_co) - 1, key="t_sl")
    B = cham_diem(dl, cfg, t2)
    tt = thi_truong(dl.V, pd.Period(t2, "M"), cfg["ma10"]["so_thang"])
    a, b, c, d = st.columns(4)
    a.metric("Mã trong rổ", len(B))
    b.metric("Qua cổng dữ liệu", int(B.DuDieuKien.sum()))
    c.metric("VN-Index", f"{tt['V']:,.2f}")
    d.metric("MA10", f"{tt['MA10']:,.2f}", "trên" if tt["tren_MA10"] else "dưới hoặc bằng")
    cot = ["Nhom", "Nganh", "DuDieuKien", "DongLuong", "DiemDongLuong", "DiemChatLuong", "DiemDinhGia", "DiemTong",
           "KyBCTC", "ROE", "PE", "PB", "GTGD_ty", "LyDoLoai", "GhiChuDiem"]
    st.dataframe(B[[c_ for c_ in cot if c_ in B.columns]].style.format(
        {"DongLuong": pt, "ROE": pt, "DiemDongLuong": "{:.0f}", "DiemChatLuong": "{:.0f}",
         "DiemDinhGia": "{:.0f}", "DiemTong": "{:.0f}"}, na_rep="–"), use_container_width=True)

    st.subheader("Tra cứu một mã")
    ma = st.selectbox("Mã", list(B.index))
    r = B.loc[ma]
    if r.DuDieuKien and pd.notna(r.DiemTong):
        hang = list(B.index).index(ma) + 1
        st.write(f"**{ma}** xếp hạng {hang}/{int(B.DiemTong.notna().sum())}. {ly_do_chon(r)}")
    else:
        st.write(f"**{ma}** chưa được chấm: {r.LyDoLoai or 'thiếu chỉ tiêu'}.")
    if ma in dl.R.columns:
        s = dl.R.loc[:pd.Period(t2, "M"), ma].dropna()
        if len(s):
            gia_dc = (1 + s).cumprod()
            st.line_chart(pd.Series(gia_dc.values, index=s.index.to_timestamp(), name=f"Chỉ số giá quy ước {ma}"))
            st.caption("Dự báo tham chiếu một tháng theo bước ngẫu nhiên: giá tháng kế tiếp bằng giá cuối tháng hiện tại.")

    st.subheader("Máy tính lãi/lỗ một giao dịch")
    k1, k2, k3, k4 = st.columns(4)
    v = k1.number_input("Vốn (đồng)", 1_000_000, value=100_000_000, step=1_000_000, key="mt_von")
    pm = k2.number_input("Giá mua (đồng/CP)", 100, value=50_000, step=100)
    pb = k3.number_input("Giá bán (đồng/CP)", 100, value=52_000, step=100)
    ct = k4.number_input("Cổ tức tiền mặt (đồng/CP)", 0, value=500, step=100)
    le2 = st.toggle("Cho phép lô lẻ", value=False, key="mt_le")
    c_ = cfg["chi_phi"]
    kqm = lai_lo(v, pm, pb, ct, c_["phi"], c_["thue_ban"], c_["thue_co_tuc"], cfg["lo"], le2)
    st.table(pd.DataFrame({"Khoản": ["Số cổ phiếu", "Tiền mua gồm phí", "Tiền mặt còn lại", "Tiền bán sau phí và thuế",
                                     "Cổ tức sau thuế", "Lãi/lỗ ròng", "Tỷ suất trên vốn giải ngân", "Tỷ suất trên tổng vốn"],
                           "Giá trị": [f"{kqm['SoCP']:,}".replace(",", "."), dong(kqm["ChiMua"]),
                                       dong(kqm["TienMatConLai"]), dong(kqm["TienBan"]), dong(kqm["CoTucRong"]),
                                       dong(kqm["LaiRong"]), pt(kqm["TySuatTrenGiaiNgan"], 2),
                                       pt(kqm["TySuatTrenTongVon"], 2)]}))
    st.caption(f"Phí {pt(c_['phi'], 2)} mỗi chiều, thuế bán {pt(c_['thue_ban'], 2)}, thuế cổ tức {pt(c_['thue_co_tuc'], 0)}.")

# ======================= KIỂM ĐỊNH VÀ PHƯƠNG PHÁP =======================
with tab_kd:
    ky = cfg["ky_kiem_dinh"][dl.che_do]
    hs_kd = st.selectbox("Hồ sơ", list(cfg["ho_so"]), index=1)

    @st.cache_data(show_spinner="Đang chạy kiểm thử B0–B3...")
    def kiem_dinh(ho_so: str):
        bd, out = {}, {}
        for pa in PHUONG_AN:
            out[pa] = chay(dl, cfg, ho_so, pa, ky["bat_dau"], ky["ket_thuc"], cfg["von_mau"], bd)
        return out, hau_kiem_var(dl, cfg, ho_so, "B2", ky["bat_dau"], ky["ket_thuc"], bd)

    kqs, hk = kiem_dinh(hs_kd)
    von0 = cfg["von_mau"]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    for pa, df in kqs.items():
        x = pd.PeriodIndex(df.Thang, freq="M").to_timestamp()
        nav = df.NAV / von0
        ax1.plot(x, nav, label=pa)
        ax2.plot(x, nav / nav.cummax().clip(lower=1) - 1, label=pa)
    ref = kqs["B0"]
    ax1.plot(pd.PeriodIndex(ref.Thang, freq="M").to_timestamp(), (1 + ref.VNIndex).cumprod(), "k--", label="VN-Index")
    ax1.plot(pd.PeriodIndex(ref.Thang, freq="M").to_timestamp(), (1 + ref.Rf).cumprod(), ":", color="grey", label="Rf")
    ax1.set_ylabel("Giá trị 1 đồng"); ax1.legend(ncol=6, fontsize=8)
    ax2.set_ylabel("Sụt giảm")
    st.pyplot(fig)

    hang = []
    for pa, df in kqs.items():
        for gd, d in [("Toàn kỳ", df), ("Ngoài mẫu", df[df.Thang >= ky["ngoai_mau_tu"]])]:
            v0 = von0 if gd == "Toàn kỳ" else float(df[df.Thang < ky["ngoai_mau_tu"]].NAV.iloc[-1])
            hang.append({"Phương án": pa, "Giai đoạn": gd, **chi_tieu(d.reset_index(drop=True), v0)})
    tong = pd.DataFrame(hang)
    st.dataframe(tong.style.format({c: pt for c in ["LoiSuatLuyKe", "LoiSuatNam", "BienDongNam", "SutGiamToiDa",
                                                   "VongQuayTB", "TyTrongCP_TB", "VNIndexLuyKe"]}
                                   | {"Sharpe": "{:.2f}", "TongChiPhi_dong": dong}), use_container_width=True)
    st.caption(f"Số kỳ B3 dùng tỷ trọng B2: {int(kqs['B3'].Co.str.contains('dùng B2').sum())}. "
               f"Hậu kiểm VaR (B2): {int(hk.Vuot.sum()) if len(hk) else 0}/{len(hk)} tháng lỗ vượt VaR 95%. "
               "Với số tháng ít, các chỉ tiêu chỉ có ý nghĩa mô tả.")
    with st.expander("Nhật ký tỷ trọng từng tháng"):
        pa_x = st.radio("Phương án", PHUONG_AN, horizontal=True)
        st.dataframe(kqs[pa_x], use_container_width=True)
    with st.expander("Phương pháp, tham số và nguồn dữ liệu"):
        st.markdown(
            "- **Hồ sơ:** khả năng tài chính = điểm thấp nhất câu 1–3; sẵn sàng = điểm thấp nhất câu 4–5; hồ sơ lấy điểm thấp hơn.\n"
            "- **Chọn mã:** điểm 40% chất lượng, 30% định giá, 30% động lượng 12–1, xếp phân vị trong nhóm ngân hàng và phi tài chính.\n"
            "- **Giải ngân:** chia đều tối đa 5 mã trong trần cổ phiếu và trần mỗi mã; VN-Index ≤ MA10 thì trần cổ phiếu còn một nửa; "
            "hạ giải ngân theo lưới 1 điểm phần trăm tới khi VaR 95% không vượt ngân sách.\n"
            "- **Đối chứng:** B0 chia đều mọi mã đủ điều kiện, B1 xếp hạng, B2 thêm MA10 và VaR, B3 phương sai tối thiểu Ledoit–Wolf.\n"
            f"- **Dữ liệu:** {' '.join(dl.nhat_ky)}")
        st.json({k: cfg[k] for k in ["trong_so", "so_ma", "ho_so", "ma10", "chi_phi", "do_tre_bctc", "cua_so_thang"]})

st.divider()
st.caption(MIEN_TRU)
