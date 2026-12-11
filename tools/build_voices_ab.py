#!/usr/bin/env python3
"""Human Voice-Over Worldizing DSP Pipeline — Via A Only (Issue #19).

Processes authentic human voice recordings (`.m4a`, `.wav`, `.mp3`, `.ogg`, `.flac`)
for *Corrida do Caldo de Cana* (Godot 4.7.2) into 44.1 kHz stereo Ogg Vorbis assets in:
    corrida-caldo-de-cana/assets/audio/

Applies character-specific DSP so recordings blend organically into the 16-bit
Brazilian arcade world:
  - Noise gate + smart speech-onset trim (< 5 ms onset)
  - Executivo do Rodízio: playful 1.12x caricato speed/pitch lift, 115 Hz HPF,
    -2 dB @ 380 Hz, +3 dB @ 2.8 kHz, de-esser, 3.2:1 punchy compression,
    20% 22 kHz warm retro sheen, 14% stereo outdoor street ambience
  - Boss Crítico: 90 Hz HPF, +2.5 dB @ 185 Hz chest warmth, +2.2 dB @ 3.2 kHz
    diction presence, 6.5 kHz de-esser, 3.2:1 compression, 18% 22 kHz warm sheen,
    16% stereo pastelaria hall ambience (warmer/tender tail for `vo_boss_defeated`)

Usage:
    python tools/build_voices_ab.py --only executivo
    python tools/build_voices_ab.py --only boss --input-dir ./raw_boss_takes
    python tools/build_voices_ab.py --input-dir ./raw_voices --only all
    python tools/build_voices_ab.py --list
"""

from __future__ import annotations

import argparse
import math
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

SR = 44100
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = REPO_ROOT / "corrida-caldo-de-cana" / "assets" / "audio"
DEFAULT_INPUT_DIR = Path(
    r"C:\Users\nicho\.gemini\antigravity\brain\a8ff3fc1-b869-4eec-8a3f-7b14643d64ff\.user_uploaded"
)


@dataclass(frozen=True)
class VoiceSpec:
    key: str
    filename: str
    aliases: tuple[str, ...]
    character: str  # "executivo" | "boss" | "boss_defeated"
    line: str
    seed: int
    uploaded_hint: str | None = None


