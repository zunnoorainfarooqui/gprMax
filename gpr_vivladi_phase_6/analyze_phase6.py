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

# Fixed categorical order for the 3 probes (used consistently across figures)
PROBE_COLORS = {'rx_back': '#c0392b', 'rx_front': '#2471a3', 'rx_rxport': '#229954'}
PROBE_LABELS = {'rx_back': 'rx_back (back-lobe)', 'rx_front': 'rx_front (toward soil)', 'rx_rxport': 'rx_rxport (Rx antenna received)'}

def load(fname):
    f = h5py.File(fname, 'r')
    dt = f.attrs['dt']
    t = np.arange(f.attrs['Iterations']) * dt
    out = {}
    for i in range(1, f.attrs['nrx'] + 1):
        grp = f['rxs'][f'rx{i}']
        name = grp.attrs['Name']
        out[name] = grp['Ex'][:]
    return t, out

def metrics(v):
    return dict(peak=np.max(np.abs(v)), energy=np.sum(v**2))

# ---------------------------------------------------------------------------
# 1) Absorber thickness sweep (5 runs: baseline, 0.01, 0.02, 0.03, 0.05 m)
# ---------------------------------------------------------------------------
thicknesses = [0.0, 0.01, 0.02, 0.03, 0.05]
labels_thick = ['baseline\n(no absorber)', '1 cm', '2 cm', '3 cm', '5 cm']
seq_colors = plt.cm.viridis(np.linspace(0.15, 0.9, len(thicknesses)))

runs1 = {}
for i, th in enumerate(thicknesses):
    t, probes = load(os.path.join(DIR, f'vivaldi_v3_phase6_absorber_sweep{i+1}.out'))
    runs1[th] = probes
t1 = t

# --- Fig 1: rx_back time domain vs thickness --------------------------------
fig, ax = plt.subplots(figsize=(10, 6))
for i, th in enumerate(thicknesses):
    ax.plot(t1 * 1e9, runs1[th]['rx_back'] * 1000, color=seq_colors[i], label=labels_thick[i].replace('\n', ' '))
ax.set_xlabel('time (ns)')
ax.set_ylabel('rx_back Ex (mV/m proxy x1000)')
ax.set_title('Phase 6a: back-lobe probe response vs. absorber thickness')
ax.legend()
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase6_absorber_rxback_timedomain.png'), dpi=140)
plt.close()

# --- Fig 2: rx_rxport time domain vs thickness -------------------------------
fig, ax = plt.subplots(figsize=(10, 6))
for i, th in enumerate(thicknesses):
    ax.plot(t1 * 1e9, runs1[th]['rx_rxport'] * 1000, color=seq_colors[i], label=labels_thick[i].replace('\n', ' '))
ax.set_xlabel('time (ns)')
ax.set_ylabel('rx_rxport Ex (mV/m proxy x1000)')
ax.set_title('Phase 6a: Rx antenna received signal vs. absorber thickness')
ax.legend()
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase6_absorber_rxport_timedomain.png'), dpi=140)
plt.close()

# --- Fig 3: peak/energy (dB rel. baseline) vs thickness, 3 probes, small multiples ---
probe_names = ['rx_back', 'rx_front', 'rx_rxport']
fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
for probe in probe_names:
    peaks = np.array([metrics(runs1[th][probe])['peak'] for th in thicknesses])
    energies = np.array([metrics(runs1[th][probe])['energy'] for th in thicknesses])
    peak_db = 20 * np.log10(peaks / peaks[0])
    energy_db = 10 * np.log10(energies / energies[0])
    axes[0].plot([t*100 for t in thicknesses], peak_db, 'o-', color=PROBE_COLORS[probe], label=PROBE_LABELS[probe])
    axes[1].plot([t*100 for t in thicknesses], energy_db, 'o-', color=PROBE_COLORS[probe], label=PROBE_LABELS[probe])
for ax, metric in zip(axes, ['Peak', 'Energy']):
    ax.axhline(0, color='gray', linewidth=1)
    ax.set_xlabel('absorber thickness (cm)')
    ax.set_ylabel(f'{metric} change vs. baseline (dB)')
    ax.set_title(f'{metric} vs. absorber thickness\n(negative = reduced vs. no-absorber baseline)')
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase6_absorber_metrics_vs_thickness.png'), dpi=140)
plt.close()

