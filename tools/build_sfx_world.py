#!/usr/bin/env python3
"""Procedural & Hybrid SFX Suite — World, Items, Threats, UI & Ambience (Issue #11).

Generates 17 production-ready 44.1 kHz stereo Ogg Vorbis assets for
*Corrida do Caldo de Cana* (Godot 4.7.2) in:
    corrida-caldo-de-cana/assets/audio/

Usage:
    python tools/build_sfx_world.py
    python tools/build_sfx_world.py --only caldo_heal
    python tools/build_sfx_world.py --only sfx_ui_start_bell,amb_moenda_vitoria
    python tools/build_sfx_world.py --list
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Callable

import numpy as np
import soundfile as sf
from scipy import signal

SR = 44100

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = REPO_ROOT / "corrida-caldo-de-cana" / "assets" / "audio"
DEFAULT_ORELHAO_SRC = Path(
    r"C:\Users\nicho\.gemini\antigravity\brain\a8ff3fc1-b869-4eec-8a3f-7b14643d64ff"
    r"\.user_uploaded\uploaded_media_1796757615830.mp3"
)


# ---------------------------------------------------------------------------
# DSP Utility Primitives
# ---------------------------------------------------------------------------

def db_to_lin(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def lin_to_db(val: float) -> float:
    return float(20.0 * np.log10(max(float(val), 1e-12)))


def time_axis(duration_s: float, sr: int = SR) -> np.ndarray:
    n = max(1, int(round(duration_s * sr)))
    return np.arange(n, dtype=np.float64) / sr


def to_stereo(x: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Convert mono array to stereo with equal-power panning (-1=L, 0=C, +1=R)."""
    if x.ndim == 2:
        return x.astype(np.float64, copy=False)
    pan = float(np.clip(pan, -1.0, 1.0))
    angle = (pan + 1.0) * (math.pi / 4.0)
    left = x * math.cos(angle)
    right = x * math.sin(angle)
    return np.stack([left, right], axis=-1)


def stereo_widen(x: np.ndarray, delay_ms: float = 0.7, mix: float = 0.18) -> np.ndarray:
    """Subtle Haas micro-widening that remains 100% mono-compatible."""
    st = to_stereo(x)
    d = max(1, int(round(delay_ms * SR / 1000.0)))
    out = st.copy()
    if d < len(st):
        out[d:, 1] = (1.0 - mix) * st[d:, 1] + mix * st[:-d, 0]
        out[d:, 0] = (1.0 - mix * 0.5) * st[d:, 0] + (mix * 0.5) * st[:-d, 1]
    return out


def butter_filter(
    x: np.ndarray,
    cutoff: float | tuple[float, float],
    btype: str,
    order: int = 2,
    sr: int = SR,
    zero_phase: bool = False,
) -> np.ndarray:
    nyq = 0.5 * sr
    if isinstance(cutoff, tuple):
        wn = (
            max(1.0, min(cutoff[0], nyq * 0.98)) / nyq,
            max(2.0, min(cutoff[1], nyq * 0.99)) / nyq,
        )
    else:
        wn = max(1.0, min(cutoff, nyq * 0.99)) / nyq
    sos = signal.butter(order, wn, btype=btype, output="sos")
    if zero_phase and x.shape[0] > 3 * (2 * order + 1):
        return signal.sosfiltfilt(sos, x, axis=0)
    return signal.sosfilt(sos, x, axis=0)


def biquad_peaking(
    x: np.ndarray,
    freq_hz: float,
    gain_db: float,
    q: float = 1.0,
    sr: int = SR,
) -> np.ndarray:
    """RBJ Audio EQ Cookbook peaking EQ filter."""
    if abs(gain_db) < 1e-4:
        return x
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq_hz / sr
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)

    b0 = 1.0 + alpha * A
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * A
    a0 = 1.0 + alpha / A
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / A
    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64)
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return signal.lfilter(b, a, x, axis=0)


def biquad_resonator_sweep(
    excitation: np.ndarray,
    freq_env: np.ndarray,
    q: float = 6.0,
    sr: int = SR,
) -> np.ndarray:
    """Time-varying 2-pole resonant bandpass filter (vectorized block-updated)."""
    n = len(excitation)
    out = np.zeros(n, dtype=np.float64)
    block = 32
    y1 = 0.0
    y2 = 0.0
    x1 = 0.0
    x2 = 0.0
    for i in range(0, n, block):
        j = min(n, i + block)
        f = float(np.clip(freq_env[(i + j) // 2], 40.0, sr * 0.45))
        w0 = 2.0 * math.pi * f / sr
        alpha = math.sin(w0) / (2.0 * q)
        cos_w0 = math.cos(w0)
        a0 = 1.0 + alpha
        b0 = alpha / a0
        b2 = -alpha / a0
        a1 = (-2.0 * cos_w0) / a0
        a2 = (1.0 - alpha) / a0
        for k in range(i, j):
            xk = float(excitation[k])
            yk = b0 * xk + b2 * x2 - a1 * y1 - a2 * y2
            out[k] = yk
            x2 = x1
            x1 = xk
            y2 = y1
            y1 = yk
    return out


def freq_sweep_phase(freqs: np.ndarray, sr: int = SR) -> np.ndarray:
    return 2.0 * math.pi * np.cumsum(freqs) / sr


def pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Voss-McCartney / spectral 1/f pink noise."""
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    scale = 1.0 / np.sqrt(np.maximum(freqs, 20.0))
    scale[0] = 0.0
    out = np.fft.irfft(spec * scale, n=n)
    rms = np.sqrt(np.mean(out**2)) + 1e-12
    return out / rms


def soft_saturate(x: np.ndarray, drive: float = 1.5) -> np.ndarray:
    return np.tanh(x * drive) / math.tanh(drive)


def add_event(buf: np.ndarray, start_s: float, clip: np.ndarray) -> None:
    """Mix mono or stereo clip into stereo buffer starting at start_s."""
    st = to_stereo(clip)
    idx = int(round(start_s * SR))
    if idx >= len(buf) or idx + len(st) <= 0:
        return
    src_start = max(0, -idx)
    dst_start = max(0, idx)
    length = min(len(buf) - dst_start, len(st) - src_start)
    if length > 0:
        buf[dst_start : dst_start + length] += st[src_start : src_start + length]


def modal_bell_strike(
    duration_s: float,
    f0: float,
    ratios: list[tuple[float, float, float]],
    brightness: float = 1.0,
    detune_cents: float = 2.5,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Synthesize metallic/ceramic/bell strike from (freq_ratio, amp, decay_s) modes."""
    t = time_axis(duration_s)
    left = np.zeros_like(t)
    right = np.zeros_like(t)
    det_mul = 2.0 ** (detune_cents / 1200.0)
    for idx, (ratio, amp, decay) in enumerate(ratios):
        freq = f0 * ratio
        if freq >= SR * 0.46:
            continue
        ph = 0.0 if rng is None else float(rng.uniform(0.0, 2.0 * math.pi))
        env = np.exp(-t / max(decay, 1e-4))
        # Subtle initial striker pitch-droop for metallic realism
        f_inst = freq * (1.0 + 0.008 * brightness * np.exp(-t / 0.006))
        phase_l = freq_sweep_phase(f_inst, SR) + ph
        phase_r = freq_sweep_phase(f_inst * (det_mul if idx % 2 else 1.0 / det_mul), SR) + ph
        left += amp * env * np.sin(phase_l)
        right += amp * env * np.sin(phase_r)
    return np.stack([left, right], axis=-1)


def finalize_oneshot(
    audio: np.ndarray,
    target_peak_db: float,
    fade_in_ms: float = 1.2,
    fade_out_ms: float = 16.0,
    hpf_hz: float = 35.0,
) -> np.ndarray:
    """Clean DC/sub-rumble, apply 1.2 ms click-free onset & tail fade, peak-normalize."""
    st = to_stereo(audio).astype(np.float64, copy=True)
    if hpf_hz > 0.0 and len(st) > 64:
        st = butter_filter(st, hpf_hz, "highpass", order=2)
    st -= np.mean(st, axis=0, keepdims=True)

    n = len(st)
    fi = min(n // 4, max(4, int(round(fade_in_ms * SR / 1000.0))))
    fo = min(n // 2, max(8, int(round(fade_out_ms * SR / 1000.0))))
    if fi > 0:
        ramp_in = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fi)))
        st[:fi] *= ramp_in[:, None]
    if fo > 0:
        ramp_out = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fo)))
        st[-fo:] *= ramp_out[:, None]
        st[-1] = 0.0

    peak = float(np.max(np.abs(st)))
    if peak > 1e-12:
        st *= db_to_lin(target_peak_db) / peak
    return np.clip(st, -0.98, 0.98)


def circular_crossfade_loop(
    audio: np.ndarray,
    loop_duration_s: float,
    crossfade_s: float = 1.6,
) -> np.ndarray:
    """Fold tail over head with equal-power sin/cos crossfade for seamless looping."""
    st = to_stereo(audio).astype(np.float64, copy=True)
    n_loop = int(round(loop_duration_s * SR))
    n_xf = int(round(crossfade_s * SR))
    assert len(st) >= n_loop + n_xf, "Source audio shorter than loop + crossfade"

    body = st[:n_loop].copy()
    tail = st[n_loop : n_loop + n_xf]
    theta = np.linspace(0.0, math.pi * 0.5, n_xf, endpoint=False)
    fade_in = np.sin(theta)[:, None]
    fade_out = np.cos(theta)[:, None]
    body[:n_xf] = body[:n_xf] * fade_in + tail * fade_out
    return body


# ---------------------------------------------------------------------------
# 17 Sound Generators
# ---------------------------------------------------------------------------