VOICE_SPECS: list[VoiceSpec] = [
    VoiceSpec(
        key="executivo_01",
        filename="vo_executivo_rodizio_01.ogg",
        aliases=("executivo_rodizio_01", "vo_executivo_rodizio_01", "executivo"),
        character="executivo",
        line="O cliente cancelou, pô! Agora é meu!",
        seed=1901,
        uploaded_hint="uploaded_media_5_1796937270517.m4a",
    ),
    VoiceSpec(
        key="executivo_02",
        filename="vo_executivo_rodizio_02.ogg",
        aliases=("executivo_rodizio_02", "vo_executivo_rodizio_02", "executivo"),
        character="executivo",
        line="Me dê, me dê, eu quero!",
        seed=1902,
        uploaded_hint="uploaded_media_1_1796928685489.m4a",
    ),
    VoiceSpec(
        key="executivo_03",
        filename="vo_executivo_rodizio_03.ogg",
        aliases=("executivo_rodizio_03", "vo_executivo_rodizio_03", "executivo"),
        character="executivo",
        line="Pode passar, viu! Eu tô aceitando!",
        seed=1909,
        uploaded_hint="uploaded_media_3_1796928685489.m4a",
    ),
    VoiceSpec(
        key="executivo_04",
        filename="vo_executivo_rodizio_04.ogg",
        aliases=("executivo_rodizio_04", "vo_executivo_rodizio_04", "executivo"),
        character="executivo",
        line="Sai da frente que a entrega é prioritária!",
        seed=1910,
        uploaded_hint="uploaded_media_2_1796937270517.m4a",
    ),
    VoiceSpec(
        key="executivo_05",
        filename="vo_executivo_rodizio_05.ogg",
        aliases=("executivo_rodizio_05", "vo_executivo_rodizio_05", "executivo"),
        character="executivo",
        line="Tô na correria, irmão! Passa o pastel!",
        seed=1911,
        uploaded_hint="uploaded_media_3_1796937270517.m4a",
    ),
    VoiceSpec(
        key="boss_intro",
        filename="vo_boss_intro.ogg",
        aliases=("vo_boss_intro", "boss"),
        character="boss",
        line="Atrasado?! Vergonha da profisson!",
        seed=1903,
        uploaded_hint="uploaded_media_3_1796931057217.m4a",
    ),
    VoiceSpec(
        key="boss_charge",
        filename="vo_boss_charge.ogg",
        aliases=("boss_charge_vo", "vo_boss_charge", "boss"),
        character="boss",
        line="Inaceitável!",
        seed=1904,
        uploaded_hint="uploaded_media_0_1796931057217.m4a",
    ),
    VoiceSpec(
        key="boss_charge_02",
        filename="vo_boss_charge_02.ogg",
        aliases=("vo_boss_charge_02", "boss"),
        character="boss",
        line="Falta temperro!",
        seed=1905,
        uploaded_hint="uploaded_media_1_1796931057217.m4a",
    ),
    VoiceSpec(
        key="boss_plates",
        filename="vo_boss_plates.ogg",
        aliases=("boss_plates_vo", "vo_boss_plates", "boss"),
        character="boss",
        line="Onde está meu pedido?!",
        seed=1906,
        uploaded_hint="uploaded_media_2_1796931057217.m4a",
    ),
    VoiceSpec(
        key="boss_plates_02",
        filename="vo_boss_plates_02.ogg",
        aliases=("vo_boss_plates_02", "boss"),
        character="boss",
        line="Prato vazio?! Cadê meu pastel?!",
        seed=1907,
        uploaded_hint="uploaded_media_2_1796933019036.m4a",
    ),
    VoiceSpec(
        key="boss_plates_03",
        filename="vo_boss_plates_03.ogg",
        aliases=("vo_boss_plates_03", "boss"),
        character="boss",
        line="Que decepção! Falta crocância nisso aí!",
        seed=1912,
        uploaded_hint="uploaded_media_3_1796933019036.m4a",
    ),
    VoiceSpec(
        key="boss_defeated",
        filename="vo_boss_defeated.ogg",
        aliases=("boss_defeated_vo", "vo_boss_defeated", "boss"),
        character="boss_defeated",
        line="Hmm... crocante... magnifique!",
        seed=1908,
        uploaded_hint="uploaded_media_6_1796930161247.m4a",
    ),
    VoiceSpec(
        key="tiozao_01",
        filename="vo_tiozao_01.ogg",
        aliases=("tiozao_attack", "vo_tiozao_01", "tiozao"),
        character="tiozao",
        line="Toma uma gelada!",
        seed=1921,
        uploaded_hint="uploaded_media_0_1796939219299.m4a",
    ),
    VoiceSpec(
        key="tiozao_02",
        filename="vo_tiozao_02.ogg",
        aliases=("tiozao_attack", "vo_tiozao_02", "tiozao"),
        character="tiozao",
        line="Happy hour, tô chegando!",
        seed=1922,
        uploaded_hint="uploaded_media_1_1796939219299.m4a",
    ),
    VoiceSpec(
        key="tiozao_03",
        filename="vo_tiozao_03.ogg",
        aliases=("tiozao_attack", "vo_tiozao_03", "tiozao"),
        character="tiozao",
        line="Haha! Hoje o Brasil ganha!",
        seed=1923,
        uploaded_hint="uploaded_media_2_1796939219299.m4a",
    ),
    VoiceSpec(
        key="tiozao_04",
        filename="vo_tiozao_04.ogg",
        aliases=("tiozao_attack", "vo_tiozao_04", "tiozao"),
        character="tiozao",
        line="Me dá a bebida aí!",
        seed=1924,
        uploaded_hint="uploaded_media_3_1796939219299.m4a",
    ),
    VoiceSpec(
        key="tiozao_05",
        filename="vo_tiozao_05.ogg",
        aliases=("tiozao_attack", "vo_tiozao_05", "tiozao"),
        character="tiozao",
        line="Eu vou beber, cair e levantar!",
        seed=1925,
        uploaded_hint="uploaded_media_4_1796939219299.m4a",
    ),
    VoiceSpec(
        key="tiozao_06",
        filename="vo_tiozao_06.ogg",
        aliases=("tiozao_attack", "vo_tiozao_06", "tiozao"),
        character="tiozao",
        line="Se é você que vai pagar, eu tô dentro!",
        seed=1926,
        uploaded_hint="uploaded_media_5_1796939219299.m4a",
    ),
    VoiceSpec(
        key="crianca_01",
        filename="vo_crianca_01.ogg",
        aliases=("crianca_attack", "vo_crianca_01", "crianca"),
        character="crianca",
        line="Mó fome, tio! Me dá o pastel!",
        seed=1931,
        uploaded_hint="uploaded_media_1_1796940400303.m4a",
    ),
    VoiceSpec(
        key="crianca_02",
        filename="vo_crianca_02.ogg",
        aliases=("crianca_attack", "vo_crianca_02", "crianca"),
        character="crianca",
        line="Ô tio, era só um pastelzinho agora!",
        seed=1932,
        uploaded_hint="uploaded_media_4_1796940400303.m4a",
    ),
    VoiceSpec(
        key="crianca_03",
        filename="vo_crianca_03.ogg",
        aliases=("crianca_attack", "vo_crianca_03", "crianca"),
        character="crianca",
        line="Ô tio, me dá o pastel!",
        seed=1933,
        uploaded_hint="uploaded_media_6_1796940400303.m4a",
    ),
    VoiceSpec(
        key="crianca_04",
        filename="vo_crianca_04.ogg",
        aliases=("crianca_attack", "vo_crianca_04", "crianca"),
        character="crianca",
        line="Tio, tio, tio, tio, pastel, pastel, pastel!",
        seed=1934,
        uploaded_hint="uploaded_media_9_1796940400303.m4a",
    ),
    VoiceSpec(
        key="crianca_05",
        filename="vo_crianca_05.ogg",
        aliases=("crianca_attack", "vo_crianca_05", "crianca"),
        character="crianca",
        line="Tio, tio, tio! Pastel!",
        seed=1935,
        uploaded_hint="uploaded_media_10_1796940400303.m4a",
    ),
]


