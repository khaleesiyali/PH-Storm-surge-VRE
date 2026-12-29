import os
import matplotlib
matplotlib.use("Agg")

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter, FFMpegWriter

from swe import run_swe1d_frames, make_profile, wind_stress, RHO_W, G, H_MIN
from config import TEAL, DARK, RED, GREY, LIGHT, OUT_DIR, ensure_out


def _save(anim, stem):
    ensure_out()
    gif = os.path.join(OUT_DIR, f"{stem}.gif")
    anim.save(gif, writer=PillowWriter(fps=18), dpi=95)
    print("saved", gif)
    try:
        mp4 = os.path.join(OUT_DIR, f"{stem}.mp4")
        anim.save(mp4, writer=FFMpegWriter(fps=25, bitrate=2400), dpi=130)
        print("saved", mp4)
    except Exception as exc:
        print("mp4 skipped (ffmpeg not found?):", exc)


def animate_odette(stem="anim_surge_odette"):
    x, z = make_profile()
    dx = float(x[1] - x[0])
    R = run_swe1d_frames(z, dx, wind_speed=54.0, t_end_hours=4.0, n_frames=200)
    xk = x / 1000.0
    ci = R["coast_idx"]
    eta_f, u_f, t_f = R["eta"], R["u"], R["t"]

    fig, (ax1, ax2, ax3) = plt.subplots(
        3, 1, figsize=(9, 8.2),
        gridspec_kw=dict(height_ratios=[2.3, 1.25, 1.15], hspace=0.42))
    fig.patch.set_facecolor("white")

    ax1.set_xlim(20, 42)
    ax1.set_ylim(-6, 8)
    ax1.plot(xk, z, "-", color="#3b3b3b", lw=1.6, zorder=5, label="bed / land")
    ax1.axhline(0, color=GREY, lw=0.7, ls=":", zorder=1)
    ax1.axvline(xk[ci], color=RED, lw=0.9, ls=":", alpha=0.7, zorder=2)
    ax1.text(xk[ci] + 0.15, 7.1, "coast", color=RED, fontsize=8.5, va="top")
    water = ax1.fill_between(xk, z, z, color=LIGHT, alpha=0.85, zorder=3)
    (surf,) = ax1.plot([], [], color=TEAL, lw=2.2, zorder=4,
                       label=r"free surface $\eta$")
    step = 12
    idx = np.arange(0, len(x), step)
    quiv = ax1.quiver(xk[idx], np.zeros(len(idx)),
                      np.zeros(len(idx)), np.zeros(len(idx)),
                      color=DARK, scale=40, width=0.0035, zorder=6)
    ttl = ax1.text(0.015, 0.94, "", transform=ax1.transAxes, fontsize=11,
                   fontweight="bold", color=DARK, va="top")
    ax1.set_ylabel("elevation / $\\eta$  [m]")
    ax1.set_title("1D shallow-water surge under sustained Odette wind "
                  "(54 m s$^{-1}$)\nsurface displacement and velocity field",
                  color=DARK, fontweight="bold", fontsize=12)
    ax1.legend(loc="upper right", fontsize=8.5, framealpha=0.92)
    ax1.spines[["top", "right"]].set_visible(False)

    umax = np.nanmax(np.abs(u_f)) * 1.1
    ax2.set_xlim(20, 42)
    ax2.set_ylim(-umax, umax)
    ax2.axhline(0, color=GREY, lw=0.8, ls=":")
    ax2.axvline(xk[ci], color=RED, lw=0.9, ls=":", alpha=0.7)
    (vel,) = ax2.plot([], [], color=DARK, lw=1.9)
    vfill = ax2.fill_between(xk, 0, 0, color=DARK, alpha=0.18)
    ax2.set_ylabel("velocity $u$  [m s$^{-1}$]")
    ax2.set_title("depth-averaged velocity  (positive = onshore)",
                  fontsize=9.5, color=GREY, loc="left")
    ax2.spines[["top", "right"]].set_visible(False)

    ax3.set_xlim(0, 4)
    ax3.set_ylim(0, max(1.35, eta_f[:, ci].max() * 1.15))
    ax3.axhline(R["coast_full"][-1], ls="--", color=GREY, lw=1,
                label=f"steady state $\\approx$ {R['coast_full'][-1]:.2f} m")
    (trace,) = ax3.plot([], [], color=TEAL, lw=2)
    (dot,) = ax3.plot([], [], "o", color=RED, ms=5)
    ax3.set_xlabel("time [hours]")
    ax3.set_ylabel("$\\eta$ at coast [m]")
    ax3.set_title("surge build-up at the coast (overshoot, then relax)",
                  fontsize=9.5, color=GREY, loc="left")
    ax3.legend(loc="lower right", fontsize=8)
    ax3.spines[["top", "right"]].set_visible(False)

    def init():
        surf.set_data([], [])
        vel.set_data([], [])
        trace.set_data([], [])
        dot.set_data([], [])
        return surf, vel, trace, dot

    def update(k):
        nonlocal water, vfill
        e = eta_f[k]
        uu = u_f[k]
        surf.set_data(xk, e)
        for coll in (water, vfill):
            coll.remove()
        water = ax1.fill_between(xk, z, e, where=(e > z), color=LIGHT,
                                 alpha=0.85, zorder=3)
        vfill = ax2.fill_between(xk, 0, np.nan_to_num(uu), color=DARK, alpha=0.18)
        wetmask = (e[idx] - z[idx]) > H_MIN
        uy = np.where(wetmask, e[idx] + 0.45, np.nan)
        uv = np.where(wetmask, np.nan_to_num(uu[idx]), 0.0)
        quiv.set_offsets(np.c_[xk[idx], uy])
        quiv.set_UVC(uv, np.zeros(len(idx)))
        vel.set_data(xk, uu)
        tt = t_f[k]
        m = R["t_full"] <= tt
        trace.set_data(R["t_full"][m], R["coast_full"][m])
        dot.set_data([tt], [e[ci]])
        ttl.set_text(f"t = {tt:4.2f} h    $\\eta_{{coast}}$ = {e[ci]:.2f} m")
        return surf, vel, trace, dot, quiv, ttl

    anim = FuncAnimation(fig, update, frames=len(t_f), init_func=init,
                         blit=False, interval=60)
    _save(anim, stem)
    plt.close(fig)


