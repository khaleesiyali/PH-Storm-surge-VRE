import matplotlib
matplotlib.use("Agg")

import numpy as np
import matplotlib.pyplot as plt

import swe
from swe import run_swe1d, make_profile, wind_stress, RHO_W, G
from config import TEAL, DARK, RED, GREY, save


def fig_transect():
    x, z = make_profile()
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(x / 1000, z, color=DARK)
    ax.axhline(0, color="b", lw=0.5)
    ax.fill_between(x / 1000, z, 0, where=z < 0, alpha=0.2, label="ocean")
    ax.set_xlabel("distance offshore -> inland [km]")
    ax.set_ylabel("elevation [m]")
    ax.set_title("Idealized representative Cebu east-coast transect",
                 color=DARK, fontweight="bold")
    ax.legend()
    save(fig, "extra_transect.png")
    plt.close(fig)


def fig_validation():
    L, h0, W = 50000.0, 10.0, 20.0
    N = 500
    dx = L / N
    zb = np.full(N, -h0)
    zb[-1] = 5.0
    out = run_swe1d(zb, dx, wind_speed=W, t_end_hours=48.0)
    tau = wind_stress(W)
    xm = (N - 6) * dx
    theory = np.sqrt(h0 ** 2 + 2 * tau * xm / (RHO_W * G)) - h0
    num = out["eta"][-6]
    err = 100 * abs(num - theory) / theory
    print(f"theoretical setup {theory:.3f} m | numerical {num:.3f} m | error {err:.1f}%")

    fig, ax = plt.subplots(figsize=(8, 4))
    # the last cell is the basin wall, so it is not plotted as water
    x = np.arange(N - 1) * dx
    exact = np.sqrt(h0 ** 2 + 2 * tau * x / (RHO_W * G)) - h0
    ax.plot(x / 1000, out["eta"][:-1], color=TEAL, lw=2.5, label="model, steady state")
    ax.plot(x / 1000, exact, "--", color=RED, label="analytic solution")
    ax.set_xlabel("distance downwind [km]")
    ax.set_ylabel("eta [m]")
    ax.set_title(f"Validation: wind setup in a flat basin (error {err:.1f}%)",
                 color=DARK, fontweight="bold")
    ax.legend()
    save(fig, "fig4_validation.png")
    plt.close(fig)
    return err


def fig_odette_slr(x, z, dx):
    scenarios = {"present (0.0 m SLR)": 0.0, "+0.5 m SLR": 0.5, "+1.0 m SLR": 1.0}
    heights = {}
    fig, ax = plt.subplots(figsize=(9, 5))
    for label, slr in scenarios.items():
        out = run_swe1d(z, dx, wind_speed=54.0, t_end_hours=4.0, eta_offshore=slr)
        ch = out["eta_max"][out["coast_idx"]]
        heights[label] = ch
        ax.plot(x / 1000, out["eta_max"], label=f"{label}: coast {ch:.2f} m")
        print(f"{label}: max surge at coast = {ch:.2f} m")
    ax.plot(x / 1000, z, "k-", lw=1, label="bed / land")
    ax.set_xlim(20, 42)
    ax.set_ylim(-5, 8)
    ax.set_xlabel("distance along transect [km]")
    ax.set_ylabel("elevation / eta_max [m]")
    ax.set_title("1D surge under Odette wind: present vs sea-level rise",
                 color=DARK, fontweight="bold")
    ax.legend(fontsize=8)
    save(fig, "fig6_odette_slr.png")
    plt.close(fig)
    return heights["present (0.0 m SLR)"]


def fig_timeseries(z, dx):
    out = run_swe1d(z, dx, wind_speed=54.0, t_end_hours=4.0, save_every=50)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(out["t"], out["eta_coast"], color=TEAL, lw=2)
    ax.axhline(out["eta_coast"][-1], ls="--", color=GREY,
               label=f"steady state ~ {out['eta_coast'][-1]:.2f} m")
    ax.set_xlabel("time [hours]")
    ax.set_ylabel("surge at coast [m]")
    ax.set_title("Surge build-up at the coast under sustained Odette wind",
                 color=DARK, fontweight="bold")
    ax.legend()
    save(fig, "fig7_timeseries.png")
    plt.close(fig)


