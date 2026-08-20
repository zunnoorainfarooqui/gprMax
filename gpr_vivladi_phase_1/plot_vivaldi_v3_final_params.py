import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import os

# 'tools' (calculate_antenna_params) ships as part of the gprMax environment
# itself (installed alongside gprMax in site-packages), so no sys.path hack
# is needed here - just run this with the gprMax conda/venv Python.
from tools.plot_antenna_params import calculate_antenna_params

# Resolve paths relative to this script's own location, so the folder can be
# moved/copied anywhere and still work as-is - the .out file is expected to
# sit alongside this script.
outdir = os.path.dirname(os.path.abspath(__file__))
fname = os.path.join(outdir, 'vivaldi_v3_final_pml_20.out')
title = "vivaldi PML 20 cells"

ap = calculate_antenna_params(fname, tltxnumber=1)
freqs = ap['freqs']
s11 = ap['s11']
zin = ap['zin']
Vincp = ap['Vincp']

valid = np.where((np.amax(Vincp[1::]) - Vincp[1::]) > 60)[0]
f_valid_max = freqs[valid[0] + 1] if len(valid) else freqs[-1]
print(f'Valid spectral data up to {f_valid_max/1e9:.2f} GHz')

pltrangemin = 1
pltrangemax = np.where(freqs[1:] > min(7e9, f_valid_max))[0][0] + 1
pltrange = np.s_[pltrangemin:pltrangemax]
f_ghz = freqs[pltrange] / 1e9

s11_lin = 10 ** (s11[pltrange] / 20)
with np.errstate(divide='ignore', invalid='ignore'):
    vswr = (1 + s11_lin) / (1 - s11_lin)
vswr[~np.isfinite(vswr)] = np.nan

f_lo, f_hi = 0.6e9, 6.0e9
band_mask = (freqs >= f_lo) & (freqs <= f_hi)
band_s11 = s11[band_mask]
frac_below_10 = np.mean(band_s11 < -10)
worst = np.max(band_s11)
worst_idx = np.argmax(band_s11)
worst_freq = freqs[band_mask][worst_idx]
print(f'FINAL RESULT: {frac_below_10*100:.1f}% of 0.6-6GHz below -10dB')
print(f'Worst S11 in band: {worst:.2f} dB at {worst_freq/1e9:.3f} GHz')

s11min_idx = np.argmin(s11[pltrange])
print(f'Best S11: {s11[pltrange][s11min_idx]:.2f} dB at {f_ghz[s11min_idx]:.3f} GHz')
print(f'Zin at band edges: 0.6GHz={zin[np.argmin(np.abs(freqs-0.6e9))]:.1f}, 6GHz={zin[np.argmin(np.abs(freqs-6e9))]:.1f}')

# --- S11 ---
fig, ax = plt.subplots(figsize=(10, 6.5))
ax.plot(f_ghz, s11[pltrange], 'g', lw=2)
ax.axhline(-10, color='gray', ls='--', lw=1, label='-10 dB target')
ax.axvspan(0.6, 6.0, color='yellow', alpha=0.08, label='target band 0.6-6GHz')
ax.set_xlabel('Frequency [GHz]')
ax.set_ylabel('S11 [dB]')
ax.set_title(f'{title} - S11 ({frac_below_10*100:.1f}% of 0.6-6GHz below -10dB, worst={worst:.1f}dB)')
ax.grid(which='both', linestyle='-.', alpha=0.6)
ax.legend()
plt.tight_layout()
plt.savefig(f'{outdir}/{title}_s11.png', dpi=140)
plt.close(fig)

# --- VSWR ---
fig, ax = plt.subplots(figsize=(10, 6.5))
ax.plot(f_ghz, vswr, 'purple', lw=2)
ax.axhline(2, color='gray', ls='--', lw=1, label='VSWR = 2 reference')
ax.axvspan(0.6, 6.0, color='yellow', alpha=0.08)
ax.set_xlabel('Frequency [GHz]')
ax.set_ylabel('VSWR')
ax.set_title(f'{title} - VSWR')
ax.set_ylim(1, 10)
ax.grid(which='both', linestyle='-.', alpha=0.6)
ax.legend()
plt.tight_layout()
plt.savefig(f'{outdir}/{title}_vswr.png', dpi=140)
plt.close(fig)

# --- Resistance ---
fig, ax = plt.subplots(figsize=(10, 6.5))
ax.plot(f_ghz, zin[pltrange].real, 'b', lw=2)
ax.axvspan(0.6, 6.0, color='yellow', alpha=0.08)
ax.set_xlabel('Frequency [GHz]')
ax.set_ylabel('Resistance [Ohms]')
ax.set_title(f'{title} - Input Impedance (Resistance, Real part)')
ax.set_ylim(bottom=0)
ax.grid(which='both', linestyle='-.', alpha=0.6)
plt.tight_layout()
plt.savefig(f'{outdir}/{title}_resistance.png', dpi=140)
plt.close(fig)

# --- Reactance ---
fig, ax = plt.subplots(figsize=(10, 6.5))
ax.plot(f_ghz, zin[pltrange].imag, 'r', lw=2)
ax.axhline(0, color='gray', ls='--', lw=1)
ax.axvspan(0.6, 6.0, color='yellow', alpha=0.08)
ax.set_xlabel('Frequency [GHz]')
ax.set_ylabel('Reactance [Ohms]')
ax.set_title(f'{title} - Input Impedance (Reactance, Imaginary part)')
ax.grid(which='both', linestyle='-.', alpha=0.6)
plt.tight_layout()
plt.savefig(f'{outdir}/{title}_reactance.png', dpi=140)
plt.close(fig)

# --- |Zin| ---
fig, ax = plt.subplots(figsize=(10, 6.5))
ax.plot(f_ghz, np.abs(zin[pltrange]), 'k', lw=2)
ax.axvspan(0.6, 6.0, color='yellow', alpha=0.08)
ax.set_xlabel('Frequency [GHz]')
ax.set_ylabel('|Zin| [Ohms]')
ax.set_title(f'{title} - Input Impedance (Magnitude)')
ax.grid(which='both', linestyle='-.', alpha=0.6)
plt.tight_layout()
plt.savefig(f'{outdir}/{title}_impedance_mag.png', dpi=140)
plt.close(fig)

print('All PNGs saved to', outdir)
