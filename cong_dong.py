"""
VIỆC 3 - CHỌN THUẬT TOÁN PHÁT HIỆN CỘNG ĐỒNG
Mạng: người dùng -> người dùng (A trả lời B), có hướng, có trọng số.
Chạy trên THÀNH PHẦN LIÊN THÔNG LỚN NHẤT (khối chung chiếm khoảng 74% số nút).

Thuật toán so sánh:
    1. Louvain                  (tối ưu modularity, mạng vô hướng có trọng số)
    2. Infomap                  (dòng chảy thông tin, dùng được HƯỚNG và trọng số)
    3. Greedy modularity (CNM)  (tối ưu modularity kiểu gộp dần, làm mốc so sánh)
    4. Label propagation        (lan truyền nhãn, nhanh, làm mốc so sánh)
    5. CPM - Clique Percolation  (cộng đồng CHỒNG LẤN, k = 3)
Tiêu chí phân hoạch: modularity, coverage, performance, conductance, số cộng đồng, kích thước.
So sánh độ giống nhau giữa các phân hoạch: NMI. Độ ổn định của Louvain: NMI giữa 10 lần chạy.

Cách dùng:  python cong_dong.py
Đầu vào:    du_lieu/canh_tuong_tac.csv, du_lieu/canh_chi_tiet.csv, du_lieu/videos.csv
Đầu ra (ket_qua_viec3/):
    danh_gia_thuat_toan.csv   bảng so sánh các thuật toán theo các tiêu chí phân hoạch
    nmi.csv                   ma trận NMI giữa các thuật toán
    cong_dong_nut.csv         cộng đồng của từng tài khoản + betweenness vô hướng
    cong_dong_louvain_top.csv 10 cộng đồng Louvain lớn nhất: số thành viên, nhân vật chính, video chủ yếu
    cpm_cong_dong.csv         các cộng đồng chồng lấn theo CPM
    kich_thuoc_cong_dong.png  biểu đồ kích thước cộng đồng
    mang_cong_dong.gexf       mạng kèm cộng đồng (mở bằng Gephi ở Việc 4)
"""
import time
import warnings
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from networkx.algorithms import community as nxc
from sklearn.metrics import normalized_mutual_info_score as nmi

warnings.filterwarnings("ignore")
DL = Path("du_lieu")
RA = Path("ket_qua_viec3")
RA.mkdir(exist_ok=True)
SEED = 42


