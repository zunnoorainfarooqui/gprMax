import os
import h5py
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Resolve paths relative to this script's own location, so the folder can be
# moved/copied anywhere (or handed to someone else) and still work as-is -
# the .out files are expected to sit alongside this script.
DIR = os.path.dirname(os.path.abspath(__file__))
dl = 0.002
c0 = 2.998e8

# ---------------------------------------------------------------------------
# Scenario tables (must mirror the .in files exactly)
# ---------------------------------------------------------------------------
spacings = [0.05, 0.10, 0.15, 0.25, 0.46]

wall_spacings = [0.05, 0.10, 0.15, 0.25, 0.46]
wall_combos = []
for s in wall_spacings:
    wall_combos.append(dict(spacing=s, wall='pec'))
for s in wall_spacings:
    wall_combos.append(dict(spacing=s, wall='absorber'))

def load_coupled(fname):
    f = h5py.File(fname, 'r')
    ex = f['rxs']['rx1']['Ex'][:]
    dt = f.attrs['dt']
    t = np.arange(f.attrs['Iterations']) * dt
    v = ex * dl
    return t, v

def freq_axis(n, dt):
    freqs = np.fft.rfftfreq(n, d=dt)
    return freqs

def spectrum(v, dt):
    n = len(v)
    # zero-pad for smoother spectrum
    npad = 4 * n
    V = np.fft.rfft(v, n=npad)
    freqs = np.fft.rfftfreq(npad, d=dt)
    return freqs, np.abs(V)

# ---------------------------------------------------------------------------
# 1) Baseline spacing sweep - coupled time-domain traces + peak/energy metrics
# ---------------------------------------------------------------------------
results_spacing = []
fig, ax = plt.subplots(figsize=(10, 6))
colors = plt.cm.viridis(np.linspace(0, 0.9, len(spacings)))
for i, s in enumerate(spacings):
    fname = os.path.join(DIR, f'vivaldi_v3_phase5_spacing_sweep{i+1}.out')
    t, v = load_coupled(fname)
    peak = np.max(np.abs(v))
    energy = np.sum(v**2)
    f_grating = c0 / (2 * s)
    results_spacing.append(dict(spacing=s, peak=peak, energy=energy, f_grating=f_grating))
    ax.plot(t * 1e9, v * 1000, color=colors[i], label=f'spacing={s*100:.0f}cm')
ax.set_xlabel('time (ns)')
ax.set_ylabel('coupled voltage proxy (mV)')
ax.set_title('Phase 5: coupled-port response at passive element vs. spacing')
ax.legend()
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase5_spacing_time_domain.png'), dpi=140)
plt.close()

# Peak / energy vs spacing (dB relative to closest spacing)
peaks = np.array([r['peak'] for r in results_spacing])
energies = np.array([r['energy'] for r in results_spacing])
peak_db = 20 * np.log10(peaks / peaks[0])
energy_db = 10 * np.log10(energies / energies[0])

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
axes[0].plot([s*100 for s in spacings], peaks * 1000, 'o-', color='tab:blue')
axes[0].set_xlabel('spacing (cm)')
axes[0].set_ylabel('peak coupled voltage proxy (mV)')
axes[0].set_title('Peak coupling vs. element spacing')
axes[0].grid(alpha=0.3)