def gen_poca_melada_step() -> np.ndarray:
    """01. sfx_poca_melada_step.ogg (~0.20s) — sticky sugar-cane syrup step."""
    rng = np.random.default_rng(1101)
    dur = 0.20
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Immediate damped shoe-sole landing thump at sample 0
    f_thud = 165.0 * np.exp(-t / 0.028) + 78.0
    thud = np.sin(freq_sweep_phase(f_thud)) * np.exp(-t / 0.022) * 0.55
    add_event(out, 0.0, to_stereo(thud, 0.0))

    # Layer 2: Viscous sugar-cane syrup squelch (dual sweeping resonant formants)
    exc = pink_noise(len(t), rng) * (0.4 + 0.6 * np.sin(2.0 * math.pi * 24.0 * t))
    exc *= np.exp(-np.maximum(0.0, t - 0.012) / 0.068) * (1.0 - 0.35 * np.exp(-t / 0.008))
    f1 = 290.0 + 540.0 * (1.0 - np.exp(-t / 0.075)) + 75.0 * np.sin(2.0 * math.pi * 16.0 * t)
    f2 = 1080.0 + 1320.0 * (1.0 - np.exp(-t / 0.085))
    sq1 = biquad_resonator_sweep(exc, f1, q=5.2)
    sq2 = biquad_resonator_sweep(exc, f2, q=6.5)
    squelch = soft_saturate(sq1 * 0.85 + sq2 * 0.55, drive=1.4)
    add_event(out, 0.0, stereo_widen(squelch * 0.80, delay_ms=0.6, mix=0.20))

    # Layer 3: Upper-mid sticky syrup micro-bubbles peeling off the shoe
    bubble_times = np.linspace(0.006, 0.165, 13) + rng.uniform(-0.004, 0.004, 13)
    for bt in bubble_times:
        bt = float(max(0.0, bt))
        bdur = float(rng.uniform(0.011, 0.022))
        tb = time_axis(bdur)
        f0 = float(rng.uniform(1350.0, 3850.0))
        fb = f0 * (1.0 + 0.72 * (tb / bdur) ** 1.3)
        b_env = np.sin(math.pi * tb / bdur) * np.exp(-tb / (bdur * 0.55))
        bub = np.sin(freq_sweep_phase(fb)) * b_env * float(rng.uniform(0.16, 0.34))
        add_event(out, bt, to_stereo(bub, float(rng.uniform(-0.35, 0.35))))

    # Subtle glossy wetness sheen in presence pocket
    wet = butter_filter(rng.standard_normal(len(t)), (2200.0, 5600.0), "bandpass", order=2)
    wet *= np.exp(-t / 0.055) * 0.12
    add_event(out, 0.0, stereo_widen(wet, delay_ms=0.8, mix=0.25))

    return finalize_oneshot(out, target_peak_db=-5.15, fade_in_ms=1.2, fade_out_ms=22.0, hpf_hz=60.0)


def gen_caldo_heal() -> np.ndarray:
    """02. sfx_caldo_heal.ogg (~0.86s) — 'Estus Flask Brasileiro' gulp + crystalline heal."""
    rng = np.random.default_rng(1102)
    dur = 0.86
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Instant cold-cup liquid sip transient + organic double "glup-glup!"
    ts = time_axis(0.09)
    splash = butter_filter(rng.standard_normal(len(ts)), (1800.0, 5800.0), "bandpass", order=2)
    splash *= np.exp(-ts / 0.022) * 0.32
    add_event(out, 0.0, stereo_widen(splash, delay_ms=0.5, mix=0.2))

    for g_start, f_lo, f_hi, g_dur, g_amp in [
        (0.000, 235.0, 595.0, 0.115, 0.75),
        (0.095, 295.0, 710.0, 0.125, 0.62),
    ]:
        tg = time_axis(g_dur)
        # Vocal-tract glup: sweeping resonant liquid harmonic + formant body
        f_glup = f_lo + (f_hi - f_lo) * (1.0 - np.exp(-tg / (g_dur * 0.38)))
        g_env = np.sin(math.pi * (tg / g_dur) ** 0.7) * np.exp(-tg / (g_dur * 0.75))
        tone = (
            np.sin(freq_sweep_phase(f_glup))
            + 0.42 * np.sin(freq_sweep_phase(f_glup * 2.02))
            + 0.18 * np.sin(freq_sweep_phase(f_glup * 3.01))
        ) * g_env
        # Add resonant liquid noise through same formant
        liq_exc = pink_noise(len(tg), rng) * g_env * 0.65
        liq_f = biquad_resonator_sweep(liq_exc, f_glup * 1.65, q=6.0)
        glup = soft_saturate((tone * 0.65 + liq_f * 0.55) * g_amp, drive=1.2)
        add_event(out, g_start, to_stereo(glup, -0.05 if g_start == 0.0 else 0.05))

    # Layer 2: Dark Souls-inspired crystalline Estus shimmer in D Major / B Dorian
    # Chord tones: D5, F#5, A5, B5, D6, F#6, A6 with delicate stereo shimmer chorus
    shimmer_notes = [
        (0.035, 587.33, 0.22, 0.42, -0.25),   # D5
        (0.055, 739.99, 0.20, 0.44, 0.25),    # F#5
        (0.075, 880.00, 0.21, 0.46, -0.30),   # A5
        (0.100, 987.77, 0.17, 0.48, 0.30),    # B5 (Dorian warmth)
        (0.135, 1174.66, 0.24, 0.46, -0.20),  # D6
        (0.175, 1479.98, 0.22, 0.42, 0.22),   # F#6
        (0.225, 1760.00, 0.20, 0.38, -0.18),  # A6
        (0.285, 2349.32, 0.15, 0.34, 0.18),   # D7 crystalline crown
    ]
    crystal_ratios = [
        (1.0, 1.0, 1.0),
        (2.0, 0.36, 0.65),
        (2.756, 0.19, 0.42),
        (4.02, 0.10, 0.28),
    ]
    for onset, f0, amp, dec, pan in shimmer_notes:
        rem = dur - onset
        tn = time_axis(rem)
        # Soft crystalline bloom + gentle shimmer tremolo
        bloom = (1.0 - np.exp(-tn / 0.025)) * np.exp(-tn / dec)
        trem = 1.0 + 0.10 * np.sin(2.0 * math.pi * 5.8 * tn + onset * 12.0)
        sig_l = np.zeros_like(tn)
        sig_r = np.zeros_like(tn)
        for idx, (r, a, d_mul) in enumerate(crystal_ratios):
            f = f0 * r
            if f > SR * 0.45:
                continue
            env = (1.0 - np.exp(-tn / 0.020)) * np.exp(-tn / (dec * d_mul)) * trem
            det = 1.0022 if idx % 2 == 0 else 0.9978
            sig_l += a * env * np.sin(2.0 * math.pi * f * tn)
            sig_r += a * env * np.sin(2.0 * math.pi * f * det * tn + 0.4)
        clip = np.stack([sig_l, sig_r], axis=-1) * amp
        # Pan slightly
        w_l = math.cos((pan + 1.0) * math.pi / 4.0)
        w_r = math.sin((pan + 1.0) * math.pi / 4.0)
        clip[:, 0] *= w_l * 1.4
        clip[:, 1] *= w_r * 1.4
        add_event(out, onset, clip)

    # Layer 3: Airy golden sparkle dust (5.5–10.5 kHz) rising with the healing glow
    tsp = time_axis(0.68)
    air = butter_filter(rng.standard_normal(len(tsp)), (5200.0, 10200.0), "bandpass", order=3)
    air_env = (1.0 - np.exp(-tsp / 0.10)) * np.exp(-tsp / 0.24) * (0.75 + 0.25 * np.sin(2.0 * math.pi * 11.0 * tsp))
    add_event(out, 0.12, stereo_widen(air * air_env * 0.14, delay_ms=1.1, mix=0.35))

    # Layer 4: Warm grounding harmonic swell (B3 + D4 + A4)
    tw = time_axis(0.76)
    warm_env = (1.0 - np.exp(-tw / 0.09)) * np.exp(-tw / 0.28)
    warm = (
        0.45 * np.sin(2.0 * math.pi * 246.94 * tw)
        + 0.55 * np.sin(2.0 * math.pi * 293.66 * tw)
        + 0.35 * np.sin(2.0 * math.pi * 440.00 * tw)
    ) * warm_env * 0.16
    add_event(out, 0.06, to_stereo(warm, 0.0))

    return finalize_oneshot(out, target_peak_db=-2.6, fade_in_ms=1.2, fade_out_ms=65.0, hpf_hz=70.0)


