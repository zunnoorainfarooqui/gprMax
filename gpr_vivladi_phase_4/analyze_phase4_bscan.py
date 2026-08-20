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

# --- Reconstruct the exact scenario table from the .in files ---------------
n_positions = 15
scan_range = 0.35
scan_offsets = np.linspace(-scan_range, scan_range, n_positions)

scenarios = [dict(name='background', material=None, depth=0.28, scan_offset=0.0)]
for off in scan_offsets:
    scenarios.append(dict(name='target1_pec_nominal', material='PEC', depth=0.28, scan_offset=off))
for off in scan_offsets:
    scenarios.append(dict(name='target2_pec_deep', material='PEC', depth=0.50, scan_offset=off))
for off in scan_offsets:
    scenarios.append(dict(name='target3_pvc_nominal', material='PVC', depth=0.28, scan_offset=off))

# --- Chunk file mapping: (chunk_label, offset) -> global run = offset + local
chunks = [('1To10', 0, 10), ('11To20', 10, 10), ('21To30', 20, 10),
          ('31To40', 30, 10), ('41To46', 40, 6)]


def out_path_for_global(g):
    for label, offset, count in chunks:
        if offset < g <= offset + count:
            local = g - offset
            return os.path.join(outdir, f'vivaldi_v3_phase4_bscan_{label}{local}.out')
    raise ValueError(g)


def load_ex(g):
    path = out_path_for_global(g)
    f = h5py.File(path, 'r')
    dt = f.attrs['dt']
    iterations = f.attrs['Iterations']
    time = np.linspace(0, (iterations - 1) * dt, num=iterations)
    ex = f['rxs/rx1/Ex'][:]
    f.close()
    return time, ex


# --- Load background (global run 1) -----------------------------------------
time, ex_bg = load_ex(1)

# --- Load each target scenario's 15-position B-scan -------------------------
target_defs = [
    ('target1_pec_nominal', 2, 'PEC, nominal depth (28cm)'),
    ('target2_pec_deep', 17, 'PEC, deep (50cm)'),
    ('target3_pvc_nominal', 32, 'PVC, nominal depth (28cm)'),
]

results = {}
for name, first_global, label in target_defs:
    traces = []
    for i in range(n_positions):
        g = first_global + i
        t, ex = load_ex(g)
        traces.append(ex)
    bscan = np.array(traces).T  # (time, position)
    bscan_meanremoved = bscan - bscan.mean(axis=1, keepdims=True)
    bscan_bgsub = bscan - ex_bg[:, None]  # single fixed-background subtraction
    results[name] = dict(label=label, bscan=bscan, mean_removed=bscan_meanremoved,
                          bg_sub=bscan_bgsub, depth=[d for n, fg, l in target_defs if n == name][0] if False else None)

# --- Physics check: predicted two-way travel time to target at broadside ---
c = 3e8
eps_r_soil = 6.0
v_soil = c / np.sqrt(eps_r_soil)


def predicted_time_ns(depth, gap_tip_to_soil=0.01, board_l=0.60):
    # one-way: tip-to-soil gap (free space) + soil_to_target (in soil)
    # two-way (round trip), broadside position only (offset=0)
    t_air = 2 * gap_tip_to_soil / c
    t_soil = 2 * depth / v_soil
    return (t_air + t_soil) * 1e9


depths = {'target1_pec_nominal': 0.28, 'target2_pec_deep': 0.50, 'target3_pvc_nominal': 0.28}

positions_cm = scan_offsets * 100

# ---------------------------------------------------------------------------
# Plot: background trace standalone
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 5.5))
ax.plot(time * 1e9, ex_bg, 'k', lw=1.3)
ax.set_xlabel('Time [ns]')
ax.set_ylabel('Ex [V/m]')
ax.set_title('Phase 4 - Background trace (no target, soil only)')
ax.grid(which='both', linestyle='-.', alpha=0.5)
plt.tight_layout()
plt.savefig(os.path.join(outdir, 'phase4_background_trace.png'), dpi=140)
plt.close(fig)
print('saved phase4_background_trace.png')

