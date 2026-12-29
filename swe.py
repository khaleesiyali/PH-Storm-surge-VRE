import numpy as np

G, RHO_W, RHO_A = 9.81, 1025.0, 1.225
CD, CF, H_MIN = 2.5e-3, 2.5e-3, 0.05


def wind_stress(W, cd=None):
    return RHO_A * (CD if cd is None else cd) * W ** 2


def run_swe1d(z_bed, dx, wind_speed, t_end_hours=4.0, eta_offshore=0.0,
              save_every=50, cd=None):
    N = len(z_bed)
    eta = np.maximum(np.full(N, eta_offshore), z_bed)
    u = np.zeros(N + 1)
    tau = wind_stress(wind_speed, cd)
    cf = CF
    depth = lambda e: np.maximum(e - z_bed, 0.0)
    dt = 0.4 * dx / np.sqrt(G * max(depth(eta).max(), 1.0))
    nsteps = int(t_end_hours * 3600 / dt)
    eta_max = eta.copy()
    coast_idx = int(np.argmax(z_bed > 0))
    t_ser, eta_coast = [], []
    for n in range(nsteps):
        h = depth(eta)
        h_face = 0.5 * (h[:-1] + h[1:])
        wet = h_face > H_MIN
        detadx = (eta[1:] - eta[:-1]) / dx
        du = np.zeros(N - 1)
        du[wet] = dt * (-G * detadx[wet] + tau / (RHO_W * h_face[wet])
                        - cf * u[1:N][wet] * np.abs(u[1:N][wet]) / h_face[wet])
        u[1:N][wet] += du[wet]
        u[1:N][~wet] = 0.0
        u[0] = u[1]
        u[N] = 0.0
        h_up = np.where(u[1:N] >= 0, h[:-1], h[1:])
        flux = np.zeros(N + 1)
        flux[1:N] = h_up * u[1:N]
        flux[0] = flux[1]
        eta -= dt * (flux[1:] - flux[:-1]) / dx
        eta[0] = eta_offshore
        eta = np.maximum(eta, z_bed)
        eta_max = np.maximum(eta_max, eta)
        if n % save_every == 0:
            t_ser.append(n * dt / 3600)
            eta_coast.append(eta[coast_idx])
    return dict(eta=eta, eta_max=eta_max, dt=dt, coast_idx=coast_idx,
                t=np.array(t_ser), eta_coast=np.array(eta_coast))


def run_swe1d_frames(z_bed, dx, wind_speed, t_end_hours=4.0,
                     eta_offshore=0.0, n_frames=200):
    N = len(z_bed)
    eta = np.maximum(np.full(N, eta_offshore), z_bed)
    u = np.zeros(N + 1)
    tau = wind_stress(wind_speed)
    depth = lambda e: np.maximum(e - z_bed, 0.0)
    dt = 0.4 * dx / np.sqrt(G * max(depth(eta).max(), 1.0))
    nsteps = int(t_end_hours * 3600 / dt)
    coast_idx = int(np.argmax(z_bed > 0))
    save_every = max(1, nsteps // n_frames)
    F_eta, F_u, F_t, coast_series, t_series = [], [], [], [], []
    for n in range(nsteps):
        h = depth(eta)
        h_face = 0.5 * (h[:-1] + h[1:])
        wet = h_face > H_MIN
        detadx = (eta[1:] - eta[:-1]) / dx
        du = np.zeros(N - 1)
        du[wet] = dt * (-G * detadx[wet] + tau / (RHO_W * h_face[wet])
                        - CF * u[1:N][wet] * np.abs(u[1:N][wet]) / h_face[wet])
        u[1:N][wet] += du[wet]
        u[1:N][~wet] = 0.0
        u[0] = u[1]
        u[N] = 0.0
        h_up = np.where(u[1:N] >= 0, h[:-1], h[1:])
        flux = np.zeros(N + 1)
        flux[1:N] = h_up * u[1:N]
        flux[0] = flux[1]
        eta -= dt * (flux[1:] - flux[:-1]) / dx
        eta[0] = eta_offshore
        eta = np.maximum(eta, z_bed)
        t_hr = n * dt / 3600.0
        t_series.append(t_hr)
        coast_series.append(eta[coast_idx])
        if n % save_every == 0:
            F_eta.append(eta.copy())
            uc = 0.5 * (u[:-1] + u[1:])
            uc = np.where(depth(eta) > H_MIN, uc, np.nan)
            F_u.append(uc)
            F_t.append(t_hr)
    return dict(eta=np.array(F_eta), u=np.array(F_u), t=np.array(F_t),
                coast_idx=coast_idx, dt=dt,
                t_full=np.array(t_series), coast_full=np.array(coast_series))


def make_profile(dx=100.0, L=40000.0):
    x = np.arange(0, L, dx)
    z = np.zeros_like(x)
    for i, xi in enumerate(x):
        if xi < 12000:
            z[i] = -350 + (xi / 12000) * (350 - 80)
        elif xi < 26000:
            z[i] = -80 + ((xi - 12000) / 14000) * 80
        elif xi < 30000:
            z[i] = ((xi - 26000) / 4000) * 3
        else:
            z[i] = 3 + ((xi - 30000) / (L - 30000)) * 40
    return x, z