axes[1].plot([s*100 for s in spacings], peak_db, 'o-', color='tab:red', label='peak (dB rel. 5cm)')
axes[1].plot([s*100 for s in spacings], energy_db, 's--', color='tab:orange', label='energy (dB rel. 5cm)')
axes[1].set_xlabel('spacing (cm)')
axes[1].set_ylabel('relative level (dB)')
axes[1].set_title('Coupling reduction vs. element spacing')
axes[1].legend()
axes[1].grid(alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase5_spacing_coupling_vs_distance.png'), dpi=140)
plt.close()

# Frequency-domain spectra
fig, ax = plt.subplots(figsize=(10, 6))
for i, s in enumerate(spacings):
    fname = os.path.join(DIR, f'vivaldi_v3_phase5_spacing_sweep{i+1}.out')
    t, v = load_coupled(fname)
    dt = t[1] - t[0]
    freqs, mag = spectrum(v, dt)
    mask = (freqs >= 0.3e9) & (freqs <= 7e9)
    ax.plot(freqs[mask] / 1e9, 20 * np.log10(mag[mask] / np.max(mag[mask])), color=colors[i], label=f'spacing={s*100:.0f}cm')
    f_grating = c0 / (2 * s)
    if f_grating <= 7e9:
        ax.axvline(f_grating / 1e9, color=colors[i], linestyle=':', alpha=0.5)
ax.set_xlabel('frequency (GHz)')
ax.set_ylabel('coupled spectrum (dB, normalized per trace)')
ax.set_title('Phase 5: coupled-port spectrum vs. spacing\n(dotted vlines = grating-lobe onset f_grating=c/(2*spacing) for that spacing)')
ax.legend()
ax.grid(alpha=0.3)
ax.set_xlim(0.3, 7)
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase5_spacing_spectrum.png'), dpi=140)
plt.close()

print('=== Spacing sweep results ===')
for r in results_spacing:
    print(f"spacing={r['spacing']*100:5.1f}cm  peak={r['peak']*1000:8.4f}mV  energy={r['energy']:.6e}  f_grating={r['f_grating']/1e9:.2f}GHz")

# ---------------------------------------------------------------------------
# 2) Isolation wall sweep - group by wall type, compare against no-wall baseline
# ---------------------------------------------------------------------------
results_wall = []
for i, combo in enumerate(wall_combos):
    fname = os.path.join(DIR, f'vivaldi_v3_phase5_isolation_wall{i+1}.out')
    t, v = load_coupled(fname)
    peak = np.max(np.abs(v))
    energy = np.sum(v**2)
    results_wall.append(dict(spacing=combo['spacing'], wall=combo['wall'], peak=peak, energy=energy))

# Match against baseline (no-wall) peak/energy at same spacing
baseline_lookup = {r['spacing']: r for r in results_spacing}

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
for wall_type, marker, color in [('pec', 'o-', 'tab:red'), ('absorber', 's--', 'tab:green')]:
    xs = [r['spacing']*100 for r in results_wall if r['wall'] == wall_type]
    ys_peak = [20*np.log10(r['peak']/baseline_lookup[r['spacing']]['peak']) for r in results_wall if r['wall'] == wall_type]
    ys_energy = [10*np.log10(r['energy']/baseline_lookup[r['spacing']]['energy']) for r in results_wall if r['wall'] == wall_type]
    axes[0].plot(xs, ys_peak, marker, color=color, label=f'{wall_type} wall')
    axes[1].plot(xs, ys_energy, marker, color=color, label=f'{wall_type} wall')

for ax, metric in zip(axes, ['peak', 'energy']):
    ax.axhline(0, color='gray', linewidth=1)
    ax.set_xlabel('spacing (cm)')
    ax.set_ylabel(f'change in {metric} vs. no-wall baseline (dB)')
    ax.set_title(f'Isolation wall effect on coupling {metric}\n(negative = wall helps, positive = wall hurts)')
    ax.legend()
    ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase5_wall_effect.png'), dpi=140)
plt.close()

# Time-domain comparison at one representative spacing (0.10m) - baseline vs PEC vs absorber
fig, ax = plt.subplots(figsize=(10, 6))
rep_spacing = 0.10
idx_baseline = spacings.index(rep_spacing)
t_b, v_b = load_coupled(os.path.join(DIR, f'vivaldi_v3_phase5_spacing_sweep{idx_baseline+1}.out'))
ax.plot(t_b * 1e9, v_b * 1000, label='no wall (baseline)', color='black')

for wall_type, color in [('pec', 'tab:red'), ('absorber', 'tab:green')]:
    idx = [i for i, c in enumerate(wall_combos) if c['spacing'] == rep_spacing and c['wall'] == wall_type][0]
    t_w, v_w = load_coupled(os.path.join(DIR, f'vivaldi_v3_phase5_isolation_wall{idx+1}.out'))
    ax.plot(t_w * 1e9, v_w * 1000, label=f'{wall_type} wall', color=color)
ax.set_xlabel('time (ns)')
ax.set_ylabel('coupled voltage proxy (mV)')
ax.set_title(f'Isolation wall comparison at spacing={rep_spacing*100:.0f}cm')
ax.legend()
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase5_wall_time_domain_10cm.png'), dpi=140)
plt.close()

print()
print('=== Isolation wall results ===')
for r in results_wall:
    base = baseline_lookup[r['spacing']]
    dpeak = 20*np.log10(r['peak']/base['peak'])
    denergy = 10*np.log10(r['energy']/base['energy'])
    print(f"spacing={r['spacing']*100:5.1f}cm  wall={r['wall']:9s}  peak={r['peak']*1000:8.4f}mV ({dpeak:+.2f}dB)  energy_change={denergy:+.2f}dB")

print()
print('Done. Plots saved to', DIR)
