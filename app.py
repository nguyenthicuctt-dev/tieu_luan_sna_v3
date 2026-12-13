"""
VIỆC 5 - ỨNG DỤNG MINH HỌA (Streamlit)
Phân tích mạng lưới tương tác bình luận bóng đá trên YouTube (SNA)

Chạy:  streamlit run app.py      (trong thư mục tieu_luan_sna_v3)
Chỉ đọc dữ liệu ĐÃ ẨN DANH; không đọc bang_ma_tai_khoan.csv.
"""
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="SNA bình luận bóng đá YouTube", page_icon="⚽", layout="wide")
DL, V2, V3, V4 = Path("du_lieu"), Path("ket_qua_viec2"), Path("ket_qua_viec3"), Path("ket_qua_viec4")
DO_DO = {
    "in_degree": "In-degree (số người trả lời mình)",
    "out_degree": "Out-degree (số người mình trả lời)",
    "in_strength": "Weighted in-degree (số lượt được trả lời)",
    "out_strength": "Weighted out-degree (số lượt đi trả lời)",
    "betweenness_vo_huong": "Betweenness vô hướng (cầu nối)",
    "betweenness": "Betweenness có hướng",
    "closeness": "Closeness",
    "eigenvector": "Eigenvector",
    "pagerank": "PageRank",
    "authority": "HITS authority",
    "hub": "HITS hub",
    "clustering": "Clustering coefficient",
    "k_core": "k-core",
}


def csv(p, **kw):
    return pd.read_csv(p, encoding="utf-8-sig", **kw)


@st.cache_data(show_spinner="Đang đọc dữ liệu...")
def doc_du_lieu():
    d = {}
    d["bl"] = csv(DL / "binh_luan_sach.csv", dtype={"parent_id": str})
    d["vd"] = csv(DL / "videos.csv")
    d["bc"] = csv(DL / "bao_cao_lam_sach.csv")
    d["canh"] = csv(DL / "canh_tuong_tac.csv")
    d["ct"] = csv(DL / "canh_chi_tiet.csv")
    d["tm"] = csv(V2 / "chi_so_toan_mang.csv")
    nut = csv(V2 / "chi_so_nut.csv", index_col="user_id")
    cd = csv(V3 / "cong_dong_nut.csv", index_col="user_id")
    cd = cd.drop(columns=[c for c in ["in_degree", "out_degree"] if c in cd.columns])
    nut = nut.join(cd, how="left")
    nut["Louvain"] = nut["Louvain"].fillna(-1).astype(int)
    nut["betweenness_vo_huong"] = nut["betweenness_vo_huong"].fillna(0.0)
    so_video = d["bl"].groupby("user_id")["video_id"].nunique().rename("so_video_tham_gia")
    so_bl = d["bl"].groupby("user_id").size().rename("so_binh_luan")
    d["nut"] = nut.join(so_video).join(so_bl)
    d["dg"] = csv(V3 / "danh_gia_thuat_toan.csv")
    d["nmi"] = csv(V3 / "nmi.csv", index_col=0)
    d["cdtop"] = csv(V3 / "cong_dong_louvain_top.csv")
    d["pos"] = csv(V4 / "vi_tri_nut.csv", index_col="user_id") if (V4 / "vi_tri_nut.csv").exists() else None
    return d


