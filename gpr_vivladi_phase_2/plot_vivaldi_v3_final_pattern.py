import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import h5py
import numpy as np
import os

# Resolve paths relative to this script's own location, so the folder can be
# moved/copied anywhere and still work as-is - the .out file is expected to
# sit alongside this script.
outdir = os.path.dirname(os.path.abspath(__file__))
base = 'vivaldi_v3_final_pattern'
outfile = os.path.join(outdir, base + '.out')

# ---------------------------------------------------------------------------
# Radiation pattern (E-plane and H-plane), time-domain energy-sum proxy.
# rx1..rx60 = E-plane ring (X-Y plane), rx61..rx120 = H-plane ring (Y-Z plane).
# 0 degrees = boresight (-Y, the antenna's aperture/tip direction).
# ---------------------------------------------------------------------------
f = h5py.File(outfile, 'r')
n_angles = 60
angles = np.linspace(0, 2 * np.pi, n_angles, endpoint=False)

def ring_pattern(rx_start):
    energy = np.zeros(n_angles)
    for i in range(n_angles):
        path = '/rxs/rx{}/'.format(rx_start + i)
        Ex = f[path + 'Ex'][:]
        Ey = f[path + 'Ey'][:]
        Ez = f[path + 'Ez'][:]
        energy[i] = np.sum(Ex**2 + Ey**2 + Ez**2)
    return energy

e_plane = ring_pattern(1)
h_plane = ring_pattern(1 + n_angles)
f.close()

def plot_pattern(energy, planename, filename):
    with np.errstate(divide='ignore'):
        power_db = 10 * np.log10(energy / np.max(energy))
    power_db[~np.isfinite(power_db)] = -40
    power_db = np.clip(power_db, -40, 0)

    theta = np.append(angles, angles[0])
    power_db_closed = np.append(power_db, power_db[0])

    fig = plt.figure(figsize=(7, 7))
    ax = plt.subplot(111, polar=True)
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.plot(theta, power_db_closed, 'b', lw=2)
    ax.set_rmax(0)
    ax.set_rmin(-40)
    ax.set_rticks([-40, -30, -20, -10, 0])
    ax.set_rlabel_position(45)
    ax.set_title('vivaldi_v3_final - {} radiation pattern (normalised, dB)\n0deg = boresight (-Y, aperture direction)'.format(planename), pad=20)
    ax.grid(True)
    fig.tight_layout()
    fig.savefig(filename, dpi=150)
    plt.close(fig)

plot_pattern(e_plane, 'E-plane', os.path.join(outdir, base + '_Eplane.png'))
plot_pattern(h_plane, 'H-plane', os.path.join(outdir, base + '_Hplane.png'))

print('Saved E-plane and H-plane pattern PNGs to', outdir)
