"""Part 1: compare NOAH hazard maps with observed building damage.

Prints and saves every Part 1 number in the paper, and draws Figures 1-3.
"""
import os

import matplotlib
matplotlib.use("Agg")

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapely
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.stats import chi2_contingency
from sklearn.cluster import DBSCAN

from config import (EMS_BUILDINGS, EMS_HYDRO, NOAH_FLOOD, SSA_FILES,
                    WORKING_CRS, DARK, ensure_out, require_data, save)

UNDAMAGED = "No visible damage"
GRADES = [UNDAMAGED, "Possibly damaged", "Damaged", "Destroyed"]
STRAIT_LON = 123.942   # no building lies between 123.939 and 123.947 E
OSM_SOURCE = 994       # EMS source code for OpenStreetMap
plt.rcParams.update({"font.size": 12})


def load_buildings():
    b = gpd.read_file(EMS_BUILDINGS)
    b["side"] = np.where(b.to_crs(4326).geometry.x > STRAIT_LON,
                         "Mactan", "Cebu City side")
    b["is_damaged"] = b["damage_gra"] != UNDAMAGED
    return b.to_crs(WORKING_CRS)


def load_layer(path, b, margin=1500):
    """Read a hazard layer, keep the parts near the buildings, repair them."""
    g = gpd.read_file(path).to_crs(WORKING_CRS).explode(index_parts=False)
    x0, y0, x1, y1 = b.total_bounds
    g = g[g.intersects(shapely.box(x0 - margin, y0 - margin,
                                   x1 + margin, y1 + margin))].copy()
    g["geometry"] = g.geometry.make_valid()
    return g


def share_table(b, layers, rows=None):
    sub = b if rows is None else b[rows]
    t = pd.DataFrame({n: sub.groupby("damage_gra")[n].mean() * 100
                      for n in layers}).T[GRADES]
    dam = sub[sub.is_damaged]
    t["Destroyed share of damaged inside"] = [
        100 * (dam.loc[dam[n], "damage_gra"] == "Destroyed").mean()
        for n in layers]
    return t.round(1)


def analyse(b, layers):
    ct = pd.crosstab(b.is_damaged, b["Flood 100yr"])
    print("\nInside flood zone: damaged %.1f%%, undamaged %.1f%%, chi-square p = %.2f" % (
        100 * b[b.is_damaged]["Flood 100yr"].mean(),
        100 * b[~b.is_damaged]["Flood 100yr"].mean(), chi2_contingency(ct)[1]))

    tables = {"All": share_table(b, layers)}
    for side in ["Cebu City side", "Mactan"]:
        tables[side] = share_table(b, layers, b.side == side)
    for name, t in tables.items():
        print(f"\nPercent of buildings inside each layer: {name}")
        print(t.to_string())
    path = os.path.join(ensure_out(), "results_by_grade.csv")
    pd.concat(tables, names=["Area", "Layer"]).to_csv(path)
    print("saved", path)

    print("\nSame, allowing a 25 m tolerance")
    near = pd.DataFrame({n: (b["dist " + n] <= 25).groupby(b.damage_gra).mean() * 100
                         for n in layers}).T[GRADES].round(1)
    print(near.to_string())

    d = b[b.damage_gra == "Destroyed"]
    either = d["Flood 100yr"] | d["SSA4"]
    print("\nDestroyed inside flood zone or SSA4: %.1f%%; outside both: %d" % (
        100 * either.mean(), (~either).sum()))
    out = d[~d["SSA4"]]
    print("Destroyed outside SSA4: %d, of which within 25 m of it: %d" % (
        len(out), (out["dist SSA4"] <= 25).sum()))
    print("\nWithin 150 m of the coast (%):",
          (b.coast_m < 150).groupby(b.damage_gra).mean().mul(100).round(1)[GRADES].to_dict())
    print("Records from OpenStreetMap:",
          (b.or_src_id == OSM_SOURCE).groupby(b.damage_gra).sum()[GRADES].to_dict())


def base_axes(b):
    fig, ax = plt.subplots(figsize=(9, 5))
    x0, y0, x1, y1 = b.total_bounds
    ax.set_xlim(x0 - 300, x1 + 300)
    ax.set_ylim(y0 - 300, y1 + 300)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.annotate("2 km", (x1 - 1900, y0 + 90), fontsize=11)
    ax.plot([x1 - 2500, x1 - 500], [y0, y0], color="black", lw=3, zorder=20)
    ax.text(x0 + 1700, y1 - 900, "Cebu City side", fontsize=12, style="italic", zorder=20)
    ax.text(x0 + 9300, y0 + 700, "Mactan Island", fontsize=12, style="italic", zorder=20)
    return fig, ax


def dot(color, label):
    return Line2D([0], [0], marker="o", color="w", markerfacecolor=color,
                  markersize=8, label=label)


