import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import h5py
import os

# Resolve paths relative to this script's own location, so the folder can be
# moved/copied anywhere and still work as-is - the .out files are expected
# to sit alongside this script.
outdir = os.path.dirname(os.path.abspath(__file__))

# run -> (material, driven port label)
runs = {
    1: ('primary (moist soil, eps_r=6, sigma=0.01)', 'H'),
    2: ('primary (moist soil, eps_r=6, sigma=0.01)', 'V'),
    3: ('secondary (dry sand, eps_r=3, sigma=0.0001)', 'H'),
    4: ('secondary (dry sand, eps_r=3, sigma=0.0001)', 'V'),
}
# port index -> label (tl1=TX-H, tl2=RX-H, tl3=TX-V, tl4=RX-V)
port_label = {1: 'TX-H', 2: 'RX-H', 3: 'TX-V', 4: 'RX-V'}

f_lo, f_hi = 0.6e9, 6.0e9


def load_run(run_idx):
    fname = os.path.join(outdir, f'vivaldi_v3_phase3_dualpol_array{run_idx}.out')
    f = h5py.File(fname, 'r')
    dt = f.attrs['dt']
    iterations = f.attrs['Iterations']
    time = np.linspace(0, (iterations - 1) * dt, num=iterations)
    data = {}
    for i in range(1, 5):
        data[i] = dict(
            Vinc=f[f'tls/tl{i}/Vinc'][:],
            Vtotal=f[f'tls/tl{i}/Vtotal'][:],
        )
    f.close()
    return time, data


def spectrum(sig, dt):
    return np.fft.fft(sig)


def valid_freq_mask(freqs, vinc_spectrum):
    """Only trust frequencies where the driving port's incident spectrum is
    within 60dB of its peak (same convention used throughout this project)."""
    with np.errstate(divide='ignore'):
        p = 20 * np.log10(np.abs(vinc_spectrum) + 1e-30)
    p = p[freqs >= 0]
    peak = np.max(p[1:])
    cutoff_idx = np.where((peak - p[1:]) > 60)[0]
    f_pos = freqs[freqs >= 0]
    return f_pos[cutoff_idx[0] + 1] if len(cutoff_idx) else f_pos[-1]


results = {}  # run_idx -> dict of channel results

for run_idx, (material, driven) in runs.items():
    time, data = load_run(run_idx)
    dt = time[1] - time[0]
    freqs = np.fft.fftfreq(len(time), d=dt)

    driving_port = 1 if driven == 'H' else 3
    Vinc_drive = spectrum(data[driving_port]['Vinc'], dt)
    f_valid_max = valid_freq_mask(freqs, Vinc_drive)

    # self S-parameter (reflection at the driving port)
    Vref_drive = data[driving_port]['Vtotal'] - data[driving_port]['Vinc']
    S_self = spectrum(Vref_drive, dt) / Vinc_drive

    channels = {}
    for i in range(1, 5):
        if i == driving_port:
            continue
        Vtotal_i = spectrum(data[i]['Vtotal'], dt)
        S_i = Vtotal_i / Vinc_drive
        channels[port_label[i]] = S_i

    results[run_idx] = dict(
        material=material, driven=driven, freqs=freqs, f_valid_max=f_valid_max,
        S_self=S_self, channels=channels, time=time,
        Vtotal_time=data,
    )
    print(f"run {run_idx}: material={material}, driven={driven}, valid to {f_valid_max/1e9:.2f}GHz")

# ---------------------------------------------------------------------------
# Build co-pol / cross-pol channel labels per run
#   run1 (H driven): RX-H=HH (co-pol), RX-V=VH (cross-pol), TX-V=H->TXV (bonus)
#   run2 (V driven): RX-V=VV (co-pol), RX-H=HV (cross-pol), TX-H=V->TXH (bonus)
# ---------------------------------------------------------------------------
channel_map = {
    1: {'RX-H': 'HH (co-pol)', 'RX-V': 'VH (cross-pol)', 'TX-V': 'TXH->TXV (bonus)'},
    2: {'RX-V': 'VV (co-pol)', 'RX-H': 'HV (cross-pol)', 'TX-H': 'TXV->TXH (bonus)'},
    3: {'RX-H': 'HH (co-pol)', 'RX-V': 'VH (cross-pol)', 'TX-V': 'TXH->TXV (bonus)'},
    4: {'RX-V': 'VV (co-pol)', 'RX-H': 'HV (cross-pol)', 'TX-H': 'TXV->TXH (bonus)'},
}

# ---------------------------------------------------------------------------
# Plot 1: self S11 (driving port reflection) for all 4 runs
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(11, 7))
for run_idx, r in results.items():
    freqs = r['freqs']
    mask = (freqs >= 0) & (freqs <= min(6.5e9, r['f_valid_max']))
    f_ghz = freqs[mask] / 1e9
    s_db = 20 * np.log10(np.abs(r['S_self'][mask]) + 1e-30)
    label = f"run{run_idx}: TX-{r['driven']} into {r['material'].split(' (')[0]}"
    ax.plot(f_ghz, s_db, lw=1.8, label=label)
