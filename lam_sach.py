"""
VIỆC 1 - LÀM SẠCH DỮ LIỆU, BÁO CÁO SỐ LƯỢNG VÀ TẠO DANH SÁCH CẠNH

Mạng nghiên cứu: MẠNG TƯƠNG TÁC NGƯỜI DÙNG – NGƯỜI DÙNG (có hướng, có trọng số)
    Nút  : tài khoản bình luận
    Cạnh : A -> B nếu A trả lời bình luận của B (hoặc A gắn @tên B trong phần trả lời)
    Trọng số: số lần A trả lời B

Cách dùng:
    python lam_sach.py
Đầu vào:  du_lieu/binh_luan_tho.jsonl, du_lieu/videos.csv
Đầu ra:
    du_lieu/binh_luan_sach.csv     bình luận sạch (mã tài khoản đã ẩn danh)
    du_lieu/canh_chi_tiet.csv      mỗi lượt trả lời là một dòng: nguon, dich, video, loai
    du_lieu/canh_tuong_tac.csv     danh sách cạnh gộp: Source, Target, Weight (nhập thẳng vào Gephi/NetworkX)
    du_lieu/bao_cao_lam_sach.csv   số bản ghi sau từng bước (đưa vào tiểu luận)
    du_lieu/bang_ma_tai_khoan.csv  bảng đối chiếu mã ẩn danh (CHỈ giữ riêng, không nộp/công bố)
"""
import hashlib
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

THU_MUC = Path("du_lieu")
MUC_TOI_THIEU = 25000          # yêu cầu: giữ lại ít nhất 25.000 bình luận hợp lệ
SPAM_LAP_LAI = 5               # 1 tài khoản đăng cùng 1 nội dung >= 5 lần => coi là spam


def chuan_hoa(text):
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFC", text)          # thống nhất dấu tiếng Việt
    return re.sub(r"\s+", " ", text).strip()


def an_danh(channel_id):
    return "U_" + hashlib.sha256(channel_id.encode()).hexdigest()[:10]


def ten_goi(name):
    """Chuẩn hóa tên hiển thị/handle để so khớp @nhắc tên."""
    if not isinstance(name, str):
        return ""
    return unicodedata.normalize("NFC", name).lstrip("@").strip().lower()


def tao_canh(df):
    """Tạo cạnh A -> B từ các bình luận trả lời."""
    goc = df[~df["is_reply"]].set_index("comment_id")["author_channel_id"]
    ten_goc = df[~df["is_reply"]].set_index("comment_id")["author_display_name"]
    canh = []
    for parent, nhom in df[df["is_reply"]].groupby("parent_id"):
        if parent not in goc.index:            # bình luận gốc đã bị loại
            continue
        tac_gia_goc = goc[parent]
        # các tài khoản có mặt trong chuỗi trả lời này (để nhận @nhắc tên)
        trong_chuoi = {ten_goi(n): a for n, a in zip(nhom["author_display_name"], nhom["author_channel_id"])}
        trong_chuoi[ten_goi(ten_goc[parent])] = tac_gia_goc
        for _, r in nhom.iterrows():
            dich, loai = tac_gia_goc, "tra_loi_binh_luan_goc"
            m = re.match(r"@(\S+)", r["text"])
            if m and ten_goi(m.group(1)) in trong_chuoi:
                dich, loai = trong_chuoi[ten_goi(m.group(1))], "nhac_ten_trong_chuoi"
            if dich != r["author_channel_id"]:   # bỏ tự trả lời chính mình
                canh.append({"nguon": r["author_channel_id"], "dich": dich,
                             "video_id": r["video_id"], "comment_id": r["comment_id"], "loai": loai})
    return pd.DataFrame(canh, columns=["nguon", "dich", "video_id", "comment_id", "loai"])


