import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import h5py
import os

# 'tools' (calculate_antenna_params) ships as part of the gprMax environment
# itself (installed alongside gprMax in site-packages), so no sys.path hack
# is needed here - just run this with the gprMax conda/venv Python.
from tools.plot_antenna_params import calculate_antenna_params

# Resolve paths relative to this script's own location, so the folder can be
# moved/copied anywhere and still work as-is - the .out files are expected
# to sit alongside this script.
outdir = os.path.dirname(os.path.abspath(__file__))

cases = [
    ('case1_dry_sand', 'Dry sand (const)', 3, 0.0001),
    ('case2_moist_soil', 'Moist soil (const)', 6, 0.01),
    ('case3_wet_clay', 'Wet clay (const)', 15, 0.05),
    ('case4_water', 'Water (const)', 80, 0.01),
    ('case6_moist_soil_debye', 'Moist soil (Debye)', 6, 0.01),
    ('case7_water_debye', 'Water (Debye)', 79, 0.01),
    ('case8_rough_interface_peplinski', 'Rough/Peplinski soil', None, None),
]

f_lo, f_hi = 0.6e9, 6.0e9
depths = [0.05, 0.10, 0.15, 0.20, 0.25]

# --- Overlaid S11 comparison plot ------------------------------------------
fig, ax = plt.subplots(figsize=(13, 8))
summary_rows = []

for fname, label, eps_r, sigma in cases:
    outfile = os.path.join(outdir, f'vivaldi_v3_phase2_{fname}.out')
    if not os.path.exists(outfile):
        print(f'MISSING: {outfile}')
        continue

    ap = calculate_antenna_params(outfile, tltxnumber=1)
    freqs = ap['freqs']
    s11 = ap['s11']
    zin = ap['zin']
    Vincp = ap['Vincp']

    valid = np.where((np.amax(Vincp[1::]) - Vincp[1::]) > 60)[0]
    f_valid_max = freqs[valid[0] + 1] if len(valid) else freqs[-1]

    mask = (freqs >= 0) & (freqs <= min(6.5e9, f_valid_max))
    f_ghz = freqs[mask] / 1e9
    ax.plot(f_ghz, s11[mask], lw=1.8, label=label)

    band_mask = (freqs >= f_lo) & (freqs <= min(f_hi, f_valid_max))
    band_s11 = s11[band_mask]
    frac_below_10 = np.mean(band_s11 < -10) if band_s11.size else np.nan
    worst = np.max(band_s11) if band_s11.size else np.nan
    best_idx = np.argmin(s11[mask])
    best_s11 = s11[mask][best_idx]
    best_freq = f_ghz[best_idx]
    zin_at_600 = zin[np.argmin(np.abs(freqs - 0.6e9))]

    # --- Depth-probe data: rx2..rx6 (rx1 is not present - transmission_line
    # doesn't add its own rx; our added receivers are rx1..rx5 for the 5 depths)
    f_h5 = h5py.File(outfile, 'r')
    nrx = f_h5.attrs['nrx']
    peak_by_depth = []
    for i in range(1, nrx + 1):
        Ex = f_h5[f'/rxs/rx{i}/Ex'][:]
        Ey = f_h5[f'/rxs/rx{i}/Ey'][:]
        Ez = f_h5[f'/rxs/rx{i}/Ez'][:]
        mag = np.sqrt(Ex**2 + Ey**2 + Ez**2)
        peak_by_depth.append(np.max(mag))
    f_h5.close()

    summary_rows.append(dict(
        case=label, fname=fname, eps_r=eps_r, sigma=sigma,
        frac_below_10=frac_below_10, worst_s11=worst,
        best_s11=best_s11, best_freq=best_freq,
        zin_600=zin_at_600, f_valid_max=f_valid_max,
        peak_by_depth=peak_by_depth, nrx=nrx,
    ))

    print(f'{label}: best S11={best_s11:.2f}dB @ {best_freq:.2f}GHz, '
          f'{frac_below_10*100:.1f}% of 0.6-6GHz below -10dB, worst={worst:.2f}dB, '
          f'valid to {f_valid_max/1e9:.2f}GHz, nrx={nrx}, peaks_by_depth={[f"{p:.3g}" for p in peak_by_depth]}')

ax.axhline(-10, color='gray', ls='--', lw=1.5, label='-10 dB target')
ax.axvspan(0.6, 6.0, color='yellow', alpha=0.08)
ax.set_xlabel('Frequency [GHz]')
ax.set_ylabel('S11 [dB]')
ax.set_title('Phase 2 - S11 comparison across lossy half-space materials')
ax.set_ylim(-40, 5)
ax.set_xlim(0, 6.5)
ax.grid(which='both', linestyle='-.', alpha=0.5)
ax.legend(fontsize=9, loc='upper right')
plt.tight_layout()
plt.savefig(os.path.join(outdir, 'phase2_s11_comparison.png'), dpi=140)
plt.close(fig)
print('saved phase2_s11_comparison.png')

# --- Depth-attenuation comparison plot --------------------------------------
fig, ax = plt.subplots(figsize=(10, 7))
for row in summary_rows:
    if row['nrx'] >= 5:
        ax.semilogy(depths[:row['nrx']], row['peak_by_depth'], 'o-', lw=2, label=row['case'])
ax.set_xlabel('Depth below surface [m]')
ax.set_ylabel('Peak |E| at depth [V/m] (log scale)')
ax.set_title('Phase 2 - Signal attenuation with depth, by material')
ax.grid(which='both', linestyle='-.', alpha=0.5)
ax.legend(fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(outdir, 'phase2_depth_attenuation.png'), dpi=140)
plt.close(fig)
print('saved phase2_depth_attenuation.png')

# --- Print summary table -----------------------------------------------------
print()
print(f"{'Case':<22}{'eps_r':>7}{'sigma':>9}{'Best S11':>11}{'@GHz':>7}{'%<-10dB':>9}{'Worst':>8}{'Zin@0.6GHz':>16}")
for row in summary_rows:
    eps_str = f"{row['eps_r']:.0f}" if row['eps_r'] else 'mixed'
    sig_str = f"{row['sigma']:.4f}" if row['sigma'] else 'mixed'
    zin = row['zin_600']
    print(f"{row['case']:<22}{eps_str:>7}{sig_str:>9}{row['best_s11']:>10.2f}dB{row['best_freq']:>6.2f}"
          f"{row['frac_below_10']*100:>8.1f}%{row['worst_s11']:>7.2f}dB   {zin.real:>6.1f}{zin.imag:+.1f}j")

np.save(os.path.join(outdir, 'phase2_summary.npy'), summary_rows)
print('Saved phase2_summary.npy')