def ve_mang(nut, canh, pos, cot_kt, to_mau, w_min, chi_top_cd, nhan_top=8):
    """Vẽ mạng bằng Plotly. Kích thước nút = cot_kt; lọc cạnh có trọng số >= w_min."""
    c = canh[(canh["Weight"] >= w_min) & canh["Source"].isin(pos.index) & canh["Target"].isin(pos.index)]
    if chi_top_cd:
        top = nut.loc[nut.index.isin(pos.index), "Louvain"].value_counts().index[:chi_top_cd]
        giu = nut.index[nut["Louvain"].isin(top)]
        c = c[c["Source"].isin(giu) & c["Target"].isin(giu)]
    ds_nut = pd.Index(pd.unique(c[["Source", "Target"]].values.ravel()))
    if len(ds_nut) == 0:
        return None, 0, 0
    P = pos.loc[ds_nut]
    N = nut.loc[ds_nut]
    fig = go.Figure()
    # cạnh: chia 3 nhóm trọng số -> 3 độ dày
    nhom = [(1, 1, 0.4, "rgba(150,150,150,0.35)", "1 lần"),
            (2, 3, 1.4, "rgba(230,120,30,0.7)", "2–3 lần"),
            (4, 10 ** 9, 3.0, "rgba(200,20,60,0.9)", "từ 4 lần")]
    for lo, hi, w, mau, ten in nhom:
        cc = c[(c["Weight"] >= lo) & (c["Weight"] <= hi)]
        if cc.empty:
            continue
        xs = np.column_stack([pos.loc[cc["Source"], "x"], pos.loc[cc["Target"], "x"], np.full(len(cc), np.nan)]).ravel()
        ys = np.column_stack([pos.loc[cc["Source"], "y"], pos.loc[cc["Target"], "y"], np.full(len(cc), np.nan)]).ravel()
        fig.add_trace(go.Scattergl(x=xs, y=ys, mode="lines", line=dict(width=w, color=mau),
                                   hoverinfo="skip", name=f"Cạnh: {ten} ({len(cc):,})"))
    gt = N[cot_kt].astype(float).clip(lower=0)
    kt = 3 + 45 * (gt / gt.max()) ** 0.7 if gt.max() > 0 else np.full(len(N), 4)
    hover = [f"<b>{u}</b><br>Cộng đồng Louvain: {r.Louvain}<br>In-degree: {int(r.in_degree)} | Out-degree: {int(r.out_degree)}"
             f"<br>Betweenness (vô hướng): {r.betweenness_vo_huong:.4f}<br>PageRank: {r.pagerank:.5f}"
             f"<br>{DO_DO.get(cot_kt, cot_kt)}: {getattr(r, cot_kt):.4g}" for u, r in N.iterrows()]
    if to_mau == "Cộng đồng Louvain":
        top10 = N["Louvain"].value_counts().index[:10]
        mau = [str(x) if x in top10 else "khác" for x in N["Louvain"]]
        thu_tu = np.argsort(gt.values)
        for nhan in list(map(str, top10)) + ["khác"]:
            m = np.array(mau)[thu_tu] == nhan
            idx = thu_tu[m]
            if idx.size == 0:
                continue
            fig.add_trace(go.Scattergl(
                x=P["x"].values[idx], y=P["y"].values[idx], mode="markers", name=f"Cộng đồng {nhan}",
                marker=dict(size=np.asarray(kt)[idx], color="lightgray" if nhan == "khác" else None,
                            line=dict(width=0.3, color="white")),
                text=np.array(hover)[idx], hoverinfo="text"))
    else:
        thu_tu = np.argsort(gt.values)
        fig.add_trace(go.Scattergl(
            x=P["x"].values[thu_tu], y=P["y"].values[thu_tu], mode="markers", name=DO_DO.get(cot_kt, cot_kt),
            marker=dict(size=np.asarray(kt)[thu_tu], color=gt.values[thu_tu], colorscale="Viridis",
                        showscale=True, colorbar=dict(title=cot_kt), line=dict(width=0)),
            text=np.array(hover)[thu_tu], hoverinfo="text"))
    for u in gt.nlargest(nhan_top).index:
        fig.add_annotation(x=pos.at[u, "x"], y=pos.at[u, "y"], text=u, showarrow=False, yshift=14,
                           font=dict(size=10), bgcolor="rgba(255,255,255,0.75)")
    fig.update_layout(height=760, showlegend=True, plot_bgcolor="white", margin=dict(l=0, r=0, t=30, b=0),
                      xaxis=dict(visible=False), yaxis=dict(visible=False, scaleanchor="x"),
                      legend=dict(itemsizing="constant"))
    return fig, len(ds_nut), len(c)


# ===================================================================== giao diện
try:
    D = doc_du_lieu()
except FileNotFoundError as e:
    st.error(f"Thiếu file kết quả: {e.filename}. Hãy chạy xong Việc 1–4 trước, và chạy ứng dụng trong thư mục tieu_luan_sna_v3.")
    st.stop()

st.sidebar.title("⚽ SNA bình luận bóng đá")
trang = st.sidebar.radio("Chọn trang", [
    "1. Tổng quan", "2. Video", "3. Tài khoản & độ đo", "4. Cộng đồng",
    "5. Hình mạng", "6. So sánh thuật toán", "7. Demo: tính trực tiếp"])
st.sidebar.caption("Mạng: A → B nghĩa là tài khoản A trả lời tài khoản B. Mã tài khoản đã được ẩn danh.")

bl, vd, nut, tm = D["bl"], D["vd"], D["nut"], D["tm"].set_index("chi_so")["gia_tri"]