def main():
    df = pd.read_json(THU_MUC / "binh_luan_tho.jsonl", lines=True, dtype={"author_channel_id": str})
    videos = pd.read_csv(THU_MUC / "videos.csv", encoding="utf-8-sig")
    df["is_reply"] = df["is_reply"].astype(bool)
    bao_cao = []

    def ghi(buoc, mo_ta):
        bao_cao.append({"buoc": buoc, "mo_ta": mo_ta, "con_lai": len(df),
                        "tra_loi": int(df["is_reply"].sum()),
                        "so_tai_khoan": df["author_channel_id"].nunique(),
                        "so_video": df["video_id"].nunique()})

    ghi("0", "Dữ liệu thô thu thập được")
    if df["is_reply"].sum() == 0:
        sys.exit("LỖI: dữ liệu thô không có bình luận trả lời nào nên không tạo được mạng.\n"
                 "Hãy lấy lại dữ liệu bằng thu_thap.py bản mới (mặc định có lấy trả lời).")

    df = df.drop_duplicates(subset="comment_id")
    ghi("1", "Loại bình luận trùng mã comment_id")

    df = df[df["author_channel_id"].notna() & (df["author_channel_id"].astype(str).str.len() > 0)]
    ghi("2", "Loại bình luận thiếu mã tài khoản tác giả")

    df = df[df["video_id"].isin(videos["video_id"])]
    ghi("3", "Loại bình luận không thuộc danh sách video")

    df = df.assign(text=df["text"].map(chuan_hoa))
    df = df[df["text"].str.len() > 0]
    ghi("4", "Chuẩn hóa văn bản (Unicode NFC, khoảng trắng), loại bình luận rỗng")

    dem = df.groupby(["author_channel_id", "text"])["comment_id"].transform("count")
    df = df[dem < SPAM_LAP_LAI]
    ghi("5", f"Loại spam (1 tài khoản đăng cùng nội dung >= {SPAM_LAP_LAI} lần)")

    # ---- tạo cạnh tương tác người dùng – người dùng
    canh = tao_canh(df)

    # ---- ẩn danh
    bang_ma = df[["author_channel_id", "author_display_name"]].drop_duplicates("author_channel_id")
    bang_ma = bang_ma.assign(user_id=bang_ma["author_channel_id"].map(an_danh))
    bang_ma.to_csv(THU_MUC / "bang_ma_tai_khoan.csv", index=False, encoding="utf-8-sig")

    df = df.assign(user_id=df["author_channel_id"].map(an_danh),
                   parent_id=df["parent_id"].where(df["parent_id"].notna(), ""))
    cot = ["comment_id", "video_id", "user_id", "text", "like_count", "published_at",
           "is_reply", "parent_id", "total_reply_count"]
    df[cot].to_csv(THU_MUC / "binh_luan_sach.csv", index=False, encoding="utf-8-sig")

    canh = canh.assign(nguon=canh["nguon"].map(an_danh), dich=canh["dich"].map(an_danh))
    canh.to_csv(THU_MUC / "canh_chi_tiet.csv", index=False, encoding="utf-8-sig")
    gop = (canh.groupby(["nguon", "dich"]).size().reset_index(name="Weight")
               .rename(columns={"nguon": "Source", "dich": "Target"}))
    gop.to_csv(THU_MUC / "canh_tuong_tac.csv", index=False, encoding="utf-8-sig")

    bc = pd.DataFrame(bao_cao)
    bc["bi_loai"] = (-bc["con_lai"].diff()).fillna(0).astype(int)
    bc.to_csv(THU_MUC / "bao_cao_lam_sach.csv", index=False, encoding="utf-8-sig")
    print(bc.to_string(index=False))

    n = len(df)
    nut = pd.unique(gop[["Source", "Target"]].values.ravel()) if len(gop) else []
    print(f"\nBình luận hợp lệ: {n:,} (cấp cao nhất {(~df['is_reply']).sum():,}, trả lời {df['is_reply'].sum():,})")
    print(f"Tài khoản: {df['user_id'].nunique():,} | video: {df['video_id'].nunique():,}")
    print(f"MẠNG NGƯỜI DÙNG–NGƯỜI DÙNG: {len(nut):,} nút, {len(gop):,} cạnh có hướng, "
          f"{len(canh):,} lượt trả lời (trong đó nhắc @tên: {(canh['loai'] == 'nhac_ten_trong_chuoi').sum():,})")
    if n < MUC_TOI_THIEU:
        print(f"CHƯA ĐẠT {MUC_TOI_THIEU:,}: cần thêm video (python thu_thap.py tim-video --so-trang 4) rồi lấy tiếp.")
        sys.exit(1)
    print(f"ĐẠT yêu cầu >= {MUC_TOI_THIEU:,} bình luận hợp lệ.")


if __name__ == "__main__":
    main()
