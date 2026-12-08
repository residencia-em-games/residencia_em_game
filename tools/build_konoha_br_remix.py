"""
Motor de Remix Brasileiro Suave (Background Loop) — Afternoon of Konoha
=======================================================================
Gera versões limpas, leves e respiráveis de música de fundo (BGM) para
`Corrida do Caldo de Cana`, mantendo espaço livre para os SFX de gameplay
e margem confortável para a aceleração de 1.18x no estado Turbo (25s):

1. bgm_corrida_piseiro_16bit.ogg  (108.0 BPM -> ~127 BPM no Turbo, 20 compassos = ~44.4s)
2. bgm_menu_manha.ogg             (102.0 BPM, 8 compassos = ~18.8s, clima calmo de manhã)

Arranjo limpo brasileiro: flauta/shamisen original nítida + surdo/zabumba suave
+ pandeiro leve swingado + cavaquinho arejado + triângulo delicado + baixo redondo.

Uso:
    python tools/build_konoha_br_remix.py
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import numpy as np
import scipy.signal as sig
import soundfile as sf

SR: int = 44100
ORIG_BPM: float = 98.0
ORIG_BAR0_SEC: float = 1.1880
ORIG_BAR_SEC: float = 4.0 * 60.0 / ORIG_BPM  # 2.44897959s

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "corrida-caldo-de-cana", "assets", "audio")
DEFAULT_SOURCE = r"C:\Users\nicho\Downloads\Naruto - Afternoon of Konoha.mp3"

NOTE_OFFSETS = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4,
    "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8,
    "A": 9, "A#": 10, "Bb": 10, "B": 11,
}


def note_freq(name: str) -> float:
    if len(name) >= 3 and name[1] in ("#", "b"):
        pitch, octave = name[:2], int(name[2:])
    else:
        pitch, octave = name[:1], int(name[1:])
    midi = (octave + 1) * 12 + NOTE_OFFSETS[pitch]
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


# =============================================================================
# Phase Vocoder Mid/Side (Time-Stretch limpo mantendo afinação original)
# =============================================================================

def _phase_vocoder_mono(x: np.ndarray, speed_ratio: float, nperseg: int = 2048, hop_a: int = 512) -> np.ndarray:
    if abs(speed_ratio - 1.0) < 1e-4:
        return x.copy()

    noverlap = nperseg - hop_a
    _, _, Z = sig.stft(x, fs=SR, window="hann", nperseg=nperseg, noverlap=noverlap, boundary="zeros")
    n_bins, n_frames = Z.shape

    time_steps = np.arange(0.0, n_frames - 1.001, speed_ratio, dtype=np.float64)
    Z_out = np.zeros((n_bins, len(time_steps)), dtype=np.complex128)

    omega = 2.0 * np.pi * np.arange(n_bins, dtype=np.float64) * hop_a / nperseg
    phase_acc = np.angle(Z[:, 0]).astype(np.float64)

    for idx, t in enumerate(time_steps):
        k = int(math.floor(t))
        frac = t - k
        c0 = Z[:, k]
        c1 = Z[:, k + 1]
        mag = (1.0 - frac) * np.abs(c0) + frac * np.abs(c1)
        if idx == 0:
            Z_out[:, 0] = mag * np.exp(1j * phase_acc)
            continue
        dp = np.angle(c1) - np.angle(c0) - omega
        dp = dp - 2.0 * np.pi * np.round(dp / (2.0 * np.pi))
        phase_acc += omega + dp
        Z_out[:, idx] = mag * np.exp(1j * phase_acc)

    _, y = sig.istft(Z_out, fs=SR, window="hann", nperseg=nperseg, noverlap=noverlap, boundary=True)
    return y.astype(np.float64)


def stretch_stereo_segment(seg: np.ndarray, target_len: int, orig_bpm: float, target_bpm: float) -> np.ndarray:
    ratio = target_bpm / orig_bpm
    mid = 0.5 * (seg[:, 0] + seg[:, 1])
    side = 0.5 * (seg[:, 0] - seg[:, 1])
    mid_s = _phase_vocoder_mono(mid, ratio)
    side_s = _phase_vocoder_mono(side, ratio)
    n = min(len(mid_s), len(side_s))
    out = np.stack([mid_s[:n] + side_s[:n], mid_s[:n] - side_s[:n]], axis=1)
    if len(out) < target_len:
        out = np.pad(out, ((0, target_len - len(out)), (0, 0)))
    return out[:target_len]


def _peaking_eq_sos(center_hz: float, gain_db: float, q: float = 0.9) -> np.ndarray:
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * center_hz / SR
    alpha = math.sin(w0) / (2.0 * q)
    b0 = 1.0 + alpha * a
    b1 = -2.0 * math.cos(w0)
    b2 = 1.0 - alpha * a
    a0 = 1.0 + alpha / a
    a1 = -2.0 * math.cos(w0)
    a2 = 1.0 - alpha / a
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def sculpt_original_stem(stem: np.ndarray, hp_hz: float = 185.0, presence_db: float = 1.5) -> np.ndarray:
    """Limpeza gentil dos subgraves antigos mantendo o calor natural da flauta/shamisen."""
    sos_hp = sig.butter(3, hp_hz, btype="highpass", fs=SR, output="sos")
    sos_lp = sig.butter(2, 12500.0, btype="lowpass", fs=SR, output="sos")
    sos_pk = _peaking_eq_sos(1600.0, presence_db, q=0.85)
    out = np.empty_like(stem)
    for ch in range(2):
        y = sig.sosfiltfilt(sos_hp, stem[:, ch])
        y = sig.sosfilt(sos_pk, y)
        y = sig.sosfilt(sos_lp, y)
        out[:, ch] = y
    return out


# =============================================================================
# Instrumentos Brasileiros Suaves & Limpos (Mix de Background)
# =============================================================================

def synth_soft_surdo(muted: bool = False, vel: float = 0.65) -> np.ndarray:
    """Surdo/Zabumba leve e redondo — marcação macia sem peso de paredão."""
    dur = 0.16 if muted else 0.34
    decay = 0.055 if muted else 0.14
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = (64.0 if muted else 56.0) + 28.0 * np.exp(-t / 0.022)
    body = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * np.exp(-t / decay)
    return body * (vel * 0.34)


def synth_soft_pandeiro(kind: str = "tip", vel: float = 0.65, seed: int = 31) -> np.ndarray:
    """Pandeiro delicado e arejado (samba/baião de calçada)."""
    rng = np.random.default_rng(seed)
    if kind == "thumb":
        n = int(0.13 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        f = 92.0 + 55.0 * np.exp(-t / 0.020)
        skin = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.052) * 0.65
        jingle = sig.sosfilt(sig.butter(2, [4800, 10000], "bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
        return (skin + jingle * np.exp(-t / 0.030) * 0.18) * (vel * 0.25)
    if kind == "slap":
        n = int(0.095 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        skin = np.sin(2.0 * np.pi * 230.0 * t) * np.exp(-t / 0.014) * 0.40
        slap_n = sig.sosfilt(sig.butter(2, [1500, 7500], "bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
        return (skin + slap_n * np.exp(-t / 0.022) * 0.55) * (vel * 0.24)
    n = int(0.065 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    jingle = sig.sosfilt(sig.butter(2, [5500, 11500], "bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    return jingle * np.exp(-t / 0.018) * (vel * 0.13)


def synth_soft_triangle(open_ring: bool = False, vel: float = 0.55) -> np.ndarray:
    dur = 0.20 if open_ring else 0.048
    decay = 0.075 if open_ring else 0.014
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    base = 2150.0
    out = np.zeros(n, dtype=np.float64)
    for i, r in enumerate((1.0, 2.13, 3.37)):
        out += (0.40 ** i) * np.sin(2.0 * np.pi * base * r * t)
    return out * np.exp(-t / decay) * (1.0 - np.exp(-t / 0.0018)) * (vel * 0.055)


def synth_soft_cuica(high_to_low: bool = False, vel: float = 0.45) -> np.ndarray:
    """Cuíca discreta e simpática apenas como detalhe nas viradas."""
    dur = 0.24
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    if high_to_low:
        f = 720.0 - 240.0 * (t / dur) + 14.0 * np.sin(2.0 * np.pi * 16.0 * t)
    else:
        f = 480.0 + 280.0 * (1.0 - np.exp(-t / 0.09)) + 14.0 * np.sin(2.0 * np.pi * 15.0 * t)
    phase = 2.0 * np.pi * np.cumsum(f) / SR
    raw = np.sin(phase) + 0.30 * np.sin(2.0 * phase)
    shaped = sig.sosfilt(sig.butter(2, [380.0, 1500.0], btype="bandpass", fs=SR, output="sos"), raw)
    env = np.sin(np.pi * t / dur) ** 0.8
    return shaped * env * (vel * 0.16)


def synth_warm_bass(freq: float, dur: float, vel: float = 0.72) -> np.ndarray:
    """Baixo redondo e suave (sem ataque FM agressivo) para sustentar o background."""
    rel = 0.05
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    wave = 0.85 * np.sin(2.0 * np.pi * freq * t) + 0.24 * np.sin(2.0 * np.pi * (freq * 2.0) * t)
    a = min(n, int(0.012 * SR))
    r = min(n - a, int(rel * SR))
    env = np.ones(n, dtype=np.float64)
    env[:a] = np.linspace(0.0, 1.0, a)
    if r > 0:
        env[-r:] = np.linspace(1.0, 0.0, r)
    env *= (0.72 + 0.28 * np.exp(-t / 0.18))
    return wave * env * (vel * 0.28)


def synth_karplus_string(freq: float, dur: float, brightness: float = 0.42, seed: int = 3) -> np.ndarray:
    n = int((dur + 0.06) * SR)
    period = max(4, int(round(SR / freq)))
    rng = np.random.default_rng(seed)
    burst = rng.uniform(-1.0, 1.0, period)
    burst = np.convolve(burst, [0.25, 0.5, 0.25], mode="same")
    y = np.zeros(n, dtype=np.float64)
    y[:period] = burst
    for i in range(period, n):
        y[i] = 0.992 * (brightness * y[i - period] + (1.0 - brightness) * y[i - period - 1])
    fade = min(n, int(0.05 * SR))
    y[-fade:] *= np.linspace(1.0, 0.0, fade)
    return y


def synth_soft_cavaquinho(notes: list[str], dur: float, vel: float = 0.6, up: bool = False) -> np.ndarray:
    """Cavaquinho rasqueado leve e arejado, encaixado atrás da melodia principal."""
    n = int((dur + 0.07) * SR)
    out = np.zeros(n, dtype=np.float64)
    ordered = list(reversed(notes)) if up else notes
    strum_delay = int(0.007 * SR)
    for idx, note in enumerate(ordered):
        s_off = idx * strum_delay
        pluck = synth_karplus_string(note_freq(note), dur, brightness=0.42, seed=101 + idx)
        end = min(n, s_off + len(pluck))
        out[s_off:end] += pluck[: end - s_off]
    out = sig.sosfilt(sig.butter(2, [340.0, 4800.0], "bandpass", fs=SR, output="sos"), out)
    return out * (vel * 0.13)


def synth_sanfona_doce(freq: float, dur: float, vel: float = 0.72, cutoff_hz: float = 1450.0) -> np.ndarray:
    """Sanfona nordestina doce e aveludada (palhetas suaves +6/-5 cents + filtro quente)."""
    rel = 0.09
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    vib_fade = np.clip((t - 0.08) / 0.12, 0.0, 1.0)
    vib = np.sin(2.0 * np.pi * 5.0 * t) * 0.0032 * vib_fade

    sig_acc = np.zeros(n, dtype=np.float64)
    for cents in (0.0, 6.0, -5.5):
        f = freq * (2.0 ** (cents / 1200.0)) * (1.0 + vib)
        p = 2.0 * np.pi * np.cumsum(f) / SR
        sig_acc += (
            1.00 * np.sin(p)
            + 0.36 * np.sin(2.0 * p)
            + 0.14 * np.sin(3.0 * p)
        )
    sig_acc /= 3.0

    sos_lp = sig.butter(2, cutoff_hz, btype="lowpass", fs=SR, output="sos")
    sig_acc = sig.sosfilt(sos_lp, sig_acc)

    a = min(n, max(1, int(0.032 * SR)))
    r = min(n - a, max(1, int(rel * SR)))
    env = np.ones(n, dtype=np.float64)
    env[:a] = np.linspace(0.0, 1.0, a)
    if r > 0:
        env[-r:] = np.linspace(1.0, 0.0, r)
    return sig_acc * env * (vel * 0.25)


def synth_sanfona_acorde(notes: list[str], dur: float, vel: float = 0.55) -> np.ndarray:
    """Acordes quentes da mão esquerda da sanfona (fole de acompanhamento de baião/xote)."""
    n = int((dur + 0.08) * SR)
    out = np.zeros(n, dtype=np.float64)
    for note in notes:
        w = synth_sanfona_doce(note_freq(note), dur, vel=vel, cutoff_hz=1750.0)
        end = min(n, len(w))
        out[:end] += w[:end]
    return out / max(1.0, len(notes) * 0.65)


# =============================================================================
# Motor de Mix Limpo e Respirável
# =============================================================================

class CleanBrazilianLoopBuilder:
    def __init__(self, target_bpm: float, bars: int, swing_amount: float = 0.12) -> None:
        self.bpm = target_bpm
        self.bars = bars
        self.step_sec = 60.0 / target_bpm / 4.0
        self.bar_sec = self.step_sec * 16.0
        self.swing_amount = swing_amount
        self.loop_samples = int(round(bars * self.bar_sec * SR))
        self.total_samples = self.loop_samples + int(round(2.0 * self.bar_sec * SR))
        self.layer_bus = np.zeros((self.total_samples, 2), dtype=np.float64)

    def _step_sample(self, step: float) -> int:
        base_i = math.floor(step)
        frac = step - base_i
        swing = self.swing_amount if (base_i % 2 == 1 and abs(frac) < 0.05) else 0.0
        return int(round((step + swing) * self.step_sec * SR))

    def add(self, step: float, wave: np.ndarray, pan: float = 0.0, gain: float = 1.0) -> None:
        pos = self._step_sample(step)
        if pos < 0 or pos >= self.total_samples:
            return
        end = min(self.total_samples, pos + len(wave))
        seg = wave[: end - pos] * gain
        angle = (np.clip(pan, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
        self.layer_bus[pos:end, 0] += seg * math.cos(angle)
        self.layer_bus[pos:end, 1] += seg * math.sin(angle)

    def _gentle_room(self, audio: np.ndarray, wet: float = 0.08) -> np.ndarray:
        taps = [(0.021, 0.30), (0.043, 0.18)]
        rev = np.zeros_like(audio)
        for d_s, g in taps:
            d = int(d_s * SR)
            if d < len(audio):
                rev[d:, 0] += audio[:-d, 1] * g
                rev[d:, 1] += audio[:-d, 0] * g
        rev[1:] = 0.55 * rev[1:] + 0.45 * rev[:-1]
        return audio + rev * wet

    def render(self, orig_stem: np.ndarray, filename: str, stem_gain: float = 1.0, target_peak_db: float = -3.0) -> dict[str, float | str]:
        stem_padded = np.zeros((self.total_samples, 2), dtype=np.float64)
        n_copy = min(self.loop_samples, len(orig_stem))
        stem_padded[:n_copy] = orig_stem[:n_copy] * stem_gain

        mix = stem_padded + self._gentle_room(self.layer_bus, wet=0.08)

        # Wrap-around matemático de cauda para loop invisível
        overflow = mix[self.loop_samples :]
        final = mix[: self.loop_samples].copy()
        wrap_len = min(len(overflow), len(final))
        final[:wrap_len] += overflow[:wrap_len]

        # Normalização limpa (sem saturação pesada) com headroom confortável de background
        peak = float(np.max(np.abs(final)))
        target_lin = 10.0 ** (target_peak_db / 20.0)
        if peak > 1e-6:
            final *= target_lin / peak

        out_path = os.path.join(OUT_DIR, filename)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        pcm = final.astype(np.float32)
        with sf.SoundFile(out_path, "w", SR, 2, format="OGG", subtype="VORBIS") as wf:
            for i in range(0, len(pcm), 4096):
                wf.write(pcm[i : i + 4096])

        rms = float(np.sqrt(np.mean(final ** 2)))
        return {
            "file": filename,
            "duration_s": round(len(final) / SR, 2),
            "size_kb": round(os.path.getsize(out_path) / 1024.0, 1),
            "peak_db": round(20.0 * math.log10(max(float(np.max(np.abs(final))), 1e-8)), 2),
            "rms_db": round(20.0 * math.log10(max(rms, 1e-8)), 2),
        }


CHORD_VOICINGS = {
    "Bm7": (["B1", "F#2", "A1"], ["B3", "D4", "F#4", "A4"]),
    "E9":  (["E2", "B1", "D2"],  ["B3", "D4", "E4", "G#4"]),
    "Em7": (["E2", "B1", "D2"],  ["B3", "D4", "E4", "G4"]),
    "A7":  (["A1", "E2", "G1"],  ["A3", "C#4", "E4", "G4"]),
    "B7":  (["B1", "F#2", "A1"], ["B3", "D#4", "F#4", "A4"]),
}


def build_main_gameplay_remix(
    orig_audio: np.ndarray,
    target_bpm: float = 108.0,
    out_name: str = "bgm_corrida_piseiro_16bit.ogg",
) -> dict[str, float | str]:
    """
    bgm_corrida_piseiro_16bit.ogg — 108.0 BPM (20 compassos = ~44.44s)
    ou bgm_corrida_piseiro_turbo_16bit.ogg — 142.0 BPM (mesmo tom, super frenético!).
    """
    bars = 20
    rmx = CleanBrazilianLoopBuilder(target_bpm=target_bpm, bars=bars, swing_amount=0.12 if target_bpm < 125.0 else 0.08)

    s0 = int(round((ORIG_BAR0_SEC + 12 * ORIG_BAR_SEC) * SR))
    s1 = int(round((ORIG_BAR0_SEC + 32 * ORIG_BAR_SEC) * SR))
    raw_slice = orig_audio[s0:s1]
    stretched = stretch_stereo_segment(raw_slice, rmx.loop_samples, ORIG_BPM, target_bpm)
    stem = sculpt_original_stem(stretched, hp_hz=185.0, presence_db=1.6)

    prog = [
        "Bm7", "E9", "Bm7", "E9", "Bm7", "E9", "Bm7", "A7",
        "Em7", "A7", "Em7", "B7",
        "Bm7", "E9", "Bm7", "E9", "Bm7", "E9", "Bm7", "A7",
    ]

    for b, ch_name in enumerate(prog):
        base = b * 16
        bass_notes, cav_notes = CHORD_VOICINGS[ch_name]
        r_lo, fifth, sev = bass_notes

        # Surdo/Zabumba suave (marcação redonda de 1 e 3, sem bumbo pesado)
        rmx.add(base + 0, synth_soft_surdo(muted=True, vel=0.62), pan=-0.06)
        rmx.add(base + 8, synth_soft_surdo(muted=False, vel=0.68), pan=-0.06)

        # Pandeiro leve com swing de fundo
        for s in range(16):
            if s in (0, 8):
                rmx.add(base + s, synth_soft_pandeiro("thumb", vel=0.60, seed=base + s), pan=-0.26)
            elif s in (4, 12):
                rmx.add(base + s, synth_soft_pandeiro("slap", vel=0.62, seed=base + s), pan=-0.26)
            else:
                rmx.add(base + s, synth_soft_pandeiro("tip", vel=0.52 if s % 2 == 0 else 0.36, seed=base + s), pan=-0.26)

        # Triângulo delicado dando o tempero nordestino
        for s in range(0, 16, 2):
            rmx.add(base + s, synth_soft_triangle(open_ring=(s % 4 == 2), vel=0.52), pan=0.35)

        # Cuíca bem discreta só nas grandes viradas (compassos 11 e 19)
        if b in (11, 19):
            rmx.add(base + 10, synth_soft_cuica(high_to_low=False, vel=0.52), pan=0.22)
            rmx.add(base + 13, synth_soft_cuica(high_to_low=True, vel=0.48), pan=0.22)

        # Baixo redondo e limpo (sem ataque agressivo)
        for s_b, n_b, d_b, v_b in [(0, r_lo, 2.8, 0.72), (6, fifth, 1.8, 0.60), (8, r_lo, 2.8, 0.70), (14, sev, 1.8, 0.62)]:
            rmx.add(base + s_b, synth_warm_bass(note_freq(n_b), d_b * rmx.step_sec, vel=v_b), pan=0.0)

        # Cavaquinho leve e espaçoso (levada suave atrás da flauta)
        for s_c, d_c, up_c, v_c in [(0, 1.4, False, 0.56), (6, 1.4, False, 0.60), (10, 1.2, True, 0.54), (14, 1.4, True, 0.60)]:
            rmx.add(base + s_c, synth_soft_cavaquinho(cav_notes, d_c * rmx.step_sec, vel=v_c, up=up_c), pan=-0.24)

        # Sanfonazinha Nordestina (respostas no Refrão 1, solinho no Break, harmonia doce no Refrão 2)
        if b in (1, 3, 5):
            for s_a, n_a, d_a, v_a in [(8, "D5", 1.8, 0.68), (10, "E5", 1.8, 0.72), (12, "F#5", 2.8, 0.76)]:
                rmx.add(base + s_a, synth_sanfona_doce(note_freq(n_a), d_a * rmx.step_sec, vel=v_a), pan=0.22)
        elif b == 7:
            for s_a, n_a, d_a, v_a in [(8, "E5", 1.8, 0.72), (10, "D5", 1.8, 0.70), (12, "C#5", 2.8, 0.74)]:
                rmx.add(base + s_a, synth_sanfona_doce(note_freq(n_a), d_a * rmx.step_sec, vel=v_a), pan=0.22)
        elif b in (8, 10):
            for s_a, n_a, d_a, v_a in [(0, "E5", 2.0, 0.74), (3, "G5", 1.8, 0.72), (6, "E5", 2.0, 0.70), (10, "D5", 2.0, 0.70), (13, "B4", 2.4, 0.72)]:
                rmx.add(base + s_a, synth_sanfona_doce(note_freq(n_a), d_a * rmx.step_sec, vel=v_a), pan=0.20)
        elif b in (9, 11):
            for s_a, n_a, d_a, v_a in [(0, "A4", 2.0, 0.72), (3, "C#5", 1.8, 0.72), (6, "E5", 2.2, 0.76), (10, "F#5", 2.2, 0.78), (13, "D5", 2.2, 0.74)]:
                rmx.add(base + s_a, synth_sanfona_doce(note_freq(n_a), d_a * rmx.step_sec, vel=v_a), pan=0.20)
        elif b >= 12:
            # Refrão 2: sanfona canta junto fazendo harmonia quente de baião/forró
            harm_phrase = [
                (0, "B4", 2.4, 0.70), (4, "D5", 2.2, 0.74), (8, "E5", 2.2, 0.76), (12, "F#5", 2.6, 0.78)
            ] if (b % 2 == 0) else [
                (0, "E5", 2.2, 0.74), (4, "D5", 2.0, 0.72), (8, "B4", 2.4, 0.70), (12, "A4", 2.6, 0.68)
            ]
            for s_a, n_a, d_a, v_a in harm_phrase:
                rmx.add(base + s_a, synth_sanfona_doce(note_freq(n_a), d_a * rmx.step_sec, vel=v_a), pan=0.22)

    return rmx.render(stem, out_name, stem_gain=1.0, target_peak_db=-3.0)


def build_turbo_gameplay_remix(orig_audio: np.ndarray) -> dict[str, float | str]:
    """
    bgm_corrida_piseiro_turbo_16bit.ogg — 142.0 BPM (20 compassos = ~33.80s):
    Mesma melodia e mesmo tom (Si Dórico), porém em 142 BPM nativos para o Pastel Triplo!
    """
    return build_main_gameplay_remix(
        orig_audio,
        target_bpm=142.0,
        out_name="bgm_corrida_piseiro_turbo_16bit.ogg",
    )


def build_menu_samba_remix(orig_audio: np.ndarray) -> dict[str, float | str]:
    """
    bgm_menu_manha.ogg — 102.0 BPM (8 compassos = ~18.82s):
    Melodia EXATA de Afternoon of Konoha (Refrão Bars 12..19) tocada pela
    SANFONA NORDESTINA com acompanhamento leve de baião/xote brasileiro.
    """
    target_bpm = 102.0
    bars = 8
    rmx = CleanBrazilianLoopBuilder(target_bpm=target_bpm, bars=bars, swing_amount=0.11)

    # Usa os 8 compassos do Refrão 1 (Bars 12..19) bem suaves ao fundo para dar apoio à sanfona
    s0 = int(round((ORIG_BAR0_SEC + 12 * ORIG_BAR_SEC) * SR))
    s1 = int(round((ORIG_BAR0_SEC + 20 * ORIG_BAR_SEC) * SR))
    raw_slice = orig_audio[s0:s1]
    stretched = stretch_stereo_segment(raw_slice, rmx.loop_samples, ORIG_BPM, target_bpm)
    stem = sculpt_original_stem(stretched, hp_hz=420.0, presence_db=0.5)

    prog = ["Bm7", "E9", "Bm7", "E9", "Bm7", "E9", "Bm7", "A7"]

    # Melodia exata de Afternoon of Konoha 1 oitava abaixo (região média doce B3..D5 da sanfona!)
    sanfona_konoha_bars = [
        [(0, "B4", 1.6, 0.90), (2, "E4", 5.2, 0.88), (8, "D4", 3.4, 0.86), (13, "A3", 1.2, 0.78), (14, "F#4", 1.2, 0.84), (15, "G#4", 1.0, 0.84)],
        [(1, "C#5", 1.5, 0.92), (2.5, "B4", 1.5, 0.88), (4, "C#5", 1.2, 0.88), (5.5, "D5", 2.4, 0.94), (8, "C#5", 1.8, 0.88), (10, "B4", 1.8, 0.86), (12, "A4", 1.8, 0.84), (14, "G#4", 1.8, 0.84)],
        [(0, "A4", 1.2, 0.88), (1.5, "B4", 1.6, 0.90), (3, "E4", 2.2, 0.86), (5.5, "D4", 2.4, 0.86), (8, "E4", 1.4, 0.86), (9.5, "F#4", 1.6, 0.88), (11, "A4", 2.0, 0.88), (13.5, "B3", 1.4, 0.80), (15, "A3", 1.0, 0.78)],
        [(0, "B3", 5.5, 0.86), (7, "G#3", 1.4, 0.78), (8.5, "C#4", 1.8, 0.82), (10.5, "G#4", 1.6, 0.86), (12.5, "A4", 1.6, 0.88), (14, "B4", 2.0, 0.90)],
        [(0, "B4", 1.6, 0.90), (2, "E4", 5.2, 0.88), (8, "D4", 2.8, 0.86), (13, "A3", 1.2, 0.78), (14, "F#4", 1.2, 0.84), (15, "G#4", 1.0, 0.84)],
        [(1, "C#5", 1.5, 0.92), (2.5, "B4", 1.6, 0.88), (4, "C#5", 1.2, 0.88), (5.5, "D5", 2.0, 0.94), (7.5, "C#5", 1.8, 0.88), (9.5, "B4", 1.8, 0.86), (11.5, "A4", 2.0, 0.86), (14, "G#4", 1.8, 0.84)],
        [(0, "A4", 1.2, 0.88), (1.5, "B4", 1.6, 0.90), (3, "E4", 1.8, 0.86), (5, "A4", 1.6, 0.88), (7, "E4", 1.6, 0.86), (9, "F#4", 1.6, 0.88), (11, "A4", 1.8, 0.88), (13.5, "G#4", 1.4, 0.84), (15, "F#4", 1.2, 0.84)],
        [(0, "G#4", 4.2, 0.88), (4.5, "D4", 1.8, 0.84), (6.5, "B3", 1.6, 0.82), (8.5, "D4", 1.8, 0.84), (11, "A3", 1.8, 0.80), (13, "B3", 1.4, 0.82), (14.5, "A4", 1.4, 0.88)],
    ]

    for b, ch_name in enumerate(prog):
        base = b * 16
        bass_notes, cav_notes = CHORD_VOICINGS[ch_name]
        r_lo, fifth, sev = bass_notes

        # Surdo/Zabumba leve de baião/xote (1 e 3)
        rmx.add(base + 0, synth_soft_surdo(muted=True, vel=0.54), pan=-0.06)
        rmx.add(base + 8, synth_soft_surdo(muted=False, vel=0.58), pan=-0.06)

        # Pandeiro leve swingado
        for s in range(0, 16, 2):
            if s in (0, 8):
                rmx.add(base + s, synth_soft_pandeiro("thumb", vel=0.50, seed=base + s), pan=-0.26)
            elif s in (4, 12):
                rmx.add(base + s, synth_soft_pandeiro("slap", vel=0.52, seed=base + s), pan=-0.26)
            else:
                rmx.add(base + s, synth_soft_pandeiro("tip", vel=0.42, seed=base + s), pan=-0.26)

        # Triângulo nordestino clássico do baião (tchic-tchic-TIING-tchic)
        for s in range(0, 16, 2):
            rmx.add(base + s, synth_soft_triangle(open_ring=(s % 4 == 2), vel=0.54), pan=0.35)

        # Baixo redondo de sanfona
        for s_b, n_b, d_b, v_b in [(0, r_lo, 3.0, 0.64), (6, fifth, 1.8, 0.54), (8, r_lo, 3.0, 0.62), (14, fifth, 1.8, 0.54)]:
            rmx.add(base + s_b, synth_warm_bass(note_freq(n_b), d_b * rmx.step_sec, vel=v_b), pan=0.0)

        # Acordes pulsantes de fole (mão esquerda da sanfona nos contratempos)
        for s_ch in (2, 6, 10, 14):
            rmx.add(base + s_ch, synth_sanfona_acorde(cav_notes, 1.4 * rmx.step_sec, vel=0.48), pan=-0.24)

        # Cavaquinho sutil complementando
        for s_c, d_c, up_c, v_c in [(0, 1.4, False, 0.38), (8, 1.4, False, 0.38)]:
            rmx.add(base + s_c, synth_soft_cavaquinho(cav_notes, d_c * rmx.step_sec, vel=v_c, up=up_c), pan=0.28)

        # Melodia EXATA de Afternoon of Konoha tocada na SANFONA NORDESTINA doce!
        for s_m, n_m, d_m, v_m in sanfona_konoha_bars[b]:
            rmx.add(base + s_m, synth_sanfona_doce(note_freq(n_m), d_m * rmx.step_sec, vel=v_m, cutoff_hz=1550.0), pan=0.04, gain=1.22)

    return rmx.render(stem, "bgm_menu_manha.ogg", stem_gain=0.22, target_peak_db=-3.0)


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera loop suave brasileiro de Afternoon of Konoha para Corrida do Caldo de Cana.")
    parser.add_argument("--source", default=DEFAULT_SOURCE, help="Caminho para Naruto - Afternoon of Konoha.mp3/.wav")
    parser.add_argument("--only", choices=["all", "menu", "gameplay", "turbo"], default="all", help="Qual faixa gerar")
    args = parser.parse_args()

    if not os.path.exists(args.source):
        print(f"[ERRO] Arquivo fonte não encontrado: {args.source}")
        return 1

    orig_audio, orig_sr = sf.read(args.source, dtype="float64", always_2d=True)
    if orig_audio.shape[1] == 1:
        orig_audio = np.repeat(orig_audio, 2, axis=1)
    elif orig_audio.shape[1] > 2:
        orig_audio = orig_audio[:, :2]
    if orig_sr != SR:
        n_out = int(round(len(orig_audio) * SR / orig_sr))
        xo = np.linspace(0.0, 1.0, len(orig_audio), endpoint=False)
        xn = np.linspace(0.0, 1.0, n_out, endpoint=False)
        orig_audio = np.column_stack([np.interp(xn, xo, orig_audio[:, 0]), np.interp(xn, xo, orig_audio[:, 1])])

    print(f"Fonte carregada: {args.source} ({len(orig_audio)/SR:.2f}s @ {SR} Hz)\n")
    builders = []
    if args.only in ("all", "menu"):
        builders.append(build_menu_samba_remix)
    if args.only in ("all", "gameplay"):
        builders.append(build_main_gameplay_remix)
    if args.only in ("all", "turbo"):
        builders.append(build_turbo_gameplay_remix)

    for builder in builders:
        stats = builder(orig_audio)
        print(
            f"[OK] {stats['file']:30s} | {stats['duration_s']:5.2f}s | "
            f"{stats['size_kb']:6.1f} KB | peak {stats['peak_db']:5.2f} dBFS | RMS {stats['rms_db']:6.2f} dBFS"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
