import matplotlib
matplotlib.use("Agg")

import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.stats import chi2_contingency
from sklearn.cluster import DBSCAN

from config import (EMS_BUILDINGS, EMS_HYDRO, NOAH_FLOOD, SSA_FILES,
                    WORKING_CRS, TEAL, DARK, save, require_data)


def load():
    ems = gpd.read_file(EMS_BUILDINGS).to_crs(WORKING_CRS)
    flood = gpd.read_file(NOAH_FLOOD).to_crs(WORKING_CRS)
    ems["is_damaged"] = ems["damage_gra"].isin(
        ["Damaged", "Destroyed", "Possibly damaged"])
    print("EMS building points :", len(ems))
    print("damage grades       :", ems["damage_gra"].value_counts().to_dict())
    print("NOAH flood classes  :", flood["Var"].value_counts().to_dict())
    return ems, flood


def flood_association(ems, flood):
    flood_u = flood.union_all()
    ems["in_flood"] = ems.geometry.within(flood_u)
    dmg, und = ems[ems.is_damaged], ems[~ems.is_damaged]
    print(f"DAMAGED   inside flood zone: {100*dmg.in_flood.mean():.1f}%  (n={len(dmg)})")
    print(f"UNDAMAGED inside flood zone: {100*und.in_flood.mean():.1f}%  (n={len(und)})")
    ct = pd.crosstab(ems.is_damaged, ems.in_flood)
    chi2, p, _, _ = chi2_contingency(ct)
    print(f"chi-square p-value: {p:.3f}  ->",
          "no significant association" if p > 0.05 else "significant")
    return flood_u


def severity_gradient(ems):
    order = ["Damaged", "Possibly damaged", "Destroyed"]
    labels, pct_out, ns = [], [], []
    for g in order:
        sub = ems[ems["damage_gra"] == g]
        labels.append(g)
        ns.append(len(sub))
        pct_out.append(100 * (~sub["in_flood"]).mean())

    fig, ax = plt.subplots(figsize=(8, 5))
    colors = [TEAL if l != "Destroyed" else DARK for l in labels]
    bars = ax.bar(labels, pct_out, color=colors, width=0.62)
    for b, p, n in zip(bars, pct_out, ns):
        ax.text(b.get_x() + b.get_width() / 2, p - 6, f"{p:.0f}%", ha="center",
                va="top", color="white", fontsize=14, fontweight="bold")
        ax.text(b.get_x() + b.get_width() / 2, 2, f"n={n}", ha="center",
                va="bottom", color="white", fontsize=9)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% of buildings OUTSIDE any flood zone")
    ax.set_title("Fig 1 - More severe damage is LESS associated with flood zones\n"
                 "(Typhoon Odette, Cebu City)", color=DARK, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "fig1_severity_gradient.png")
    plt.close(fig)


def coverage_check(ems, flood):
    hull = flood.union_all().convex_hull
    envelope = gpd.GeoSeries([hull], crs=flood.crs).buffer(500).iloc[0]
    ems["in_coverage"] = ems.geometry.within(envelope)
    print(f"damaged buildings inside coverage envelope: "
          f"{100*ems[ems.is_damaged].in_coverage.mean():.1f}%  "
          f"(0% gap = result is real)")