def gen_caldo_turbo() -> np.ndarray:
    """03. sfx_caldo_turbo.ogg (~0.64s) — fast energized gulp + fizzy ascending turbo shimmer."""
    rng = np.random.default_rng(1103)
    dur = 0.64
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Fast snappy energized gulp at sample 0
    tg = time_axis(0.13)
    f_g = 290.0 + 560.0 * (1.0 - np.exp(-tg / 0.042))
    g_env = np.sin(math.pi * (tg / 0.13) ** 0.6) * np.exp(-tg / 0.085)
    gulp = (np.sin(freq_sweep_phase(f_g)) + 0.45 * np.sin(freq_sweep_phase(f_g * 2.0))) * g_env * 0.65
    add_event(out, 0.0, to_stereo(gulp, 0.0))

    # Crisp fizz ignition pop at t=0
    t_pop = time_axis(0.04)
    pop = butter_filter(rng.standard_normal(len(t_pop)), (2600.0, 7800.0), "bandpass", order=2)
    pop *= np.exp(-t_pop / 0.011) * 0.45
    add_event(out, 0.0, stereo_widen(pop, delay_ms=0.5, mix=0.25))

    # Layer 2: Fizzy ascending effervescent whoosh (4.2 - 11.5 kHz)
    tf = time_axis(0.58)
    fizz_raw = butter_filter(rng.standard_normal(len(tf)), (4200.0, 11200.0), "bandpass", order=3)
    # Granular sparkle modulation
    mod = 0.65 + 0.35 * np.sin(2.0 * math.pi * (18.0 + 28.0 * tf / 0.58) * tf)
    fizz_env = (1.0 - np.exp(-tf / 0.06)) * np.exp(-np.maximum(0.0, tf - 0.30) / 0.14)
    add_event(out, 0.03, stereo_widen(fizz_raw * fizz_env * mod * 0.28, delay_ms=0.9, mix=0.35))

    # Layer 3: Ascending 16-bit turbo arpeggio (B Dorian / D Major rush)
    arp_notes = [493.88, 587.33, 659.25, 739.99, 880.00, 987.77, 1174.66, 1479.98]
    for i, f0 in enumerate(arp_notes):
        onset = 0.045 + i * 0.048
        rem = max(0.06, dur - onset)
        tn = time_axis(rem)
        env = (1.0 - np.exp(-tn / 0.004)) * np.exp(-tn / (0.14 + i * 0.02))
        # FM bell-synth bright timbre
        fm = np.sin(2.0 * math.pi * f0 * tn + (1.4 * np.exp(-tn / 0.045)) * np.sin(2.0 * math.pi * f0 * 2.0 * tn))
        sub_oct = 0.25 * np.sin(2.0 * math.pi * f0 * 0.5 * tn)
        pan = -0.35 + 0.70 * (i / (len(arp_notes) - 1))
        add_event(out, onset, to_stereo((fm + sub_oct) * env * (0.22 + i * 0.02), pan))

    # Layer 4: Smooth harmonic turbo pitch-riser sweep
    tr = time_axis(0.52)
    f_rise = 440.0 * (2.0 ** (2.1 * (tr / 0.52) ** 1.25))
    r_env = (1.0 - np.exp(-tr / 0.09)) * np.exp(-np.maximum(0.0, tr - 0.34) / 0.09)
    riser = (
        np.sin(freq_sweep_phase(f_rise))
        + 0.35 * np.sin(freq_sweep_phase(f_rise * 1.5))
    ) * r_env * 0.24
    add_event(out, 0.06, stereo_widen(riser, delay_ms=0.8, mix=0.28))

    return finalize_oneshot(out, target_peak_db=-2.5, fade_in_ms=1.2, fade_out_ms=42.0, hpf_hz=70.0)


def gen_pickup_guarana() -> np.ndarray:
    """04. sfx_pickup_guarana.ogg (~0.25s) — cold aluminum can clink + micro-fizz."""
    rng = np.random.default_rng(1104)
    dur = 0.25
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Crisp pull-tab / aluminum clink transient right at sample 0
    t_clk = time_axis(0.015)
    click = butter_filter(rng.standard_normal(len(t_clk)), (3000.0, 9500.0), "bandpass", order=2)
    click = soft_saturate(click * np.exp(-t_clk / 0.0032) * 0.52, drive=1.5)
    add_event(out, 0.0, to_stereo(click, 0.0))

    # Aluminum soda can modal shell resonances ("clink!")
    can_modes = [
        (1.000, 0.65, 0.048),
        (1.582, 0.55, 0.042),
        (2.215, 0.45, 0.036),
        (3.045, 0.34, 0.028),
        (3.910, 0.22, 0.022),
    ]
    clink1 = modal_bell_strike(0.14, 1860.0, can_modes, brightness=1.2, detune_cents=4.0, rng=rng)
    add_event(out, 0.0, clink1 * 0.65)
    # Subtle second cold-can bounce tap 18ms later
    clink2 = modal_bell_strike(0.11, 2240.0, can_modes, brightness=1.0, detune_cents=3.0, rng=rng)
    add_event(out, 0.018, clink2 * 0.36)

    # Layer 2: Refreshing micro-fizz ("tsss!")
    tf = time_axis(0.22)
    fizz = butter_filter(rng.standard_normal(len(tf)), (4600.0, 12200.0), "bandpass", order=3)
    fizz_env = (1.0 - np.exp(-tf / 0.006)) * np.exp(-tf / 0.072)
    # Add tiny carbonation micro-pops
    pops = (rng.random(len(tf)) > 0.9965).astype(np.float64) * rng.uniform(0.4, 1.0, len(tf))
    pops = butter_filter(pops, (3800.0, 10000.0), "bandpass", order=2) * fizz_env * 2.5
    add_event(out, 0.022, stereo_widen((fizz * fizz_env * 0.52 + pops * 0.35), delay_ms=0.7, mix=0.30))

    # Layer 3: Subtle sparkling pickup harmonic glint (D6 + A6)
    tg = time_axis(0.18)
    glint_env = np.exp(-tg / 0.055)
    glint = (0.55 * np.sin(2.0 * math.pi * 1174.66 * tg) + 0.45 * np.sin(2.0 * math.pi * 1760.0 * tg)) * glint_env * 0.22
    add_event(out, 0.014, to_stereo(glint, 0.10))

    return finalize_oneshot(out, target_peak_db=-2.55, fade_in_ms=1.2, fade_out_ms=26.0, hpf_hz=120.0)


def gen_powerup_bandeja() -> np.ndarray:
    """05. sfx_powerup_bandeja.ogg (~0.48s) — stainless tray ring + hot-oil sizzle + 16-bit triad."""
    rng = np.random.default_rng(1105)
    dur = 0.48
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Bright stainless-steel serving tray ring at sample 0
    tray_modes = [
        (1.000, 0.60, 0.145),
        (1.628, 0.55, 0.120),
        (2.448, 0.48, 0.095),
        (3.356, 0.34, 0.075),
        (4.590, 0.24, 0.055),
        (5.810, 0.15, 0.042),
    ]
    tray = modal_bell_strike(0.32, 1180.0, tray_modes, brightness=1.3, detune_cents=5.5, rng=rng)
    add_event(out, 0.0, tray * 0.58)

    # Immediate metallic palm-slap impact transient
    t_imp = time_axis(0.025)
    imp = butter_filter(rng.standard_normal(len(t_imp)), (1800.0, 7500.0), "bandpass", order=2)
    imp *= np.exp(-t_imp / 0.005) * 0.55
    add_event(out, 0.0, to_stereo(imp, 0.0))

    # Layer 2: Appetizing hot-oil pastel sizzle ("tsssss~" + oil crackles)
    ts = time_axis(0.43)
    oil_bed = butter_filter(rng.standard_normal(len(ts)), (3600.0, 9800.0), "bandpass", order=3)
    oil_env = (1.0 - np.exp(-ts / 0.018)) * np.exp(-np.maximum(0.0, ts - 0.14) / 0.14)
    crackles = (rng.random(len(ts)) > 0.9945).astype(np.float64) * rng.uniform(0.35, 1.0, len(ts))
    crackles = butter_filter(crackles, (2800.0, 8800.0), "bandpass", order=2) * oil_env * 2.8
    add_event(out, 0.028, stereo_widen((oil_bed * oil_env * 0.30 + crackles * 0.28), delay_ms=0.9, mix=0.32))

    # Layer 3: Bright 16-bit celebratory D-major triad arpeggio (D5 -> F#5 -> A5 -> D6)
    triad = [
        (0.030, 587.33, 0.26, -0.25),
        (0.078, 739.99, 0.28, 0.00),
        (0.126, 880.00, 0.30, 0.25),
        (0.175, 1174.66, 0.38, 0.00),
    ]
    for onset, f0, amp, pan in triad:
        rem = dur - onset
        tn = time_axis(rem)
        env = (1.0 - np.exp(-tn / 0.004)) * np.exp(-tn / 0.15)
        # Retro-modern pulse-chime wave (fundamental + warm odd/even 16-bit partials)
        tone = (
            1.0 * np.sin(2.0 * math.pi * f0 * tn)
            + 0.42 * np.sin(2.0 * math.pi * f0 * 2.0 * tn)
            + 0.24 * np.sin(2.0 * math.pi * f0 * 3.0 * tn) * np.exp(-tn / 0.05)
            + 0.12 * np.sin(2.0 * math.pi * f0 * 4.0 * tn) * np.exp(-tn / 0.03)
        )
        add_event(out, onset, to_stereo(tone * env * amp, pan))

    return finalize_oneshot(out, target_peak_db=-2.6, fade_in_ms=1.2, fade_out_ms=36.0, hpf_hz=90.0)