# ----------------------------------------------------------------- 1. Tổng quan
if trang.startswith("1"):
    st.title("Phân tích mạng lưới tương tác bình luận bóng đá trên YouTube")
    st.caption("Phương pháp Phân tích mạng xã hội (SNA) – mạng người dùng – người dùng, có hướng, có trọng số")
    c = st.columns(5)
    c[0].metric("Bình luận hợp lệ", f"{len(bl):,}")
    c[1].metric("Bình luận gốc", f"{(~bl['is_reply'].astype(bool)).sum():,}")
    c[2].metric("Trả lời", f"{bl['is_reply'].astype(bool).sum():,}")
    c[3].metric("Tài khoản", f"{bl['user_id'].nunique():,}")
    c[4].metric("Video", f"{bl['video_id'].nunique():,}")
    c = st.columns(5)
    c[0].metric("Nút của mạng", f"{int(tm['So_nut']):,}")
    c[1].metric("Cạnh có hướng", f"{int(tm['So_canh']):,}")
    c[2].metric("Density", f"{tm['Density']:.6f}")
    c[3].metric("Reciprocity", f"{tm['Reciprocity']:.1%}")
    c[4].metric("Modularity (Louvain)", f"{D['dg'].set_index('thuat_toan').at['Louvain', 'modularity']:.4f}")
    st.subheader("Báo cáo làm sạch dữ liệu")
    st.dataframe(D["bc"], width="stretch", hide_index=True)
    st.subheader("Chỉ số toàn mạng")
    st.dataframe(D["tm"], width="stretch", hide_index=True)

# ----------------------------------------------------------------- 2. Video
elif trang.startswith("2"):
    st.title("Video có nhiều bình luận nhất")
    thong_ke = bl.groupby("video_id").agg(
        binh_luan_thu_thap=("comment_id", "size"),
        tra_loi=("is_reply", lambda s: int(s.astype(bool).sum())),
        so_tai_khoan=("user_id", "nunique"))
    canh_vd = D["ct"].groupby("video_id").size().rename("luot_tuong_tac_trong_mang")
    bang = vd.set_index("video_id").join(thong_ke).join(canh_vd).fillna(0)
    bang = bang.sort_values("binh_luan_thu_thap", ascending=False).reset_index()
    cot = ["tieu_de", "ten_kenh", "ngay_dang", "luot_xem", "so_binh_luan", "binh_luan_thu_thap",
           "tra_loi", "so_tai_khoan", "luot_tuong_tac_trong_mang"]
    st.dataframe(bang[[c for c in cot if c in bang]], width="stretch", hide_index=True)
    bang["ten_ngan"] = bang["tieu_de"].astype(str).str.slice(0, 60)
    fig = px.bar(bang, y="ten_ngan", x=["binh_luan_thu_thap", "tra_loi"], orientation="h", barmode="group",
                 labels={"value": "Số bình luận", "ten_ngan": "", "variable": ""}, height=120 + 45 * len(bang))
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------- 3. Tài khoản & độ đo
elif trang.startswith("3"):
    st.title("Tài khoản và các độ đo trung tâm")
    c1, c2 = st.columns([2, 1])
    co = [c for c in DO_DO if c in nut.columns] + ["so_video_tham_gia"]
    ten = {**DO_DO, "so_video_tham_gia": "Số video đã bình luận"}
    chon = c1.selectbox("Xếp hạng theo", co, format_func=lambda x: ten[x])
    n = c2.slider("Số tài khoản", 5, 50, 10)
    top = nut.sort_values(chon, ascending=False).head(n)
    hien = ["so_video_tham_gia", "so_binh_luan", "in_degree", "out_degree", "betweenness_vo_huong",
            "pagerank", "eigenvector", "closeness", "Louvain"]
    st.dataframe(top[[chon] + [h for h in hien if h != chon]], width="stretch")
    fig = px.bar(top.reset_index(), x=chon, y="user_id", orientation="h", height=120 + 28 * n,
                 labels={chon: ten[chon], "user_id": ""})
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Phân phối bậc (degree distribution)")
    loai = st.radio("Loại bậc", ["in_degree", "out_degree", "degree"], horizontal=True)
    pp = nut[loai][nut[loai] > 0].value_counts().sort_index().reset_index()
    pp.columns = ["bac", "so_tai_khoan"]
    st.plotly_chart(px.scatter(pp, x="bac", y="so_tai_khoan", log_x=True, log_y=True,
                               labels={"bac": "Bậc (log)", "so_tai_khoan": "Số tài khoản (log)"}),
                    width="stretch")

    st.subheader("Tra cứu một tài khoản")
    u = st.selectbox("Mã tài khoản", nut.sort_values("degree", ascending=False).index[:500])
    st.dataframe(nut.loc[[u]].T.rename(columns={u: "giá trị"}).astype(str), width="stretch")
    mau = bl[bl["user_id"] == u][["video_id", "text", "is_reply", "like_count"]].head(10)
    st.caption("Một số bình luận của tài khoản này (để đọc định tính):")
    st.dataframe(mau, width="stretch", hide_index=True)

