# Robo-advisor VN30 (MFF4031 – Đề tài 4)

Web mô phỏng phân bổ giữa cổ phiếu VN30 và tiền mặt theo hồ sơ rủi ro, theo đề cương nhóm đã chốt.
Sản phẩm học tập, không phải khuyến nghị đầu tư.

## Cấu trúc

| Tệp | Khâu | Nội dung |
|---|---|---|
| `cau_hinh.yaml` | – | Mọi tham số: rổ, ngưỡng, trần hồ sơ, phí, thuế, độ trễ BCTC, kỳ kiểm định |
| `loi/du_lieu.py` | 1–2 | Đọc tệp học phần hoặc dữ liệu vnstock, chuẩn hoá về R, R_kb, H, V, Rf |
| `loi/kiem_dl.py` | 2 | Kiểm lợi suất bất thường, bảng độ phủ, mốc Rm/Rf |
| `loi/ho_so.py` | – | Bảng hỏi hai trục, xếp hồ sơ (mục 3.1) |
| `loi/chien_luoc.py` | 3–4 | Cổng dữ liệu, chỉ tiêu BCTC theo độ trễ, điểm 40/30/30 (mục 3.2) |
| `loi/danh_muc.py` | 6 | Trần theo hồ sơ, MA10, VaR, lô chẵn/lẻ, tư vấn, B0–B3 (mục 3.3–3.4, 4.2) |
| `loi/may_tinh.py` | – | Máy tính lãi/lỗ một giao dịch (mục 3.5) |
| `loi/kiem_thu.py` | – | Kiểm thử cuốn chiếu, chỉ tiêu, hậu kiểm VaR (mục 4.1–4.3) |
| `loi/moc_hoc_phan.py` | – | Mốc slide Buổi 5: RS, giá/đỉnh, MA10, công tắc M, CASI |
| `chay_pipeline.py` | – | Chạy một mạch, ghi `ket_qua/` và `nhat_ky/` |
| `app.py` | 5 | Giao diện Streamlit: Tư vấn, Sàng lọc và tra cứu, Kiểm định và phương pháp |
| `du_lieu/keo_vnstock.py` | 1 | Kéo dữ liệu VN30 bằng vnstock (chạy trên máy có mạng) |
| `tests/` | – | 33 bài kiểm nghiệm thu |

## Chạy

Windows:
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
python chay_pipeline.py
streamlit run app.py
```
macOS/Linux: thay dòng thứ hai bằng `source .venv/bin/activate`.

## Hai chế độ dữ liệu

1. `che_do: hoc_phan` (mặc định). Đặt `Ri, Rm, Rf 3 sàn.xlsx` vào `du_lieu/`. Tệp có lợi suất tháng 2016–2020,
   15/30 mã của rổ VN30 kỳ 07/2025. Không có BCTC, thanh khoản và giá thật, nên chỉ chấm được nhóm động lượng
   (trọng số được chia lại, có ghi chú trên màn hình). Giá quy ra cổ phiếu là giá giả định của học phần
   (`gia_gia_dinh.csv`). Kiểm thử 01/2019–12/2020, năm 2020 là ngoài mẫu minh họa.
2. `che_do: vnstock`. Chạy `python du_lieu/keo_vnstock.py`, điền `du_lieu/vnstock/rf.csv` (TPCP 10 năm từ 2021),
   kiểm tên cột và đơn vị, rồi đổi `che_do: vnstock`. Kiểm thử 01/2019–11/2026, ngoài mẫu từ 12/2025.
   Mã của chế độ này đã chạy qua bộ CSV giả lập trong `tests/test_che_do_vnstock.py`, chưa chạy với dữ liệu thật.

Tệp CASI của Buổi 5: đặt `MFF4031_Buoi05_SoLieuMoPhong_CASI_20261211.csv` vào `du_lieu/` thì pipeline tự chấm mốc CASI.
Kiểm lại tên hai cột doanh thu trong `cau_hinh.yaml > casi`.

## Việc còn mở

- Đối chiếu danh sách `ro_vn30` với công bố HOSE kỳ 07/2025.
- Phân ngành trong `cau_hinh.yaml` là tạm; chế độ vnstock thay bằng ICB.
- vnstock chỉ trả giá điều chỉnh: `Gia_tho_cuoi` đang tạm bằng giá điều chỉnh, cần nguồn giá thô cho định giá và số lô.
- Đưa lên Internet: tạo kho GitHub riêng tư, đẩy mã, vào share.streamlit.io chọn kho và `app.py`.

## Khai báo công cụ AI

Mã được dựng với trợ giúp của Claude (Anthropic). Nhóm tự chạy lại `pytest` và kiểm các mốc trước khi dùng.