def fig_sensitivity(z, dx):
    def coast_surge(wind=54.0, cd=None):
        out = run_swe1d(z, dx, wind_speed=wind, t_end_hours=4.0, cd=cd)
        return out["eta_max"][out["coast_idx"]]

    winds = np.array([40, 45, 50, 54, 60, 65, 70], float)
    sw = np.array([coast_surge(wind=w) for w in winds])
    cds = np.array([1.5e-3, 2.0e-3, 2.5e-3, 3.0e-3])
    scd = np.array([coast_surge(cd=c) for c in cds])
    expo = np.polyfit(np.log(winds), np.log(sw), 1)[0]
    print(f"fitted surge ~ W^{expo:.2f}  (theory: W^2)")

    fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
    ax[0].plot(winds, sw, "o-", color=TEAL)
    ax[0].plot(winds, sw[3] * (winds / 54.0) ** 2, "--", color=GREY,
               label=r"$\propto W^2$ reference")
    ax[0].axvline(54, ls=":", color=RED, alpha=.6, label="Odette (54 m/s)")
    ax[0].set_xlabel("wind speed [m/s]")
    ax[0].set_ylabel("max surge at coast [m]")
    ax[0].set_title("Sensitivity to wind speed")
    ax[0].legend(fontsize=8)
    ax[1].plot(cds * 1e3, scd, "s-", color=TEAL)
    ax[1].axvline(2.5, ls=":", color=RED, alpha=.6, label="baseline")
    ax[1].set_xlabel(r"drag coefficient $C_d$ [$\times10^{-3}$]")
    ax[1].set_ylabel("max surge at coast [m]")
    ax[1].set_title("Sensitivity to drag")
    ax[1].legend(fontsize=8)
    fig.suptitle(f"Sensitivity  (model recovers surge ~ W^{expo:.2f}, theory W$^2$)",
                 color=DARK, fontweight="bold", y=1.03)
    save(fig, "fig5_sensitivity.png")
    plt.close(fig)


def fig_budget(model_windsetup):
    surveyed = 2.54  # maximum surge estimated on Cebu Island, Esteban et al. (2023)
    gap = surveyed - model_windsetup
    print(f"wind setup is {100 * model_windsetup / surveyed:.0f}% of the surveyed maximum")
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.bar(0, model_windsetup, width=0.5, color=TEAL, label="Wind setup (this model)")
    ax.bar(0, gap, width=0.5, bottom=model_windsetup, color="#d9d9d9",
           label="Not modelled: waves, pressure, funnelling")
    ax.axhline(surveyed, ls="--", color=RED,
               label="Maximum surge surveyed on Cebu Island (2.54 m)")
    ax.text(0, model_windsetup / 2, f"{model_windsetup:.1f} m", ha="center",
            va="center", color="white", fontweight="bold")
    ax.text(0, model_windsetup + gap / 2, f"{gap:.1f} m", ha="center", va="center")
    ax.set_xticks([])
    ax.set_xlim(-0.5, 0.5)
    ax.set_ylim(0, 3.8)
    ax.set_ylabel("surge height at coast [m]")
    ax.legend(loc="upper center", fontsize=10)
    save(fig, "fig8_surge_budget.png")
    plt.close(fig)


def main():
    fig_transect()
    fig_validation()
    x, z = make_profile()
    dx = float(x[1] - x[0])
    model_surge = fig_odette_slr(x, z, dx)
    fig_timeseries(z, dx)
    fig_sensitivity(z, dx)
    fig_budget(model_surge)
    print("part 2 done")


if __name__ == "__main__":
    main()
