"""
VIỆC 4 - TRỰC QUAN HÓA MẠNG TƯƠNG TÁC
Dùng kết quả của Việc 1 (cạnh), Việc 2 (chỉ số) và Việc 3 (cộng đồng).

Cách dùng:  python truc_quan.py
Đầu ra (ket_qua_viec4/):
    H1_mang_tong_the_louvain.png    mạng khối lớn nhất, màu = cộng đồng Louvain, kích thước = in-degree
    H2_mang_6_do_do.png             cùng một hình mạng, kích thước + màu theo 6 độ đo khác nhau
    H3_mang_trong_so_canh.png       độ dày/màu cạnh theo trọng số (liên kết nhỏ -> lớn)
    H4_cong_dong_lon_nhat.png       cận cảnh cộng đồng lớn nhất, có mũi tên
    H5_kich_thuoc_cong_dong.png     10 cộng đồng Louvain lớn nhất và video chủ yếu
    H6_top10_do_do.png              10 tài khoản đứng đầu theo 4 độ đo
    H7_so_sanh_thuat_toan.png       modularity, số cộng đồng, NMI giữa các thuật toán
    H8_mang_tuong_tac.html          mạng tương tác (kéo, phóng to, rê chuột xem chỉ số) – 5 cộng đồng lớn nhất
    mang_day_du.gexf                cả mạng + mọi chỉ số + cộng đồng, mở bằng Gephi
    mang_khoi_lon_nhat_da_ve.gexf   khối lớn nhất đã có sẵn vị trí, màu, kích thước (mở Gephi là thấy hình ngay)
    vi_tri_nut.csv                  tọa độ các nút (dùng lại cho ứng dụng Streamlit ở Việc 5)
"""
import math
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D

warnings.filterwarnings("ignore")
RA = Path("ket_qua_viec4")
RA.mkdir(exist_ok=True)
MAU_CD = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
          "#8c564b", "#e377c2", "#17becf", "#bcbd22", "#7f7f7f"]
XAM = "#d0d0d0"


def doc():
    canh = pd.read_csv("du_lieu/canh_tuong_tac.csv", encoding="utf-8-sig")
    v2 = pd.read_csv("ket_qua_viec2/chi_so_nut.csv", encoding="utf-8-sig", index_col="user_id")
    v3 = pd.read_csv("ket_qua_viec3/cong_dong_nut.csv", encoding="utf-8-sig", index_col="user_id")
    v3 = v3.drop(columns=[c for c in ["in_degree", "out_degree"] if c in v3.columns])
    ds = v2.join(v3, how="left")
    for c in ["Louvain", "Infomap", "Greedy modularity (CNM)", "Label propagation"]:
        if c in ds:
            ds[c] = ds[c].fillna(-1).astype(int)
    ds["betweenness_vo_huong"] = ds["betweenness_vo_huong"].fillna(0.0)
    ds["cpm"] = ds["cpm"].fillna("").astype(str)
    return canh, ds


def bo_tri(U):
    """Tọa độ nút: igraph Fruchterman-Reingold (nhanh); nếu không có igraph thì dùng networkx."""
    nodes = list(U.nodes())
    try:
        import igraph as ig
        idx = {v: i for i, v in enumerate(nodes)}
        g = ig.Graph(n=len(nodes), edges=[(idx[a], idx[b]) for a, b in U.edges()])
        import random
        random.seed(42)
        lay = g.layout_fruchterman_reingold(niter=1500)
        xy = np.array(lay.coords)
    except ImportError:
        print("(Không có igraph, dùng spring_layout của networkx – chậm hơn, khoảng 1–3 phút)")
        p = nx.spring_layout(U, iterations=50, seed=42)
        xy = np.array([p[v] for v in nodes])
    xy = (xy - xy.mean(0)) / xy.std(0)
    return {v: xy[i] for i, v in enumerate(nodes)}


def ve_canh(ax, U, pos, mau="#bbbbbb", lw=0.3, alpha=0.5):
    seg = [(pos[a], pos[b]) for a, b in U.edges()]
    ax.add_collection(LineCollection(seg, colors=mau, linewidths=lw, alpha=alpha, zorder=1))