ax.axhline(-10, color='gray', ls='--', lw=1)
ax.axvspan(0.6, 6.0, color='yellow', alpha=0.08)
ax.set_xlabel('Frequency [GHz]')
ax.set_ylabel('S11 (driving port) [dB]')
ax.set_title('Phase 3 - active TX self-reflection, all 4 runs')
ax.set_ylim(-40, 5)
ax.set_xlim(0, 6.5)
ax.grid(which='both', linestyle='-.', alpha=0.5)
ax.legend(fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(outdir, 'phase3_tx_self_s11.png'), dpi=140)
plt.close(fig)
print('saved phase3_tx_self_s11.png')

# ---------------------------------------------------------------------------
# Plot 2: co-pol vs cross-pol coupling magnitude, per material
# ---------------------------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(15, 7), sharey=True)
for ax_idx, mat_key in enumerate(['primary', 'secondary']):
    ax = axs[ax_idx]
    run_h = 1 if mat_key == 'primary' else 3
    run_v = 2 if mat_key == 'primary' else 4

    r = results[run_h]
    freqs = r['freqs']
    mask = (freqs >= 0) & (freqs <= min(6.5e9, r['f_valid_max']))
    f_ghz = freqs[mask] / 1e9
    hh_db = 20 * np.log10(np.abs(r['channels']['RX-H'][mask]) + 1e-30)
    vh_db = 20 * np.log10(np.abs(r['channels']['RX-V'][mask]) + 1e-30)
    ax.plot(f_ghz, hh_db, 'b', lw=1.8, label='HH (co-pol, TX-H->RX-H)')
    ax.plot(f_ghz, vh_db, 'b--', lw=1.5, label='VH (cross-pol, TX-H->RX-V)')

    r = results[run_v]
    freqs = r['freqs']
    mask = (freqs >= 0) & (freqs <= min(6.5e9, r['f_valid_max']))
    f_ghz = freqs[mask] / 1e9
    vv_db = 20 * np.log10(np.abs(r['channels']['RX-V'][mask]) + 1e-30)
    hv_db = 20 * np.log10(np.abs(r['channels']['RX-H'][mask]) + 1e-30)
    ax.plot(f_ghz, vv_db, 'r', lw=1.8, label='VV (co-pol, TX-V->RX-V)')
    ax.plot(f_ghz, hv_db, 'r--', lw=1.5, label='HV (cross-pol, TX-V->RX-H)')

    ax.axvspan(0.6, 6.0, color='yellow', alpha=0.08)
    ax.set_xlabel('Frequency [GHz]')
    ax.set_title(f"{'Primary: moist soil' if mat_key=='primary' else 'Secondary: dry sand'}")
    ax.grid(which='both', linestyle='-.', alpha=0.5)
    ax.legend(fontsize=9)
    ax.set_xlim(0, 6.5)
axs[0].set_ylabel('|Coupling coefficient| [dB]')
fig.suptitle('Phase 3 - Co-pol vs Cross-pol coupling')
plt.tight_layout()
plt.savefig(os.path.join(outdir, 'phase3_copol_crosspol_coupling.png'), dpi=140)
plt.close(fig)
print('saved phase3_copol_crosspol_coupling.png')

# ---------------------------------------------------------------------------
# Plot 3: cross-pol isolation (co-pol - cross-pol, in dB) vs frequency
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(11, 7))
for mat_key, ls in [('primary', '-'), ('secondary', '--')]:
    run_h = 1 if mat_key == 'primary' else 3
    run_v = 2 if mat_key == 'primary' else 4
    matname = 'moist soil' if mat_key == 'primary' else 'dry sand'

    r = results[run_h]
    freqs = r['freqs']
    mask = (freqs >= 0) & (freqs <= min(6.5e9, r['f_valid_max']))
    f_ghz = freqs[mask] / 1e9
    hh_db = 20 * np.log10(np.abs(r['channels']['RX-H'][mask]) + 1e-30)
    vh_db = 20 * np.log10(np.abs(r['channels']['RX-V'][mask]) + 1e-30)
    ax.plot(f_ghz, hh_db - vh_db, 'b' + ls, lw=1.8, label=f'HH-VH isolation ({matname})')

    r = results[run_v]
    freqs = r['freqs']
    mask = (freqs >= 0) & (freqs <= min(6.5e9, r['f_valid_max']))
    f_ghz = freqs[mask] / 1e9
    vv_db = 20 * np.log10(np.abs(r['channels']['RX-V'][mask]) + 1e-30)
    hv_db = 20 * np.log10(np.abs(r['channels']['RX-H'][mask]) + 1e-30)
    ax.plot(f_ghz, vv_db - hv_db, 'r' + ls, lw=1.8, label=f'VV-HV isolation ({matname})')