# ----------------------------------------------------------------- 4. Cộng đồng
elif trang.startswith("4"):
    st.title("Cộng đồng (Louvain)")
    kt = nut[nut["Louvain"] >= 0]["Louvain"].value_counts().reset_index()
    kt.columns = ["cong_dong", "so_thanh_vien"]
    kt["cong_dong"] = kt["cong_dong"].astype(str)
    st.plotly_chart(px.bar(kt.head(30), x="cong_dong", y="so_thanh_vien",
                           title="Kích thước 30 cộng đồng lớn nhất",
                           labels={"cong_dong": "Cộng đồng", "so_thanh_vien": "Số thành viên"}),
                    width="stretch")
    st.subheader("10 cộng đồng lớn nhất")
    st.dataframe(D["cdtop"], width="stretch", hide_index=True)

    cd = st.selectbox("Xem chi tiết cộng đồng", kt["cong_dong"].astype(int).tolist())
    tv = nut[nut["Louvain"] == cd].sort_values("in_degree", ascending=False)
    c = st.columns(3)
    c[0].metric("Số thành viên", f"{len(tv):,}")
    ct = D["ct"]
    trong = ct[ct["nguon"].isin(tv.index) & ct["dich"].isin(tv.index)]
    c[1].metric("Lượt trả lời bên trong", f"{len(trong):,}")
    c[2].metric("Số video liên quan", f"{trong['video_id'].nunique():,}")
    vv = trong["video_id"].value_counts().rename("luot").reset_index()
    vv = vv.merge(vd[["video_id", "tieu_de"]], on="video_id", how="left")
    st.dataframe(vv, width="stretch", hide_index=True)
    st.write("**Thành viên nổi bật**")
    st.dataframe(tv[["in_degree", "out_degree", "betweenness_vo_huong", "pagerank", "so_video_tham_gia"]].head(10),
                 width="stretch")
    trung_tam = tv.index[0]
    st.write(f"**Bình luận mẫu của tài khoản trung tâm {trung_tam}** (dùng cho phần đọc định tính):")
    st.dataframe(bl[bl["user_id"] == trung_tam][["video_id", "text", "like_count", "is_reply"]]
                 .sort_values("like_count", ascending=False).head(10), width="stretch", hide_index=True)
    if D["pos"] is not None:
        cc = D["canh"][D["canh"]["Source"].isin(tv.index) & D["canh"]["Target"].isin(tv.index)]
        fig, n_nut, n_canh = ve_mang(nut, cc, D["pos"], "in_degree",
                                     "Độ đo", 1, 0, nhan_top=5)
        if fig:
            st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------- 5. Hình mạng
elif trang.startswith("5"):
    st.title("Hình mạng tương tác")
    tab1, tab2, tab3 = st.tabs(["Mạng tùy chỉnh (theo độ đo)", "Hình đã vẽ (Việc 4)", "Mạng kéo thả (HTML)"])
    with tab1:
        if D["pos"] is None:
            st.warning("Chưa có ket_qua_viec4/vi_tri_nut.csv – hãy chạy Việc 4 trước.")
        else:
            c1, c2, c3, c4 = st.columns(4)
            cot_kt = c1.selectbox("Kích thước nút theo", [c for c in DO_DO if c in nut.columns],
                                  format_func=lambda x: DO_DO[x])
            to_mau = c2.radio("Màu nút", ["Cộng đồng Louvain", "Độ đo"])
            w_max = int(D["canh"]["Weight"].max())
            w_min = c3.slider("Chỉ hiện liên kết có trọng số ≥", 1, max(2, w_max), 1,
                              help="Kéo sang phải để chỉ giữ các liên kết lớn (trả lời nhau nhiều lần)")
            chi_top = c4.slider("Chỉ hiện N cộng đồng lớn nhất (0 = tất cả)", 0, 44, 0)
            fig, n_nut, n_canh = ve_mang(nut, D["canh"], D["pos"], cot_kt, to_mau, w_min, chi_top)
            if fig is None:
                st.info("Không còn cạnh nào với bộ lọc này.")
            else:
                st.caption(f"Đang hiển thị {n_nut:,} nút và {n_canh:,} cạnh. Rê chuột vào nút để xem chỉ số; "
                           "kéo để phóng to. Cạnh xám = 1 lần, cam = 2–3 lần, đỏ = từ 4 lần trả lời.")
                st.plotly_chart(fig, width="stretch")
    with tab2:
        anh = sorted(V4.glob("H*.png"))
        if not anh:
            st.warning("Chưa có hình của Việc 4.")
        for a in anh:
            st.image(str(a), caption=a.stem, width="stretch")
    with tab3:
        f = V4 / "H8_mang_tuong_tac.html"
        if f.exists():
            components.html(f.read_text(encoding="utf-8"), height=820, scrolling=True)
        else:
            st.warning("Chưa có H8_mang_tuong_tac.html.")