def gen_meter_full() -> np.ndarray:
    """06. sfx_meter_full.ogg (~0.42s) — double order-ready counter bell + golden shimmer."""
    rng = np.random.default_rng(1106)
    dur = 0.42
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    bell_modes = [
        (1.000, 0.90, 0.20),
        (2.000, 0.44, 0.14),
        (2.756, 0.30, 0.10),
        (4.070, 0.18, 0.065),
        (5.404, 0.10, 0.042),
    ]
    # Double counter-bell "PLIM-PLIM!" (F#6 -> A6 ascending victorious ready cue)
    for onset, f0, amp, pan in [
        (0.000, 1479.98, 0.66, -0.14),
        (0.105, 1760.00, 0.78, 0.14),
    ]:
        rem = dur - onset
        bell = modal_bell_strike(rem, f0, bell_modes, brightness=1.15, detune_cents=3.0, rng=rng)
        # Striker ping
        t_ping = time_axis(0.010)
        ping = butter_filter(rng.standard_normal(len(t_ping)), (3600.0, 9500.0), "bandpass", order=2)
        ping *= np.exp(-t_ping / 0.002) * 0.40
        add_event(out, onset, bell * amp)
        add_event(out, onset, to_stereo(ping, pan))

    # Golden shimmer halo on second bell (D6 + F#6 + A6 + D7)
    tsh = time_axis(0.31)
    sh_env = (1.0 - np.exp(-tsh / 0.018)) * np.exp(-tsh / 0.125)
    trem = 1.0 + 0.12 * np.sin(2.0 * math.pi * 16.0 * tsh)
    sh_l = (
        0.38 * np.sin(2.0 * math.pi * 1174.66 * tsh)
        + 0.34 * np.sin(2.0 * math.pi * 1479.98 * tsh)
        + 0.30 * np.sin(2.0 * math.pi * 2349.32 * tsh)
    ) * sh_env * trem * 0.26
    sh_r = (
        0.38 * np.sin(2.0 * math.pi * 1177.2 * tsh + 0.5)
        + 0.34 * np.sin(2.0 * math.pi * 1483.1 * tsh + 0.3)
        + 0.30 * np.sin(2.0 * math.pi * 2354.5 * tsh + 0.7)
    ) * sh_env * trem * 0.26
    add_event(out, 0.105, np.stack([sh_l, sh_r], axis=-1))

    return finalize_oneshot(out, target_peak_db=-2.6, fade_in_ms=1.2, fade_out_ms=34.0, hpf_hz=110.0)