ax.axvspan(0.6, 6.0, color='yellow', alpha=0.08)
ax.set_xlabel('Frequency [GHz]')
ax.set_ylabel('Co-pol minus Cross-pol [dB] (higher = better isolation)')
ax.set_title('Phase 3 - Cross-pol isolation')
ax.set_xlim(0, 6.5)
ax.grid(which='both', linestyle='-.', alpha=0.5)
ax.legend(fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(outdir, 'phase3_crosspol_isolation.png'), dpi=140)
plt.close(fig)
print('saved phase3_crosspol_isolation.png')

# ---------------------------------------------------------------------------
# Plot 4: time-domain traces at RX-H and RX-V for both TX drives (primary material)
# ---------------------------------------------------------------------------
fig, axs = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
r1 = results[1]
axs[0].plot(r1['time'] * 1e9, r1['Vtotal_time'][2]['Vtotal'], 'b', label='RX-H (co-pol, TX-H driven)')
axs[0].plot(r1['time'] * 1e9, r1['Vtotal_time'][4]['Vtotal'], 'b--', label='RX-V (cross-pol, TX-H driven)')
axs[0].set_ylabel('Voltage [V]')
axs[0].set_title('TX-H driven (primary material)')
axs[0].legend()
axs[0].grid(which='both', linestyle='-.', alpha=0.5)

r2 = results[2]
axs[1].plot(r2['time'] * 1e9, r2['Vtotal_time'][4]['Vtotal'], 'r', label='RX-V (co-pol, TX-V driven)')
axs[1].plot(r2['time'] * 1e9, r2['Vtotal_time'][2]['Vtotal'], 'r--', label='RX-H (cross-pol, TX-V driven)')
axs[1].set_ylabel('Voltage [V]')
axs[1].set_xlabel('Time [ns]')
axs[1].set_title('TX-V driven (primary material)')
axs[1].legend()
axs[1].grid(which='both', linestyle='-.', alpha=0.5)

plt.tight_layout()
plt.savefig(os.path.join(outdir, 'phase3_time_domain_traces.png'), dpi=140)
plt.close(fig)
print('saved phase3_time_domain_traces.png')

# ---------------------------------------------------------------------------
# Summary table
# ---------------------------------------------------------------------------
print()
print("=== Summary ===")
summary_rows = []
for mat_key in ['primary', 'secondary']:
    run_h = 1 if mat_key == 'primary' else 3
    run_v = 2 if mat_key == 'primary' else 4
    matname = 'Moist soil' if mat_key == 'primary' else 'Dry sand'

    rH = results[run_h]
    rV = results[run_v]
    band_h = (rH['freqs'] >= f_lo) & (rH['freqs'] <= min(f_hi, rH['f_valid_max']))
    band_v = (rV['freqs'] >= f_lo) & (rV['freqs'] <= min(f_hi, rV['f_valid_max']))

    hh = 20 * np.log10(np.abs(rH['channels']['RX-H'][band_h]) + 1e-30)
    vh = 20 * np.log10(np.abs(rH['channels']['RX-V'][band_h]) + 1e-30)
    vv = 20 * np.log10(np.abs(rV['channels']['RX-V'][band_v]) + 1e-30)
    hv = 20 * np.log10(np.abs(rV['channels']['RX-H'][band_v]) + 1e-30)

    s11_h = 20 * np.log10(np.abs(rH['S_self'][band_h]) + 1e-30)
    s11_v = 20 * np.log10(np.abs(rV['S_self'][band_v]) + 1e-30)

    row = dict(
        material=matname,
        hh_mean=np.mean(hh), hh_max=np.max(hh),
        vh_mean=np.mean(vh), vh_max=np.max(vh),
        vv_mean=np.mean(vv), vv_max=np.max(vv),
        hv_mean=np.mean(hv), hv_max=np.max(hv),
        iso_h_mean=np.mean(hh - vh), iso_h_min=np.min(hh - vh),
        iso_v_mean=np.mean(vv - hv), iso_v_min=np.min(vv - hv),
        s11_h_worst=np.max(s11_h), s11_v_worst=np.max(s11_v),
    )
    summary_rows.append(row)
    print(f"{matname}: HH(mean/max)={row['hh_mean']:.1f}/{row['hh_max']:.1f}dB, "
          f"VH(mean/max)={row['vh_mean']:.1f}/{row['vh_max']:.1f}dB, "
          f"VV(mean/max)={row['vv_mean']:.1f}/{row['vv_max']:.1f}dB, "
          f"HV(mean/max)={row['hv_mean']:.1f}/{row['hv_max']:.1f}dB, "
          f"H-isolation(mean/min)={row['iso_h_mean']:.1f}/{row['iso_h_min']:.1f}dB, "
          f"V-isolation(mean/min)={row['iso_v_mean']:.1f}/{row['iso_v_min']:.1f}dB, "
          f"TX-H worst S11={row['s11_h_worst']:.1f}dB, TX-V worst S11={row['s11_v_worst']:.1f}dB")

np.save(os.path.join(outdir, 'phase3_summary.npy'), summary_rows)
print('Saved phase3_summary.npy and all PNGs to', outdir)
