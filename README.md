# Phân tích mạng lưới tương tác bình luận bóng đá trên YouTube (SNA)

## Thông tin tiểu luận

| Mục | Nội dung |
| --- | --- |
| **Đề tài** | Phân tích mạng lưới tương tác bình luận bóng đá Việt Nam trên YouTube |
| **Học phần** | Phân tích mạng xã hội |
| **Sinh viên thực hiện** | Nguyễn Thị Cúc |
| **MSSV** | 1001260001 |
| **Giảng viên hướng dẫn** | Phạm Nguyễn Huy Phương |

---

## 1. Mô tả bài toán & Mô hình mạng

Dự án áp dụng phương pháp **Phân tích Mạng Xã hội (Social Network Analysis – SNA)** để khảo sát cấu trúc tương tác giữa người dùng trong phần bình luận các video bóng đá Việt Nam trên YouTube.

- **Loại mạng:** Mạng người dùng – người dùng, **có hướng (directed)** và **có trọng số (weighted)**.
- **Nút (Node):** Tài khoản bình luận đã được ẩn danh bằng hàm băm SHA-256 (`U_xxxxxxxxxx`).
- **Cạnh (Edge):** Cạnh có hướng `A → B` biểu thị tài khoản `A` trả lời bình luận của `B` (hoặc nhắc `@tên` của `B` trong chuỗi phản hồi).
- **Trọng số (Weight):** Tổng số lượt `A` trả lời `B`.

---

## 2. Tóm tắt dữ liệu & Kết quả chính

### Làm sạch dữ liệu (Việc 1)

| Bước | Mô tả | Bình luận còn lại | Lượt trả lời | Số tài khoản | Bị loại |
| :---: | --- | ---: | ---: | ---: | ---: |
| 0 | Dữ liệu thô thu thập từ 11 video YouTube | 40.789 | 8.641 | 31.590 | 0 |
| 1 | Loại bình luận trùng mã `comment_id` | 40.647 | 8.502 | 31.590 | 142 |
| 2–3 | Kiểm tra mã tác giả & danh sách video | 40.647 | 8.502 | 31.590 | 0 |
| 4 | Chuẩn hóa Unicode NFC, loại bình luận rỗng | 40.640 | 8.500 | 31.585 | 7 |
| 5 | Loại spam (1 tài khoản đăng trùng nội dung ≥ 5 lần) | **40.528** | **8.402** | **31.584** | 112 |

### Chỉ số toàn mạng (Việc 2)

| Chỉ số | Giá trị | Ý nghĩa |
| --- | ---: | --- |
| Số nút (`So_nut`) | **6.728** | Tài khoản có tham gia trả lời hoặc được trả lời |
| Số cạnh có hướng (`So_canh`) | **7.127** | Số cặp tương tác `A → B` khác nhau |
| Tổng trọng số (`Tong_trong_so`) | **8.122** | Tổng số lượt trả lời |
| Mật độ (`Density`) | **0,000157** | Mạng thưa đặc trưng của mạng xã hội lớn |
| Bậc trung bình (`Bac_trung_binh`) | **2,12** | Trung bình số kết nối (vào + ra) mỗi tài khoản |
| Bậc lớn nhất (`Bac_lon_nhat`) | **466** | Tài khoản có nhiều kết nối nhất |
| Tính tương hỗ (`Reciprocity`) | **5,61%** | 200 cặp trả lời qua lại hai chiều |
| Thành phần liên thông lớn nhất (LCC) | **5.006 nút (74,41%)** | Trong tổng số 641 thành phần liên thông yếu |
| Đường đi trung bình / Đường kính (LCC) | **7,55 / 25** | Khoảng cách trung bình và xa nhất trên LCC |
| Assortativity theo bậc | **-0,1014** | Mạng phi đồng loại (hub nối với nhiều nút bậc thấp) |
| Gini in-degree / out-degree | **0,859 / 0,433** | Lượt được trả lời tập trung rất cao vào nhóm nhỏ |
| Tỉ lệ cạnh dính tới top 1% nút | **42,47%** | Mức tập trung cao theo quy luật lũy thừa ($\alpha \approx 2{,}39$) |

### So sánh thuật toán phát hiện cộng đồng trên LCC (Việc 3)