# ---------------------------------------------------------------------------
# Plots: B-scan (raw + mean-removed) for each of the 3 target scenarios
# ---------------------------------------------------------------------------
summary_rows = []
for name, first_global, label in target_defs:
    r = results[name]
    bscan = r['bscan']
    meanrem = r['mean_removed']

    fig, axs = plt.subplots(1, 2, figsize=(15, 7))
    extent = [positions_cm[0], positions_cm[-1], time[-1] * 1e9, time[0] * 1e9]

    vmax_raw = np.percentile(np.abs(bscan), 99)
    im0 = axs[0].imshow(bscan, aspect='auto', extent=extent, cmap='seismic',
                         vmin=-vmax_raw, vmax=vmax_raw, interpolation='bilinear')
    axs[0].set_xlabel('Scan position [cm]')
    axs[0].set_ylabel('Time [ns]')
    axs[0].set_title(f'{label}\n(raw)')
    plt.colorbar(im0, ax=axs[0], label='Ex [V/m]')

    vmax_mr = np.percentile(np.abs(meanrem), 99.5)
    im1 = axs[1].imshow(meanrem, aspect='auto', extent=extent, cmap='seismic',
                         vmin=-vmax_mr, vmax=vmax_mr, interpolation='bilinear')
    axs[1].set_xlabel('Scan position [cm]')
    axs[1].set_ylabel('Time [ns]')
    axs[1].set_title(f'{label}\n(mean-trace background removed)')
    plt.colorbar(im1, ax=axs[1], label='Ex [V/m]')

    plt.tight_layout()
    fname = f'phase4_bscan_{name}.png'
    plt.savefig(os.path.join(outdir, fname), dpi=140)
    plt.close(fig)
    print('saved', fname)

    # --- Detection metrics ---
    # Apex search restricted to (a) time 5-16ns (excludes early direct
    # coupling AND late-time residual ringing) and (b) scan position within
    # +/-15cm of broadside (excludes edge/PML-adjacent artifacts at the
    # extreme +/-35cm positions, which can exceed a weak target's own
    # amplitude - confirmed visually in phase4_bscan_comparison.png, where
    # the true hyperbola apex is clearly centred near 0cm for all 3 cases,
    # but a naive whole-image argmax picked up an edge artifact for the weak
    # PVC case instead).
    time_mask = (time > 5e-9) & (time < 16e-9)
    pos_mask = np.abs(positions_cm) <= 15
    sub = meanrem[np.ix_(time_mask, pos_mask)]
    sub_time = time[time_mask]
    sub_pos = positions_cm[pos_mask]

    peak_idx = np.unravel_index(np.argmax(np.abs(sub)), sub.shape)
    peak_time_ns = sub_time[peak_idx[0]] * 1e9
    peak_pos_cm = sub_pos[peak_idx[1]]
    peak_amp = sub[peak_idx]

    depth = depths[name]
    pred_t = predicted_time_ns(depth)

    # noise floor: RMS of mean-removed data in the late-time window, away
    # from the apex and away from edge artifacts (same +/-15cm restriction)
    noise_mask = time > 20e-9
    noise_rms = np.sqrt(np.mean(meanrem[np.ix_(noise_mask, pos_mask)] ** 2))
    snr_db = 20 * np.log10(np.abs(peak_amp) / noise_rms) if noise_rms > 0 else np.nan

    summary_rows.append(dict(
        name=name, label=label, depth=depth,
        peak_amp=peak_amp, peak_time_ns=peak_time_ns, peak_pos_cm=peak_pos_cm,
        pred_time_ns=pred_t, snr_db=snr_db, noise_rms=noise_rms,
    ))
    print(f'{label}: peak={peak_amp:.4g}V/m @ t={peak_time_ns:.2f}ns, pos={peak_pos_cm:.1f}cm '
          f'(predicted broadside apex time={pred_t:.2f}ns), SNR={snr_db:.1f}dB')

# ---------------------------------------------------------------------------
# Overlay comparison plot: mean-removed B-scans side-by-side for all 3 cases
# ---------------------------------------------------------------------------
fig, axs = plt.subplots(1, 3, figsize=(20, 7), sharey=True)
for ax, (name, first_global, label) in zip(axs, target_defs):
    meanrem = results[name]['mean_removed']
    extent = [positions_cm[0], positions_cm[-1], time[-1] * 1e9, time[0] * 1e9]
    vmax = np.percentile(np.abs(meanrem), 99.5)
    im = ax.imshow(meanrem, aspect='auto', extent=extent, cmap='seismic',
                    vmin=-vmax, vmax=vmax, interpolation='bilinear')
    ax.set_xlabel('Scan position [cm]')
    ax.set_title(label)
    plt.colorbar(im, ax=ax, label='Ex [V/m]')
axs[0].set_ylabel('Time [ns]')
fig.suptitle('Phase 4 - B-scan comparison (mean-trace background removed)')
plt.tight_layout()
plt.savefig(os.path.join(outdir, 'phase4_bscan_comparison.png'), dpi=140)
plt.close(fig)
print('saved phase4_bscan_comparison.png')

print()
print('=== Summary ===')
for row in summary_rows:
    print(row)

np.save(os.path.join(outdir, 'phase4_summary.npy'), summary_rows)
print('Saved phase4_summary.npy and all PNGs to', outdir)