# ---------------------------------------------------------------------------
# DSP Building Blocks
# ---------------------------------------------------------------------------

def db_to_lin(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def lin_to_db(val: float) -> float:
    return float(20.0 * np.log10(max(float(val), 1e-12)))


def butter_filter(
    x: np.ndarray,
    cutoff: float | tuple[float, float],
    btype: str,
    order: int = 2,
    sr: int = SR,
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
    return signal.sosfilt(sos, x, axis=0)


def biquad_peaking(
    x: np.ndarray,
    freq_hz: float,
    gain_db: float,
    q: float = 1.0,
    sr: int = SR,
) -> np.ndarray:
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


def resample_to_sr(x: np.ndarray, src_sr: int, dst_sr: int = SR) -> np.ndarray:
    if src_sr == dst_sr:
        return x.astype(np.float64, copy=True)
    g = math.gcd(int(src_sr), int(dst_sr))
    return signal.resample_poly(x.astype(np.float64), dst_sr // g, int(src_sr) // g, axis=0)


def soft_saturate(x: np.ndarray, drive: float = 1.25) -> np.ndarray:
    return np.tanh(x * drive) / math.tanh(drive)


def smooth_envelope(abs_x: np.ndarray, attack_ms: float, release_ms: float, sr: int = SR) -> np.ndarray:
    """Fast one-pole RMS envelope follower (block-vectorized in 2ms hops)."""
    hop = max(1, int(round(0.002 * sr)))
    n = len(abs_x)
    n_blocks = (n + hop - 1) // hop
    padded = np.zeros(n_blocks * hop, dtype=np.float64)
    padded[:n] = abs_x
    block_rms = np.sqrt(np.mean(padded.reshape(n_blocks, hop) ** 2, axis=1))

    att_a = math.exp(-hop / max(1.0, attack_ms * sr / 1000.0))
    rel_a = math.exp(-hop / max(1.0, release_ms * sr / 1000.0))
    env_b = np.zeros(n_blocks, dtype=np.float64)
    cur = 0.0
    for i in range(n_blocks):
        v = float(block_rms[i])
        coeff = att_a if v > cur else rel_a
        cur = coeff * cur + (1.0 - coeff) * v
        env_b[i] = cur

    idx_b = np.arange(n_blocks, dtype=np.float64) * hop + hop * 0.5
    idx_s = np.arange(n, dtype=np.float64)
    return np.interp(idx_s, idx_b, env_b)


def apply_noise_gate(mono: np.ndarray, thresh_db: float = -40.0, floor_db: float = -24.0) -> np.ndarray:
    """Smooth downward expander for microphone/phone recordings."""
    env = smooth_envelope(np.abs(mono), attack_ms=4.0, release_ms=65.0)
    env_db = 20.0 * np.log10(np.maximum(env, 1e-9))
    knee = 6.0
    below = np.clip((thresh_db - env_db) / knee, 0.0, 1.0)
    gain_db = below * floor_db
    return mono * (10.0 ** (gain_db / 20.0))


def trim_author_speech(
    mono: np.ndarray,
    onset_rms_db: float = -25.0,
    tail_rms_db: float = -34.0,
    sample_thresh_db: float = -42.0,
) -> np.ndarray:
    """Trim phone/mic dead silence & quiet pre-speech breath while keeping < 5ms crisp onset."""
    pk = float(np.max(np.abs(mono)))
    if pk <= 1e-12:
        return mono
    env = smooth_envelope(np.abs(mono), attack_ms=4.0, release_ms=18.0)
    env_pk = float(np.max(env)) + 1e-12

    onset_hits = np.flatnonzero(env >= env_pk * db_to_lin(onset_rms_db))
    tail_hits = np.flatnonzero(env >= env_pk * db_to_lin(tail_rms_db))
    if len(onset_hits) == 0 or len(tail_hits) == 0:
        active = np.flatnonzero(np.abs(mono) >= pk * db_to_lin(sample_thresh_db))
        if len(active) == 0:
            return mono
        s0 = max(0, int(active[0]) - int(round(0.0015 * SR)))
        s1 = min(len(mono), int(active[-1]) + int(round(0.020 * SR)))
        return mono[s0:s1].copy()

    s0_core = int(onset_hits[0])
    lookback = int(round(0.018 * SR))
    win_start = max(0, s0_core - lookback)
    sub_hits = np.flatnonzero(np.abs(mono[win_start : s0_core + 1]) >= pk * db_to_lin(sample_thresh_db))
    s0 = win_start + int(sub_hits[0]) if len(sub_hits) > 0 else s0_core
    s0 = max(0, s0 - int(round(0.0015 * SR)))

    s1 = min(len(mono), int(tail_hits[-1]) + int(round(0.045 * SR)))
    return mono[s0:s1].copy()


def apply_caricato_speed(mono: np.ndarray, speed: float = 1.12) -> np.ndarray:
    """Clean polyphase speed/pitch boost for playful, snappier caricato arcade voice."""
    if abs(speed - 1.0) < 1e-3:
        return mono
    down = int(round(speed * 100.0))
    up = 100
    g = math.gcd(up, down)
    return signal.resample_poly(mono.astype(np.float64), up // g, down // g)


def apply_compressor(
    mono: np.ndarray,
    thresh_db: float = -18.0,
    ratio: float = 3.0,
    attack_ms: float = 7.0,
    release_ms: float = 75.0,
    makeup_db: float = 3.0,
) -> np.ndarray:
    """Smooth broadcast/character speech compressor."""
    env = smooth_envelope(np.abs(mono), attack_ms=attack_ms, release_ms=release_ms)
    env_db = 20.0 * np.log10(np.maximum(env, 1e-9))
    over_db = np.maximum(0.0, env_db - thresh_db)
    gr_db = -over_db * (1.0 - 1.0 / ratio)
    gain = 10.0 ** ((gr_db + makeup_db) / 20.0)
    return mono * gain


def apply_deesser(mono: np.ndarray, center_hz: float = 6500.0, thresh_db: float = -24.0, max_cut_db: float = 5.5) -> np.ndarray:
    """Gentle dynamic sibilance tamer around 6.5 kHz."""
    sib = butter_filter(mono, (center_hz * 0.78, min(center_hz * 1.32, SR * 0.44)), "bandpass", order=2)
    env = smooth_envelope(np.abs(sib), attack_ms=2.0, release_ms=35.0)
    env_db = 20.0 * np.log10(np.maximum(env, 1e-9))
    over = np.maximum(0.0, env_db - thresh_db)
    cut_db = np.minimum(max_cut_db, over * 0.65)
    att = 1.0 - (10.0 ** (-cut_db / 20.0))
    out = mono - sib * att
    return biquad_peaking(out, freq_hz=center_hz, gain_db=-1.5, q=1.4)


def apply_16bit_warm_sheen(mono: np.ndarray, wet_mix: float = 0.20, sat_drive: float = 1.22) -> np.ndarray:
    """Subtle 22.05 kHz downsample-interpolation texture + warm analog soft-clip."""
    pk = float(np.max(np.abs(mono))) + 1e-12
    norm = mono / pk
    pre = butter_filter(norm, 9400.0, "lowpass", order=3)
    down = pre[::2]
    down = soft_saturate(down, drive=sat_drive)
    idx_d = np.arange(len(down), dtype=np.float64) * 2.0
    idx_u = np.arange(len(norm), dtype=np.float64)
    up = np.interp(idx_u, idx_d, down)
    up = butter_filter(up, 8200.0, "lowpass", order=2)
    blended = (1.0 - wet_mix) * soft_saturate(norm, drive=1.08) + wet_mix * up
    return blended * pk


def apply_diegetic_room(
    mono: np.ndarray,
    rng: np.random.Generator,
    wet_mix: float = 0.15,
    rt_decay_s: float = 0.048,
    bp_hz: tuple[float, float] = (380.0, 3600.0),
    ir_dur_s: float = 0.18,
    early_taps: list[tuple[float, float, float]] | None = None,
) -> np.ndarray:
    """Convolve mono voice with short stereo diegetic street/pastelaria ambience."""
    ir_len = int(round(ir_dur_s * SR))
    t_ir = np.arange(ir_len, dtype=np.float64) / SR
    ir = np.zeros((ir_len, 2), dtype=np.float64)

    if early_taps is None:
        early_taps = [
            (0.0085, 0.44, 0.24),
            (0.0142, 0.22, 0.40),
            (0.0218, 0.30, 0.19),
            (0.0296, 0.16, 0.29),
            (0.0385, 0.19, 0.14),
        ]
    for td, gl, gr in early_taps:
        k = int(round(td * SR))
        if k < ir_len:
            ir[k, 0] += gl
            ir[k, 1] += gr

    diff_l = rng.standard_normal(ir_len) * np.exp(-t_ir / rt_decay_s) * (t_ir >= 0.011)
    diff_r = rng.standard_normal(ir_len) * np.exp(-t_ir / (rt_decay_s * 1.06)) * (t_ir >= 0.013)
    diff = butter_filter(np.stack([diff_l, diff_r], axis=-1), bp_hz, "bandpass", order=2)
    ir += diff * 0.22
    ir /= np.sqrt(np.sum(ir**2, axis=0, keepdims=True)) + 1e-12

    tail_pad = int(round(min(0.09, rt_decay_s * 1.5) * SR))
    dry_padded = np.concatenate([mono, np.zeros(tail_pad, dtype=np.float64)])
    wet_l = signal.fftconvolve(dry_padded, ir[:, 0], mode="full")[: len(dry_padded)]
    wet_r = signal.fftconvolve(dry_padded, ir[:, 1], mode="full")[: len(dry_padded)]

    dry_st = np.stack([dry_padded, dry_padded], axis=-1)
    wet_st = np.stack([wet_l, wet_r], axis=-1)
    return (1.0 - wet_mix) * dry_st + wet_mix * wet_st


def process_character_voice(
    raw_audio: np.ndarray,
    src_sr: int,
    spec: VoiceSpec,
    author_speed: float = 1.12,
) -> np.ndarray:
    """Full Character Voice Worldizing DSP Chain for authentic human recordings."""
    rng = np.random.default_rng(spec.seed)

    mono = raw_audio.mean(axis=1) if raw_audio.ndim == 2 else raw_audio.astype(np.float64)
    mono = resample_to_sr(mono, src_sr, SR)
    mono -= float(np.mean(mono))

    mono = butter_filter(mono, 95.0, "highpass", order=2)
    mono = apply_noise_gate(mono, thresh_db=-40.0, floor_db=-24.0)
    mono = trim_author_speech(mono, onset_rms_db=-25.0, tail_rms_db=-34.0, sample_thresh_db=-42.0)

    if spec.character == "executivo" and author_speed != 1.0:
        mono = apply_caricato_speed(mono, speed=author_speed)
    elif spec.character == "boss_defeated":
        # Gentle -4% deeper velvety Anton Ego warmth
        mono = apply_caricato_speed(mono, speed=0.96)
    elif spec.character == "tiozao":
        # Deeper gravelly Brazilian barbecue uncle gravitas (-6%)
        mono = apply_caricato_speed(mono, speed=0.94)
    elif spec.character == "crianca":
        # Bright playful kid pitch/speed lift (+22%)
        mono = apply_caricato_speed(mono, speed=1.22)

    pk0 = float(np.max(np.abs(mono)))
    if pk0 > 1e-12:
        mono *= db_to_lin(-3.0) / pk0

    if spec.character == "executivo":
        mono = butter_filter(mono, 115.0, "highpass", order=2)
        mono = biquad_peaking(mono, freq_hz=380.0, gain_db=-2.0, q=1.1)
        mono = biquad_peaking(mono, freq_hz=2800.0, gain_db=3.0, q=1.0)
        mono = apply_deesser(mono, center_hz=6800.0, thresh_db=-23.0, max_cut_db=4.0)
        mono = apply_compressor(mono, thresh_db=-18.5, ratio=3.2, attack_ms=6.0, release_ms=68.0, makeup_db=3.8)
        mono = apply_16bit_warm_sheen(mono, wet_mix=0.20, sat_drive=1.26)
        st = apply_diegetic_room(
            mono,
            rng=rng,
            wet_mix=0.14,
            rt_decay_s=0.036,
            bp_hz=(420.0, 3900.0),
            ir_dur_s=0.14,
            early_taps=[
                (0.0080, 0.42, 0.24),
                (0.0155, 0.20, 0.36),
                (0.0245, 0.25, 0.18),
                (0.0330, 0.14, 0.22),
            ],
        )
        target_peak_db = -2.15
        fade_out_ms = 14.0
        hpf_final = 110.0

    elif spec.character == "tiozao":
        mono = butter_filter(mono, 82.0, "highpass", order=2)
        mono = biquad_peaking(mono, freq_hz=155.0, gain_db=3.2, q=0.9)
        mono = biquad_peaking(mono, freq_hz=2400.0, gain_db=2.2, q=1.0)
        mono = apply_deesser(mono, center_hz=6500.0, thresh_db=-24.0, max_cut_db=4.5)
        mono = apply_compressor(mono, thresh_db=-18.0, ratio=3.2, attack_ms=7.0, release_ms=78.0, makeup_db=3.5)
        mono = apply_16bit_warm_sheen(mono, wet_mix=0.18, sat_drive=1.32)
        st = apply_diegetic_room(
            mono,
            rng=rng,
            wet_mix=0.14,
            rt_decay_s=0.038,
            bp_hz=(380.0, 3600.0),
            ir_dur_s=0.15,
            early_taps=[
                (0.0082, 0.42, 0.24),
                (0.0158, 0.20, 0.36),
                (0.0250, 0.25, 0.18),
                (0.0340, 0.14, 0.22),
            ],
        )
        target_peak_db = -1.70
        fade_out_ms = 14.0
        hpf_final = 80.0

    elif spec.character == "crianca":
        mono = butter_filter(mono, 140.0, "highpass", order=2)
        mono = biquad_peaking(mono, freq_hz=420.0, gain_db=-2.2, q=1.1)
        mono = biquad_peaking(mono, freq_hz=3200.0, gain_db=2.8, q=1.0)
        mono = apply_deesser(mono, center_hz=6800.0, thresh_db=-23.0, max_cut_db=4.5)
        mono = apply_compressor(mono, thresh_db=-18.5, ratio=3.0, attack_ms=5.0, release_ms=65.0, makeup_db=3.5)
        mono = apply_16bit_warm_sheen(mono, wet_mix=0.18, sat_drive=1.20)
        st = apply_diegetic_room(
            mono,
            rng=rng,
            wet_mix=0.14,
            rt_decay_s=0.036,
            bp_hz=(450.0, 4200.0),
            ir_dur_s=0.14,
            early_taps=[
                (0.0080, 0.42, 0.24),
                (0.0155, 0.20, 0.36),
                (0.0245, 0.25, 0.18),
                (0.0330, 0.14, 0.22),
            ],
        )
        target_peak_db = -2.00
        fade_out_ms = 14.0
        hpf_final = 135.0

    elif spec.character == "boss_defeated":
        mono = butter_filter(mono, 88.0, "highpass", order=2)
        mono = biquad_peaking(mono, freq_hz=160.0, gain_db=3.0, q=0.9)
        mono = biquad_peaking(mono, freq_hz=2900.0, gain_db=1.7, q=1.0)
        mono = apply_deesser(mono, center_hz=6500.0, thresh_db=-25.0, max_cut_db=5.0)
        mono = apply_compressor(mono, thresh_db=-19.0, ratio=2.7, attack_ms=9.0, release_ms=95.0, makeup_db=3.0)
        mono = apply_16bit_warm_sheen(mono, wet_mix=0.16, sat_drive=1.18)
        st = apply_diegetic_room(
            mono,
            rng=rng,
            wet_mix=0.20,
            rt_decay_s=0.072,
            bp_hz=(320.0, 3200.0),
            ir_dur_s=0.25,
            early_taps=[
                (0.0095, 0.44, 0.26),
                (0.0172, 0.24, 0.42),
                (0.0265, 0.30, 0.20),
                (0.0370, 0.18, 0.28),
                (0.0490, 0.16, 0.14),
            ],
        )
        target_peak_db = -2.00
        fade_out_ms = 24.0
        hpf_final = 85.0

    else:  # "boss" (theatrical French Chef Jacquin)
        mono = butter_filter(mono, 90.0, "highpass", order=2)
        mono = biquad_peaking(mono, freq_hz=175.0, gain_db=2.5, q=0.9)
        mono = biquad_peaking(mono, freq_hz=1450.0, gain_db=2.2, q=1.1)
        mono = biquad_peaking(mono, freq_hz=3200.0, gain_db=2.2, q=1.0)
        mono = apply_deesser(mono, center_hz=6500.0, thresh_db=-24.0, max_cut_db=5.5)
        mono = apply_compressor(mono, thresh_db=-17.5, ratio=3.2, attack_ms=7.0, release_ms=80.0, makeup_db=3.5)
        mono = apply_16bit_warm_sheen(mono, wet_mix=0.18, sat_drive=1.22)
        st = apply_diegetic_room(
            mono,
            rng=rng,
            wet_mix=0.16,
            rt_decay_s=0.050,
            bp_hz=(350.0, 3500.0),
            ir_dur_s=0.19,
            early_taps=[
                (0.0090, 0.44, 0.26),
                (0.0160, 0.24, 0.40),
                (0.0250, 0.30, 0.20),
                (0.0355, 0.17, 0.27),
                (0.0450, 0.15, 0.14),
            ],
        )
        target_peak_db = -1.85
        fade_out_ms = 14.0
        hpf_final = 88.0

    st = butter_filter(st, hpf_final, "highpass", order=2)
    st -= np.mean(st, axis=0, keepdims=True)

    pk_pre = float(np.max(np.abs(st)))
    if pk_pre > 1e-12:
        st = soft_saturate(st / pk_pre, drive=1.12) * pk_pre

    n = len(st)
    fi = min(n // 4, max(8, int(round(1.5 * SR / 1000.0))))
    fo = min(n // 2, max(16, int(round(fade_out_ms * SR / 1000.0))))
    st[:fi] *= (0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fi))))[:, None]
    st[-fo:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fo))))[:, None]
    st[-1] = 0.0

    peak = float(np.max(np.abs(st)))
    if peak > 1e-12:
        st *= db_to_lin(target_peak_db) / peak
    return np.clip(st, -0.96, 0.96)


