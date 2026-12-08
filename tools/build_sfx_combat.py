"""
Gerador DSP de SFX de Combate, Locomocao & Estados Criticos — Issue #11
=======================================================================
Corrida do Caldo de Cana (Godot 4.7.2)

Gera os 13 arquivos .ogg (44100 Hz, Ogg Vorbis estereo) de combate,
movimentacao e sobrevivencia em corrida-caldo-de-cana/assets/audio/:

  1. sfx_jump.ogg               (~0.14s)  -4.5 dBFS
  2. sfx_land_soft.ogg          (~0.09s)  -4.5 dBFS
  3. sfx_player_damage.ogg      (~0.26s)  -1.5 dBFS
  4. sfx_critical_alert.ogg     (~0.34s)  -1.5 dBFS
  5. sfx_heartbeat_low_hp.ogg   (~0.96s)  -3.0 dBFS  (SEAMLESS LOOP)
  6. sfx_player_defeat.ogg      (~0.78s)  -3.0 dBFS
  7. sfx_throw_pastel.ogg       (~0.12s)  -4.5 dBFS
  8. sfx_throw_pastel_forte.ogg (~0.11s)  -5.0 dBFS
  9. sfx_pastel_hit.ogg         (~0.11s)  -4.5 dBFS
 10. sfx_faminto_saciado.ogg    (~0.40s)  -3.0 dBFS
 11. sfx_throw_guarana.ogg      (~0.28s)  -3.0 dBFS
 12. sfx_guarana_explode.ogg    (~0.72s)  -1.5 dBFS
 13. sfx_tiozao_throw.ogg       (~0.19s)  -3.0 dBFS

Regras de engenharia de audio aplicadas:
- Zero-latency onset: 0 amostras mortas no inicio, micro fade-in de 1.2 ms
  (sem clique DC) e fade-out limpo no final.
- Spectral slotting: recorte suave de lama em 250-500 Hz (espaco da BGM),
  bolso de presenca tatica em 2.4-6.2 kHz, traducao de graves (130-260 Hz)
  para speakers pequenos / WebGL.
- Normalizacao hierarquica por categoria + verificacao pos-encode Ogg Vorbis.

Uso:
    python tools/build_sfx_combat.py
    python tools/build_sfx_combat.py --only all
    python tools/build_sfx_combat.py --only guarana_explode
    python tools/build_sfx_combat.py --list
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from typing import Callable, Dict, List, Tuple

import numpy as np
import scipy.signal as sig
import soundfile as sf

SR = 44100
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TOOLS_DIR)
OUT_DIR = os.path.join(REPO_ROOT, "corrida-caldo-de-cana", "assets", "audio")


# =============================================================================
# Primitivas DSP de Engenharia de Audio
# =============================================================================

def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def lin_to_db(val: float) -> float:
    return 20.0 * math.log10(max(abs(val), 1e-9))


def ensure_stereo(x: np.ndarray) -> np.ndarray:
    if x.ndim == 1:
        return np.column_stack([x, x]).astype(np.float64)
    return x.astype(np.float64)


def pan_mono(x: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Equal-power pan: -1.0 (L) a +1.0 (R)."""
    angle = (np.clip(pan, -1.0, 1.0) + 1.0) * (math.pi * 0.25)
    return np.column_stack([x * math.cos(angle), x * math.sin(angle)])


def butter_filter(
    x: np.ndarray,
    cutoff: float | Tuple[float, float],
    btype: str,
    order: int = 2,
) -> np.ndarray:
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        lo = max(10.0, min(cutoff[0], nyq - 200.0))
        hi = max(lo + 20.0, min(cutoff[1], nyq - 100.0))
        wn: float | Tuple[float, float] = (lo / nyq, hi / nyq)
    else:
        wn = max(10.0, min(cutoff, nyq - 100.0)) / nyq
    sos = sig.butter(order, wn, btype=btype, output="sos")
    return sig.sosfilt(sos, x, axis=0)