def kich_thuoc(x, nho=1, lon=400, mu=0.8):
    """Nút giá trị nhỏ thành chấm nhỏ, nút giá trị lớn nổi bật hẳn lên."""
    x = np.asarray(x, dtype=float)
    if x.max() <= 0:
        return np.full_like(x, nho)
    return nho + (lon - nho) * (np.clip(x, 0, None) / x.max()) ** mu


def mau_louvain(ds, nodes, top):
    ma = {c: MAU_CD[i] for i, c in enumerate(top)}
    return [ma.get(ds.at[v, "Louvain"], XAM) for v in nodes]


def khung(ax, tieu_de):
    ax.set_title(tieu_de, fontsize=11)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.autoscale()


def main():
    canh, ds = doc()
    G = nx.DiGraph()
    G.add_weighted_edges_from(canh[["Source", "Target", "Weight"]].itertuples(index=False))
    U = nx.Graph()
    for a, b, d in G.edges(data=True):
        U.add_edge(a, b, weight=d["weight"] + (U[a][b]["weight"] if U.has_edge(a, b) else 0))
    U = U.subgraph(max(nx.connected_components(U), key=len)).copy()
    nodes = list(U.nodes())
    print(f"Vẽ khối lớn nhất: {len(nodes):,} nút, {U.number_of_edges():,} cạnh")

    pos = bo_tri(U)
    pd.DataFrame([(v, *pos[v]) for v in nodes], columns=["user_id", "x", "y"]).to_csv(
        RA / "vi_tri_nut.csv", index=False, encoding="utf-8-sig")
    xy = np.array([pos[v] for v in nodes])
    sub = ds.loc[nodes]
    top_cd = sub["Louvain"].value_counts().index[:10].tolist()
    nhan_top = sub["in_degree"].nlargest(5).index.tolist()

    # ---------- H1: tổng thể, màu Louvain
    fig, ax = plt.subplots(figsize=(11, 11))
    ve_canh(ax, U, pos)
    mau1 = np.array(mau_louvain(ds, nodes, top_cd))
    kt1 = kich_thuoc(sub["in_degree"], 3, 700)
    tt = np.lexsort((kt1, mau1 != XAM))               # nút xám vẽ trước, nút lớn vẽ sau
    ax.scatter(xy[tt, 0], xy[tt, 1], s=kt1[tt], c=mau1[tt], edgecolors="white", linewidths=0.2, zorder=2)
    for v in nhan_top:
        ax.annotate(f"{v}\n(in={int(ds.at[v, 'in_degree'])})", pos[v], fontsize=8, ha="center",
                    xytext=(0, 12), textcoords="offset points", zorder=3,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.8, lw=0))
    leg = [Line2D([], [], marker="o", ls="", color=MAU_CD[i], label=f"Cộng đồng {c} ({(sub['Louvain'] == c).sum()} người)")
           for i, c in enumerate(top_cd)] + [Line2D([], [], marker="o", ls="", color=XAM, label="Các cộng đồng khác")]
    ax.legend(handles=leg, loc="lower left", fontsize=8, frameon=True)
    khung(ax, "Hình 1. Mạng tương tác người dùng (khối lớn nhất)\nMàu = cộng đồng Louvain; kích thước nút = in-degree (số người trả lời mình)")
    fig.tight_layout()
    fig.savefig(RA / "H1_mang_tong_the_louvain.png", dpi=200)
    plt.close(fig)

    # ---------- H2: 6 độ đo trên cùng hình mạng
    do_do = [("in_degree", "In-degree (được trả lời)"), ("out_degree", "Out-degree (đi trả lời)"),
             ("betweenness_vo_huong", "Betweenness (cầu nối)"), ("pagerank", "PageRank"),
             ("eigenvector", "Eigenvector"), ("closeness", "Closeness")]
    fig, axs = plt.subplots(2, 3, figsize=(16, 11))
    for ax, (c, ten) in zip(axs.ravel(), do_do):
        gt = sub[c].values.astype(float)
        thu_tu = np.argsort(gt)                       # nút giá trị cao vẽ sau cùng (nằm trên)
        ve_canh(ax, U, pos, lw=0.2, alpha=0.35)
        sc = ax.scatter(xy[thu_tu, 0], xy[thu_tu, 1], s=kich_thuoc(gt[thu_tu], 0.5, 350), c=gt[thu_tu],
                        cmap="viridis", zorder=2, linewidths=0)
        fig.colorbar(sc, ax=ax, fraction=0.035, pad=0.01)
        dau = sub[c].idxmax()
        ax.annotate(dau, pos[dau], fontsize=7, xytext=(0, 10), textcoords="offset points", ha="center",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.8, lw=0))
        khung(ax, ten)
    fig.suptitle("Hình 2. Cùng một mạng, kích thước và màu nút theo 6 độ đo khác nhau", fontsize=14)
    fig.tight_layout()
    fig.savefig(RA / "H2_mang_6_do_do.png", dpi=170)
    plt.close(fig)

    # ---------- H3: trọng số cạnh (liên kết nhỏ -> lớn)
    w = np.array([d["weight"] for _, _, d in U.edges(data=True)], dtype=float)
    seg = np.array([(pos[a], pos[b]) for a, b in U.edges()])
    thu_tu = np.argsort(w)
    cmap = plt.get_cmap("plasma_r")
    chuan = matplotlib.colors.LogNorm(vmin=1, vmax=max(2, w.max()))
    fig, ax = plt.subplots(figsize=(11, 11))
    ax.add_collection(LineCollection(seg[thu_tu], colors=cmap(chuan(w[thu_tu])),
                                     linewidths=0.3 + 2.5 * np.log1p(w[thu_tu]) / np.log1p(w.max()),
                                     alpha=0.85, zorder=1))
    ax.scatter(xy[:, 0], xy[:, 1], s=1.5, c="#555555", zorder=2)
    sm = plt.cm.ScalarMappable(norm=chuan, cmap=cmap)
    fig.colorbar(sm, ax=ax, fraction=0.03, pad=0.01, label="Trọng số cạnh (số lần trả lời, thang log)")
    khung(ax, f"Hình 3. Trọng số liên kết: từ liên kết nhỏ (1 lần, nhạt, mảnh) đến liên kết lớn (tối đa {int(w.max())} lần, đậm, dày)\n"
              f"{(w == 1).mean():.0%} liên kết chỉ có 1 lượt trả lời")
    fig.tight_layout()
    fig.savefig(RA / "H3_mang_trong_so_canh.png", dpi=200)
    plt.close(fig)

    # ---------- H4: cận cảnh cộng đồng lớn nhất (có hướng, mũi tên)
    c0 = top_cd[0]
    tv = sub.index[sub["Louvain"] == c0].tolist()
    H = G.subgraph(tv).copy()
    p4 = bo_tri(H.to_undirected())        # Fruchterman-Reingold: tỏa đều quanh tâm, không dồn cục
    fig, ax = plt.subplots(figsize=(11, 11))
    wt = [d["weight"] for _, _, d in H.edges(data=True)]
    nx.draw_networkx_edges(H, p4, ax=ax, width=[0.4 + 0.8 * math.log1p(x) for x in wt], alpha=0.4,
                           edge_color="#888888", arrows=True, arrowsize=6, node_size=20)
    ind = np.array([H.in_degree(v) for v in H])
    outd = np.array([H.out_degree(v) for v in H])
    mau = np.where(ind >= outd, "#d62728", "#1f77b4")
    nx.draw_networkx_nodes(H, p4, ax=ax, node_size=kich_thuoc(ind + outd, 6, 350), node_color=mau,
                           edgecolors="white", linewidths=0.3)
    lech = [(0, 22), (40, -30), (-40, -30), (45, 25), (-45, 25)]
    for k, v in enumerate(sorted(H, key=lambda v: -(H.in_degree(v) + H.out_degree(v)))[:5]):
        ax.annotate(f"{v}\nin={H.in_degree(v)}, out={H.out_degree(v)}", p4[v], fontsize=8, xytext=lech[k],
                    arrowprops=dict(arrowstyle="-", color="#555555", lw=0.5),
                    textcoords="offset points", ha="center",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.85, lw=0))
    ax.legend(handles=[Line2D([], [], marker="o", ls="", color="#d62728", label="Được trả lời nhiều hơn đi trả lời"),
                       Line2D([], [], marker="o", ls="", color="#1f77b4", label="Đi trả lời nhiều hơn được trả lời")],
              loc="lower left", fontsize=9)
    khung(ax, f"Hình 4. Cận cảnh cộng đồng Louvain lớn nhất (cộng đồng {c0}: {len(tv)} tài khoản, {H.number_of_edges()} cạnh có hướng)")
    fig.tight_layout()
    fig.savefig(RA / "H4_cong_dong_lon_nhat.png", dpi=200)
    plt.close(fig)

    # ---------- H5: kích thước 10 cộng đồng lớn nhất + video chủ yếu
    mt = pd.read_csv("ket_qua_viec3/cong_dong_louvain_top.csv", encoding="utf-8-sig")
    fig, ax = plt.subplots(figsize=(12, 6))
    nhan = [f"CĐ {r.louvain_id}" for r in mt.itertuples()]
    ax.barh(nhan[::-1], mt["so_thanh_vien"][::-1], color=MAU_CD[:len(mt)][::-1])
    for i, r in enumerate(mt[::-1].itertuples()):
        vid = str(r.video_chu_yeu)
        vid = vid if len(vid) <= 55 else vid[:52] + "..."
        ax.text(r.so_thanh_vien + 3, i, f"{vid}  ({r.ti_le_tuong_tac_o_video_chu_yeu:.0%})", va="center", fontsize=8)
    ax.set(xlabel="Số thành viên", title="Hình 5. 10 cộng đồng Louvain lớn nhất và video nơi cộng đồng tương tác nhiều nhất")
    ax.set_xlim(0, mt["so_thanh_vien"].max() * 2.3)
    fig.tight_layout()
    fig.savefig(RA / "H5_kich_thuoc_cong_dong.png", dpi=200)
    plt.close(fig)

    # ---------- H6: top 10 theo 4 độ đo
    fig, axs = plt.subplots(2, 2, figsize=(14, 9))
    for ax, (c, ten) in zip(axs.ravel(), [do_do[0], do_do[1], do_do[2], do_do[3]]):
        t10 = ds[c].nlargest(10)[::-1]
        ax.barh(t10.index, t10.values, color="#4c72b0")
        ax.set_title(ten)
        ax.tick_params(axis="y", labelsize=8)
    fig.suptitle("Hình 6. 10 tài khoản đứng đầu theo từng độ đo", fontsize=14)
    fig.tight_layout()
    fig.savefig(RA / "H6_top10_do_do.png", dpi=200)
    plt.close(fig)

    # ---------- H7: so sánh thuật toán + NMI
    dg = pd.read_csv("ket_qua_viec3/danh_gia_thuat_toan.csv", encoding="utf-8-sig")
    M = pd.read_csv("ket_qua_viec3/nmi.csv", encoding="utf-8-sig", index_col=0)
    fig, axs = plt.subplots(1, 3, figsize=(17, 5))
    mau_tt = ["#2ca02c" if t == "Louvain" else "#9e9e9e" for t in dg["thuat_toan"]]
    axs[0].bar(dg["thuat_toan"], dg["modularity"], color=mau_tt)
    axs[0].set(title="Modularity (cao hơn = tốt hơn)", ylim=(0, 1))
    axs[1].bar(dg["thuat_toan"], dg["so_cong_dong"], color=mau_tt)
    axs[1].set(title="Số cộng đồng tìm được")
    for ax in axs[:2]:
        ax.tick_params(axis="x", rotation=20, labelsize=8)
        for p in ax.patches:
            ax.annotate(f"{p.get_height():,.0f}" if p.get_height() >= 10 else f"{p.get_height():.3f}", (p.get_x() + p.get_width() / 2, p.get_height()),
                        ha="center", va="bottom", fontsize=8)
    im = axs[2].imshow(M.values, cmap="Blues", vmin=0, vmax=1)
    axs[2].set_xticks(range(len(M)), M.columns, rotation=20, fontsize=8)
    axs[2].set_yticks(range(len(M)), M.index, fontsize=8)
    for i in range(len(M)):
        for j in range(len(M)):
            axs[2].text(j, i, f"{M.values[i, j]:.2f}", ha="center", va="center",
                        color="white" if M.values[i, j] > 0.6 else "black", fontsize=9)
    axs[2].set_title("NMI giữa các thuật toán (1 = giống hệt)")
    fig.colorbar(im, ax=axs[2], fraction=0.046)
    fig.suptitle("Hình 7. So sánh các thuật toán phát hiện cộng đồng (Louvain tô xanh)", fontsize=14)
    fig.tight_layout()
    fig.savefig(RA / "H7_so_sanh_thuat_toan.png", dpi=200)
    plt.close(fig)

    # ---------- H8: mạng tương tác HTML (5 cộng đồng lớn nhất)
    try:
        from pyvis.network import Network
        chon = sub.index[sub["Louvain"].isin(top_cd[:5])].tolist()
        H = G.subgraph(chon)
        net = Network(height="800px", width="100%", directed=True, bgcolor="#ffffff", cdn_resources="in_line")
        ma = {c: MAU_CD[i] for i, c in enumerate(top_cd)}
        mx = max(1, ds.loc[chon, "in_degree"].max())
        for v in H:
            r = ds.loc[v]
            net.add_node(v, label=v if r["in_degree"] >= 0.15 * mx else " ",
                         color=ma.get(r["Louvain"], XAM), size=5 + 40 * math.sqrt(r["in_degree"] / mx),
                         title=(f"{v}\nCộng đồng Louvain: {r['Louvain']}\nIn-degree: {int(r['in_degree'])}\n"
                                f"Out-degree: {int(r['out_degree'])}\nBetweenness (vô hướng): {r['betweenness_vo_huong']:.4f}\n"
                                f"PageRank: {r['pagerank']:.5f}"))
        for a, b, d in H.edges(data=True):
            net.add_edge(a, b, value=d["weight"], title=f"{a} → {b}: {d['weight']} lần")
        net.barnes_hut(gravity=-3000, spring_length=80)
        net.toggle_physics(True)
        net.write_html(str(RA / "H8_mang_tuong_tac.html"), notebook=False)
    except ImportError:
        print("(Chưa cài pyvis – bỏ qua H8. Cài: pip install pyvis)")

    # ---------- GEXF cho Gephi
    so = [c for c in ds.columns if c != "cpm" and pd.api.types.is_numeric_dtype(ds[c])]
    for c in so:
        kieu = int if c in ["Louvain", "Infomap", "Greedy modularity (CNM)", "Label propagation",
                            "in_degree", "out_degree", "degree", "k_core", "thanh_phan"] else float
        nx.set_node_attributes(G, {v: kieu(x) for v, x in ds[c].items()}, c.replace(" ", "_").replace("(", "").replace(")", ""))
    nx.set_node_attributes(G, {v: str(x) for v, x in ds["cpm"].items()}, "cpm")
    nx.set_node_attributes(G, {v: int(v in pos) for v in G}, "khoi_lon_nhat")
    nx.write_gexf(G, RA / "mang_day_du.gexf")

    K = G.subgraph(nodes).copy()
    ma = {c: MAU_CD[i] for i, c in enumerate(top_cd)}
    kt = dict(zip(nodes, kich_thuoc(sub["in_degree"], 2, 60)))
    for v in K:
        h = ma.get(ds.at[v, "Louvain"], XAM).lstrip("#")
        K.nodes[v]["viz"] = {"position": {"x": float(pos[v][0] * 1000), "y": float(pos[v][1] * 1000), "z": 0.0},
                             "color": {"r": int(h[0:2], 16), "g": int(h[2:4], 16), "b": int(h[4:6], 16), "a": 1.0},
                             "size": float(kt[v])}
    nx.write_gexf(K, RA / "mang_khoi_lon_nhat_da_ve.gexf")
    print(f"Xong. Đã lưu {len(list(RA.iterdir()))} file trong thư mục {RA}/")


if __name__ == "__main__":
    main()
