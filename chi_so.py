"""
VIỆC 2 - TÍNH CÁC CHỈ SỐ MẠNG XÃ HỘI
Mạng: người dùng -> người dùng (A trả lời B), có hướng, có trọng số.

Cách dùng:  python chi_so.py
Đầu vào:    du_lieu/canh_tuong_tac.csv   (Source, Target, Weight)
Đầu ra (thư mục ket_qua_viec2/):
    chi_so_toan_mang.csv     chỉ số của cả mạng (density, reciprocity, clustering, ...)
    chi_so_nut.csv           chỉ số của từng nút (degree, betweenness, eigenvector, ...)
    top10_<chi_so>.csv       10 tài khoản cao nhất theo từng chỉ số
    phan_phoi_bac.png        biểu đồ phân phối bậc (degree distribution)
    mang_tuong_tac.gexf      mạng kèm các chỉ số, mở bằng Gephi (dùng cho Việc 4)
"""
import time
import warnings
warnings.filterwarnings('ignore')
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd

VAO = Path("du_lieu/canh_tuong_tac.csv")
RA = Path("ket_qua_viec2")
RA.mkdir(exist_ok=True)


def gini(x):
    """Hệ số Gini: 0 = mọi người như nhau, gần 1 = tập trung vào rất ít người."""
    x = np.sort(np.asarray(x, dtype=float))
    if x.sum() == 0:
        return 0.0
    n = len(x)
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def bao(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main():
    canh = pd.read_csv(VAO, encoding="utf-8-sig")
    G = nx.DiGraph()
    G.add_weighted_edges_from(canh[["Source", "Target", "Weight"]].itertuples(index=False))
    U = G.to_undirected()                   # bản vô hướng cho các chỉ số chỉ định nghĩa trên mạng vô hướng
    n, m = G.number_of_nodes(), G.number_of_edges()
    bao(f"Đã dựng mạng: {n:,} nút, {m:,} cạnh có hướng")

    # ---------------- thành phần liên thông
    wcc = sorted(nx.weakly_connected_components(G), key=len, reverse=True)
    scc = sorted(nx.strongly_connected_components(G), key=len, reverse=True)
    lcc = U.subgraph(wcc[0]).copy()          # thành phần lớn nhất (vô hướng)
    thanh_phan = {v: i for i, c in enumerate(wcc) for v in c}

    # ---------------- chỉ số từng nút
    bao("Tính degree, strength...")
    ds = pd.DataFrame(index=list(G.nodes()))
    ds["in_degree"] = pd.Series(dict(G.in_degree()))
    ds["out_degree"] = pd.Series(dict(G.out_degree()))
    ds["degree"] = ds["in_degree"] + ds["out_degree"]
    ds["in_strength"] = pd.Series(dict(G.in_degree(weight="weight")))
    ds["out_strength"] = pd.Series(dict(G.out_degree(weight="weight")))
    ds["degree_centrality"] = pd.Series(nx.degree_centrality(G))
    ds["in_degree_centrality"] = pd.Series(nx.in_degree_centrality(G))
    ds["out_degree_centrality"] = pd.Series(nx.out_degree_centrality(G))

    bao("Tính betweenness centrality (có thể mất vài phút)...")
    ds["betweenness"] = pd.Series(nx.betweenness_centrality(G, normalized=True))

    bao("Tính closeness centrality...")
    ds["closeness"] = pd.Series(nx.closeness_centrality(G))           # theo đường đi tới nút (incoming)

    bao("Tính eigenvector centrality (trên thành phần lớn nhất, vô hướng, có trọng số)...")
    ev = nx.eigenvector_centrality_numpy(lcc, weight="weight")
    ds["eigenvector"] = pd.Series(ev).reindex(ds.index).fillna(0.0)

    bao("Tính PageRank, HITS...")
    ds["pagerank"] = pd.Series(nx.pagerank(G, weight="weight"))
    hub, auth = nx.hits(G, max_iter=1000, normalized=True)
    ds["hub"] = pd.Series(hub)
    ds["authority"] = pd.Series(auth)

    bao("Tính clustering coefficient, k-core...")
    ds["clustering"] = pd.Series(nx.clustering(U))
    U_khong_vong = U.copy()
    U_khong_vong.remove_edges_from(nx.selfloop_edges(U_khong_vong))
    ds["k_core"] = pd.Series(nx.core_number(U_khong_vong))
    ds["thanh_phan"] = pd.Series(thanh_phan)
    ds.index.name = "user_id"
    ds = ds.sort_values("degree", ascending=False)
    ds.to_csv(RA / "chi_so_nut.csv", encoding="utf-8-sig")

    # ---------------- chỉ số toàn mạng
    bao("Tính chỉ số toàn mạng (đường đi ngắn nhất trên thành phần lớn nhất)...")
    hai_chieu = sum(1 for u, v in G.edges() if G.has_edge(v, u))
    deg = ds["degree"].values
    top1 = ds["degree"].nlargest(max(1, n // 100)).index
    canh_top1 = sum(1 for u, v in G.edges() if u in top1 or v in top1)
    tm = [
        ("So_nut", n, "Số tài khoản có tham gia trả lời hoặc được trả lời"),
        ("So_canh", m, "Số cặp A → B khác nhau"),
        ("Tong_trong_so", int(canh["Weight"].sum()), "Tổng số lượt trả lời"),
        ("Density", nx.density(G), "Mật độ: số cạnh thực tế / số cạnh tối đa có thể"),
        ("Bac_trung_binh", deg.mean(), "Trung bình số người mỗi tài khoản có tương tác (vào + ra)"),
        ("In_degree_trung_binh", ds["in_degree"].mean(), "= out-degree trung bình = số cạnh / số nút"),
        ("Bac_lon_nhat", int(deg.max()), "Tài khoản có nhiều kết nối nhất"),
        ("Reciprocity", nx.reciprocity(G), "Tỉ lệ cạnh có chiều ngược lại (A → B và B → A)"),
        ("So_cap_tra_loi_qua_lai", hai_chieu // 2, "Số cặp tài khoản trả lời qua lại hai chiều"),
        ("Clustering_trung_binh", nx.average_clustering(U), "Hệ số phân cụm trung bình (vô hướng)"),
        ("Transitivity", nx.transitivity(U), "Tỉ lệ bộ ba khép kín trên toàn mạng"),
        ("So_thanh_phan_lien_thong_yeu", len(wcc), "Số nhóm tách rời nhau"),
        ("Thanh_phan_lon_nhat_so_nut", len(wcc[0]), "Số nút trong nhóm lớn nhất"),
        ("Thanh_phan_lon_nhat_ti_le", len(wcc[0]) / n, "Tỉ lệ nút thuộc nhóm lớn nhất"),
        ("So_thanh_phan_lien_thong_manh", len(scc), "Số nhóm mà trong đó ai cũng tới được ai theo chiều mũi tên"),
        ("SCC_lon_nhat_so_nut", len(scc[0]), "Số nút trong thành phần liên thông mạnh lớn nhất"),
        ("Duong_di_trung_binh_LCC", nx.average_shortest_path_length(lcc), "Số bước trung bình giữa hai tài khoản (nhóm lớn nhất, vô hướng)"),
        ("Duong_kinh_LCC", nx.diameter(lcc), "Khoảng cách xa nhất giữa hai tài khoản (nhóm lớn nhất)"),
        ("Assortativity_bac", nx.degree_assortativity_coefficient(U), "Âm: tài khoản nhiều kết nối hay nối với tài khoản ít kết nối"),
        ("Gini_in_degree", gini(ds["in_degree"]), "Mức tập trung của việc được trả lời (0 = đều, 1 = tập trung)"),
        ("Gini_out_degree", gini(ds["out_degree"]), "Mức tập trung của việc đi trả lời"),
        ("Ti_le_canh_dinh_toi_top1pct", canh_top1 / m, "Tỉ lệ cạnh có dính tới 1% tài khoản nhiều kết nối nhất"),
        ("Ti_le_nut_bac_1", float((deg == 1).mean()), "Tỉ lệ tài khoản chỉ có đúng 1 kết nối"),
    ]
    try:
        import powerlaw
        fit = powerlaw.Fit(deg, discrete=True, verbose=False)
        R, p = fit.distribution_compare("power_law", "lognormal")
        tm += [("Power_law_alpha", fit.power_law.alpha, "Số mũ luật lũy thừa của phân phối bậc"),
               ("Power_law_xmin", fit.power_law.xmin, "Bậc nhỏ nhất áp dụng luật lũy thừa"),
               ("So_sanh_powerlaw_vs_lognormal_R", R, "R > 0: power law phù hợp hơn; R < 0: lognormal phù hợp hơn"),
               ("So_sanh_p_value", p, "p < 0,05 thì kết luận so sánh mới có ý nghĩa")]
    except ImportError:
        print("(Chưa cài thư viện powerlaw, bỏ qua phần kiểm định luật lũy thừa)")
    tm = pd.DataFrame(tm, columns=["chi_so", "gia_tri", "y_nghia"])
    tm.to_csv(RA / "chi_so_toan_mang.csv", index=False, encoding="utf-8-sig")

    # ---------------- top 10
    for cs in ["in_degree", "out_degree", "in_strength", "betweenness", "closeness",
               "eigenvector", "pagerank", "authority", "hub"]:
        ds[cs].nlargest(10).to_csv(RA / f"top10_{cs}.csv", encoding="utf-8-sig")

    # ---------------- phân phối bậc
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for cot, mau in [("in_degree", "tab:blue"), ("out_degree", "tab:orange"), ("degree", "tab:green")]:
        dem = ds[cot][ds[cot] > 0].value_counts().sort_index()
        nho = dem[dem.index <= 15]
        ax[0].bar(nho.index + {"in_degree": -0.27, "out_degree": 0, "degree": 0.27}[cot],
                  nho.values, width=0.27, color=mau, label=cot)
        ax[1].loglog(dem.index, dem.values, "o", ms=4, color=mau, label=cot, alpha=.75)
    ax[0].set(title="Phân phối bậc (bậc 1–15)", xlabel="Bậc (degree)", ylabel="Số tài khoản")
    ax[1].set(title="Phân phối bậc (thang log–log)", xlabel="Bậc (log)", ylabel="Số tài khoản (log)")
    for a in ax:
        a.legend()
    fig.tight_layout()
    fig.savefig(RA / "phan_phoi_bac.png", dpi=150)

    # ---------------- xuất cho Gephi
    for c in ds.columns:
        nx.set_node_attributes(G, {k: float(v) for k, v in ds[c].items()}, c)
    nx.write_gexf(G, RA / "mang_tuong_tac.gexf")

    # ---------------- in tóm tắt
    pd.set_option("display.width", 200, "display.max_colwidth", 80)
    print("\n================ CHỈ SỐ TOÀN MẠNG ================")
    print(tm.to_string(index=False, float_format=lambda x: f"{x:,.4f}"))
    print("\n================ TOP 10 THEO TỪNG CHỈ SỐ ================")
    cot_xem = ["in_degree", "out_degree", "betweenness", "eigenvector", "pagerank"]
    for cs in cot_xem:
        print(f"\n--- {cs} ---")
        print(ds.sort_values(cs, ascending=False)[cot_xem].head(10).to_string(float_format=lambda x: f"{x:.4f}"))
    bao(f"Xong. Kết quả trong thư mục {RA}/")


if __name__ == "__main__":
    main()