def peaking_eq(x: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    """Filtro biquad peaking EQ (RBJ Audio EQ Cookbook)."""
    if abs(gain_db) < 1e-4:
        return x
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * max(20.0, min(freq, 0.45 * SR)) / SR
    alpha = math.sin(w0) / (2.0 * max(q, 0.1))
    cos_w0 = math.cos(w0)

    b0 = 1.0 + alpha * a
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * a
    a0 = 1.0 + alpha / a
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / a

    b = np.array([b0, b1, b2], dtype=np.float64) / a0
    a_coef = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return sig.lfilter(b, a_coef, x, axis=0)


def high_shelf(x: np.ndarray, freq: float, gain_db: float, slope: float = 0.7) -> np.ndarray:
    """Filtro biquad high-shelf (RBJ)."""
    if abs(gain_db) < 1e-4:
        return x
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * max(200.0, min(freq, 0.45 * SR)) / SR
    cos_w0 = math.cos(w0)
    sin_w0 = math.sin(w0)
    alpha = sin_w0 / 2.0 * math.sqrt((a + 1.0 / a) * (1.0 / slope - 1.0) + 2.0)
    sq = 2.0 * math.sqrt(a) * alpha

    b0 = a * ((a + 1.0) + (a - 1.0) * cos_w0 + sq)
    b1 = -2.0 * a * ((a - 1.0) + (a + 1.0) * cos_w0)
    b2 = a * ((a + 1.0) + (a - 1.0) * cos_w0 - sq)
    a0 = (a + 1.0) - (a - 1.0) * cos_w0 + sq
    a1 = 2.0 * ((a - 1.0) - (a + 1.0) * cos_w0)
    a2 = (a + 1.0) - (a - 1.0) * cos_w0 - sq

    b = np.array([b0, b1, b2], dtype=np.float64) / a0
    a_coef = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return sig.lfilter(b, a_coef, x, axis=0)


def time_varying_bandpass(
    noise: np.ndarray,
    freq_curve: np.ndarray,
    q: float = 2.5,
) -> np.ndarray:
    """Filtro bandpass variante no tempo via SVF (Chamberlin estavel) em blocos suaves."""
    n = len(noise)
    out = np.zeros(n, dtype=np.float64)
    # Oversampling 2x leve para estabilidade do SVF ate 10 kHz
    lp = 0.0
    bp = 0.0
    damp = 1.0 / max(q, 0.5)
    # Processa em pequenos blocos ou amostra-a-amostra (n <= 32000, rapido com chunks)
    # Para manter velocidade < 50ms em Python puro, usamos filtro de banco de bandas
    # com crossfade suave (12 bandas logaritmicas) — zero zipper noise e 100x mais rapido!
    f_min = max(80.0, float(np.min(freq_curve)) * 0.85)
    f_max = min(14000.0, float(np.max(freq_curve)) * 1.15)
    if f_max <= f_min * 1.05:
        return butter_filter(noise, (f_min * 0.75, f_min * 1.35), "bandpass", order=2)

    n_bands = 10
    centers = np.geomspace(f_min, f_max, n_bands)
    log_centers = np.log(centers)
    log_curve = np.log(np.clip(freq_curve, f_min, f_max))

    bw_ratio = 2.0 ** (0.5 / max(q, 0.6))
    bands = np.empty((n_bands, n), dtype=np.float64)
    for i, fc in enumerate(centers):
        lo = max(35.0, fc / bw_ratio)
        hi = min(0.46 * SR, fc * bw_ratio)
        if hi <= lo + 25.0:
            hi = min(0.46 * SR, lo + 50.0)
        bands[i] = butter_filter(noise, (lo, hi), "bandpass", order=2)

    # Interpolacao linear entre as duas bandas adjacentes no dominio log-freq
    pos = np.interp(log_curve, log_centers, np.arange(n_bands, dtype=np.float64))
    idx0 = np.clip(np.floor(pos).astype(np.int64), 0, n_bands - 2)
    frac = np.clip(pos - idx0, 0.0, 1.0)
    idx1 = idx0 + 1

    ar = np.arange(n)
    out = bands[idx0, ar] * (1.0 - frac) + bands[idx1, ar] * frac
    return out


def formant_filter(x: np.ndarray, freq: float, bw: float) -> np.ndarray:
    """Ressonador de formante biquad com ganho unitario no pico."""
    r = math.exp(-math.pi * bw / SR)
    w0 = 2.0 * math.pi * freq / SR
    a1 = -2.0 * r * math.cos(w0)
    a2 = r * r
    # Ganho no pico ~= 1 - r
    b = np.array([1.0 - r, 0.0, -(1.0 - r) * r], dtype=np.float64)
    a = np.array([1.0, a1, a2], dtype=np.float64)
    return sig.lfilter(b, a, x)


def soft_saturate(x: np.ndarray, drive: float = 1.5) -> np.ndarray:
    if drive <= 1e-4:
        return x
    return np.tanh(x * drive) / math.tanh(drive)


def add_at(buf: np.ndarray, sound: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    """Soma `sound` (mono ou stereo) em `buf` (stereo) a partir de `start_s` segundos."""
    s_st = ensure_stereo(sound) * gain
    i0 = int(round(start_s * SR))
    if i0 >= len(buf):
        return
    if i0 < 0:
        s_st = s_st[-i0:]
        i0 = 0
    i1 = min(len(buf), i0 + len(s_st))
    if i1 > i0:
        buf[i0:i1] += s_st[: i1 - i0]


def modal_tray_hit(
    dur_s: float,
    base_freq: float,
    rng: np.random.Generator,
    brightness: float = 1.0,
) -> np.ndarray:
    """Sintese modal de bandeja de aco inox (modos inarmonicos de placa metalica)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Modos tipicos de placa retangular de inox (bordas livres)
    mode_ratios = [1.00, 1.58, 2.13, 2.71, 3.42, 4.18, 5.05, 6.12]
    mode_amps = [0.65, 1.00, 0.82, 0.70, 0.52, 0.38, 0.25, 0.16]
    mode_decays = [0.17, 0.14, 0.11, 0.085, 0.068, 0.052, 0.040, 0.030]

    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    for idx, (r, amp, dec) in enumerate(zip(mode_ratios, mode_amps, mode_decays)):
        f = base_freq * r * (1.0 + rng.uniform(-0.012, 0.012))
        if f >= 0.44 * SR:
            continue
        # Leve pitch-bend inicial pela tensao mecanica do impacto
        f_env = f * (1.0 + 0.015 * np.exp(-t / 0.008))
        ph = 2.0 * math.pi * np.cumsum(f_env) / SR
        ph0_l = rng.uniform(0.0, 2.0 * math.pi)
        ph0_r = ph0_l + rng.uniform(-0.45, 0.45) * (idx / len(mode_ratios))
        env = np.exp(-t / max(dec * (0.7 + 0.3 * brightness), 0.012))
        # Pequeno batimento (tray wobble)
        wobble = 1.0 + 0.14 * np.sin(2.0 * math.pi * rng.uniform(14.0, 28.0) * t)
        w = amp * (brightness ** (idx * 0.18)) * env * wobble
        left += w * np.sin(ph + ph0_l)
        right += w * np.sin(ph + ph0_r)

    # Transiente de contato metalico imediato (0-8 ms)
    imp = rng.standard_normal(n) * np.exp(-t / 0.0045)
    imp_hp = butter_filter(imp, (2400.0, 7200.0), "bandpass", order=2)
    left += imp_hp * 0.55
    right += imp_hp * 0.52

    return np.column_stack([left, right])


def apply_onset_and_tail(
    x: np.ndarray,
    fade_in_ms: float = 1.2,
    fade_out_ms: float = 12.0,
    is_loop: bool = False,
) -> np.ndarray:
    """Garante micro-fade de entrada (1.2ms, zero DC click) e saida limpa."""
    y = ensure_stereo(x).copy()
    if is_loop:
        return y
    n = len(y)
    fi = min(n // 4, max(1, int(round(fade_in_ms * 0.001 * SR))))
    fo = min(n // 2, max(1, int(round(fade_out_ms * 0.001 * SR))))
    # Raised-cosine fade-in e fade-out suaves
    ramp_in = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fi)))
    ramp_out = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fo)))
    y[:fi] *= ramp_in[:, None]
    y[-fo:] *= ramp_out[:, None]
    return y


def finalize_and_export(
    audio: np.ndarray,
    filename: str,
    target_peak_db: float,
    hp_hz: float = 35.0,
    mud_cut_db: float = -3.0,
    mud_freq: float = 360.0,
    presence_db: float = 0.0,
    presence_freq: float = 3800.0,
    fade_in_ms: float = 1.2,
    fade_out_ms: float = 12.0,
    is_loop: bool = False,
) -> Dict[str, object]:
    """Masterizacao leve, spectral slotting, normalizacao e exportacao Ogg Vorbis 44.1 kHz."""
    y = ensure_stereo(audio)

    # Remove DC offset
    y -= np.mean(y, axis=0, keepdims=True)

    # High-pass de limpeza subsonica (evita filtro em loop que quebraria continuidade)
    if hp_hz > 0.0 and not is_loop:
        y = butter_filter(y, hp_hz, "highpass", order=2)

    # Spectral slotting: recorte de lama 250-500 Hz + presenca tatica 2.4-6.2 kHz
    if not is_loop:
        if abs(mud_cut_db) > 0.05:
            y = peaking_eq(y, mud_freq, q=1.2, gain_db=mud_cut_db)
        if abs(presence_db) > 0.05:
            y = peaking_eq(y, presence_freq, q=1.1, gain_db=presence_db)

    y = apply_onset_and_tail(y, fade_in_ms=fade_in_ms, fade_out_ms=fade_out_ms, is_loop=is_loop)

    # Normalizacao de pico com margem de seguranca anti-overshoot do Vorbis
    # (Vorbis pode variar ~0.1-0.3 dB nos transientes, entao calibramos iterativamente se necessario)
    peak = float(np.max(np.abs(y)))
    if peak > 1e-8:
        y = y * (db_to_lin(target_peak_db) / peak)

    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, filename)

    def _write_ogg(sig_arr: np.ndarray) -> Tuple[np.ndarray, int]:
        pcm = np.clip(sig_arr, -0.99, 0.99).astype(np.float32)
        with sf.SoundFile(out_path, "w", SR, 2, format="OGG", subtype="VORBIS") as wf:
            for i in range(0, len(pcm), 4096):
                wf.write(pcm[i : i + 4096])
        return sf.read(out_path, dtype="float64", always_2d=True)

    decoded, dec_sr = _write_ogg(y)
    dec_peak_db = lin_to_db(float(np.max(np.abs(decoded))))

    # Convergencia pos-Vorbis amortecida (ate 3 passos) para ficar proximo do target sem overshoot
    for _ in range(3):
        err_db = dec_peak_db - target_peak_db
        if -0.35 <= err_db <= 0.25 and dec_peak_db <= -0.80:
            break
        step_db = -err_db * 0.75 if err_db < 0.0 else -err_db
        y = y * db_to_lin(step_db)
        decoded, dec_sr = _write_ogg(y)
        dec_peak_db = lin_to_db(float(np.max(np.abs(decoded))))

    dec_rms_db = lin_to_db(float(np.sqrt(np.mean(decoded ** 2))))
    mono_abs = np.max(np.abs(decoded), axis=1)
    peak_lin = max(float(np.max(mono_abs)), 1e-9)
    onset_idx = int(np.argmax(mono_abs >= peak_lin * 0.02))
    onset_ms = (onset_idx / dec_sr) * 1000.0
    loop_jump = float(np.max(np.abs(decoded[-1] - decoded[0]))) if is_loop else 0.0

    return {
        "file": filename,
        "sr": dec_sr,
        "duration_s": round(len(decoded) / dec_sr, 3),
        "size_kb": round(os.path.getsize(out_path) / 1024.0, 1),
        "peak_db": round(dec_peak_db, 2),
        "rms_db": round(dec_rms_db, 2),
        "onset_ms": round(onset_ms, 2),
        "loop_jump": round(loop_jump, 5),
        "is_loop": is_loop,
    }


# =============================================================================
# Os 13 Geradores de SFX (Combate, Locomocao & Estados Criticos)
# =============================================================================

def build_jump() -> Dict[str, object]:
    """1. sfx_jump.ogg (~0.14s) — impulso elastico 16-bit moderno + puff de tecido."""
    rng = np.random.default_rng(1101)
    dur = 0.14
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Camada 1: Varredura elastica 16-bit moderna (340 -> 960 Hz, fora da lama da BGM)
    f_sweep = 340.0 + 620.0 * (1.0 - np.exp(-t / 0.044))
    phase = 2.0 * math.pi * np.cumsum(f_sweep) / SR
    tone = (
        1.00 * np.sin(phase)
        + 0.34 * np.sin(2.0 * phase)
        + 0.16 * np.sin(3.0 * phase)
        + 0.07 * np.sin(4.0 * phase)
    )
    tone = butter_filter(tone, 5400.0, "lowpass", order=2)
    env_tone = np.exp(-t / 0.052) * (1.0 - 0.12 * np.exp(-t / 0.005))
    tone *= env_tone

    # Camada 2: Snap imediato de impulso da sola (0-18 ms) para latencia 0ms
    snap_f = 1200.0 + 2100.0 * (1.0 - np.exp(-t / 0.010))
    snap = np.sin(2.0 * math.pi * np.cumsum(snap_f) / SR) * np.exp(-t / 0.009)

    # Camada 3: Puff sutil de tecido / tenis saindo do chao (2.6 - 6.2 kHz)
    puff_noise = rng.standard_normal(n)
    puff = butter_filter(puff_noise, (2600.0, 6200.0), "bandpass", order=2)
    puff *= np.exp(-t / 0.032)

    mix_l = tone * 0.78 + snap * 0.34 + puff * 0.44
    mix_r = tone * 0.78 + snap * 0.33 + butter_filter(rng.standard_normal(n), (2700.0, 6000.0), "bandpass", order=2) * np.exp(-t / 0.032) * 0.42
    mix = np.column_stack([mix_l, mix_r])

    return finalize_and_export(
        mix,
        "sfx_jump.ogg",
        target_peak_db=-4.5,
        hp_hz=180.0,
        mud_cut_db=-4.5,
        mud_freq=380.0,
        presence_db=2.8,
        presence_freq=3600.0,
        fade_in_ms=1.2,
        fade_out_ms=14.0,
    )


def build_land_soft() -> Dict[str, object]:
    """2. sfx_land_soft.ogg (~0.09s) — toque macio de tenis na calcada (180 Hz + micro-areia)."""
    rng = np.random.default_rng(1102)
    dur = 0.09
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Camada 1: Thump amortecido de sola de borracha (~180 Hz -> 110 Hz)
    f_thump = 110.0 + 115.0 * np.exp(-t / 0.018)
    ph = 2.0 * math.pi * np.cumsum(f_thump) / SR
    thump = np.sin(ph) + 0.30 * np.sin(2.0 * ph)  # harmonico superior traduz bem em notebook
    thump = soft_saturate(thump, 1.35) * np.exp(-t / 0.024)
    thump = butter_filter(thump, 520.0, "lowpass", order=2)

    # Camada 2: Micro-areia / graos da calcada (2.4 - 5.8 kHz)
    grit_raw = rng.standard_normal(n)
    # 4 micro-graos discretos nos primeiros 30 ms
    grain_env = np.exp(-t / 0.016) * 0.55
    for g_t, g_a in [(0.001, 0.7), (0.007, 0.5), (0.015, 0.35), (0.026, 0.22)]:
        grain_env += g_a * np.exp(-0.5 * ((t - g_t) / 0.0022) ** 2)
    grit_l = butter_filter(grit_raw * grain_env, (2400.0, 5800.0), "bandpass", order=2)
    grit_r = butter_filter(rng.standard_normal(n) * grain_env, (2500.0, 5600.0), "bandpass", order=2)

    mix = np.column_stack([thump * 0.90 + grit_l * 0.30, thump * 0.90 + grit_r * 0.28])
    return finalize_and_export(
        mix,
        "sfx_land_soft.ogg",
        target_peak_db=-4.5,
        hp_hz=65.0,
        mud_cut_db=-3.0,
        mud_freq=340.0,
        presence_db=1.0,
        presence_freq=3500.0,
        fade_in_ms=1.2,
        fade_out_ms=12.0,
    )


def build_player_damage() -> Dict[str, object]:
    """3. sfx_player_damage.ogg (~0.26s) — impacto cartunesco + bandeja inox + queda comica."""
    rng = np.random.default_rng(1103)
    dur = 0.26
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    buf = np.zeros((n, 2), dtype=np.float64)

    # Camada 1: Pancada cartunesca macia (nao-violenta, estilo bonk elastico)
    f_bonk = 130.0 + 240.0 * np.exp(-t / 0.024)
    ph_bonk = 2.0 * math.pi * np.cumsum(f_bonk) / SR
    bonk = soft_saturate(np.sin(ph_bonk) + 0.38 * np.sin(2.0 * ph_bonk), 1.6) * np.exp(-t / 0.042)
    slap = butter_filter(rng.standard_normal(n), (1500.0, 4200.0), "bandpass", order=2) * np.exp(-t / 0.012)
    add_at(buf, bonk * 0.95 + slap * 0.45, 0.0, gain=1.0)

    # Camada 2: Tilintar modal de bandeja de aco inox (3 re-excitacoes de chacoalho)
    tray1 = modal_tray_hit(0.22, base_freq=885.0, rng=rng, brightness=1.05)
    tray2 = modal_tray_hit(0.16, base_freq=920.0, rng=rng, brightness=0.95)
    tray3 = modal_tray_hit(0.11, base_freq=860.0, rng=rng, brightness=0.85)
    add_at(buf, tray1, 0.004, gain=0.44)
    add_at(buf, tray2, 0.052, gain=0.30)
    add_at(buf, tray3, 0.112, gain=0.20)

    # Camada 3: Queda curta comica ("dwooop" simpatico 16-bit)
    f_dip = 540.0 * np.exp(-t / 0.19) + 165.0
    f_dip *= 1.0 + 0.025 * np.sin(2.0 * math.pi * 22.0 * t)
    ph_dip = 2.0 * math.pi * np.cumsum(f_dip) / SR
    dip = (0.75 * np.sin(ph_dip) + 0.30 * np.sin(2.0 * ph_dip) + 0.12 * np.sin(3.0 * ph_dip))
    dip = butter_filter(dip, 2800.0, "lowpass", order=2)
    env_dip = (1.0 - np.exp(-t / 0.008)) * np.exp(-t / 0.105)
    add_at(buf, dip * env_dip, 0.010, gain=0.58)

    return finalize_and_export(
        buf,
        "sfx_player_damage.ogg",
        target_peak_db=-1.5,
        hp_hz=60.0,
        mud_cut_db=-3.5,
        mud_freq=380.0,
        presence_db=2.8,
        presence_freq=3600.0,
        fade_in_ms=1.2,
        fade_out_ms=18.0,
    )


def build_critical_alert() -> Dict[str, object]:
    """4. sfx_critical_alert.ogg (~0.34s) — bipe duplo urgente de 1 HP (corta BGM em 2.4-5.5 kHz)."""
    rng = np.random.default_rng(1104)
    dur = 0.34
    n = int(round(dur * SR))
    buf = np.zeros((n, 2), dtype=np.float64)

    def _warning_pulse(p_dur: float, f_start: float, f_end: float, pan: float) -> np.ndarray:
        pn = int(round(p_dur * SR))
        pt = np.arange(pn, dtype=np.float64) / SR
        # Queda leve de pressao no final de cada pulso
        f = f_end + (f_start - f_end) * np.exp(-pt / 0.045)
        ph = 2.0 * math.pi * np.cumsum(f) / SR
        # Timbre arcade metalico-brilhante com energia forte em 2.4-5.5 kHz
        sig_p = (
            0.55 * np.sin(ph)
            + 0.85 * np.sin(2.0 * ph)
            + 0.58 * np.sin(3.0 * ph)
            + 0.30 * np.sin(4.0 * ph)
            + 0.22 * np.sin(2.0 * math.pi * (f * 1.498) * pt)  # quinta brilhante de alerta
        )
        sig_p = soft_saturate(sig_p, 1.45)
        sig_p = butter_filter(sig_p, (1100.0, 6200.0), "bandpass", order=2)
        env = np.minimum(1.0, pt / 0.0025) * np.exp(-pt / (p_dur * 0.52))
        # Micro-escape de pressao sincronizado
        hiss = butter_filter(rng.standard_normal(pn), (3200.0, 5800.0), "bandpass", order=2)
        hiss *= np.exp(-pt / 0.032) * 0.35
        return pan_mono(sig_p * env + hiss, pan=pan)

    # Pulso 1 (0.00s): D6 -> C#6 (anuncia queda de pressao)
    add_at(buf, _warning_pulse(0.145, 1174.66, 1108.73, pan=-0.10), 0.000, gain=0.92)
    # Pulso 2 (0.155s): F#6 -> D6 (segundo bipe mais urgente)
    add_at(buf, _warning_pulse(0.180, 1479.98, 1244.51, pan=0.10), 0.155, gain=1.00)

    return finalize_and_export(
        buf,
        "sfx_critical_alert.ogg",
        target_peak_db=-1.5,
        hp_hz=420.0,
        mud_cut_db=-3.0,
        mud_freq=420.0,
        presence_db=3.5,
        presence_freq=3900.0,
        fade_in_ms=1.2,
        fade_out_ms=16.0,
    )


def build_heartbeat_low_hp() -> Dict[str, object]:
    """5. sfx_heartbeat_low_hp.ogg (~0.96s, SEAMLESS LOOP) — 'lub-dub' 62 Hz + harmonico 145 Hz."""
    rng = np.random.default_rng(1105)
    dur = 0.96
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    def _beat_impulse(center_s: float, f0: float, f_chest: float, width_s: float, amp: float) -> np.ndarray:
        # Distancia circular no periodo [0, dur) para loop matematicamente perfeito
        dt = (t - center_s) % dur
        # Janela suave: ataque organico (16ms) + decaimento exponencial amortecido
        active = dt < 0.32
        env = np.zeros(n, dtype=np.float64)
        da = dt[active]
        att = 1.0 - np.exp(-da / 0.014)
        dec = np.exp(-da / width_s)
        # Janela de terminacao garantida em 0.30s para zero residuo na fronteira do loop
        taper = np.clip((0.30 - da) / 0.04, 0.0, 1.0)
        env[active] = att * dec * taper

        # Fundamental profunda (~62 Hz) com queda organica sutil
        f_sub = f0 * (1.0 + 0.14 * np.exp(-dt / 0.035))
        # Fase local relativa ao inicio do batimento
        ph_sub = 2.0 * math.pi * f0 * dt + 2.0 * math.pi * (0.14 * f0 * 0.035) * (1.0 - np.exp(-dt / 0.035))
        sub = np.sin(ph_sub)

        # Harmonico de peito (145 Hz + 3o suave) p/ traducao forte em speakers de notebook/WebGL
        ph_chest = 2.0 * math.pi * f_chest * dt
        chest = 0.78 * np.sin(ph_chest + 0.25) + 0.28 * np.sin(2.0 * math.pi * (f_chest * 1.52) * dt)

        # Leve fechamento de valvula abafado
        valve = butter_filter(rng.standard_normal(n), (110.0, 270.0), "bandpass", order=2)
        valve_env = np.zeros(n, dtype=np.float64)
        valve_env[active] = np.exp(-da / 0.026) * taper

        raw = (sub * 0.90 + chest * 0.85 + valve * valve_env * 0.30) * env
        return soft_saturate(raw, 1.35) * amp

    # S1 ("LUB") em t = 0.08s | S2 ("DUB") em t = 0.34s
    # Em t = 0.00s e t = 0.96s ambos ja zeraram completamente -> continuidade perfeita de loop!
    lub = _beat_impulse(center_s=0.08, f0=62.0, f_chest=145.0, width_s=0.068, amp=1.00)
    dub = _beat_impulse(center_s=0.34, f0=70.0, f_chest=162.0, width_s=0.052, amp=0.76)

    # Leve pulso de fluxo sanguineo periodico (harmonica exata do periodo do loop)
    blood_lfo = 0.5 * (1.0 - np.cos(2.0 * math.pi * t / dur))
    blood_tone = 0.018 * np.sin(2.0 * math.pi * round(52.0 * dur) * t / dur) * blood_lfo

    mono = lub + dub + blood_tone
    # Filtro passa-baixa circular via FFT (preserva periodicidade exata sem transiente de borda!)
    spec = np.fft.rfft(mono)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    # Remove DC, mantem 35-420 Hz limpo e quente
    lp_resp = 1.0 / np.sqrt(1.0 + (freqs / 340.0) ** 6)
    hp_resp = np.where(freqs < 28.0, (freqs / 28.0) ** 4, 1.0)
    spec *= lp_resp * hp_resp
    spec[0] = 0.0
    mono_clean = np.fft.irfft(spec, n=n)

    # Micro-taper de 4ms nas pontas para garantir 0.00000 de salto mesmo pos-codec
    edge = int(round(0.004 * SR))
    mono_clean[:edge] *= np.linspace(0.0, 1.0, edge)
    mono_clean[-edge:] *= np.linspace(1.0, 0.0, edge)

    mix = np.column_stack([mono_clean, mono_clean])
    return finalize_and_export(
        mix,
        "sfx_heartbeat_low_hp.ogg",
        target_peak_db=-3.0,
        hp_hz=0.0,
        is_loop=True,
    )


def build_player_defeat() -> Dict[str, object]:
    """6. sfx_player_defeat.ogg (~0.78s) — chacoalhar comico de bandeja + sanfona descendo."""
    rng = np.random.default_rng(1106)
    dur = 0.78
    n = int(round(dur * SR))
    buf = np.zeros((n, 2), dtype=np.float64)

    # Camada 1: Bandeja de inox caindo e quicando comicamente (quiques acelerados)
    bounces = [
        (0.002, 0.24, 830.0, 1.00, 0.50, -0.15),
        (0.115, 0.19, 865.0, 0.92, 0.36, 0.14),
        (0.205, 0.15, 895.0, 0.85, 0.25, -0.10),
        (0.275, 0.12, 920.0, 0.80, 0.17, 0.08),
        (0.328, 0.09, 955.0, 0.72, 0.11, 0.00),
    ]
    for st, bd, bf, br, g, pan_bias in bounces:
        hit = modal_tray_hit(bd, base_freq=bf, rng=rng, brightness=br)
        hit[:, 0] *= 1.0 - max(0.0, pan_bias) * 0.4
        hit[:, 1] *= 1.0 + min(0.0, pan_bias) * 0.4
        add_at(buf, hit, st, gain=g)

    # Camada 2: Slide murcho e simpatico de sanfona (Si Dorico / Re Maior: F#4 -> E4 -> D4 -> B3)
    acc_start = 0.045
    acc_dur = 0.72
    na = int(round(acc_dur * SR))
    ta = np.arange(na, dtype=np.float64) / SR

    # Contorno melodico em 3 degraus com portamento expressivo de fole murchando
    t_knots = np.array([0.00, 0.14, 0.20, 0.34, 0.42, 0.62, 0.72])
    f_knots = np.array([369.99, 362.0, 329.63, 322.0, 293.66, 246.94, 224.0])
    f_curve = np.interp(ta, t_knots, f_knots)
    # Vibrato gentil e chorosinho de sanfona
    vib = 1.0 + 0.0085 * np.sin(2.0 * math.pi * 5.6 * ta) * np.clip(ta / 0.12, 0.0, 1.0)
    f_curve *= vib

    acc = np.zeros(na, dtype=np.float64)
    for cents in (0.0, 11.5, -10.5):
        fc = f_curve * (2.0 ** (cents / 1200.0))
        ph = 2.0 * math.pi * np.cumsum(fc) / SR
        acc += (
            1.00 * np.sin(ph)
            + 0.48 * np.sin(2.0 * ph)
            + 0.24 * np.sin(3.0 * ph)
            + 0.11 * np.sin(4.0 * ph)
        )
    acc /= 3.0
    # Ar de fole suave acompanhando a descida
    bellows = butter_filter(rng.standard_normal(na), (700.0, 2400.0), "bandpass", order=2) * 0.07
    acc = butter_filter(acc + bellows, 2350.0, "lowpass", order=2)
    env_acc = np.minimum(1.0, ta / 0.025) * np.exp(-np.maximum(0.0, ta - 0.35) / 0.22)
    env_acc *= np.clip((acc_dur - ta) / 0.075, 0.0, 1.0)
    add_at(buf, acc * env_acc, acc_start, gain=0.88)

    return finalize_and_export(
        buf,
        "sfx_player_defeat.ogg",
        target_peak_db=-3.0,
        hp_hz=70.0,
        mud_cut_db=-3.0,
        mud_freq=350.0,
        presence_db=1.8,
        presence_freq=3300.0,
        fade_in_ms=1.2,
        fade_out_ms=30.0,
    )


def build_throw_pastel() -> Dict[str, object]:
    """7. sfx_throw_pastel.ogg (~0.12s) — swish rede de basquete + micro-crocancia, zero fadiga."""
    rng = np.random.default_rng(1107)
    dur = 0.12
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Camada 1: Swish aerodinamico estilo rede de basquete (1.6 -> 4.6 -> 2.5 kHz)
    f_swish = 1600.0 + 3000.0 * np.sin(math.pi * np.clip(t / 0.095, 0.0, 1.0)) ** 0.75
    swish_l = time_varying_bandpass(rng.standard_normal(n), f_swish, q=2.6)
    swish_r = time_varying_bandpass(rng.standard_normal(n), f_swish * 1.02, q=2.6)
    env_sw = (1.0 - np.exp(-t / 0.005)) * np.exp(-t / 0.036)

    # Camada 2: Corpo de ar agil (780 -> 380 Hz)
    f_air = 380.0 + 420.0 * np.exp(-t / 0.032)
    air = np.sin(2.0 * math.pi * np.cumsum(f_air) / SR) * np.exp(-t / 0.022) * 0.26

    # Camada 3: Micro-crocancia sutil (zero fadiga em rajadas de 0.35s)
    crunch_env = np.zeros(n, dtype=np.float64)
    for ct, ca in [(0.002, 0.85), (0.011, 0.55), (0.022, 0.38), (0.034, 0.22)]:
        crunch_env += ca * np.exp(-0.5 * ((t - ct) / 0.0018) ** 2)
    crunch = butter_filter(rng.standard_normal(n) * crunch_env, (3400.0, 6200.0), "bandpass", order=2)

    mix_l = swish_l * env_sw * 0.95 + air + crunch * 0.34
    mix_r = swish_r * env_sw * 0.95 + air + crunch * 0.32
    mix = butter_filter(np.column_stack([mix_l, mix_r]), 8800.0, "lowpass", order=2)

    return finalize_and_export(
        mix,
        "sfx_throw_pastel.ogg",
        target_peak_db=-4.5,
        hp_hz=180.0,
        mud_cut_db=-4.0,
        mud_freq=350.0,
        presence_db=2.2,
        presence_freq=3800.0,
        fade_in_ms=1.2,
        fade_out_ms=14.0,
    )


def build_throw_pastel_forte() -> Dict[str, object]:
    """8. sfx_throw_pastel_forte.ogg (~0.11s) — leve, crocante e aereo: 3 swishes + brilho >2.5kHz."""
    rng = np.random.default_rng(2108)
    dur = 0.11
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    buf = np.zeros((n, 2), dtype=np.float64)

    # Camada 1: 3 swishes ultra-enxutos e aereos (0ms, 22ms, 44ms) — zero peso grave/medio-grave
    for st, f_lo, f_hi, g, pan in [
        (0.000, 2200.0, 5200.0, 0.72, -0.18),
        (0.022, 2600.0, 5800.0, 0.85, 0.00),
        (0.044, 3000.0, 6600.0, 0.78, 0.18),
    ]:
        sd = 0.056
        sn = int(round(sd * SR))
        ts = np.arange(sn, dtype=np.float64) / SR
        fc = f_lo + (f_hi - f_lo) * np.sin(math.pi * np.clip(ts / sd, 0.0, 1.0)) ** 0.75
        sw = time_varying_bandpass(rng.standard_normal(sn), fc, q=2.8)
        env = np.minimum(1.0, ts / 0.003) * np.exp(-ts / 0.017) * np.clip((sd - ts) / 0.010, 0.0, 1.0)
        add_at(buf, pan_mono(sw * env, pan), st, gain=g)

    # Camada 2: Brilho delicado agudo (> 2.5 kHz): micro-cintilacao cristalina + chiadinho leve
    sparkle = np.zeros((n, 2), dtype=np.float64)
    for st, freq, amp, dec, pan in [
        (0.004, 2959.96, 0.30, 0.038, -0.14),   # F#7 (brilho dourado sem corpo grave)
        (0.024, 3951.07, 0.34, 0.040, 0.14),    # B7
        (0.046, 5919.91, 0.20, 0.036, 0.00),    # F#8 cintilacao aerea
    ]:
        dt_s = t - st
        mask = dt_s >= 0.0
        tone = np.zeros(n, dtype=np.float64)
        dm = dt_s[mask]
        tone[mask] = np.sin(2.0 * math.pi * freq * dm) * np.minimum(1.0, dm / 0.002) * np.exp(-dm / dec)
        sparkle += pan_mono(tone, pan) * amp

    # Micro-chiado aereo delicado (5.2 - 9.2 kHz)
    air_l = butter_filter(rng.standard_normal(n), (5200.0, 9200.0), "bandpass", order=2)
    air_r = butter_filter(rng.standard_normal(n), (5400.0, 9400.0), "bandpass", order=2)
    env_air = np.minimum(1.0, t / 0.005) * np.exp(-t / 0.040)
    add_at(buf, sparkle * 0.62 + np.column_stack([air_l, air_r]) * env_air[:, None] * 0.24, 0.0, gain=1.0)

    # High-pass forte em 620 Hz (ordem 3) garante ZERO "tuba"/lama de medios-graves
    buf = butter_filter(buf, 620.0, "highpass", order=3)

    return finalize_and_export(
        buf,
        "sfx_throw_pastel_forte.ogg",
        target_peak_db=-5.0,
        hp_hz=550.0,
        mud_cut_db=-4.0,
        mud_freq=420.0,
        presence_db=1.8,
        presence_freq=4400.0,
        fade_in_ms=1.2,
        fade_out_ms=14.0,
    )


def build_pastel_hit() -> Dict[str, object]:
    """9. sfx_pastel_hit.ogg (~0.11s) — 'pof-crunch!' crocante de massa folhada em 2.5-6 kHz."""
    rng = np.random.default_rng(1109)
    dur = 0.11
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Camada 1: 'Pof!' macio de impacto nao-violento (240 -> 115 Hz + puff 900 Hz)
    f_pof = 115.0 + 135.0 * np.exp(-t / 0.014)
    ph_pof = 2.0 * math.pi * np.cumsum(f_pof) / SR
    pof = soft_saturate(np.sin(ph_pof) + 0.32 * np.sin(2.0 * ph_pof), 1.3) * np.exp(-t / 0.018)
    puff = butter_filter(rng.standard_normal(n), (750.0, 1650.0), "bandpass", order=2) * np.exp(-t / 0.014)

    # Camada 2: 'Crunch!' granular de massa folhada crocante (12 micro-estalos em 2.5-6.2 kHz)
    crack_l = np.zeros(n, dtype=np.float64)
    crack_r = np.zeros(n, dtype=np.float64)
    times = np.array([0.002, 0.006, 0.011, 0.016, 0.022, 0.028, 0.035, 0.043, 0.052, 0.062, 0.073, 0.085])
    amps = np.exp(-times / 0.042) * rng.uniform(0.80, 1.10, size=len(times))
    for ct, ca in zip(times, amps):
        w = rng.uniform(0.0014, 0.0026)
        g_env = ca * np.exp(-0.5 * ((t - ct) / w) ** 2)
        crack_l += rng.standard_normal(n) * g_env
        crack_r += rng.standard_normal(n) * g_env
    crunch_l = soft_saturate(butter_filter(crack_l, (2500.0, 6200.0), "bandpass", order=2) * 1.4, 1.55)
    crunch_r = soft_saturate(butter_filter(crack_r, (2500.0, 6200.0), "bandpass", order=2) * 1.4, 1.55)

    mix_l = pof * 0.65 + puff * 0.40 + crunch_l * 1.05
    mix_r = pof * 0.65 + puff * 0.38 + crunch_r * 1.05
    mix = soft_saturate(np.column_stack([mix_l, mix_r]), 1.25)

    return finalize_and_export(
        mix,
        "sfx_pastel_hit.ogg",
        target_peak_db=-4.5,
        hp_hz=90.0,
        mud_cut_db=-3.5,
        mud_freq=360.0,
        presence_db=3.2,
        presence_freq=4100.0,
        fade_in_ms=1.2,
        fade_out_ms=12.0,
    )


def build_faminto_saciado() -> Dict[str, object]:
    """
    10. sfx_faminto_saciado.ogg (~0.40s) — Combo natural e alegre em 3 partes (zero formante artificial):
        (1) Mordida leve e crocante de massa folhada (0-85ms)
        (2) Pop organico quente de madeira/bolha (85-160ms)
        (3) Carrilhao/celesta ascendente alegre D5 -> F#5 -> A5 (130-400ms)
        Cristalino e musical em 0.82x (Tiozao), 1.00x (Basico) e 1.22x (Crianca).
    """
    rng = np.random.default_rng(2110)
    dur = 0.40
    n = int(round(dur * SR))
    buf = np.zeros((n, 2), dtype=np.float64)

    # --- Parte 1: Mordida leve e crocante em massa folhada (0 - 85 ms) ---
    nb = int(round(0.088 * SR))
    tb = np.arange(nb, dtype=np.float64) / SR
    bite_env = np.zeros(nb, dtype=np.float64)
    bite_clicks = [
        (0.002, 0.92, 0.0018),
        (0.008, 0.80, 0.0020),
        (0.016, 0.72, 0.0022),
        (0.026, 0.52, 0.0022),
        (0.040, 0.76, 0.0020),
        (0.050, 0.56, 0.0022),
        (0.062, 0.34, 0.0024),
    ]
    for ct, ca, cw in bite_clicks:
        bite_env += ca * np.exp(-0.5 * ((tb - ct) / cw) ** 2)
    crunch_l = soft_saturate(butter_filter(rng.standard_normal(nb) * bite_env, (2400.0, 5600.0), "bandpass", order=2) * 1.35, 1.45)
    crunch_r = soft_saturate(butter_filter(rng.standard_normal(nb) * bite_env, (2400.0, 5600.0), "bandpass", order=2) * 1.35, 1.45)
    # Leve toque organico de mordida sem peso grave
    jaw = np.sin(2.0 * math.pi * 220.0 * tb) * np.exp(-tb / 0.015) * 0.18
    add_at(buf, np.column_stack([crunch_l * 0.78 + jaw, crunch_r * 0.78 + jaw]), 0.000, gain=1.18)

    # --- Parte 2: Pop organico quente de madeira / bolha feliz (85 - 160 ms) ---
    npop = int(round(0.078 * SR))
    tpop = np.arange(npop, dtype=np.float64) / SR
    # Bolha organica subindo alegremente (330 -> 690 Hz, pura e redonda, zero zumbido)
    f_bub = 330.0 * np.exp(np.clip(tpop / 0.042, 0.0, 1.4) * 0.74)
    ph_bub = 2.0 * math.pi * np.cumsum(f_bub) / SR
    bub = np.sin(ph_bub) * np.minimum(1.0, tpop / 0.004) * np.exp(-tpop / 0.022)
    # Toque quente de marimba/madeira (A4 = 440 Hz + 4o harmonico de barra de madeira)
    wood = (
        0.70 * np.sin(2.0 * math.pi * 440.0 * tpop) * np.exp(-tpop / 0.024)
        + 0.25 * np.sin(2.0 * math.pi * 1760.0 * tpop) * np.exp(-tpop / 0.008)
    ) * np.minimum(1.0, tpop / 0.002)
    pop_mono = (bub * 0.75 + wood * 0.55) * np.clip((0.078 - tpop) / 0.012, 0.0, 1.0)
    add_at(buf, pan_mono(pop_mono, 0.0), 0.085, gain=1.35)

    # --- Parte 3: Celesta / glockenspiel alegre ascendente D5 -> F#5 -> A5 (130 - 400 ms) ---
    nc = int(round(0.270 * SR))
    tc = np.arange(nc, dtype=np.float64) / SR
    chime = np.zeros((nc, 2), dtype=np.float64)
    # Parciais puros de celesta/marimba (1x, 2x, 3x, 4x) limitados < 7.2 kHz p/ soar limpo ate 1.22x
    notes = [
        (0.000, 587.33, 0.72, 0.140, -0.14),   # D5
        (0.052, 739.99, 0.80, 0.145, 0.12),    # F#5
        (0.104, 880.00, 0.96, 0.160, 0.00),    # A5 (nota de brilho final)
    ]
    for st, freq, amp, dec, pan in notes:
        dt_n = tc - st
        mask = dt_n >= 0.0
        tone = np.zeros(nc, dtype=np.float64)
        dm = dt_n[mask]
        env_att = np.minimum(1.0, dm / 0.0025)
        # Corpo quente de celesta/marimba + brilho puro de glockenspiel
        sig_n = (
            1.00 * np.sin(2.0 * math.pi * freq * dm) * np.exp(-dm / dec)
            + 0.42 * np.sin(2.0 * math.pi * (freq * 2.0) * dm) * np.exp(-dm / (dec * 0.62))
            + 0.22 * np.sin(2.0 * math.pi * (freq * 3.0) * dm) * np.exp(-dm / (dec * 0.40))
            + 0.14 * np.sin(2.0 * math.pi * (freq * 4.0) * dm) * np.exp(-dm / (dec * 0.26))
        )
        # Micro-batida suave de baqueta de feltro/madeira no ataque (3ms)
        mallet = np.sin(2.0 * math.pi * (freq * 5.0) * dm) * np.exp(-dm / 0.004) * 0.12
        tone[mask] = (sig_n + mallet) * env_att
        chime += pan_mono(tone, pan) * amp
    chime *= np.clip((0.270 - tc) / 0.032, 0.0, 1.0)[:, None]
    add_at(buf, chime, 0.130, gain=0.92)

    return finalize_and_export(
        buf,
        "sfx_faminto_saciado.ogg",
        target_peak_db=-3.0,
        hp_hz=180.0,
        mud_cut_db=-3.0,
        mud_freq=380.0,
        presence_db=2.2,
        presence_freq=3600.0,
        fade_in_ms=1.2,
        fade_out_ms=22.0,
    )


def build_throw_guarana() -> Dict[str, object]:
    """11. sfx_throw_guarana.ogg (~0.28s) — chacoalhada dupla ('tchk-tchk') + assobio parabolico."""
    rng = np.random.default_rng(1111)
    dur = 0.28
    n = int(round(dur * SR))
    buf = np.zeros((n, 2), dtype=np.float64)

    # Camada 1: Chacoalhada dupla de lata de guarana com gas ('tchk-tchk')
    def _can_shake(pan: float, bright: float) -> np.ndarray:
        sn = int(round(0.068 * SR))
        ts = np.arange(sn, dtype=np.float64) / SR
        # Slosh gasoso efervescente
        fizz = butter_filter(rng.standard_normal(sn), (3200.0, 8800.0), "bandpass", order=2)
        env_f = np.minimum(1.0, ts / 0.0025) * np.exp(-ts / 0.018)
        # Pequeno clink metalico da lata de aluminio
        can = (
            0.50 * np.sin(2.0 * math.pi * 2180.0 * ts)
            + 0.42 * np.sin(2.0 * math.pi * 3480.0 * ts)
            + 0.28 * np.sin(2.0 * math.pi * 4920.0 * ts)
        ) * np.exp(-ts / 0.012) * bright
        # Corpo liquido curto
        liq = butter_filter(rng.standard_normal(sn), (650.0, 1450.0), "bandpass", order=2)
        liq *= np.exp(-ts / 0.022) * 0.40
        return pan_mono(fizz * env_f * 1.15 + can * 0.36 + liq, pan)

    add_at(buf, _can_shake(pan=-0.16, bright=1.00), 0.000, gain=0.95)
    add_at(buf, _can_shake(pan=0.16, bright=1.12), 0.064, gain=1.00)

    # Camada 2: Assobio parabolico de arremesso ('fiuuu' em arco 110-280ms)
    wn = int(round(0.175 * SR))
    tw = np.arange(wn, dtype=np.float64) / SR
    # Curva parabolica limpa: sobe rapido de 640 -> 1220 Hz e cai suavemente ate 780 Hz
    arc = np.sin(math.pi * np.clip(tw / 0.165, 0.0, 1.0)) ** 0.72
    f_whis = 640.0 + 580.0 * arc + 140.0 * (tw / 0.175)
    ph_w = 2.0 * math.pi * np.cumsum(f_whis) / SR
    whistle = 0.85 * np.sin(ph_w) + 0.16 * np.sin(2.0 * ph_w)
    # Brisa aerea acompanhando o assobio
    air = time_varying_bandpass(rng.standard_normal(wn), f_whis * 2.2, q=3.2) * 0.30
    env_w = np.minimum(1.0, tw / 0.015) * np.exp(-np.maximum(0.0, tw - 0.085) / 0.055)
    env_w *= np.clip((0.175 - tw) / 0.022, 0.0, 1.0)
    add_at(buf, (whistle + air) * env_w, 0.105, gain=0.78)

    return finalize_and_export(
        buf,
        "sfx_throw_guarana.ogg",
        target_peak_db=-3.0,
        hp_hz=160.0,
        mud_cut_db=-3.0,
        mud_freq=360.0,
        presence_db=2.2,
        presence_freq=4200.0,
        fade_in_ms=1.2,
        fade_out_ms=18.0,
    )


def build_guarana_explode() -> Dict[str, object]:
    """
    12. sfx_guarana_explode.ogg (~0.72s) — Explosao Mentos + Guarana:
        (1) Estouro metalico do lacre + sub-punch (0-65ms)
        (2) Jato espumante sob pressao (50-380ms)
        (3) Cauda borbulhante efervescente (330-720ms)
    """
    rng = np.random.default_rng(1112)
    dur = 0.72
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    buf = np.zeros((n, 2), dtype=np.float64)

    # --- Estagio 1: Estouro pressurizado do lacre + Sub-punch (0 - 65ms) ---
    # Sub-punch (110 -> 52 Hz) + traducao forte MaxxBass (145 & 220 Hz) para WebGL/notebook
    f_sub = 52.0 + 72.0 * np.exp(-t / 0.032)
    ph_sub = 2.0 * math.pi * np.cumsum(f_sub) / SR
    sub = (
        0.85 * np.sin(ph_sub)
        + 0.95 * np.sin(2.0 * ph_sub)    # ~145-230 Hz punch audivel em caixas pequenas
        + 0.42 * np.sin(3.0 * ph_sub)
    )
    sub = soft_saturate(sub, 1.75) * np.exp(-t / 0.085)

    # Pop pressurizado de rolha/lata ("P-POP!")
    f_pop = 190.0 + 820.0 * np.exp(-t / 0.011)
    pop = np.sin(2.0 * math.pi * np.cumsum(f_pop) / SR) * np.exp(-t / 0.016)
    tab_snap = butter_filter(rng.standard_normal(n), (2600.0, 6400.0), "bandpass", order=2) * np.exp(-t / 0.008)
    tab_ring = (
        np.sin(2.0 * math.pi * 2850.0 * t) + 0.7 * np.sin(2.0 * math.pi * 4320.0 * t)
    ) * np.exp(-t / 0.018)
    add_at(buf, sub * 0.82 + pop * 0.52 + tab_snap * 0.65 + tab_ring * 0.24, 0.000, gain=1.0)

    # --- Estagio 2: Jato espumante sob pressao (45 - 390ms) ---
    nj = int(round(0.36 * SR))
    tj = np.arange(nj, dtype=np.float64) / SR
    # Corpo de espuma subindo em pressao e expandindo
    f_foam = 480.0 + 1650.0 * np.sin(math.pi * np.clip(tj / 0.34, 0.0, 1.0)) ** 0.65
    foam_l = time_varying_bandpass(rng.standard_normal(nj), f_foam, q=1.5)
    foam_r = time_varying_bandpass(rng.standard_normal(nj), f_foam * 1.03, q=1.5)
    # Jato pressurizado de alta presenca (2.5 - 6.8 kHz) + spray aereo (6.8 - 11.5 kHz)
    jet_l = butter_filter(rng.standard_normal(nj), (2500.0, 6800.0), "bandpass", order=2)
    jet_r = butter_filter(rng.standard_normal(nj), (2500.0, 6800.0), "bandpass", order=2)
    spray_l = butter_filter(rng.standard_normal(nj), (6800.0, 11500.0), "bandpass", order=2)
    spray_r = butter_filter(rng.standard_normal(nj), (6800.0, 11500.0), "bandpass", order=2)

    # Turbulencia natural do jato de Mentos + refrigerante (~26 Hz)
    turb = 1.0 + 0.16 * np.sin(2.0 * math.pi * 26.0 * tj)
    env_jet = np.minimum(1.0, tj / 0.014) * np.exp(-tj / 0.165) * np.clip((0.36 - tj) / 0.045, 0.0, 1.0)
    blast_st = np.column_stack([
        (foam_l * 0.90 + jet_l * 1.15 + spray_l * 0.58) * env_jet * turb,
        (foam_r * 0.90 + jet_r * 1.15 + spray_r * 0.58) * env_jet * turb,
    ])
    add_at(buf, blast_st, 0.032, gain=1.22)

    # --- Estagio 3: Cauda borbulhante efervescente (300 - 720ms) ---
    nt = int(round(0.42 * SR))
    tt = np.arange(nt, dtype=np.float64) / SR
    # Chiado efervescente continuo (gas borbulhando no chao)
    fizz_l = butter_filter(rng.standard_normal(nt), (4200.0, 10800.0), "bandpass", order=2)
    fizz_r = butter_filter(rng.standard_normal(nt), (4300.0, 10800.0), "bandpass", order=2)
    env_fizz = np.minimum(1.0, tt / 0.030) * np.exp(-tt / 0.21) * np.clip((0.42 - tt) / 0.055, 0.0, 1.0)
    tail_st = np.column_stack([fizz_l * env_fizz * 0.65, fizz_r * env_fizz * 0.65])

    # 72 micro-bolhas estourando com chirps ascendentes realistas (espalhamento estereo suave)
    n_bubbles = 72
    b_times = np.sort(rng.uniform(0.005, 0.370, size=n_bubbles))
    for bt in b_times:
        bdur = rng.uniform(0.007, 0.015)
        bn = int(round(bdur * SR))
        tb_loc = np.arange(bn, dtype=np.float64) / SR
        f0_b = rng.uniform(650.0, 2100.0)
        f_b = f0_b * np.exp(tb_loc / (bdur * 1.15))  # chirp ascendente classico de bolha!
        ph_b = 2.0 * math.pi * np.cumsum(f_b) / SR
        env_b = np.sin(math.pi * np.clip(tb_loc / bdur, 0.0, 1.0)) * np.exp(-tb_loc / (bdur * 0.55))
        # Decaimento global das bolhas ao longo da cauda
        macro_amp = math.exp(-bt / 0.26) * rng.uniform(0.14, 0.32)
        pan_b = rng.uniform(-0.55, 0.55)
        add_at(tail_st, pan_mono(np.sin(ph_b) * env_b, pan_b), bt, gain=macro_amp)

    add_at(buf, tail_st, 0.300, gain=1.25)
    # Soft glue bus para impacto heroico denso e controlado
    buf = soft_saturate(buf * 1.15, 1.35)

    return finalize_and_export(
        buf,
        "sfx_guarana_explode.ogg",
        target_peak_db=-1.5,
        hp_hz=36.0,
        mud_cut_db=-3.5,
        mud_freq=340.0,
        presence_db=2.4,
        presence_freq=3900.0,
        fade_in_ms=1.2,
        fade_out_ms=32.0,
    )


def build_tiozao_throw() -> Dict[str, object]:
    """13. sfx_tiozao_throw.ogg (~0.19s) — whoosh grave encorpado de arremesso pesado."""
    rng = np.random.default_rng(1113)
    dur = 0.19
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Camada 1: Impulso grave imediato de lancamento pesado (160 -> 78 Hz + 2o harmonico)
    f_imp = 78.0 + 95.0 * np.exp(-t / 0.028)
    ph_imp = 2.0 * math.pi * np.cumsum(f_imp) / SR
    imp = soft_saturate(np.sin(ph_imp) + 0.45 * np.sin(2.0 * ph_imp), 1.45) * np.exp(-t / 0.042)

    # Camada 2: Whoosh aerodinamico grave-medio encorpado (220 -> 760 -> 280 Hz)
    arc = np.sin(math.pi * np.clip(t / 0.175, 0.0, 1.0)) ** 0.72
    f_whoosh = 220.0 + 540.0 * arc
    wh_l = time_varying_bandpass(rng.standard_normal(n), f_whoosh, q=1.8)
    wh_r = time_varying_bandpass(rng.standard_normal(n), f_whoosh * 1.03, q=1.8)
    env_wh = np.minimum(1.0, t / 0.012) * np.exp(-np.maximum(0.0, t - 0.065) / 0.058)

    # Camada 3: Corpo tonal Doppler de objeto pesado cortando o ar (185 -> 310 -> 150 Hz)
    f_dop = 150.0 + 165.0 * arc
    ph_dop = 2.0 * math.pi * np.cumsum(f_dop) / SR
    dop = soft_saturate(np.sin(ph_dop) + 0.30 * np.sin(2.0 * ph_dop), 1.25) * env_wh * 0.48

    # Camada 4: Fio de presenca (2.4 - 4.8 kHz) para leitura clara mesmo sobre a BGM
    edge_l = butter_filter(rng.standard_normal(n), (2400.0, 4800.0), "bandpass", order=2) * env_wh * 0.42
    edge_r = butter_filter(rng.standard_normal(n), (2400.0, 4800.0), "bandpass", order=2) * env_wh * 0.40

    mix = np.column_stack([
        imp * 0.72 + wh_l * env_wh * 1.15 + dop + edge_l,
        imp * 0.72 + wh_r * env_wh * 1.15 + dop + edge_r,
    ])

    return finalize_and_export(
        mix,
        "sfx_tiozao_throw.ogg",
        target_peak_db=-3.0,
        hp_hz=55.0,
        mud_cut_db=-4.2,
        mud_freq=360.0,
        presence_db=2.6,
        presence_freq=3400.0,
        fade_in_ms=1.2,
        fade_out_ms=18.0,
    )


# =============================================================================
# Registro e CLI
# =============================================================================

BUILDERS: Dict[str, Callable[[], Dict[str, object]]] = {
    "jump": build_jump,
    "land_soft": build_land_soft,
    "player_damage": build_player_damage,
    "critical_alert": build_critical_alert,
    "heartbeat_low_hp": build_heartbeat_low_hp,
    "player_defeat": build_player_defeat,
    "throw_pastel": build_throw_pastel,
    "throw_pastel_forte": build_throw_pastel_forte,
    "pastel_hit": build_pastel_hit,
    "faminto_saciado": build_faminto_saciado,
    "throw_guarana": build_throw_guarana,
    "guarana_explode": build_guarana_explode,
    "tiozao_throw": build_tiozao_throw,
}


def normalize_event_key(raw: str) -> str:
    key = raw.strip().lower()
    if key == "all":
        return "all"
    if key.endswith(".ogg"):
        key = key[:-4]
    if key.startswith("sfx_"):
        key = key[4:]
    return key


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera os 13 SFX de combate/locomocao/estados criticos (44.1 kHz Ogg Vorbis)."
    )
    parser.add_argument(
        "--only",
        default="all",
        help="Evento especifico (ex: jump, guarana_explode, sfx_pastel_hit) ou 'all'.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Lista todos os eventos suportados e sai.",
    )
    args = parser.parse_args(argv)

    if args.list:
        for k in BUILDERS:
            print(k)
        return 0

    raw_parts = [p.strip() for p in args.only.split(",") if p.strip()]
    targets: List[str] = []
    for part in raw_parts:
        key = normalize_event_key(part)
        if key == "all":
            targets = list(BUILDERS.keys())
            break
        elif key in BUILDERS:
            if key not in targets:
                targets.append(key)
        else:
            valid = ", ".join(["all"] + list(BUILDERS.keys()))
            print(f"[ERRO] Evento desconhecido: '{part}'. Validos: {valid}", file=sys.stderr)
            return 2

    print(f"Gerando {len(targets)} SFX de combate em: {OUT_DIR}\n")
    for name in targets:
        st = BUILDERS[name]()
        extra = f"loop_jump {st['loop_jump']:.5f}" if st["is_loop"] else f"onset {st['onset_ms']:4.2f}ms"
        print(
            f"[OK] {st['file']:28s} | {st['sr']}Hz | {st['duration_s']:5.3f}s | "
            f"{st['size_kb']:5.1f} KB | peak {st['peak_db']:6.2f} dBFS | "
            f"RMS {st['rms_db']:6.2f} dBFS | {extra}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
