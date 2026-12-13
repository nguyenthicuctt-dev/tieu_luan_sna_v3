"""
VIỆC 1 - THU THẬP BÌNH LUẬN YOUTUBE (YouTube Data API v3)
Đề tài: Phân tích mạng lưới tương tác bình luận bóng đá trên YouTube (SNA)

Cách dùng:
    pip install requests pandas
    # Windows (cmd):   set YT_API_KEY=khoa_api_cua_ban
    # macOS/Linux:     export YT_API_KEY=khoa_api_cua_ban

    # 1) Tìm danh sách video theo từ khóa
    python thu_thap.py tim-video

    # 2) Chạy thử với 10 video đầu tiên
    python thu_thap.py lay-binh-luan --so-video 10

    # 3) Chạy đầy đủ đến khi đạt khoảng 40.000 bình luận
    python thu_thap.py lay-binh-luan --muc-tieu 40000

    Mặc định chương trình lấy ĐẦY ĐỦ phần trả lời, vì cạnh của mạng người dùng–người dùng
    được tạo từ quan hệ "A trả lời B".

Kết quả nằm trong thư mục du_lieu/:
    videos.csv              danh sách video và số bình luận
    binh_luan_tho.jsonl     bình luận thô (mỗi dòng một bình luận)
    nhat_ky_quota.csv       số đơn vị hạn mức đã dùng
Chương trình có thể chạy lại: video đã lấy xong sẽ được bỏ qua.
"""
import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

API = "https://www.googleapis.com/youtube/v3/"
THU_MUC = Path("du_lieu")
FILE_VIDEO = THU_MUC / "videos.csv"
FILE_BL = THU_MUC / "binh_luan_tho.jsonl"
FILE_XONG = THU_MUC / "video_da_lay.txt"
FILE_QUOTA = THU_MUC / "nhat_ky_quota.csv"

TU_KHOA = [
    "Đội tuyển Việt Nam",
    "bóng đá Việt Nam",
    "Việt Nam AFF Cup",
    "tuyển Việt Nam highlights",
    "Việt Nam vs Thái Lan",
    "Việt Nam vs Indonesia",
]
# Chi phí hạn mức theo tài liệu YouTube Data API v3
CHI_PHI = {"search": 100, "videos": 1, "commentThreads": 1, "comments": 1}
quota_da_dung = 0


class HetQuota(Exception):
    pass


def goi_api(ten, tham_so):
    """Gọi API, tự thử lại khi lỗi mạng, ghi nhận quota."""
    global quota_da_dung
    tham_so = dict(tham_so, key=os.environ["YT_API_KEY"])
    for lan in range(5):
        try:
            r = requests.get(API + ten, params=tham_so, timeout=30)
        except requests.RequestException:
            time.sleep(2 ** lan)
            continue
        quota_da_dung += CHI_PHI[ten]
        if r.status_code == 200:
            return r.json()
        loi = r.json().get("error", {})
        ly_do = (loi.get("errors") or [{}])[0].get("reason", "")
        if ly_do in ("quotaExceeded", "dailyLimitExceeded"):
            raise HetQuota()
        if r.status_code in (500, 503):
            time.sleep(2 ** lan)
            continue
        # commentsDisabled, videoNotFound, forbidden...: trả lý do cho nơi gọi
        return {"_loi": ly_do or str(r.status_code)}
    return {"_loi": "network"}


def ghi_quota(viec):
    moi = not FILE_QUOTA.exists()
    with open(FILE_QUOTA, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if moi:
            w.writerow(["thoi_gian", "viec", "quota_da_dung"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), viec, quota_da_dung])


# ---------------------------------------------------------------- tìm video
def tim_video(so_trang, binh_luan_toi_thieu):
    ids = []
    for tk in TU_KHOA:
        token = None
        for _ in range(so_trang):
            p = {"part": "id", "q": tk, "type": "video", "maxResults": 50,
                 "regionCode": "VN", "relevanceLanguage": "vi", "order": "relevance"}
            if token:
                p["pageToken"] = token
            d = goi_api("search", p)
            ids += [it["id"]["videoId"] for it in d.get("items", [])]
            token = d.get("nextPageToken")
            if not token:
                break
    ids = list(dict.fromkeys(ids))  # bỏ trùng, giữ thứ tự

    hang = []
    for i in range(0, len(ids), 50):
        d = goi_api("videos", {"part": "snippet,statistics", "id": ",".join(ids[i:i + 50])})
        for v in d.get("items", []):
            st, sn = v.get("statistics", {}), v["snippet"]
            if "commentCount" not in st:      # bình luận bị tắt
                continue
            hang.append({
                "video_id": v["id"],
                "tieu_de": sn["title"],
                "kenh_id": sn["channelId"],
                "ten_kenh": sn["channelTitle"],
                "ngay_dang": sn["publishedAt"],
                "luot_xem": int(st.get("viewCount", 0)),
                "so_binh_luan": int(st["commentCount"]),
            })
    hang = [h for h in hang if h["so_binh_luan"] >= binh_luan_toi_thieu]
    hang.sort(key=lambda h: h["so_binh_luan"], reverse=True)

    THU_MUC.mkdir(exist_ok=True)
    with open(FILE_VIDEO, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(hang[0].keys()) if hang else ["video_id"])
        w.writeheader()
        w.writerows(hang)
    tong = sum(h["so_binh_luan"] for h in hang)
    print(f"Tìm được {len(ids)} video, giữ {len(hang)} video có >= {binh_luan_toi_thieu} bình luận.")
    print(f"Tổng số bình luận YouTube công bố trên các video này: {tong:,}")
    print(f"Quota đã dùng: {quota_da_dung}")
    ghi_quota("tim-video")