# ---------------------------------------------------------------------------
# Audio I/O & CLI
# ---------------------------------------------------------------------------

def read_audio_any_format(path: Path) -> tuple[np.ndarray, int]:
    """Read WAV/MP3/OGG/FLAC via soundfile, falling back cleanly to imageio-ffmpeg for M4A/AAC."""
    if path.suffix.lower() not in (".m4a", ".aac", ".mp4", ".webm", ".wma"):
        try:
            data, sr = sf.read(str(path), dtype="float64")
            return data, int(sr)
        except Exception:
            pass

    try:
        import imageio_ffmpeg

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise RuntimeError(
            f"Cannot decode {path.name}: install imageio-ffmpeg (`pip install --user imageio-ffmpeg`)."
        ) from exc

    with tempfile.TemporaryDirectory() as td:
        tmp_wav = Path(td) / "decoded.wav"
        subprocess.run(
            [ffmpeg_exe, "-y", "-i", str(path), "-ac", "1", "-ar", str(SR), str(tmp_wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        data, sr = sf.read(str(tmp_wav), dtype="float64")
        return data, int(sr)


def find_author_source(input_dir: Path, spec: VoiceSpec) -> Path | None:
    stem = spec.filename.removesuffix(".ogg")
    exts = (".wav", ".m4a", ".mp3", ".ogg", ".flac", ".aac", ".aiff")
    candidates = [stem, spec.key, *[a for a in spec.aliases if a not in ("executivo", "boss")]]
    for name in candidates:
        for ext in exts:
            p = input_dir / f"{name}{ext}"
            if p.exists():
                return p
    if spec.uploaded_hint:
        hint_path = input_dir / spec.uploaded_hint
        if hint_path.exists():
            return hint_path
    return None


def measure_onset_ms(audio: np.ndarray, thresh_db: float = -35.0) -> float:
    mono = np.max(np.abs(audio), axis=1) if audio.ndim == 2 else np.abs(audio)
    pk = float(np.max(mono))
    if pk <= 1e-12:
        return 999.0
    hits = np.flatnonzero(mono >= pk * db_to_lin(thresh_db))
    return (float(hits[0]) / SR * 1000.0) if len(hits) > 0 else 999.0


def resolve_targets(only_arg: str) -> list[VoiceSpec]:
    tokens = [t.strip().lower() for t in only_arg.split(",") if t.strip()]
    if not tokens or "all" in tokens:
        return list(VOICE_SPECS)

    selected: list[VoiceSpec] = []
    seen: set[str] = set()
    for tok in tokens:
        matched = [
            spec
            for spec in VOICE_SPECS
            if (
                tok == spec.key.lower()
                or tok == spec.filename.lower()
                or tok == spec.filename.removesuffix(".ogg").lower()
                or tok in [a.lower() for a in spec.aliases]
            )
        ]
        if not matched:
            valid = ", ".join(s.key for s in VOICE_SPECS)
            raise SystemExit(f"Unknown voice id '{tok}'. Valid keys: {valid}, executivo, boss, all")
        for spec in matched:
            if spec.key not in seen:
                seen.add(spec.key)
                selected.append(spec)
    return selected


def run_pipeline(args: argparse.Namespace) -> int:
    targets = resolve_targets(args.only)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Processing {len(targets)} Via A voice asset(s) from {args.input_dir} -> {args.out_dir}\n")
    print(f"{'File':28s} {'Source':34s} {'Dur(s)':>6s} {'KB':>6s} {'Peak':>7s} {'RMS':>7s} {'Onset':>8s}")
    print("-" * 102)

    for spec in targets:
        out_path = args.out_dir / spec.filename
        src_file = find_author_source(args.input_dir, spec)
        if src_file is None:
            print(f"{spec.filename:28s} [SKIPPED — no source recording found]")
            continue

        raw, src_sr = read_audio_any_format(src_file)
        audio = process_character_voice(raw, int(src_sr), spec, author_speed=args.author_speed)
        if not np.all(np.isfinite(audio)):
            raise RuntimeError(f"Non-finite samples detected in {spec.filename}")

        sf.write(str(out_path), audio.astype(np.float32), SR, format="OGG", subtype="VORBIS")

        rb, rb_sr = sf.read(str(out_path), dtype="float64")
        assert rb_sr == SR, f"Sample rate mismatch for {spec.filename}: {rb_sr}"
        dur_s = len(rb) / rb_sr
        size_kb = out_path.stat().st_size / 1024.0
        peak_db = lin_to_db(float(np.max(np.abs(rb))))
        rms_db = lin_to_db(float(np.sqrt(np.mean(rb**2))))
        onset_ms = measure_onset_ms(rb)
        print(
            f"{spec.filename:28s} {src_file.name:34s} {dur_s:6.3f} {size_kb:6.1f} {peak_db:7.2f} {rms_db:7.2f} {onset_ms:6.2f}ms"
        )

    print("\nDone.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Process authentic human (Via A) voice-over OGG assets (Issue #19)."
    )
    parser.add_argument(
        "--source",
        choices=("author",),
        default="author",
        help="Voice source (Via A human recordings only).",
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=DEFAULT_INPUT_DIR,
        help=f"Input directory containing Via A recordings (default: {DEFAULT_INPUT_DIR})",
    )
    parser.add_argument(
        "--only",
        default="all",
        help="Process 'all' or comma-separated voice ID(s)/filename(s)/groups ('executivo', 'boss').",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help=f"Output directory (default: {DEFAULT_OUT_DIR})",
    )
    parser.add_argument(
        "--author-speed",
        type=float,
        default=1.12,
        help="Caricato speed/pitch boost multiplier for Executivo recordings (default: 1.12).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all 11 voice IDs, filenames, and lines.",
    )
    args = parser.parse_args()

    if args.list:
        for s in VOICE_SPECS:
            print(f"{s.key:16s} -> {s.filename:28s} [{s.character:13s}] \"{s.line}\"")
        return 0

    return run_pipeline(args)


if __name__ == "__main__":
    raise SystemExit(main())