def bao(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def nhan(communities, nodes):
    """Chuyển danh sách cộng đồng -> nhãn của từng nút (theo thứ tự nodes)."""
    m = {v: i for i, c in enumerate(communities) for v in c}
    return [m[v] for v in nodes]


def danh_gia(ten, comms, U, giay):
    comms = [set(c) for c in comms]
    cov, perf = nxc.partition_quality(U, comms)
    lon = [c for c in comms if len(c) >= 3]
    cond = [nx.conductance(U, c) for c in lon if len(c) < U.number_of_nodes()]
    kt = sorted((len(c) for c in comms), reverse=True)
    return {
        "thuat_toan": ten,
        "so_cong_dong": len(comms),
        "so_cong_dong_tu_10_nut": sum(k >= 10 for k in kt),
        "lon_nhat": kt[0],
        "ti_le_lon_nhat": kt[0] / U.number_of_nodes(),
        "kich_thuoc_trung_vi": float(np.median(kt)),
        "modularity": nxc.modularity(U, comms, weight="weight"),
        "coverage": cov,
        "performance": perf,
        "conductance_tb": float(np.mean(cond)) if cond else np.nan,
        "thoi_gian_giay": round(giay, 2),
    }


def main():
    canh = pd.read_csv(DL / "canh_tuong_tac.csv", encoding="utf-8-sig")
    G_all = nx.DiGraph()
    G_all.add_weighted_edges_from(canh[["Source", "Target", "Weight"]].itertuples(index=False))
    lcc_nodes = max(nx.weakly_connected_components(G_all), key=len)
    G = G_all.subgraph(lcc_nodes).copy()
    # bản vô hướng: trọng số = tổng hai chiều (A->B và B->A)
    U = nx.Graph()
    for a, b, d in G.edges(data=True):
        w = d["weight"] + (U[a][b]["weight"] if U.has_edge(a, b) else 0)
        U.add_edge(a, b, weight=w)
    nodes = list(U.nodes())
    bao(f"Thành phần lớn nhất: {U.number_of_nodes():,} nút ({U.number_of_nodes() / G_all.number_of_nodes():.1%}), "
        f"{G.number_of_edges():,} cạnh có hướng")

    ket_qua, phan_hoach = [], {}

    # 1. Louvain
    bao("Chạy Louvain...")
    t = time.time()
    louvain = nxc.louvain_communities(U, weight="weight", resolution=1.0, seed=SEED)
    ket_qua.append(danh_gia("Louvain", louvain, U, time.time() - t))
    phan_hoach["Louvain"] = louvain

    # 2. Infomap (có hướng, có trọng số)
    bao("Chạy Infomap...")
    try:
        from infomap import Infomap
        t = time.time()
        idx = {v: i for i, v in enumerate(nodes)}
        im = Infomap(f"--directed --two-level --silent --seed {SEED} --num-trials 5")
        for a, b, d in G.edges(data=True):
            im.add_link(idx[a], idx[b], d["weight"])
        im.run()
        mod = {}
        for node in im.tree:
            if node.is_leaf:
                mod.setdefault(node.module_id, set()).add(nodes[node.node_id])
        infomap_c = list(mod.values())
        ket_qua.append(danh_gia("Infomap", infomap_c, U, time.time() - t))
        phan_hoach["Infomap"] = infomap_c
        bao(f"  Infomap codelength = {im.codelength:.4f} bit")
    except ImportError:
        print("Chưa cài infomap (pip install infomap) - bỏ qua")

    # 3. Greedy modularity (Clauset-Newman-Moore)
    bao("Chạy Greedy modularity...")
    t = time.time()
    greedy = nxc.greedy_modularity_communities(U, weight="weight")
    ket_qua.append(danh_gia("Greedy modularity (CNM)", greedy, U, time.time() - t))
    phan_hoach["Greedy modularity (CNM)"] = greedy

    # 4. Label propagation
    bao("Chạy Label propagation...")
    t = time.time()
    lpa = list(nxc.asyn_lpa_communities(U, weight="weight", seed=SEED))
    ket_qua.append(danh_gia("Label propagation", lpa, U, time.time() - t))
    phan_hoach["Label propagation"] = lpa

    bang = pd.DataFrame(ket_qua)
    bang.to_csv(RA / "danh_gia_thuat_toan.csv", index=False, encoding="utf-8-sig")

    # NMI giữa các thuật toán
    ten = list(phan_hoach)
    nh = {k: nhan(v, nodes) for k, v in phan_hoach.items()}
    M = pd.DataFrame([[nmi(nh[a], nh[b]) for b in ten] for a in ten], index=ten, columns=ten)
    M.to_csv(RA / "nmi.csv", encoding="utf-8-sig")

    # Độ ổn định Louvain: 10 lần chạy với seed khác nhau
    bao("Kiểm tra độ ổn định Louvain (10 lần chạy)...")
    lan = [nhan(nxc.louvain_communities(U, weight="weight", seed=s), nodes) for s in range(10)]
    on_dinh = [nmi(a, b) for a, b in combinations(lan, 2)]
    mods = [nxc.modularity(U, [set(np.array(nodes)[np.array(l) == k]) for k in set(l)], weight="weight") for l in lan]

    # 5. CPM - cộng đồng chồng lấn
    bao("Chạy CPM (clique percolation, k = 3)...")
    t = time.time()
    U_kv = U.copy()
    U_kv.remove_edges_from(nx.selfloop_edges(U_kv))
    cpm = [set(c) for c in nxc.k_clique_communities(U_kv, 3)]
    t_cpm = time.time() - t
    thuoc = {}
    for i, c in enumerate(cpm):
        for v in c:
            thuoc.setdefault(v, []).append(i)
    chong = sum(1 for v in thuoc if len(thuoc[v]) > 1)
    pd.DataFrame([{"cpm_id": i, "so_nut": len(c), "thanh_vien": " ".join(sorted(c))}
                  for i, c in enumerate(sorted(cpm, key=len, reverse=True))]
                 ).to_csv(RA / "cpm_cong_dong.csv", index=False, encoding="utf-8-sig")

    # Betweenness vô hướng (tìm người làm cầu nối)
    bao("Tính betweenness vô hướng trên khối lớn nhất (có thể mất 1-3 phút)...")
    btw = nx.betweenness_centrality(U, normalized=True)

    # Bảng cộng đồng từng nút
    ds = pd.DataFrame(index=nodes)
    ds.index.name = "user_id"
    for k in phan_hoach:
        ds[k] = nh[k]
    ds["cpm"] = [";".join(map(str, thuoc.get(v, []))) for v in nodes]
    ds["in_degree"] = [G.in_degree(v) for v in nodes]
    ds["out_degree"] = [G.out_degree(v) for v in nodes]
    ds["betweenness_vo_huong"] = [btw[v] for v in nodes]
    ds.to_csv(RA / "cong_dong_nut.csv", encoding="utf-8-sig")

    # Mô tả 10 cộng đồng Louvain lớn nhất: nhân vật chính + video chủ yếu (trả lời CH3)
    ct = pd.read_csv(DL / "canh_chi_tiet.csv", encoding="utf-8-sig")
    vd = pd.read_csv(DL / "videos.csv", encoding="utf-8-sig").set_index("video_id")["tieu_de"]
    cd = ds["Louvain"]
    ct = ct[ct["nguon"].isin(cd.index) & ct["dich"].isin(cd.index)]
    ct = ct.assign(cd_nguon=ct["nguon"].map(cd), cd_dich=ct["dich"].map(cd))
    trong = ct[ct["cd_nguon"] == ct["cd_dich"]]
    mo_ta = []
    for c in cd.value_counts().index[:10]:
        tv = ds[ds["Louvain"] == c]
        sub = U.subgraph(tv.index)
        v = trong[trong["cd_nguon"] == c]["video_id"].value_counts()
        mo_ta.append({
            "louvain_id": c,
            "so_thanh_vien": len(tv),
            "so_canh_ben_trong": sub.number_of_edges(),
            "mat_do_ben_trong": nx.density(sub),
            "nhan_vat_chinh (in-degree cao nhất)": tv["in_degree"].idxmax(),
            "in_degree_nhan_vat_chinh": int(tv["in_degree"].max()),
            "cau_noi (betweenness vô hướng cao nhất)": tv["betweenness_vo_huong"].idxmax(),
            "so_video_lien_quan": int(v.size),
            "video_chu_yeu": vd.get(v.index[0], v.index[0]) if len(v) else "",
            "ti_le_tuong_tac_o_video_chu_yeu": float(v.iloc[0] / v.sum()) if len(v) else np.nan,
        })
    mo_ta = pd.DataFrame(mo_ta)
    mo_ta.to_csv(RA / "cong_dong_louvain_top.csv", index=False, encoding="utf-8-sig")

    # Biểu đồ kích thước cộng đồng
    fig, ax = plt.subplots(figsize=(9, 4))
    for k, mau in zip(phan_hoach, ["tab:blue", "tab:orange", "tab:green", "tab:red"]):
        kt = sorted((len(c) for c in phan_hoach[k]), reverse=True)[:30]
        ax.plot(range(1, len(kt) + 1), kt, "o-", ms=3, color=mau, label=k)
    ax.set(title="Kích thước 30 cộng đồng lớn nhất theo từng thuật toán",
           xlabel="Thứ hạng cộng đồng", ylabel="Số thành viên", yscale="log")
    ax.legend()
    fig.tight_layout()
    fig.savefig(RA / "kich_thuoc_cong_dong.png", dpi=150)

    # Xuất cho Gephi: cả mạng có hướng, kèm cộng đồng (nút ngoài khối lớn nhất = -1)
    for k in list(phan_hoach) + ["betweenness_vo_huong"]:
        nx.set_node_attributes(G_all, {v: (-1.0 if k == "betweenness_vo_huong" else -1) for v in G_all}, k.replace(" ", "_"))
        nx.set_node_attributes(G_all, {v: float(x) if k == "betweenness_vo_huong" else int(x)
                                       for v, x in ds[k].items()}, k.replace(" ", "_"))
    nx.write_gexf(G_all, RA / "mang_cong_dong.gexf")

    # In kết quả
    pd.set_option("display.width", 220, "display.max_colwidth", 60)
    print("\n============ SO SÁNH CÁC THUẬT TOÁN (tiêu chí phân hoạch) ============")
    print(bang.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print("\n============ NMI GIỮA CÁC THUẬT TOÁN ============")
    print(M.round(3).to_string())
    print(f"\nĐộ ổn định Louvain (10 lần): NMI trung bình = {np.mean(on_dinh):.3f}, "
          f"modularity từ {min(mods):.4f} đến {max(mods):.4f}")
    print(f"\nCPM (k = 3): {len(cpm)} cộng đồng chồng lấn, phủ {len(thuoc):,} nút "
          f"({len(thuoc) / len(nodes):.1%}), {chong} nút thuộc từ 2 cộng đồng trở lên, {t_cpm:.1f} giây")
    print("\n============ 10 CỘNG ĐỒNG LOUVAIN LỚN NHẤT ============")
    print(mo_ta.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print("\n============ TOP 10 CẦU NỐI (betweenness vô hướng) ============")
    print(ds.sort_values("betweenness_vo_huong", ascending=False)
            [["betweenness_vo_huong", "in_degree", "out_degree", "Louvain"]].head(10).to_string())
    bao(f"Xong. Kết quả trong thư mục {RA}/")


if __name__ == "__main__":
    main()