def _apply_orelhao_booth_fx(sig: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Treat orelhão phone-card audio so it sits organically in our 16-bit Brazilian game world."""
    st = to_stereo(sig).astype(np.float64, copy=True)

    # 1. Clean telephone-booth bandpass (240 Hz - 4.0 kHz) + warm analog tilt
    st = butter_filter(st, (240.0, 4000.0), "bandpass", order=2)
    st = biquad_peaking(st, freq_hz=760.0, gain_db=2.2, q=0.85)
    st = biquad_peaking(st, freq_hz=2350.0, gain_db=-3.2, q=1.15)

    # 2. Mild 22.05 kHz retro downsample-interpolation sheen + warm soft-clip
    #    (glues external sample into the warm 16-bit arcade texture without harsh bitcrush)
    pre_22k = butter_filter(st, 9500.0, "lowpass", order=3)
    down = pre_22k[::2]
    pk_d = float(np.max(np.abs(down))) + 1e-12
    down = soft_saturate(down / pk_d, drive=1.55) * pk_d
    # Subtle 12-bit-like DAC warmth blended gently (15% wet)
    q_step = pk_d / 384.0
    down_warm = 0.85 * down + 0.15 * (np.round(down / q_step) * q_step)
    # Linear interpolation back to 44.1 kHz
    idx_orig = np.arange(len(down_warm), dtype=np.float64) * 2.0
    idx_up = np.arange(len(st), dtype=np.float64)
    up_l = np.interp(idx_up, idx_orig, down_warm[:, 0])
    up_r = np.interp(idx_up, idx_orig, down_warm[:, 1])
    retro = np.stack([up_l, up_r], axis=-1)
    retro = butter_filter(retro, 4050.0, "lowpass", order=2)

    # 3. Light stereo street-booth short room ambience (~18% wet)
    #    Curved fiberglass orelhão dome early reflections (7-36ms) + warm short street tail
    ir_len = int(round(0.165 * SR))
    t_ir = np.arange(ir_len, dtype=np.float64) / SR
    ir = np.zeros((ir_len, 2), dtype=np.float64)
    # Asymmetric early dome reflections
    er_taps = [
        (0.0072, 0.42, 0.24),
        (0.0118, 0.22, 0.38),
        (0.0175, 0.31, 0.19),
        (0.0242, 0.18, 0.28),
        (0.0315, 0.21, 0.16),
        (0.0378, 0.13, 0.19),
    ]
    for td, gl, gr in er_taps:
        k = int(round(td * SR))
        if k < ir_len:
            ir[k, 0] += gl
            ir[k, 1] += gr
    # Warm diffused short street-corner decay tail
    diff_l = rng.standard_normal(ir_len) * np.exp(-t_ir / 0.042) * (t_ir >= 0.010)
    diff_r = rng.standard_normal(ir_len) * np.exp(-t_ir / 0.045) * (t_ir >= 0.012)
    diff = butter_filter(np.stack([diff_l, diff_r], axis=-1), (380.0, 3100.0), "bandpass", order=2)
    ir += diff * 0.18
    ir /= np.sqrt(np.sum(ir**2, axis=0, keepdims=True)) + 1e-12

    wet_l = signal.fftconvolve(retro[:, 0], ir[:, 0], mode="full")[: len(retro)]
    wet_r = signal.fftconvolve(retro[:, 1], ir[:, 1], mode="full")[: len(retro)]
    wet = np.stack([wet_l, wet_r], axis=-1)

    blended = 0.82 * retro + 0.18 * wet
    return blended


def _make_orelhao_framing(
    dur: float,
    chime_start_s: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    """Create (card_click, green_chime) stereo framing layers."""
    n = int(round(dur * SR))
    click_buf = np.zeros((n, 2), dtype=np.float64)
    chime_buf = np.zeros((n, 2), dtype=np.float64)

    # Start (0ms): Tactile orelhão magnetic phone-card insert & slot latch click
    t_cc = time_axis(0.026)
    plastic_thump = np.sin(freq_sweep_phase(480.0 * np.exp(-t_cc / 0.004) + 210.0)) * np.exp(-t_cc / 0.007) * 0.55
    slot_click = butter_filter(rng.standard_normal(len(t_cc)), (1350.0, 4200.0), "bandpass", order=2)
    slot_click *= np.exp(-t_cc / 0.0040) * 0.70
    latch_tick = np.sin(2.0 * math.pi * 1950.0 * t_cc) * np.exp(-t_cc / 0.0050) * 0.30
    add_event(click_buf, 0.0015, to_stereo(plastic_thump + slot_click + latch_tick, -0.05))

    # End: Delicate warm game-world green-light checkpoint chime (F#5 + A5 + soft D6 bell)
    # Matches B Dorian / D Major palette and bridges Telebrás F#6 directly into game harmony!
    chime_modes = [
        (1.000, 0.88, 0.19),
        (2.000, 0.34, 0.12),
        (2.756, 0.14, 0.075),
    ]
    rem1 = max(0.08, dur - chime_start_s)
    bell_fsharp = modal_bell_strike(rem1, 739.99, chime_modes, brightness=0.65, detune_cents=2.8, rng=rng)  # F#5
    bell_fsharp = butter_filter(bell_fsharp, 4600.0, "lowpass", order=2)
    add_event(chime_buf, chime_start_s, bell_fsharp * 0.44)

    t_a = chime_start_s + 0.042
    rem2 = max(0.08, dur - t_a)
    bell_a = modal_bell_strike(rem2, 880.00, chime_modes, brightness=0.70, detune_cents=3.2, rng=rng)  # A5
    bell_a = butter_filter(bell_a, 4800.0, "lowpass", order=2)
    add_event(chime_buf, t_a, bell_a * 0.40)

    # Gentle D6 harmonic shimmer tail so the green LED glow feels unmistakably arcade-warm
    t_d = chime_start_s + 0.078
    rem3 = max(0.06, dur - t_d)
    td = time_axis(rem3)
    d_env = (1.0 - np.exp(-td / 0.012)) * np.exp(-td / 0.11)
    d_glow = (0.75 * np.sin(2.0 * math.pi * 1174.66 * td) + 0.25 * np.sin(2.0 * math.pi * 1479.98 * td)) * d_env * 0.20
    add_event(chime_buf, t_d, stereo_widen(d_glow, delay_ms=0.9, mix=0.30))

    click_buf /= float(np.max(np.abs(click_buf))) + 1e-12
    chime_buf /= float(np.max(np.abs(chime_buf))) + 1e-12
    return click_buf, chime_buf


def _synth_orelhao_fallback() -> np.ndarray:
    """Fallback synthesized Brazilian Telebrás phone-card melody when MP3 is absent."""
    rng = np.random.default_rng(1107)
    # Tightened arcade-paced 8-note Telebrás melody (~1.84s total)
    notes = [
        (0.018, 0.16, 1093.8),  # C#6
        (0.188, 0.24, 1231.2),  # D#6
        (0.485, 0.16, 1468.8),  # F#6
        (0.655, 0.16, 1231.2),  # D#6
        (0.825, 0.24, 1375.0),  # F6
        (1.135, 0.16, 1643.8),  # G#6
        (1.305, 0.16, 1375.0),  # F6
        (1.475, 0.28, 1468.8),  # F#6 (tonic resolution)
    ]
    dur = 1.84
    melody = np.zeros((int(round(dur * SR)), 2), dtype=np.float64)

    for onset, ndur, freq in notes:
        tn = time_axis(ndur + 0.07)
        env = (1.0 - np.exp(-tn / 0.003)) * np.exp(-np.maximum(0.0, tn - ndur * 0.72) / 0.042)
        sig = (
            1.00 * np.sin(2.0 * math.pi * freq * tn)
            + 0.24 * np.sin(2.0 * math.pi * freq * 2.0 * tn)
            + 0.08 * np.sin(2.0 * math.pi * freq * 3.0 * tn)
        ) * env * 0.48
        add_event(melody, onset, stereo_widen(sig, delay_ms=0.6, mix=0.14))

    treated = _apply_orelhao_booth_fx(melody, rng)
    treated /= float(np.max(np.abs(treated))) + 1e-12
    click_buf, chime_buf = _make_orelhao_framing(dur, chime_start_s=1.48, rng=rng)
    out = treated * 0.48 + click_buf * 1.00 + chime_buf * 0.54
    return finalize_oneshot(out, target_peak_db=-3.0, fade_in_ms=1.2, fade_out_ms=85.0, hpf_hz=120.0)


def gen_checkpoint_orelhao(orelhao_src: Path | None = None) -> np.ndarray:
    """07. sfx_checkpoint_orelhao.ogg — 100% intact original Telebrás MP3 with 16-bit booth treatment."""
    rng = np.random.default_rng(1107)
    src = orelhao_src if orelhao_src is not None else DEFAULT_ORELHAO_SRC
    if not src.exists():
        print(f"  [ORELHAO] source=SYNTH_FALLBACK (file not found: {src})")
        return _synth_orelhao_fallback()

    data, src_sr = sf.read(str(src), dtype="float64")
    if data.ndim == 1:
        data = to_stereo(data, 0.0)
    elif data.shape[1] > 2:
        data = data[:, :2]

    # Resample cleanly to 44100 Hz using exact rational polyphase resampling
    if src_sr != SR:
        g = math.gcd(SR, int(src_sr))
        data = signal.resample_poly(data, SR // g, int(src_sr) // g, axis=0)

    # Preserve 100% of the original MP3 melody, notes, and internal pauses untouched!
    # Trim ONLY dead silence below -55 dBFS at the very start and very end.
    mono_abs = np.max(np.abs(data), axis=1)
    dead_thresh = db_to_lin(-55.0)
    active = np.flatnonzero(mono_abs >= dead_thresh)
    start_idx = int(active[0]) if len(active) > 0 else 0
    end_idx = int(active[-1]) + 1 if len(active) > 0 else len(data)
    melody = data[start_idx:end_idx].copy()
    dur = len(melody) / SR

    print(
        f"  [ORELHAO] source=MP3_UPLOADED path={src.name} "
        f"trim={start_idx / SR:.3f}s..{end_idx / SR:.3f}s intact_dur={dur:.3f}s"
    )

    # Normalize raw intact melody before FX for deterministic framing balance
    m_pk = float(np.max(np.abs(melody))) + 1e-12
    melody /= m_pk

    # Apply 16-bit game-world booth treatment:
    # - 240 Hz - 4.0 kHz warm telephone-booth bandpass + warm analog tilt
    # - mild 22.05 kHz retro downsample-interpolation sheen + warm soft saturation
    # - 18% wet stereo street/booth dome micro-ambience
    treated = _apply_orelhao_booth_fx(melody, rng)
    t_pk = float(np.max(np.abs(treated))) + 1e-12
    treated /= t_pk

    # Subtle stereo micro-widening if source is near-mono
    if float(np.max(np.abs(treated[:, 0] - treated[:, 1]))) < 0.04:
        treated = stereo_widen(treated.mean(axis=1), delay_ms=0.6, mix=0.16)

    # Place soft green-light chime (F#5/A5/D6, B Dorian / D Major) right as the
    # final note resolves (~ -22 dB tail of original melody, ~0.55s before end)
    tail_hits = np.flatnonzero(np.max(np.abs(melody), axis=1) >= db_to_lin(-18.0))
    if len(tail_hits) > 0:
        chime_start_s = min(max(0.45, float(tail_hits[-1]) / SR - 0.08), max(0.45, dur - 0.38))
    else:
        chime_start_s = max(0.45, dur - 0.45)

    click_buf, chime_buf = _make_orelhao_framing(dur, chime_start_s=chime_start_s, rng=rng)

    # Match exact buffer length of intact original MP3
    n = len(treated)
    click_buf = click_buf[:n]
    chime_buf = chime_buf[:n]

    # Balance: intact original Telebrás melody stays unmistakable and warm in the
    # game mix (~-16 dBFS RMS), framed by tactile 0ms card click + soft green-light bell.
    combined = treated * 0.58 + click_buf * 0.98 + chime_buf * 0.56
    combined = soft_saturate(combined, drive=1.10)

    return finalize_oneshot(combined, target_peak_db=-2.95, fade_in_ms=1.2, fade_out_ms=120.0, hpf_hz=120.0)


def gen_executivo_alert() -> np.ndarray:
    """08. sfx_executivo_alert.ogg (0.25s exact) — 16-bit tactical '!' alert sting."""
    rng = np.random.default_rng(1108)
    dur = 0.25
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Instant Metal-Gear / Spider-Sense exclamation interval stab (G#5 -> E6/E7)
    # Ultra-fast 16 ms upward snap into tense ringing high brass/FM exclamation
    f_main = np.where(t < 0.016, 830.61 + (1318.51 - 830.61) * (t / 0.016), 1318.51)
    # Tight tactical vibrato in tail
    f_vib = f_main * (1.0 + 0.012 * np.sin(2.0 * math.pi * 28.0 * t) * (t > 0.02))
    ph1 = freq_sweep_phase(f_vib)
    ph2 = freq_sweep_phase(f_vib * 2.0)
    ph_tritone = freq_sweep_phase(f_vib * 1.498)  # Crisp fifth/tension upper edge

    env_stab = np.exp(-np.maximum(0.0, t - 0.018) / 0.105)
    # FM brassy 16-bit bite
    fm_idx = 2.2 * np.exp(-t / 0.045) + 0.55
    brass = np.sin(ph1 + fm_idx * np.sin(ph2))
    hi_edge = np.sin(ph2) * 0.48 + np.sin(ph_tritone) * 0.32
    sting = soft_saturate((brass * 0.85 + hi_edge * 0.55) * env_stab, drive=1.6)
    add_event(out, 0.0, stereo_widen(sting * 0.72, delay_ms=0.5, mix=0.22))

    # Layer 2: Crisp percussive transient accent at sample 0 (2.5 - 6.2 kHz presence)
    t_sn = time_axis(0.022)
    snap = butter_filter(rng.standard_normal(len(t_sn)), (2400.0, 6500.0), "bandpass", order=2)
    snap *= np.exp(-t_sn / 0.004) * 0.65
    add_event(out, 0.0, to_stereo(snap, 0.0))

    # Layer 3: Compact low-mid punch so it hits on small laptop speakers
    f_kick = 240.0 * np.exp(-t / 0.015) + 125.0
    kick = np.sin(freq_sweep_phase(f_kick)) * np.exp(-t / 0.028) * 0.42
    add_event(out, 0.0, to_stereo(kick, 0.0))

    return finalize_oneshot(out, target_peak_db=-1.8, fade_in_ms=1.2, fade_out_ms=22.0, hpf_hz=75.0)


def gen_boss_charge() -> np.ndarray:
    """09. sfx_boss_charge.ogg (~0.52s) — heavy stomping step + bull-scrape before '! INVESTIDA !'."""
    rng = np.random.default_rng(1109)
    dur = 0.52
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Heavy boss stomp at sample 0 (sub drop + small-speaker 150-260Hz punch)
    t1 = time_axis(0.22)
    f_stomp = 128.0 * np.exp(-t1 / 0.032) + 52.0
    ph_s = freq_sweep_phase(f_stomp)
    stomp_sub = np.sin(ph_s) * np.exp(-t1 / 0.085)
    stomp_harm = soft_saturate(np.sin(ph_s * 2.0) * 0.65 + np.sin(ph_s * 3.0) * 0.35, drive=1.8) * np.exp(-t1 / 0.055)
    sole_slap = butter_filter(rng.standard_normal(len(t1)), (750.0, 3400.0), "bandpass", order=2) * np.exp(-t1 / 0.012) * 0.70
    add_event(out, 0.0, to_stereo((stomp_sub * 0.85 + stomp_harm * 0.55 + sole_slap * 0.60), -0.08))

    # Layer 2: Gritty leather-shoe bull-scrape on sidewalk (0.12s - 0.48s)
    t_scr = time_axis(0.36)
    scr_exc = pink_noise(len(t_scr), rng)
    # Gritty asphalt friction micro-grains
    grit = (rng.random(len(t_scr)) > 0.985).astype(np.float64) * rng.uniform(-1.0, 1.0, len(t_scr))
    scr_src = scr_exc * 0.75 + grit * 1.4
    f_scr = 950.0 + 1850.0 * np.sin(math.pi * (t_scr / 0.36) ** 0.85)
    scrape = biquad_resonator_sweep(scr_src, f_scr, q=3.2)
    scrape_hi = butter_filter(scr_src, (2200.0, 5600.0), "bandpass", order=2) * 0.32
    scr_env = (1.0 - np.exp(-t_scr / 0.025)) * np.sin(math.pi * (t_scr / 0.36)) ** 0.75
    add_event(out, 0.115, stereo_widen(soft_saturate((scrape * 0.75 + scrape_hi) * scr_env, drive=1.4) * 0.58, delay_ms=0.8, mix=0.25))

    # Layer 3: Second bracing step + low tense brass-growl buildup (0.33s - 0.52s)
    t2 = time_axis(0.19)
    f_stomp2 = 148.0 * np.exp(-t2 / 0.022) + 64.0
    stomp2 = soft_saturate(np.sin(freq_sweep_phase(f_stomp2)) + 0.55 * np.sin(freq_sweep_phase(f_stomp2 * 2.0)), drive=1.6)
    stomp2 *= np.exp(-t2 / 0.068) * 0.65
    add_event(out, 0.32, to_stereo(stomp2, 0.10))

    # Tense low-brass warning swell underneath
    t_sw = time_axis(0.46)
    f_sw = 146.83 * (1.0 + 0.14 * (t_sw / 0.46) ** 1.5)  # D3 rising slightly in tension
    ph_sw = freq_sweep_phase(f_sw)
    swell = (np.sin(ph_sw) + 0.55 * np.sin(ph_sw * 2.0) + 0.30 * np.sin(ph_sw * 3.0))
    swell = butter_filter(swell, 1200.0, "lowpass", order=2)
    sw_env = (t_sw / 0.46) ** 1.2 * np.exp(-np.maximum(0.0, t_sw - 0.36) / 0.05)
    add_event(out, 0.05, to_stereo(swell * sw_env * 0.32, 0.0))

    return finalize_oneshot(out, target_peak_db=-1.8, fade_in_ms=1.2, fade_out_ms=26.0, hpf_hz=38.0)


def gen_plate_throw() -> np.ndarray:
    """10. sfx_plate_throw.ogg (~0.16s) — spinning porcelain plate aerodynamic whoosh.

    Note: AudioManager pitches plate_throw UP by 1.05x-1.18x, so center frequencies
    are tuned ~1.1x lower so playback lands cleanly in the 2.2-5.2 kHz presence slot.
    """
    rng = np.random.default_rng(1110)
    dur = 0.16
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Aerodynamic disc-spin whoosh with 32 Hz rotational wobble
    exc = rng.standard_normal(len(t))
    f_whoosh = 880.0 + 1650.0 * np.sin(math.pi * (t / dur) ** 0.72)
    whoosh = biquad_resonator_sweep(exc, f_whoosh, q=2.6)
    spin_am = 0.72 + 0.28 * np.sin(2.0 * math.pi * 32.0 * t)
    env = (1.0 - np.exp(-t / 0.005)) * np.sin(math.pi * (t / dur) ** 0.68)
    add_event(out, 0.0, stereo_widen(whoosh * spin_am * env * 0.90, delay_ms=0.7, mix=0.28))

    # Layer 2: Porcelain edge air-whistle (clean spinning ceramic ring)
    f_whistle = 1320.0 + 520.0 * np.sin(math.pi * (t / dur) ** 0.75)
    whistle = np.sin(freq_sweep_phase(f_whistle)) * spin_am * env * 0.24
    add_event(out, 0.0, to_stereo(whistle, 0.0))

    # Layer 3: Crisp finger-flick release transient at sample 0
    t_fl = time_axis(0.018)
    flick = butter_filter(rng.standard_normal(len(t_fl)), (1800.0, 5200.0), "bandpass", order=2)
    flick *= np.exp(-t_fl / 0.0035) * 0.62
    add_event(out, 0.0, to_stereo(flick, -0.08))

    return finalize_oneshot(out, target_peak_db=-3.0, fade_in_ms=1.2, fade_out_ms=20.0, hpf_hz=140.0)


def gen_plate_break() -> np.ndarray:
    """11. sfx_plate_break.ogg (~0.36s) — rich multi-fragment porcelain shatter ('CRASH-tling!')."""
    rng = np.random.default_rng(1111)
    dur = 0.36
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Immediate ceramic fracture CRASH at sample 0
    t_cr = time_axis(0.085)
    crash_noise = butter_filter(rng.standard_normal(len(t_cr)), (1900.0, 11200.0), "bandpass", order=2)
    crash_noise = soft_saturate(crash_noise * np.exp(-t_cr / 0.019) * 0.65, drive=1.8)
    add_event(out, 0.0, stereo_widen(crash_noise, delay_ms=0.6, mix=0.30))

    # Grounding ceramic-on-concrete knock (0-40ms)
    tk = time_axis(0.045)
    knock = np.sin(freq_sweep_phase(270.0 * np.exp(-tk / 0.010) + 115.0)) * np.exp(-tk / 0.014) * 0.52
    add_event(out, 0.0, to_stereo(knock, 0.0))

    # Primary dense porcelain plate crack modes at t=0
    main_modes = [
        (1.000, 0.55, 0.052),
        (1.372, 0.62, 0.044),
        (1.895, 0.58, 0.038),
        (2.410, 0.50, 0.032),
        (3.115, 0.44, 0.028),
        (3.840, 0.36, 0.024),
    ]
    main_ring = modal_bell_strike(0.16, 1980.0, main_modes, brightness=1.4, detune_cents=12.0, rng=rng)
    add_event(out, 0.0, soft_saturate(main_ring * 0.62, drive=1.5))

    # Layer 2: 20 cascading porcelain shard bounces ("tling-clink-tink!") across stereo field
    # Exponentially spaced onset cluster so shards scatter & settle naturally
    shard_onsets = np.sort(0.012 + (rng.random(20) ** 1.45) * 0.275)
    for idx, onset in enumerate(shard_onsets):
        sdur = float(rng.uniform(0.036, 0.082))
        f_base = float(rng.uniform(2550.0, 6400.0))
        shard_modes = [
            (1.000, 0.72, sdur * 0.46),
            (float(rng.uniform(1.38, 1.72)), 0.56, sdur * 0.36),
            (float(rng.uniform(2.05, 2.55)), 0.40, sdur * 0.25),
        ]
        # Decay overall shard volume over time as smaller pieces settle
        attenuation = (1.0 - 0.55 * (onset / 0.30)) * float(rng.uniform(0.28, 0.55))
        shard = modal_bell_strike(sdur, f_base, shard_modes, brightness=1.0, detune_cents=8.0, rng=rng)
        # Micro transient tap per shard
        tap_n = min(len(shard), int(0.004 * SR))
        tap = butter_filter(rng.standard_normal(max(16, tap_n)), (3200.0, 9500.0), "bandpass", order=2)[:tap_n]
        tap *= np.exp(-np.arange(tap_n) / (0.0012 * SR)) * 0.42
        pan = float(rng.uniform(-0.65, 0.65))
        mono_shard = shard.mean(axis=1)
        mono_shard[:tap_n] += tap
        add_event(out, float(onset), to_stereo(mono_shard * attenuation, pan))

    out = soft_saturate(out * 1.05, drive=1.25)
    return finalize_oneshot(out, target_peak_db=-3.6, fade_in_ms=1.2, fade_out_ms=28.0, hpf_hz=95.0)


def gen_boss_shockwave() -> np.ndarray:
    """12. sfx_boss_shockwave.ogg (~0.58s) — seismic floor impact + cavernous hungry-stomach rumble.

    Note: AudioManager pitches boss_shockwave DOWN by 0.75x-0.85x, so fundamentals &
    small-speaker harmonics (175-315 Hz) land dead-on 60-72 Hz sub + 140-260 Hz in-game!
    """
    rng = np.random.default_rng(1112)
    dur = 0.58
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Seismic floor slam at sample 0
    f_seis = 148.0 * np.exp(-t / 0.042) + 64.0
    ph_seis = freq_sweep_phase(f_seis)
    seis_sub = np.sin(ph_seis) * np.exp(-t / 0.145)
    # MaxxBass upper-harmonic translation (140-260 Hz after 0.8x playback pitch!)
    seis_harm = (
        0.72 * np.sin(ph_seis * 2.0)
        + 0.46 * np.sin(ph_seis * 3.0)
        + 0.24 * np.sin(ph_seis * 4.0)
    ) * np.exp(-t / 0.105)
    seis = soft_saturate(seis_sub * 0.85 + seis_harm * 0.65, drive=1.75)
    add_event(out, 0.0, to_stereo(seis * 0.85, 0.0))

    # Concrete shock crack transient at sample 0
    t_ck = time_axis(0.055)
    crack = butter_filter(rng.standard_normal(len(t_ck)), (1100.0, 4800.0), "bandpass", order=2)
    crack *= np.exp(-t_ck / 0.014) * 0.68
    add_event(out, 0.0, stereo_widen(crack, delay_ms=0.7, mix=0.25))

    # Layer 2: Cavernous modulated hungry-stomach rumble ("GRRROOOAAW~")
    tr = time_axis(0.54)
    # Expressive hungry-stomach pitch contour
    f_growl = 96.0 - 22.0 * np.sin(math.pi * tr / 0.54) + 18.0 * np.sin(2.0 * math.pi * 4.2 * tr)
    # Sawtooth-like rich glottal pulse source (bandwidth-limited via additive harmonics)
    ph_g = freq_sweep_phase(f_growl)
    glottal = np.zeros_like(tr)
    for k in range(1, 8):
        glottal += (1.0 / (k ** 0.78)) * np.sin(ph_g * k)
    glottal = soft_saturate(glottal * 0.55, drive=1.5)
    # Add subtle gastric air turbulence
    glottal += pink_noise(len(tr), rng) * 0.22

    # Sweeping cavernous stomach formants (F1 & F2)
    f1_env = 250.0 + 185.0 * np.sin(math.pi * (tr / 0.54) ** 0.85) + 45.0 * np.sin(2.0 * math.pi * 9.5 * tr)
    f2_env = 620.0 + 340.0 * np.cos(math.pi * tr / 0.54)
    g_f1 = biquad_resonator_sweep(glottal, f1_env, q=3.8)
    g_f2 = biquad_resonator_sweep(glottal, f2_env, q=4.5)
    g_env = (1.0 - np.exp(-tr / 0.035)) * np.exp(-np.maximum(0.0, tr - 0.30) / 0.13)
    # Gastric modulation tremor (14 Hz rumble)
    g_mod = 0.76 + 0.24 * np.sin(2.0 * math.pi * 14.0 * tr)
    rumble = soft_saturate((g_f1 * 0.80 + g_f2 * 0.45) * g_env * g_mod, drive=1.35)
    add_event(out, 0.035, stereo_widen(rumble * 0.72, delay_ms=1.1, mix=0.25))

    # Layer 3: 4 subtle cavernous stomach bubble glugs
    for bt, f0 in [(0.11, 210.0), (0.21, 185.0), (0.31, 245.0), (0.40, 175.0)]:
        tb = time_axis(0.055)
        fb = f0 * (1.0 + 0.55 * (tb / 0.055))
        bub = np.sin(freq_sweep_phase(fb)) * np.sin(math.pi * tb / 0.055) * 0.22
        add_event(out, bt, to_stereo(bub, float(rng.uniform(-0.25, 0.25))))

    return finalize_oneshot(out, target_peak_db=-1.95, fade_in_ms=1.2, fade_out_ms=42.0, hpf_hz=35.0)


def gen_ui_hover() -> np.ndarray:
    """13. sfx_ui_hover.ogg (0.045s) — warm wooden/counter tick, 0ms latency, gentle."""
    rng = np.random.default_rng(1113)
    dur = 0.045
    t = time_axis(dur)

    # Warm wooden counter-block resonance (gentle, non-harsh)
    wood = (
        0.72 * np.sin(2.0 * math.pi * 640.0 * t) * np.exp(-t / 0.011)
        + 0.34 * np.sin(2.0 * math.pi * 1490.0 * t) * np.exp(-t / 0.0065)
        + 0.14 * np.sin(2.0 * math.pi * 2380.0 * t) * np.exp(-t / 0.0038)
    )
    # Soft fingertip wood-tap transient
    tap = butter_filter(rng.standard_normal(len(t)), (1400.0, 3600.0), "bandpass", order=2)
    tap *= np.exp(-t / 0.0028) * 0.24
    sig = wood + tap
    return finalize_oneshot(to_stereo(sig, 0.0), target_peak_db=-5.2, fade_in_ms=1.2, fade_out_ms=8.0, hpf_hz=110.0)


def gen_ui_click() -> np.ndarray:
    """14. sfx_ui_click.ogg (0.090s) — crisp counter order-stamp click."""
    rng = np.random.default_rng(1114)
    dur = 0.090
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Primary crisp wooden/bakelite stamp press at sample 0
    f_body = 340.0 * np.exp(-t / 0.010) + 210.0
    body = np.sin(freq_sweep_phase(f_body)) * np.exp(-t / 0.016) * 0.55
    wood_click = (
        0.65 * np.sin(2.0 * math.pi * 920.0 * t) * np.exp(-t / 0.014)
        + 0.42 * np.sin(2.0 * math.pi * 2320.0 * t) * np.exp(-t / 0.008)
    )
    snap = butter_filter(rng.standard_normal(len(t)), (1800.0, 5200.0), "bandpass", order=2)
    snap *= np.exp(-t / 0.0035) * 0.48
    add_event(out, 0.0, to_stereo(body + wood_click + snap, 0.0))

    # Layer 2: Subtle mechanical stamp return-latch tick 20ms later
    t2 = time_axis(0.045)
    latch = (
        0.50 * np.sin(2.0 * math.pi * 1580.0 * t2) * np.exp(-t2 / 0.010)
        + 0.28 * np.sin(2.0 * math.pi * 3120.0 * t2) * np.exp(-t2 / 0.006)
    ) * 0.40
    add_event(out, 0.020, to_stereo(latch, 0.06))

    return finalize_oneshot(out, target_peak_db=-5.0, fade_in_ms=1.2, fade_out_ms=14.0, hpf_hz=100.0)


def gen_ui_start_bell() -> np.ndarray:
    """15. sfx_ui_start_bell.ogg (~0.62s) — classic lanchonete counter bell ('PLIM-PLIM!') + pastel sizzle."""
    rng = np.random.default_rng(1115)
    dur = 0.62
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Classic chrome/brass lanchonete counter bell ("PLIM-PLIM!")
    # Authentic desk-bell modal partials tuned to D Major world (F#6 = 1480 Hz)
    desk_bell_modes = [
        (1.000, 0.95, 0.28),
        (2.000, 0.46, 0.18),
        (2.756, 0.34, 0.13),
        (3.840, 0.20, 0.085),
        (5.120, 0.12, 0.055),
    ]
    for onset, f0, amp, pan in [
        (0.000, 1479.98, 0.72, -0.10),  # PLIM!
        (0.145, 1479.98 * 1.003, 0.78, 0.10),  # PLIM! (tiny organic strike variation)
    ]:
        rem = dur - onset
        bell = modal_bell_strike(rem, f0, desk_bell_modes, brightness=1.2, detune_cents=3.5, rng=rng)
        # Crisp metal striker click
        t_str = time_axis(0.010)
        striker = butter_filter(rng.standard_normal(len(t_str)), (3400.0, 9600.0), "bandpass", order=2)
        striker *= np.exp(-t_str / 0.0022) * 0.45
        add_event(out, onset, bell * amp)
        add_event(out, onset, to_stereo(striker, pan))

    # Layer 2: Soft appetizing hot-oil pastel sizzle ("tsssss~")
    ts = time_axis(0.56)
    sizzle = butter_filter(rng.standard_normal(len(ts)), (3400.0, 9200.0), "bandpass", order=3)
    siz_env = (1.0 - np.exp(-ts / 0.045)) * np.exp(-np.maximum(0.0, ts - 0.24) / 0.16)
    pops = (rng.random(len(ts)) > 0.9958).astype(np.float64) * rng.uniform(0.3, 0.95, len(ts))
    pops = butter_filter(pops, (2800.0, 8200.0), "bandpass", order=2) * siz_env * 2.4
    add_event(out, 0.055, stereo_widen((sizzle * siz_env * 0.22 + pops * 0.22), delay_ms=1.0, mix=0.35))

    return finalize_oneshot(out, target_peak_db=-2.5, fade_in_ms=1.2, fade_out_ms=55.0, hpf_hz=120.0)


def gen_ui_pause() -> np.ndarray:
    """16. sfx_ui_pause.ogg (0.18s) — muted counter bell + paper ticket brush for Pause toggle."""
    rng = np.random.default_rng(1116)
    dur = 0.18
    t = time_axis(dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Palm-damped warm counter bell (A5 = 880 Hz, fast damping)
    muted_modes = [
        (1.000, 0.85, 0.058),
        (2.000, 0.34, 0.036),
        (2.756, 0.18, 0.022),
    ]
    bell = modal_bell_strike(dur, 880.0, muted_modes, brightness=0.5, detune_cents=2.5, rng=rng)
    bell = butter_filter(bell, 3200.0, "lowpass", order=2)
    add_event(out, 0.0, bell * 0.72)

    # Layer 2: Soft comanda/paper-ticket slide & tap
    t_pap = time_axis(0.075)
    pap = butter_filter(rng.standard_normal(len(t_pap)), (1300.0, 4200.0), "bandpass", order=2)
    pap_env = (1.0 - np.exp(-t_pap / 0.004)) * np.exp(-t_pap / 0.022)
    add_event(out, 0.0, stereo_widen(pap * pap_env * 0.38, delay_ms=0.6, mix=0.22))

    return finalize_oneshot(out, target_peak_db=-2.75, fade_in_ms=1.2, fade_out_ms=26.0, hpf_hz=100.0)


def gen_amb_moenda_vitoria() -> np.ndarray:
    """17. amb_moenda_vitoria.ogg (8.00s, SEAMLESS CIRCULAR LOOP) — pastelaria moenda + cane juice & ice."""
    rng = np.random.default_rng(1117)
    loop_dur = 8.00
    xfade_dur = 1.60
    total_dur = loop_dur + xfade_dur
    t = time_axis(total_dur)
    out = np.zeros((len(t), 2), dtype=np.float64)

    # Layer 1: Smooth electric sugar-cane mill (moenda) — integer cycles over 8.00s!
    # 60 Hz Brazilian mains electric hum (soft, warm, non-fatiguing)
    hum = (
        0.55 * np.sin(2.0 * math.pi * 60.0 * t)
        + 0.32 * np.sin(2.0 * math.pi * 120.0 * t + 0.4)
        + 0.14 * np.sin(2.0 * math.pi * 180.0 * t + 1.1)
    )
    # Rhythmic steel-roller rotation at 2.0 Hz (16 exact cycles in 8.0s)
    roller_lfo = 0.76 + 0.24 * np.sin(2.0 * math.pi * 2.0 * t)
    gear_whir = (
        0.38 * np.sin(2.0 * math.pi * 144.0 * t + 0.3 * np.sin(2.0 * math.pi * 2.0 * t))
        + 0.24 * np.sin(2.0 * math.pi * 216.0 * t)
        + 0.12 * np.sin(2.0 * math.pi * 324.0 * t)
    ) * roller_lfo
    moenda_mech = butter_filter((hum * 0.48 + gear_whir * 0.52), 780.0, "lowpass", order=2)
    add_event(out, 0.0, to_stereo(moenda_mech * 0.42, -0.22))

    # Gentle cane-stalk fiber pressing whisper synchronized to roller rotation
    cane_noise = pink_noise(len(t), rng)
    cane_filt = butter_filter(cane_noise, (420.0, 2400.0), "bandpass", order=2)
    cane_rhythm = 0.55 + 0.45 * (0.5 * (1.0 + np.sin(2.0 * math.pi * 2.0 * t - 0.6))) ** 1.5
    add_event(out, 0.0, stereo_widen(cane_filt * cane_rhythm * 0.16, delay_ms=1.3, mix=0.28))

    # Layer 2: Fresh cold cane juice pouring smoothly into stainless pitcher (right-of-center)
    pour_raw = pink_noise(len(t), rng)
    pour_mid = butter_filter(pour_raw, (550.0, 3200.0), "bandpass", order=2)
    pour_air = butter_filter(rng.standard_normal(len(t)), (2600.0, 5600.0), "bandpass", order=2)
    # Slow natural breathing modulation (0.5 Hz & 0.75 Hz = exact integer cycles in 8.0s)
    pour_mod = (
        0.74
        + 0.16 * np.sin(2.0 * math.pi * 0.50 * t + 0.5)
        + 0.10 * np.sin(2.0 * math.pi * 0.75 * t + 1.8)
    )
    pour_sig = (pour_mid * 0.26 + pour_air * 0.08) * pour_mod
    add_event(out, 0.0, to_stereo(pour_sig, 0.26))

    # Gentle foam/liquid bubbles inside pitcher across full 9.6s
    n_bubbles = 64
    b_times = np.sort(rng.uniform(0.08, total_dur - 0.12, n_bubbles))
    for bt in b_times:
        bd = float(rng.uniform(0.018, 0.042))
        tb = time_axis(bd)
        f0 = float(rng.uniform(620.0, 1950.0))
        fb = f0 * (1.0 + 0.58 * (tb / bd))
        bub = np.sin(freq_sweep_phase(fb)) * np.sin(math.pi * tb / bd) * float(rng.uniform(0.035, 0.085))
        add_event(out, float(bt), to_stereo(bub, float(rng.uniform(0.05, 0.45))))

    # Layer 3: Soft cold ice cubes clinking gently in glass/pitcher (~7 delicate clinks)
    ice_times = [0.65, 1.95, 3.10, 4.45, 5.70, 6.85, 8.65]
    ice_modes = [
        (1.000, 0.65, 0.045),
        (1.540, 0.45, 0.032),
        (2.310, 0.28, 0.022),
    ]
    for it in ice_times:
        f_ice = float(rng.uniform(1950.0, 2950.0))
        clink = modal_bell_strike(0.11, f_ice, ice_modes, brightness=0.6, detune_cents=5.0, rng=rng)
        clink = butter_filter(clink, 5200.0, "lowpass", order=2)
        pan = float(rng.uniform(0.10, 0.48))
        add_event(out, it, to_stereo(clink.mean(axis=1) * 0.11, pan))

    # Apply seamless circular equal-power crossfade over 1.60s -> exact 8.00s loop!
    looped = circular_crossfade_loop(out, loop_duration_s=loop_dur, crossfade_s=xfade_dur)

    # Warm master ambience filtering (< 6.5 kHz warmth, zero sub-45 Hz mud)
    # Use periodic padding before filtering so loop seam stays mathematically seamless!
    pad = int(round(0.25 * SR))
    padded = np.concatenate([looped[-pad:], looped, looped[:pad]], axis=0)
    padded = butter_filter(padded, 48.0, "highpass", order=2, zero_phase=True)
    padded = butter_filter(padded, 5800.0, "lowpass", order=4, zero_phase=True)
    looped = padded[pad : pad + len(looped)].copy()
    looped -= np.mean(looped, axis=0, keepdims=True)

    # Target RMS around -21.0 dBFS (spec: -22 to -20 dBFS), soft & non-fatiguing
    rms = float(np.sqrt(np.mean(looped**2)))
    if rms > 1e-12:
        looped *= db_to_lin(-21.0) / rms

    # Safety peak ceiling at -6.0 dBFS
    peak = float(np.max(np.abs(looped)))
    if peak > db_to_lin(-6.0):
        looped *= db_to_lin(-6.0) / peak

    # Rotate circular buffer to the cleanest stereo zero-crossing so the Vorbis
    # MDCT file boundary has minimal amplitude & slope discontinuity
    prev_samp = np.roll(looped, 1, axis=0)
    seam_cost = (
        np.max(np.abs(looped), axis=1)
        + np.max(np.abs(prev_samp), axis=1)
        + 2.0 * np.max(np.abs(looped - prev_samp), axis=1)
    )
    best_idx = int(np.argmin(seam_cost))
    looped = np.roll(looped, -best_idx, axis=0)

    return np.clip(looped, -0.95, 0.95)


# ---------------------------------------------------------------------------
# Registry & CLI
# ---------------------------------------------------------------------------

def build_registry(orelhao_src: Path) -> list[tuple[str, str, list[str], Callable[[], np.ndarray]]]:
    """Return ordered list of (canonical_key, filename, aliases, generator_fn)."""
    return [
        ("poca_step", "sfx_poca_melada_step.ogg", ["poca_melada_step", "sfx_poca_melada_step"], gen_poca_melada_step),
        ("caldo_heal", "sfx_caldo_heal.ogg", ["sfx_caldo_heal"], gen_caldo_heal),
        ("caldo_turbo", "sfx_caldo_turbo.ogg", ["sfx_caldo_turbo"], gen_caldo_turbo),
        ("pickup_guarana", "sfx_pickup_guarana.ogg", ["sfx_pickup_guarana"], gen_pickup_guarana),
        ("powerup_bandeja", "sfx_powerup_bandeja.ogg", ["sfx_powerup_bandeja"], gen_powerup_bandeja),
        ("meter_full", "sfx_meter_full.ogg", ["sfx_meter_full"], gen_meter_full),
        (
            "checkpoint_orelhao",
            "sfx_checkpoint_orelhao.ogg",
            ["orelhao", "sfx_checkpoint_orelhao"],
            lambda: gen_checkpoint_orelhao(orelhao_src),
        ),
        ("executivo_alert", "sfx_executivo_alert.ogg", ["sfx_executivo_alert"], gen_executivo_alert),
        ("boss_charge", "sfx_boss_charge.ogg", ["sfx_boss_charge"], gen_boss_charge),
        ("plate_throw", "sfx_plate_throw.ogg", ["sfx_plate_throw"], gen_plate_throw),
        ("plate_break", "sfx_plate_break.ogg", ["sfx_plate_break"], gen_plate_break),
        ("boss_shockwave", "sfx_boss_shockwave.ogg", ["sfx_boss_shockwave"], gen_boss_shockwave),
        ("ui_hover", "sfx_ui_hover.ogg", ["sfx_ui_hover"], gen_ui_hover),
        ("ui_click", "sfx_ui_click.ogg", ["sfx_ui_click"], gen_ui_click),
        ("ui_start_bell", "sfx_ui_start_bell.ogg", ["sfx_ui_start_bell"], gen_ui_start_bell),
        ("ui_pause", "sfx_ui_pause.ogg", ["sfx_ui_pause"], gen_ui_pause),
        ("amb_moenda", "amb_moenda_vitoria.ogg", ["amb_moenda_vitoria"], gen_amb_moenda_vitoria),
    ]


def measure_onset_ms(audio: np.ndarray, thresh_db: float = -35.0) -> float:
    mono = np.max(np.abs(audio), axis=1) if audio.ndim == 2 else np.abs(audio)
    pk = float(np.max(mono))
    if pk <= 1e-12:
        return 999.0
    hits = np.flatnonzero(mono >= pk * db_to_lin(thresh_db))
    return (float(hits[0]) / SR * 1000.0) if len(hits) > 0 else 999.0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build the 17 World/Items/Threats/UI/Ambience Ogg Vorbis SFX assets."
    )
    parser.add_argument(
        "--only",
        default="all",
        help="Generate 'all' or specific event key(s)/filename(s), comma-separated.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help=f"Output directory (default: {DEFAULT_OUT_DIR})",
    )
    parser.add_argument(
        "--orelhao-src",
        type=Path,
        default=DEFAULT_ORELHAO_SRC,
        help="Path to the Telebrás Orelhão source MP3/WAV (falls back to synth if absent).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all supported world SFX keys and exit.",
    )
    args = parser.parse_args()

    registry = build_registry(args.orelhao_src)
    if args.list:
        for key, filename, _, _ in registry:
            print(f"{key:20s} -> {filename}")
        return 0

    lookup: dict[str, tuple[str, str, Callable[[], np.ndarray]]] = {}
    for key, filename, aliases, fn in registry:
        entry = (key, filename, fn)
        for token in [key, filename, filename.removesuffix(".ogg"), *aliases]:
            lookup[token.lower()] = entry

    requested = [tok.strip().lower() for tok in args.only.split(",") if tok.strip()]
    if not requested or "all" in requested or "world" in requested:
        targets = [(key, filename, fn) for key, filename, _, fn in registry]
    else:
        targets = []
        seen: set[str] = set()
        for tok in requested:
            if tok not in lookup:
                valid = ", ".join(k for k, _, _, _ in registry)
                parser.error(f"Unknown event '{tok}'. Valid keys: {valid}")
            entry = lookup[tok]
            if entry[0] not in seen:
                seen.add(entry[0])
                targets.append(entry)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Building {len(targets)} world/UI/ambience SFX asset(s) -> {args.out_dir}\n")
    print(f"{'File':28s} {'Dur(s)':>7s} {'Size(KB)':>9s} {'Peak(dB)':>9s} {'RMS(dB)':>8s} {'Onset(ms)':>10s}")
    print("-" * 77)

    for key, filename, fn in targets:
        audio = fn()
        if not np.all(np.isfinite(audio)):
            raise RuntimeError(f"Non-finite samples detected in {filename}")

        out_path = args.out_dir / filename
        sf.write(str(out_path), audio.astype(np.float32), SR, format="OGG", subtype="VORBIS")

        # Read back encoded OGG to verify real on-disk metrics
        rb, rb_sr = sf.read(str(out_path), dtype="float64")
        assert rb_sr == SR, f"Sample rate mismatch for {filename}: {rb_sr}"
        dur_s = len(rb) / rb_sr
        size_kb = out_path.stat().st_size / 1024.0
        peak_db = lin_to_db(float(np.max(np.abs(rb))))
        rms_db = lin_to_db(float(np.sqrt(np.mean(rb**2))))
        onset_ms = measure_onset_ms(rb)
        extra = ""
        if key == "amb_moenda":
            seam_diff = float(np.max(np.abs(rb[-1] - rb[0])))
            extra = f"  [loop seam Δ={seam_diff:.5f}]"
        print(
            f"{filename:28s} {dur_s:7.3f} {size_kb:9.1f} {peak_db:9.2f} {rms_db:8.2f} {onset_ms:9.2f}ms{extra}"
        )

    print("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