def clusters(ems):
    destroyed = ems[ems["damage_gra"] == "Destroyed"].copy()
    xy = np.c_[destroyed.geometry.x, destroyed.geometry.y]
    destroyed["cluster"] = DBSCAN(eps=300, min_samples=15).fit(xy).labels_
    cl = sorted(c for c in destroyed["cluster"].unique() if c != -1)

    hydro = gpd.read_file(EMS_HYDRO).to_crs(WORKING_CRS)
    coast = hydro[hydro["obj_type"].str.contains("Coastline", case=False, na=False)]
    rivers = hydro[hydro["obj_type"].str.contains("River|Stream", case=False, na=False)]
    coast_u = coast.union_all() if len(coast) else None

    fig, ax = plt.subplots(figsize=(9, 8))
    if len(rivers):
        rivers.plot(ax=ax, color="#8ECAE6", lw=1.0, alpha=0.9, zorder=2)
    if len(coast):
        coast.plot(ax=ax, color="#1F6FB2", lw=2.0, alpha=0.95, zorder=3)
    noise = destroyed[destroyed.cluster == -1]
    noise.plot(ax=ax, color="#CCCCCC", markersize=5, alpha=0.6, zorder=4)
    leg = [Line2D([0], [0], marker="o", color="w", markerfacecolor="#CCCCCC",
                  markersize=7, label=f"scattered (n={len(noise)})")]
    cmap = plt.get_cmap("tab10")
    for i, c in enumerate(cl):
        sub = destroyed[destroyed.cluster == c]
        near_coast = (sub.geometry.distance(coast_u) < 150).mean() if coast_u is not None else 0
        tag = "near coast" if near_coast >= 0.5 else "near river"
        sub.plot(ax=ax, color=cmap(i % 10), markersize=16, alpha=0.9,
                 edgecolor="white", linewidth=0.4, zorder=5)
        leg.append(Line2D([0], [0], marker="o", color="w",
                          markerfacecolor=cmap(i % 10), markersize=9,
                          label=f"Cluster {c+1}: n={len(sub)} ({tag})"))
    if len(coast):
        leg.append(Line2D([0], [0], color="#1F6FB2", lw=2.2, label="coastline (EMS)"))
    if len(rivers):
        leg.append(Line2D([0], [0], color="#8ECAE6", lw=1.5, label="rivers/streams (EMS)"))
    ax.legend(handles=leg, loc="best", fontsize=9, framealpha=0.93)
    ax.set_title("Fig 2 - Destroyed-building clusters hug the coastline\n"
                 "(Typhoon Odette, Cebu City)", color=DARK, fontweight="bold")
    ax.set_xticks([])
    ax.set_yticks([])
    save(fig, "fig2_destroyed_clusters.png")
    plt.close(fig)
    return destroyed


def surge_capture(destroyed, flood_u):
    surge = {n: gpd.read_file(p).to_crs(WORKING_CRS) for n, p in SSA_FILES.items()}
    print("destroyed buildings captured by each surge advisory:")
    for n in ["SSA1", "SSA2", "SSA3", "SSA4"]:
        pin = 100 * destroyed.geometry.within(surge[n].union_all()).mean()
        print(f"  {n}: {pin:.1f}%")
    print(f"  (contrast) inside NOAH flood zone: "
          f"{100*destroyed.geometry.within(flood_u).mean():.1f}%")
    return surge


def surge_hazard_map(destroyed, surge):
    HAZ_COLOR = {1.0: "#FDD835", 2.0: "#FB8C00", 3.0: "#E53935"}
    HAZ_LABEL = {1.0: "Surge hazard: Low", 2.0: "Surge hazard: Medium",
                 3.0: "Surge hazard: High"}
    s4 = surge["SSA4"]
    minx, miny, maxx, maxy = destroyed.total_bounds
    mx, my = (maxx - minx) * 0.08, (maxy - miny) * 0.08
    win = [minx - mx, miny - my, maxx + mx, maxy + my]

    def clip(g):
        try:
            return g.clip(win)
        except Exception:
            return g

    fig, ax = plt.subplots(figsize=(11, 8))
    for haz in [1.0, 2.0, 3.0]:
        sub = s4[s4["HAZ"] == haz]
        if len(sub):
            clip(sub).plot(ax=ax, color=HAZ_COLOR[haz], alpha=0.78,
                           edgecolor="none", zorder=2 + haz)
    destroyed.plot(ax=ax, color="#111111", markersize=10, alpha=0.9,
                   edgecolor="white", linewidth=0.3, zorder=10)
    ax.set_xlim(win[0], win[2])
    ax.set_ylim(win[1], win[3])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title("Fig 3 - NOAH storm-surge hazard (SSA4, >4 m) vs destroyed buildings\n"
                 "Destruction concentrates in the surge-hazard zone",
                 color=DARK, fontweight="bold")
    leg = [Patch(facecolor=HAZ_COLOR[3.0], alpha=.85, label=HAZ_LABEL[3.0]),
           Patch(facecolor=HAZ_COLOR[2.0], alpha=.85, label=HAZ_LABEL[2.0]),
           Patch(facecolor=HAZ_COLOR[1.0], alpha=.85, label=HAZ_LABEL[1.0]),
           Line2D([0], [0], marker="o", color="w", markerfacecolor="#111111",
                  markersize=9, label="destroyed buildings")]
    ax.legend(handles=leg, loc="lower left", fontsize=10, framealpha=0.93)
    save(fig, "fig3_surge_hazard_map.png")
    plt.close(fig)


def main():
    require_data()
    ems, flood = load()
    flood_u = flood_association(ems, flood)
    severity_gradient(ems)
    coverage_check(ems, flood)
    destroyed = clusters(ems)
    surge = surge_capture(destroyed, flood_u)
    surge_hazard_map(destroyed, surge)
    print("part 1 done")


if __name__ == "__main__":
    main()