print('=== Absorber sweep results (dB relative to baseline) ===')
for probe in probe_names:
    print(f'-- {probe} --')
    peaks = np.array([metrics(runs1[th][probe])['peak'] for th in thicknesses])
    energies = np.array([metrics(runs1[th][probe])['energy'] for th in thicknesses])
    for i, th in enumerate(thicknesses):
        pdb = 20 * np.log10(peaks[i] / peaks[0])
        edb = 10 * np.log10(energies[i] / energies[0])
        print(f'  thickness={th*100:4.1f}cm  peak={peaks[i]*1000:9.4f}mV ({pdb:+6.2f}dB)  energy_change={edb:+6.2f}dB')

# ---------------------------------------------------------------------------
# 2) Reflector + final enclosure (3 runs)
# ---------------------------------------------------------------------------
scenario_labels = ['best absorber\nalone', '+ reflector', '+ reflector\n+ enclosure (final)']
cat_colors = ['#7d3c98', '#af7ac5', '#1b4f72']

runs2 = {}
for i in range(1, 4):
    t, probes = load(os.path.join(DIR, f'vivaldi_v3_phase6_reflector_and_final{i}.out'))
    runs2[i] = probes
t2 = t

fig, axes = plt.subplots(3, 1, figsize=(10, 11), sharex=True)
for probe, ax in zip(probe_names, axes):
    for i in range(1, 4):
        ax.plot(t2 * 1e9, runs2[i][probe] * 1000, color=cat_colors[i-1], label=scenario_labels[i-1].replace('\n', ' '))
    ax.set_ylabel(f'{probe} Ex (mV/m proxy x1000)')
    ax.set_title(PROBE_LABELS[probe])
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
axes[-1].set_xlabel('time (ns)')
plt.suptitle('Phase 6b: reflector + enclosure progression (best absorber = 3cm placeholder)', y=1.0)
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase6_reflector_final_timedomain.png'), dpi=140)
plt.close()

# Bar chart: dB change of each stage relative to run 1 (best absorber alone)
fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
x = np.arange(3)
width = 0.25
for j, probe in enumerate(probe_names):
    peaks = np.array([metrics(runs2[i][probe])['peak'] for i in range(1, 4)])
    energies = np.array([metrics(runs2[i][probe])['energy'] for i in range(1, 4)])
    peak_db = 20 * np.log10(peaks / peaks[0])
    energy_db = 10 * np.log10(energies / energies[0])
    axes[0].bar(x + (j-1)*width, peak_db, width, color=PROBE_COLORS[probe], label=PROBE_LABELS[probe])
    axes[1].bar(x + (j-1)*width, energy_db, width, color=PROBE_COLORS[probe], label=PROBE_LABELS[probe])
for ax, metric in zip(axes, ['Peak', 'Energy']):
    ax.axhline(0, color='gray', linewidth=1)
    ax.set_xticks(x)
    ax.set_xticklabels(['absorber\nalone (ref)', '+reflector', '+reflector\n+enclosure'])
    ax.set_ylabel(f'{metric} change vs. absorber-alone (dB)')
    ax.set_title(f'{metric}: effect of reflector / enclosure')
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3, axis='y')
plt.tight_layout()
plt.savefig(os.path.join(DIR, 'phase6_reflector_final_metrics.png'), dpi=140)
plt.close()

print()
print('=== Reflector/enclosure results (dB relative to run 1: absorber alone) ===')
for probe in probe_names:
    print(f'-- {probe} --')
    peaks = np.array([metrics(runs2[i][probe])['peak'] for i in range(1, 4)])
    energies = np.array([metrics(runs2[i][probe])['energy'] for i in range(1, 4)])
    for i in range(3):
        pdb = 20 * np.log10(peaks[i] / peaks[0])
        edb = 10 * np.log10(energies[i] / energies[0])
        print(f'  {scenario_labels[i].replace(chr(10)," "):28s} peak={peaks[i]*1000:9.4f}mV ({pdb:+6.2f}dB)  energy_change={edb:+6.2f}dB')

print()
print('Done. Plots saved to', DIR)
