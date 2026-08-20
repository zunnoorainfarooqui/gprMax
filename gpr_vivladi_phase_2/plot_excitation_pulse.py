import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import os

outdir = os.path.dirname(os.path.abspath(__file__))

# --- Waveform parameters, matching '#waveform: gaussian 1 1.8e9 mypulse' ---
amp = 1
freq = 1.8e9  # Hz

# --- gprMax's own 'gaussian' formula (gprMax/waveforms.py) -----------------
chi = 1 / freq
zeta = 2 * np.pi**2 * freq**2

dt = 5e-12          # time step for plotting (finer than the sim's own dt is fine)
time_window = 3e-9  # long enough to show the full pulse decay
time = np.arange(0, time_window, dt)
value = amp * np.exp(-zeta * (time - chi) ** 2)

# --- Time domain ---
fig, ax = plt.subplots(figsize=(9, 5.5))
ax.plot(time * 1e9, value, 'r', lw=2)
ax.set_xlabel('Time [ns]')
ax.set_ylabel('Amplitude')
ax.set_title('Excitation waveform: gaussian, amp=1, freq=1.8GHz')
ax.grid(which='both', linestyle='-.', alpha=0.6)
fig.tight_layout()
fig.savefig(os.path.join(outdir, 'excitation_pulse_time.png'), dpi=150)
plt.close(fig)

# --- Frequency domain (spectrum) ---
spectrum = np.fft.fft(value)
freqs = np.fft.fftfreq(len(value), d=dt)
pos = freqs >= 0
spectrum_db = 20 * np.log10(np.abs(spectrum[pos]) / np.max(np.abs(spectrum[pos])))

fig, ax = plt.subplots(figsize=(9, 5.5))
ax.plot(freqs[pos] / 1e9, spectrum_db, 'b', lw=2)
ax.axvspan(0.6, 6.0, color='yellow', alpha=0.15, label='target band 0.6-6GHz')
ax.axhline(-60, color='gray', ls='--', lw=1, label='-60 dB (usable-content cutoff)')
ax.set_xlabel('Frequency [GHz]')
ax.set_ylabel('Normalised amplitude [dB]')
ax.set_title('Excitation waveform spectrum: gaussian, freq=1.8GHz')
ax.set_xlim(0, 10)
ax.set_ylim(-100, 5)
ax.legend()
ax.grid(which='both', linestyle='-.', alpha=0.6)
fig.tight_layout()
fig.savefig(os.path.join(outdir, 'excitation_pulse_spectrum.png'), dpi=150)
plt.close(fig)

print('Saved excitation_pulse_time.png and excitation_pulse_spectrum.png to', outdir)