def animate_validation(stem="anim_validation_basin"):
    L, h0, W = 50000.0, 10.0, 20.0
    N = 500
    dx = L / N
    zb = np.full(N, -h0)
    zb[-1] = 5.0
    R = run_swe1d_frames(zb, dx, wind_speed=W, t_end_hours=48.0, n_frames=200)
    tau = wind_stress(W)
    xm = (N - 6) * dx
    theory = np.sqrt(h0 ** 2 + 2 * tau * xm / (RHO_W * G)) - h0
    x = np.arange(N) * dx / 1000.0
    eta_f, u_f, t_f = R["eta"], R["u"], R["t"]

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(9, 6), gridspec_kw=dict(height_ratios=[1.5, 1], hspace=0.4))
    fig.patch.set_facecolor("white")

    ax1.set_xlim(0, L / 1000)
    ax1.set_ylim(-0.25, theory * 1.7)
    ax1.plot(x, np.linspace(0, theory, N), "--", color=RED, lw=1.6,
             label=f"analytic steady setup ({theory:.3f} m)")
    (surf,) = ax1.plot([], [], color=TEAL, lw=2.2, label="model $\\eta$")
    ttl = ax1.text(0.015, 0.93, "", transform=ax1.transAxes, fontsize=11,
                   fontweight="bold", color=DARK, va="top")
    ax1.set_ylabel("$\\eta$ [m]")
    ax1.set_title("Validation: flat closed basin adjusting to steady wind setup\n"
                  "the fluid sloshes, then converges on the analytic solution",
                  color=DARK, fontweight="bold", fontsize=12)
    ax1.legend(loc="upper left", fontsize=9, framealpha=0.92)
    ax1.spines[["top", "right"]].set_visible(False)

    umax = np.nanmax(np.abs(u_f)) * 1.1
    ax2.set_xlim(0, L / 1000)
    ax2.set_ylim(-umax, umax)
    ax2.axhline(0, color=GREY, lw=0.8, ls=":")
    (vel,) = ax2.plot([], [], color=DARK, lw=1.8)
    ax2.set_xlabel("distance downwind [km]")
    ax2.set_ylabel("$u$ [m s$^{-1}$]")
    ax2.set_title("velocity field (transient seiche decays to rest)",
                  fontsize=9.5, color=GREY, loc="left")
    ax2.spines[["top", "right"]].set_visible(False)

    def update(k):
        surf.set_data(x, eta_f[k])
        vel.set_data(x, u_f[k])
        ttl.set_text(f"t = {t_f[k]:5.1f} h")
        return surf, vel, ttl

    anim = FuncAnimation(fig, update, frames=len(t_f), blit=False, interval=60)
    _save(anim, stem)
    plt.close(fig)


def main():
    animate_odette()
    animate_validation()
    print("animations done")


if __name__ == "__main__":
    main()