# ----------------------------------------------------------------- 6. Thuật toán
elif trang.startswith("6"):
    st.title("So sánh thuật toán phát hiện cộng đồng")
    st.dataframe(D["dg"], width="stretch", hide_index=True)
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.bar(D["dg"], x="thuat_toan", y="modularity", title="Modularity", color="thuat_toan"),
                    width="stretch")
    c2.plotly_chart(px.imshow(D["nmi"].round(3), text_auto=True, zmin=0, zmax=1, color_continuous_scale="Blues",
                              title="NMI giữa các thuật toán"), width="stretch")
    st.success("Kết luận: chọn **Louvain** – modularity cao nhất, conductance thấp nhất, ổn định qua 10 lần chạy, "
               "số cộng đồng vừa phải và chạy nhanh.")

# ----------------------------------------------------------------- 7. Demo
else:
    st.title("Demo: tính chỉ số và cộng đồng trực tiếp")
    st.write("Chọn một **video** (hoặc tải lên file cạnh `Source,Target,Weight`), chương trình sẽ dựng mạng "
             "và tính ngay các chỉ số, chạy Louvain và vẽ hình.")
    nguon = st.radio("Dữ liệu", ["Mạng của một video", "Tải file CSV lên"], horizontal=True)
    if nguon == "Mạng của một video":
        vd_ten = vd.set_index("video_id")["tieu_de"].to_dict()
        v = st.selectbox("Video", D["ct"]["video_id"].value_counts().index,
                         format_func=lambda x: str(vd_ten.get(x, x))[:90])
        e = D["ct"][D["ct"]["video_id"] == v].groupby(["nguon", "dich"]).size().reset_index()
        e.columns = ["Source", "Target", "Weight"]
    else:
        f = st.file_uploader("File CSV có 3 cột Source, Target, Weight", type="csv")
        if f is None:
            st.stop()
        e = pd.read_csv(f)
    if st.button("▶ Tính toán", type="primary"):
        G = nx.DiGraph()
        G.add_weighted_edges_from(e[["Source", "Target", "Weight"]].itertuples(index=False))
        U = G.to_undirected()
        with st.spinner("Đang tính..."):
            cds = nx.community.louvain_communities(U, weight="weight", seed=42)
            c = st.columns(6)
            c[0].metric("Nút", G.number_of_nodes())
            c[1].metric("Cạnh", G.number_of_edges())
            c[2].metric("Density", f"{nx.density(G):.5f}")
            c[3].metric("Reciprocity", f"{nx.reciprocity(G):.3f}")
            c[4].metric("Cộng đồng Louvain", len(cds))
            c[5].metric("Modularity", f"{nx.community.modularity(U, cds, weight='weight'):.3f}")
            t = pd.DataFrame({"in_degree": dict(G.in_degree()), "out_degree": dict(G.out_degree()),
                              "betweenness_vo_huong": nx.betweenness_centrality(U),
                              "pagerank": nx.pagerank(G, weight="weight")})
            nhan = {u: i for i, cc in enumerate(cds) for u in cc}
            t["Louvain"] = pd.Series(nhan)
            st.dataframe(t.sort_values("in_degree", ascending=False).head(15), width="stretch")
            p = nx.spring_layout(U, seed=42, iterations=100)
            ps = pd.DataFrame(p, index=["x", "y"]).T
            t2 = t.reindex(ps.index)
            for k in ["in_strength", "out_strength", "closeness", "eigenvector"]:
                t2[k] = 0.0
            fig, _, _ = ve_mang(t2, e, ps, "in_degree", "Cộng đồng Louvain", 1, 0, nhan_top=5)
            st.plotly_chart(fig, width="stretch")