def legend_below(ax, handles, ncol):
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.02),
              ncol=ncol, fontsize=11, frameon=False)


def fig_overlay(b, flood):
    fig, ax = base_axes(b)
    flood.plot(ax=ax, color="#C3E3DC", zorder=1)
    d = b[b.is_damaged]
    for inside, color in [(False, "#C0392B"), (True, "black")]:
        d[d["Flood 100yr"] == inside].plot(ax=ax, color=color, markersize=7, zorder=5)
    legend_below(ax, [Patch(facecolor="#C3E3DC", label="NOAH flood zone"),
                      dot("black", "damaged, in flood zone"),
                      dot("#C0392B", "damaged, not in flood zone")], 3)
    ax.set(xlabel="", ylabel="")
    save(fig, "fig1_overlay_map.png")
    plt.close(fig)


def fig_surge(b, ssa):
    colors = {4: "#FDE3B0", 3: "#F9B45C", 2: "#E8743B", 1: "#A61C1C"}
    fig, ax = base_axes(b)
    for i in [4, 3, 2, 1]:
        ssa[f"SSA{i}"].plot(ax=ax, color=colors[i], zorder=5 - i)
    b[b.damage_gra == "Destroyed"].plot(ax=ax, color="black", markersize=5, zorder=10)
    label = {1: "SSA1 (up to 2 m)", 2: "SSA2 (up to 3 m)",
             3: "SSA3 (up to 4 m)", 4: "SSA4 (above 4 m)"}
    legend_below(ax, [Patch(facecolor=colors[i], label=label[i]) for i in [1, 2, 3, 4]]
                 + [dot("black", "destroyed building")], 3)
    ax.set(xlabel="", ylabel="")
    save(fig, "fig3_surge_haz_destroyed.png")
    plt.close(fig)


def fig_clusters(b, coast, rivers):
    d = b[b.damage_gra == "Destroyed"].copy()
    xy = np.c_[d.geometry.x, d.geometry.y]
    d["cluster"] = DBSCAN(eps=300, min_samples=15).fit(xy).labels_
    fig, ax = base_axes(b)
    rivers.plot(ax=ax, color="#8ECAE6", lw=1.2, zorder=2)
    coast.plot(ax=ax, color="#1F6FB2", lw=2, zorder=3)
    d[d.cluster == -1].plot(ax=ax, color="#AAAAAA", markersize=6, zorder=4)
    handles = [dot("#AAAAAA", f"scattered (n={(d.cluster == -1).sum()})")]
    print("\nClusters of destroyed buildings")
    for c in sorted(set(d.cluster) - {-1}):
        s = d[d.cluster == c]
        color = plt.get_cmap("Dark2")(c)
        s.plot(ax=ax, color=color, markersize=12, zorder=5)
        near = 100 * (s.coast_m < 150).mean()
        pt = gpd.GeoSeries([s.union_all().centroid], crs=WORKING_CRS).to_crs(4326)[0]
        kind = "coastal" if near >= 50 else "river"
        handles.append(dot(color, f"cluster {c + 1}: {kind} (n={len(s)})"))
        print(f"  {c + 1}: n={len(s)}, {near:.0f}% within 150 m of coast, "
              f"{s.side.mode()[0]}, centre {pt.y:.4f} N {pt.x:.4f} E")
    handles += [Line2D([0], [0], color="#1F6FB2", lw=2, label="coastline"),
                Line2D([0], [0], color="#8ECAE6", lw=1.5, label="rivers")]
    legend_below(ax, handles, 3)
    ax.set(xlabel="", ylabel="")
    save(fig, "fig2_clusters_vs_hydro.png")
    plt.close(fig)


def main():
    require_data()
    b = load_buildings()
    print("Buildings:", len(b), b.damage_gra.value_counts()[GRADES].to_dict())
    print(pd.crosstab(b.damage_gra, b.side).loc[GRADES].to_string())

    layers = {"Flood 100yr": load_layer(NOAH_FLOOD, b)}
    layers.update({n: load_layer(p, b) for n, p in SSA_FILES.items()})
    for name, g in layers.items():
        geom = g.union_all()
        shapely.prepare(geom)
        b[name] = b.geometry.within(geom)
        b["dist " + name] = b.geometry.distance(geom)

    hydro = gpd.read_file(EMS_HYDRO).to_crs(WORKING_CRS)
    coast = hydro[hydro.obj_type.str.contains("Coastline", case=False, na=False)]
    rivers = hydro[hydro.obj_type.str.contains("River|Stream", case=False, na=False)]
    b["coast_m"] = b.geometry.distance(coast.union_all())

    analyse(b, list(layers))
    fig_overlay(b, layers["Flood 100yr"])
    fig_surge(b, layers)
    fig_clusters(b, coast, rivers)
    print("part 1 done")


if __name__ == "__main__":
    main()