| Thuật toán | Số cộng đồng | Cộng đồng ≥ 10 nút | Lớn nhất | Modularity | Coverage | Performance | Conductance TB | Thời gian (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Louvain** *(được chọn)* | **44** | **44** | 461 | **0,8815** | 0,9173 | 0,9631 | **0,0728** | 0,50 |
| Greedy modularity (CNM) | 52 | 48 | 576 | 0,8777 | 0,9272 | 0,9514 | 0,0734 | 9,58 |
| Infomap | 397 | 143 | 373 | 0,7995 | 0,8146 | 0,9884 | 0,2129 | 0,98 |
| Label Propagation | 692 | 94 | 423 | 0,7572 | 0,7538 | 0,9878 | 0,2801 | 0,14 |

Ngoài 4 thuật toán phân hoạch rời rạc trên, dự án còn chạy **CPM (Clique Percolation, k = 3)** để phát hiện các cộng đồng chồng lấn (`ket_qua_viec3/cpm_cong_dong.csv`) và đánh giá độ tương đồng phân hoạch bằng ma trận **NMI** (`ket_qua_viec3/nmi.csv`).

---

## 3. Hình ảnh trực quan tiêu biểu (Việc 4)

### Mạng tổng thể theo cộng đồng Louvain
![Mạng tổng thể theo cộng đồng Louvain](ket_qua_viec4/H1_mang_tong_the_louvain.png)

### Top 10 tài khoản theo 4 độ đo trung tâm
![Top 10 tài khoản theo 4 độ đo](ket_qua_viec4/H6_top10_do_do.png)

### So sánh các thuật toán phát hiện cộng đồng
![So sánh thuật toán phát hiện cộng đồng](ket_qua_viec4/H7_so_sanh_thuat_toan.png)

> Toàn bộ 7 hình ảnh (`H1`–`H7`), bản đồ mạng tương tác kéo-thả (`H8_mang_tuong_tac.html`) và các tệp `.gexf` mở trực tiếp trên **Gephi** nằm trong thư mục `ket_qua_viec4/`.

---

## 4. Cấu trúc thư mục

```text
tieu_luan_sna_v3/
├── thu_thap.py          # Việc 1a: Thu thập video & bình luận qua YouTube Data API v3
├── lam_sach.py          # Việc 1b: Làm sạch, ẩn danh tài khoản, tạo danh sách cạnh
├── chi_so.py            # Việc 2 : Tính chỉ số toàn mạng, chỉ số từng nút, top 10 & xuất .gexf
├── cong_dong.py         # Việc 3 : Phát hiện & so sánh cộng đồng (Louvain, Infomap, CNM, LPA, CPM)
├── truc_quan.py         # Việc 4 : Vẽ hình H1–H7, đồ thị tương tác H8 (HTML) & xuất Gephi
├── app.py               # Việc 5 : Ứng dụng web minh họa tương tác bằng Streamlit
├── requirements.txt     # Danh sách thư viện Python cần thiết
├── du_lieu/             # Dữ liệu video, bình luận sạch, báo cáo làm sạch, danh sách cạnh
├── ket_qua_viec2/       # Bảng chỉ số toàn mạng, chỉ số nút, top 10, phân phối bậc & .gexf
├── ket_qua_viec3/       # Bảng so sánh thuật toán, NMI, phân nhóm cộng đồng & .gexf
└── ket_qua_viec4/       # Các hình H1–H7 (.png), mạng tương tác H8 (.html), tọa độ nút & .gexf
```

---

## 5. Hướng dẫn cài đặt và chạy cho Giảng viên

Toàn bộ dữ liệu sạch và kết quả phân tích (Việc 1–4) đã được chạy sẵn và lưu trong các thư mục `du_lieu/`, `ket_qua_viec2/`, `ket_qua_viec3/`, `ket_qua_viec4/`. Giảng viên **không cần cấu hình YouTube API key** để xem kết quả hoặc chạy ứng dụng minh họa.

### Bước 1: Tải mã nguồn & cài thư viện

```bash
git clone https://github.com/nguyenthicuctt-dev/tieu_luan_sna_v3.git
cd tieu_luan_sna_v3
pip install -r requirements.txt
```

### Bước 2: Chạy ứng dụng minh họa tương tác (Việc 5 – Streamlit)

```bash
streamlit run app.py
```

Ứng dụng gồm 7 trang tương tác:
1. **Tổng quan:** Báo cáo làm sạch dữ liệu & chỉ số toàn mạng.
2. **Video:** Thống kê video có nhiều bình luận/trả lời nhất.
3. **Tài khoản & độ đo:** Xếp hạng độ đo trung tâm, phân phối bậc và tra cứu từng tài khoản.
4. **Cộng đồng:** Khám phá các cộng đồng Louvain và nhân vật trung tâm.
5. **Hình mạng:** Vẽ mạng tùy chỉnh theo độ đo/trọng số, xem hình H1–H7 và mạng kéo-thả H8.
6. **So sánh thuật toán:** Bảng so sánh tiêu chí phân hoạch và ma trận NMI.
7. **Demo: tính trực tiếp:** Chạy trực tiếp thuật toán tính chỉ số và phát hiện cộng đồng.

### (Tùy chọn) Chạy lại từng bước phân tích

```bash
# Việc 1b: Làm sạch dữ liệu & dựng danh sách cạnh
python lam_sach.py

# Việc 2: Tính các chỉ số mạng xã hội
python chi_so.py

# Việc 3: Phát hiện & so sánh thuật toán cộng đồng
python cong_dong.py

# Việc 4: Tạo toàn bộ biểu đồ, HTML tương tác và tệp Gephi
python truc_quan.py
```

> Nếu muốn chạy lại bước thu thập mới từ YouTube (`thu_thap.py`), cần đặt biến môi trường `YT_API_KEY` (YouTube Data API v3).

---

## 6. Ghi chú về ẩn danh & bảo mật dữ liệu

- Mọi định danh tài khoản trong dữ liệu phân tích (`binh_luan_sach.csv`, `canh_tuong_tac.csv`, các kết quả Việc 2–4 và ứng dụng `app.py`) đều đã được **ẩn danh hóa** sang mã `U_...`.
- Bảng đối chiếu mã tài khoản gốc (`bang_ma_tai_khoan.*`) không được công bố trên kho lưu trữ công khai theo nguyên tắc bảo vệ quyền riêng tư dữ liệu.