# ---------------------------------------------------------- lấy bình luận
def dong_binh_luan(c, video_id, parent_id=None, so_tra_loi=0):
    s = c["snippet"]
    return {
        "comment_id": c["id"],
        "video_id": video_id,
        "author_channel_id": (s.get("authorChannelId") or {}).get("value"),
        "author_display_name": s.get("authorDisplayName"),
        "text": s.get("textOriginal"),
        "like_count": s.get("likeCount", 0),
        "published_at": s.get("publishedAt"),
        "updated_at": s.get("updatedAt"),
        "parent_id": parent_id,
        "is_reply": parent_id is not None,
        "total_reply_count": so_tra_loi,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def lay_tra_loi(parent_id, video_id):
    token, ra = None, []
    while True:
        p = {"part": "snippet", "parentId": parent_id, "maxResults": 100, "textFormat": "plainText"}
        if token:
            p["pageToken"] = token
        d = goi_api("comments", p)
        ra += [dong_binh_luan(c, video_id, parent_id) for c in d.get("items", [])]
        token = d.get("nextPageToken")
        if not token:
            return ra


def lay_binh_luan_video(video_id, lay_tra_loi_day_du):
    token, so = None, 0
    with open(FILE_BL, "a", encoding="utf-8") as f:
        while True:
            p = {"part": "snippet,replies", "videoId": video_id, "maxResults": 100,
                 "textFormat": "plainText", "order": "time"}
            if token:
                p["pageToken"] = token
            d = goi_api("commentThreads", p)
            if "_loi" in d:
                print(f"  bỏ qua {video_id}: {d['_loi']}")
                return so
            for th in d.get("items", []):
                top = th["snippet"]["topLevelComment"]
                n_rep = th["snippet"].get("totalReplyCount", 0)
                hang = [dong_binh_luan(top, video_id, None, n_rep)]
                if lay_tra_loi_day_du and n_rep > 0:
                    kem_theo = th.get("replies", {}).get("comments", [])
                    if len(kem_theo) >= n_rep:
                        # API đã trả đủ trả lời kèm theo => không tốn thêm quota
                        hang += [dong_binh_luan(c, video_id, top["id"]) for c in kem_theo]
                    else:
                        hang += lay_tra_loi(top["id"], video_id)
                for h in hang:
                    f.write(json.dumps(h, ensure_ascii=False) + "\n")
                so += len(hang)
            token = d.get("nextPageToken")
            if not token:
                return so


def dem_da_co():
    if not FILE_BL.exists():
        return 0
    with open(FILE_BL, encoding="utf-8") as f:
        return sum(1 for _ in f)


def lay_binh_luan(so_video, muc_tieu, lay_tra_loi_day_du):
    if not FILE_VIDEO.exists():
        sys.exit("Chưa có du_lieu/videos.csv. Hãy chạy: python thu_thap.py tim-video")
    with open(FILE_VIDEO, encoding="utf-8-sig") as f:
        videos = [r["video_id"] for r in csv.DictReader(f)]
    if so_video:
        videos = videos[:so_video]
    xong = set(FILE_XONG.read_text().split()) if FILE_XONG.exists() else set()
    tong = dem_da_co()
    print(f"Đã có {tong:,} bình luận, {len(xong)} video xong.")
    try:
        for i, vid in enumerate(videos, 1):
            if vid in xong:
                continue
            if muc_tieu and tong >= muc_tieu:
                print(f"Đã đạt mục tiêu {muc_tieu:,} bình luận.")
                break
            n = lay_binh_luan_video(vid, lay_tra_loi_day_du)
            tong += n
            with open(FILE_XONG, "a") as f:
                f.write(vid + "\n")
            print(f"[{i}/{len(videos)}] {vid}: +{n:,}  (tổng {tong:,}, quota {quota_da_dung})")
    except HetQuota:
        print("HẾT QUOTA trong ngày. Dữ liệu đã lưu; ngày mai chạy lại lệnh cũ để lấy tiếp.")
        print("Lưu ý: video đang lấy dở sẽ có bình luận bị lặp; bước làm sạch sẽ loại trùng.")
    ghi_quota("lay-binh-luan")
    print(f"Tổng bình luận thô: {tong:,}. Quota đã dùng lần chạy này: {quota_da_dung}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Thu thập bình luận YouTube cho bài SNA")
    sub = ap.add_subparsers(dest="lenh", required=True)
    a = sub.add_parser("tim-video")
    a.add_argument("--so-trang", type=int, default=2, help="số trang kết quả mỗi từ khóa (50 video/trang, 100 quota/trang)")
    a.add_argument("--binh-luan-toi-thieu", type=int, default=100)
    b = sub.add_parser("lay-binh-luan")
    b.add_argument("--so-video", type=int, default=0, help="chỉ lấy N video đầu (chạy thử)")
    b.add_argument("--muc-tieu", type=int, default=40000)
    b.add_argument("--khong-lay-tra-loi", action="store_true",
                   help="chỉ lấy bình luận cấp cao nhất (mặc định: lấy đầy đủ trả lời để dựng mạng)")
    args = ap.parse_args()
    if not os.environ.get("YT_API_KEY"):
        sys.exit("Chưa đặt biến môi trường YT_API_KEY.")
    THU_MUC.mkdir(exist_ok=True)
    if args.lenh == "tim-video":
        tim_video(args.so_trang, args.binh_luan_toi_thieu)
    else:
        lay_binh_luan(args.so_video, args.muc_tieu, not args.khong_lay_tra_loi)
