"""
Gerador Coeso — Boss (Remix Francês de Konoha), Jingle e Vitória (Meio Termo)
=============================================================================
1. bgm_boss_critico_16bit.ogg  (118 BPM, 16 compassos, loop):
   A PRÓPRIA melodia de Afternoon of Konoha tocada do ponto de vista de um
   FRANCÊS (Acordeão Musette Parisiense + 'La Pompe' Manouche + Contrabaixo
   caminhando + Cravo pontuando os acordes + vassourinha/pandeiro sutil).
   Uma única música coesa — zero conflito de duas melodias!

2. jingle_fase_concluida.ogg   (134 BPM, Sol Maior, ~2.55s one-shot):
   Meio termo perfeito (D4..F#5, cutoff 2150 Hz) com a mesma paleta sonora das fases.

3. bgm_vitoria_expediente.ogg  (114 BPM, Sol Maior, 8 compassos = ~16.84s, loop):
   Meio termo perfeito (D4..G5, cutoff 2150 Hz) usando o mesmo groove leve de
   surdo, pandeiro, cavaquinho, triângulo e sanfona das fases em Sol Maior ensolarado.

Uso:
    python tools/build_other_bgms_br.py
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import numpy as np
import scipy.signal as sig
import soundfile as sf

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from build_konoha_br_remix import (
    SR,
    OUT_DIR,
    ORIG_BPM,
    ORIG_BAR0_SEC,
    ORIG_BAR_SEC,
    DEFAULT_SOURCE,
    CleanBrazilianLoopBuilder,
    note_freq,
    stretch_stereo_segment,
    sculpt_original_stem,
    synth_sanfona_doce,
    synth_sanfona_acorde,
    synth_soft_cavaquinho,
    synth_soft_pandeiro,
    synth_soft_surdo,
    synth_soft_triangle,
    synth_warm_bass,
)


def synth_acordeao_musette_frances(freq: float, dur: float, vel: float = 0.85) -> np.ndarray:
    """Acordeão Musette parisiense autêntico (+14/-13 cents, cutoff 2250 Hz, fole expressivo)."""
    rel = 0.085
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    vib_fade = np.clip((t - 0.06) / 0.10, 0.0, 1.0)
    vib = np.sin(2.0 * np.pi * 5.8 * t) * 0.0040 * vib_fade

    sig_acc = np.zeros(n, dtype=np.float64)
    for cents in (0.0, 14.0, -13.0):
        f = freq * (2.0 ** (cents / 1200.0)) * (1.0 + vib)
        p = 2.0 * np.pi * np.cumsum(f) / SR
        sig_acc += (
            1.00 * np.sin(p)
            + 0.44 * np.sin(2.0 * p)
            + 0.22 * np.sin(3.0 * p)
            + 0.08 * np.sin(4.0 * p)
        )
    sig_acc /= 3.0
    sig_acc = sig.sosfilt(sig.butter(2, 2250.0, btype="lowpass", fs=SR, output="sos"), sig_acc)

    a = min(n, max(1, int(0.022 * SR)))
    r = min(n - a, max(1, int(rel * SR)))
    env = np.ones(n, dtype=np.float64)
    env[:a] = np.linspace(0.0, 1.0, a)
    if r > 0:
        env[-r:] = np.linspace(1.0, 0.0, r)
    return sig_acc * env * (vel * 0.25)


def synth_manouche_guitar(notes: list[str], dur: float, vel: float = 0.65) -> np.ndarray:
    """Violão Jazz Manouche ('la pompe' parisiense: ataque seco e percussivo no contratempo)."""
    w = synth_soft_cavaquinho(notes, dur, vel=vel, up=False)
    # Realça médios-graves de violão acústico parisiense
    return sig.sosfilt(sig.butter(2, [220.0, 3200.0], "bandpass", fs=SR, output="sos"), w) * 1.35


def synth_cravo_pontual(freq: float, dur: float, vel: float = 0.55) -> np.ndarray:
    """Cravo discreto para pontuar acentos de bistrô francês."""
    rel = 0.07
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    mod = (1.4 * np.exp(-t / 0.08) + 0.15) * np.sin(2.0 * np.pi * (freq * 2.0) * t)
    car = np.sin(2.0 * np.pi * freq * t + mod)
    car = sig.sosfilt(sig.butter(2, 2500.0, btype="lowpass", fs=SR, output="sos"), car)
    env = np.exp(-t / max(0.12, dur * 0.85))
    a = min(n, max(1, int(0.004 * SR)))
    env[:a] *= np.linspace(0.0, 1.0, a)
    return car * env * (vel * 0.13)


def synth_brush_swish(vel: float = 0.45, seed: int = 23) -> np.ndarray:
    """Vassourinha suave de jazz/bistrô francês."""
    n = int(0.09 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    noise = sig.sosfilt(sig.butter(2, [2500.0, 8500.0], "bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    env = np.sin(np.pi * t / 0.09) ** 0.8
    return noise * env * (vel * 0.14)


def synth_flauta_doce(freq: float, dur: float, vel: float = 0.72) -> np.ndarray:
    """Flauta suave de apoio para dobrar a sanfona com brilho equilibrado."""
    rel = 0.06
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    vib = np.sin(2.0 * np.pi * 5.5 * t) * 0.004 * np.clip((t - 0.06) / 0.10, 0.0, 1.0)
    p = 2.0 * np.pi * np.cumsum(freq * (1.0 + vib)) / SR
    tone = np.sin(p) + 0.18 * np.sin(2.0 * p)
    a = min(n, max(1, int(0.018 * SR)))
    r = min(n - a, max(1, int(rel * SR)))
    env = np.ones(n, dtype=np.float64)
    env[:a] = np.linspace(0.0, 1.0, a)
    if r > 0:
        env[-r:] = np.linspace(1.0, 0.0, r)
    return tone * env * (vel * 0.16)


def synth_agogo_equilibrado(high: bool = True, vel: float = 0.45) -> np.ndarray:
    dur = 0.18
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = 784.0 if high else 587.33  # G5 / D5 suave
    w = np.sin(2.0 * np.pi * f * t) + 0.15 * np.sin(2.0 * np.pi * (f * 2.0) * t)
    return w * np.exp(-t / 0.055) * (1.0 - np.exp(-t / 0.002)) * (vel * 0.08)


def build_boss_critico_br(orig_audio: np.ndarray) -> dict[str, float | str]:
    """
    bgm_boss_critico_16bit.ogg — 118.0 BPM, 16 compassos (~32.54s):
    A PRÓPRIA música do jogo (Afternoon of Konoha) tocada por um FRANCÊS:
    - Sem segunda melodia concorrente!
    - Acordeão Musette Francês assumindo a melodia exata de Konoha (com acentos de Paris)
    - Violão Manouche ('la pompe' nos 4 tempos) + Contrabaixo walking + Vassourinha + Cravo pontual
    - Faixa original mantida super discreta atrás (stem_gain=0.14) apenas para dar cola de reconhecimento.
    """
    bpm = 118.0
    bars = 16
    rmx = CleanBrazilianLoopBuilder(target_bpm=bpm, bars=bars, swing_amount=0.13)

    # 16 compassos do tema original (Refrão 1 [8] + Break [4] + Refrão 1 variação [4]) -> ou Bars 12..19 x2!
    # Usar Bars 12..19 (8 compassos) + Bars 24..31 (8 compassos) = 16 compassos exatos de pura melodia reconhecível!
    s12 = int(round((ORIG_BAR0_SEC + 12 * ORIG_BAR_SEC) * SR))
    s20 = int(round((ORIG_BAR0_SEC + 20 * ORIG_BAR_SEC) * SR))
    s24 = int(round((ORIG_BAR0_SEC + 24 * ORIG_BAR_SEC) * SR))
    s32 = int(round((ORIG_BAR0_SEC + 32 * ORIG_BAR_SEC) * SR))
    raw_16 = np.concatenate([orig_audio[s12:s20], orig_audio[s24:s32]], axis=0)
    stretched = stretch_stereo_segment(raw_16, rmx.loop_samples, ORIG_BPM, bpm)
    stem = sculpt_original_stem(stretched, hp_hz=520.0, presence_db=0.0)

    # Harmonia elegante estilo Bistrô Francês / Jazz Manouche sobre B Dórico -> F#7 dominante
    manouche_voicings = {
        "Bm6": (["B1", "F#2", "D2", "A1"], ["B3", "D4", "G#4", "F#4"]),
        "E9":  (["E2", "B1", "G#1", "D2"], ["B3", "D4", "E4", "G#4"]),
        "F#7": (["F#1", "C#2", "E2", "A#1"], ["A#3", "C#4", "E4", "F#4"]),
        "A7":  (["A1", "E2", "G1", "C#2"], ["A3", "C#4", "E4", "G4"]),
    }
    prog = [
        "Bm6", "E9", "Bm6", "E9", "Bm6", "E9", "Bm6", "F#7",
        "Bm6", "E9", "Bm6", "E9", "Bm6", "E9", "A7",  "F#7",
    ]

    # A PRÓPRIA melodia de Afternoon of Konoha tocada no Acordeão Musette Francês!
    # (Registro médio-brilhante B4..D6 com expressividade parisiense, sem duplicar melodias)
    konoha_musette_8 = [
        [(0, "B4", 1.6, 0.90), (2, "E4", 4.8, 0.86), (8, "D4", 3.2, 0.86), (13, "A4", 1.2, 0.82), (14, "F#4", 1.2, 0.84), (15, "G#4", 1.0, 0.86)],
        [(1, "C#5", 1.5, 0.92), (2.5, "B4", 1.5, 0.88), (4, "C#5", 1.2, 0.88), (5.5, "D5", 2.4, 0.94), (8, "C#5", 1.8, 0.88), (10, "B4", 1.8, 0.86), (12, "A4", 1.8, 0.84), (14, "G#4", 1.8, 0.84)],
        [(0, "A4", 1.2, 0.88), (1.5, "B4", 1.6, 0.90), (3, "E4", 2.2, 0.86), (5.5, "D4", 2.4, 0.86), (8, "E4", 1.4, 0.86), (9.5, "F#4", 1.6, 0.88), (11, "A4", 2.0, 0.88), (13.5, "B3", 1.4, 0.80), (15, "A3", 1.0, 0.78)],
        [(0, "B3", 5.5, 0.86), (7, "G#3", 1.4, 0.78), (8.5, "C#4", 1.8, 0.82), (10.5, "G#4", 1.6, 0.86), (12.5, "A4", 1.6, 0.88), (14, "B4", 2.0, 0.90)],
        [(0, "B4", 1.6, 0.90), (2, "E4", 4.8, 0.86), (8, "D4", 2.8, 0.86), (13, "A4", 1.2, 0.82), (14, "F#4", 1.2, 0.84), (15, "G#4", 1.0, 0.86)],
        [(1, "C#5", 1.5, 0.92), (2.5, "B4", 1.6, 0.88), (4, "C#5", 1.2, 0.88), (5.5, "D5", 2.0, 0.94), (7.5, "C#5", 1.8, 0.88), (9.5, "B4", 1.8, 0.86), (11.5, "A4", 2.0, 0.86), (14, "G#4", 1.8, 0.84)],
        [(0, "A4", 1.2, 0.88), (1.5, "B4", 1.6, 0.90), (3, "E4", 1.8, 0.86), (5, "A4", 1.6, 0.88), (7, "E4", 1.6, 0.86), (9, "F#4", 1.6, 0.88), (11, "A4", 1.8, 0.88), (13.5, "G#4", 1.4, 0.84), (15, "F#4", 1.2, 0.84)],
        [(0, "G#4", 4.0, 0.88), (4.5, "D4", 1.8, 0.84), (6.5, "B3", 1.6, 0.82), (8.5, "F#4", 1.8, 0.86), (11, "A#4", 1.8, 0.88), (13.5, "C#5", 1.8, 0.88)],
    ]

    for b, ch_name in enumerate(prog):
        base = b * 16
        walk_notes, chord_notes = manouche_voicings[ch_name]

        # Contrabaixo walking francês (4 tempos caminhando com firmeza elegante)
        for idx_w, s_w in enumerate((0, 4, 8, 12)):
            n_w = walk_notes[idx_w]
            rmx.add(base + s_w, synth_warm_bass(note_freq(n_w), 3.4 * rmx.step_sec, vel=0.78 if idx_w in (0, 2) else 0.68), pan=0.0)

        # 'La Pompe' Manouche (violão francês marcando 1-2-3-4 com acento no 2 e 4!)
        for idx_p, s_p in enumerate((0, 4, 8, 12)):
            is_accent = (idx_p in (1, 3))
            rmx.add(base + s_p, synth_manouche_guitar(chord_notes, (1.1 if is_accent else 1.5) * rmx.step_sec, vel=0.82 if is_accent else 0.58), pan=-0.24)
            rmx.add(base + s_p, synth_brush_swish(vel=0.60 if is_accent else 0.35, seed=base + s_p), pan=0.26)

        # Surdo/Pandeiro bem sutil no fundo para lembrar que ainda é no Brasil!
        rmx.add(base + 0, synth_soft_surdo(muted=True, vel=0.45), pan=-0.05)
        rmx.add(base + 8, synth_soft_surdo(muted=False, vel=0.48), pan=-0.05)
        for s_t in (2, 6, 10, 14):
            rmx.add(base + s_t, synth_soft_pandeiro("tip", vel=0.35, seed=base + s_t), pan=0.32)

        # Na 2ª metade (compassos 8..15), entra o Cravo pontuando os contratempos + Acordeão mais expressivo
        if b >= 8:
            for s_cr in (2, 6, 10, 14):
                rmx.add(base + s_cr, synth_cravo_pontual(note_freq(chord_notes[s_cr // 4]), 1.4 * rmx.step_sec, vel=0.62), pan=0.28)

        # Melodia exata de Konoha no Acordeão Musette Francês!
        oct_shift = 1 if b >= 8 else 0
        for s_m, n_m, d_m, v_m in konoha_musette_8[b % 8]:
            freq_m = note_freq(n_m) * (1.0 if oct_shift == 0 else 2.0 if n_m.endswith("3") else 1.0)
            rmx.add(base + s_m, synth_acordeao_musette_frances(freq_m, d_m * rmx.step_sec, vel=v_m), pan=0.04, gain=1.18)
            # Dobra discreta de cravo na cabeça das frases da 2ª volta
            if b >= 8 and s_m in (0, 8):
                rmx.add(base + s_m, synth_cravo_pontual(freq_m, d_m * rmx.step_sec, vel=0.55), pan=0.24)

    return rmx.render(stem, "bgm_boss_critico_16bit.ogg", stem_gain=0.14, target_peak_db=-2.5)


def build_boss_transition_stinger() -> dict[str, float | str]:
    """
    sfx_boss_transition.ogg (~1.35s one-shot):
    Prato em crescendo (cymbal swell) + impacto grave teatral + acorde francês
    dramático (F#7 -> Bm) para anunciar a entrada épica do Crítico Gastronômico!
    """
    dur = 1.35
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(77)

    # 1. Cymbal Swell (0.0s -> 0.48s) crescendo até a pancada
    swell_env = np.zeros(n, dtype=np.float64)
    hit_idx = int(0.46 * SR)
    swell_env[:hit_idx] = (np.linspace(0.0, 1.0, hit_idx) ** 2.4)
    swell_env[hit_idx:] = np.exp(-(t[hit_idx:] - 0.46) / 0.28)
    cymbal_noise = sig.sosfilt(sig.butter(2, [2800.0, 9500.0], "bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    cymbal = cymbal_noise * swell_env * 0.28

    # 2. Impacto grave épico (0.46s): surdo/tímpano + sub-drop
    impact = np.zeros(n, dtype=np.float64)
    t_imp = np.maximum(0.0, t - 0.46)
    mask_imp = t >= 0.46
    f_imp = 44.0 + 96.0 * np.exp(-t_imp / 0.035)
    p_imp = 2.0 * np.pi * np.cumsum(f_imp) / SR
    impact[mask_imp] = np.sin(p_imp[mask_imp]) * np.exp(-t_imp[mask_imp] / 0.22) * 0.65

    # 3. Acorde dramático francês (F#7 -> Bm6 em 0.46s) no Acordeão Musette + Cravo
    chord_layer = np.zeros(n, dtype=np.float64)
    for idx_n, note_name in enumerate(["B3", "D4", "F#4", "G#4", "B4"]):
        w_acc = synth_acordeao_musette_frances(note_freq(note_name), 0.78, vel=0.72)
        w_cr = synth_cravo_pontual(note_freq(note_name), 0.78, vel=0.65)
        w_len = min(len(w_acc), len(w_cr))
        w = w_acc[:w_len] + w_cr[:w_len]
        end = min(n, hit_idx + len(w))
        chord_layer[hit_idx:end] += w[: end - hit_idx] * 0.36

    mix_mono = cymbal + impact + chord_layer
    mix = np.column_stack([mix_mono, mix_mono])
    # Leve abertura estéreo no prato/acorde
    rev = np.zeros_like(mix)
    d = int(0.025 * SR)
    rev[d:, 0] += mix[:-d, 1] * 0.22
    rev[d:, 1] += mix[:-d, 0] * 0.18
    mix = mix + rev

    fade_n = int(0.18 * SR)
    mix[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= (10.0 ** (-1.5 / 20.0)) / peak

    out_path = os.path.join(OUT_DIR, "sfx_boss_transition.ogg")
    pcm = mix.astype(np.float32)
    with sf.SoundFile(out_path, "w", SR, 2, format="OGG", subtype="VORBIS") as wf:
        for i in range(0, len(pcm), 4096):
            wf.write(pcm[i : i + 4096])

    rms = float(np.sqrt(np.mean(mix ** 2)))
    return {
        "file": "sfx_boss_transition.ogg",
        "duration_s": round(len(mix) / SR, 2),
        "size_kb": round(os.path.getsize(out_path) / 1024.0, 1),
        "peak_db": round(20.0 * math.log10(max(float(np.max(np.abs(mix))), 1e-8)), 2),
        "rms_db": round(20.0 * math.log10(max(rms, 1e-8)), 2),
    }


def build_jingle_fase_br() -> dict[str, float | str]:
    """jingle_fase_concluida.ogg — ~2.55s one-shot NO MESMO TOM das fases (Si Dórico / Ré Maior)."""
    bpm = 134.0
    rmx = CleanBrazilianLoopBuilder(target_bpm=bpm, bars=1, swing_amount=0.08)
    rmx.loop_samples = int(round(2.55 * SR))
    rmx.total_samples = int(round(3.2 * SR))
    rmx.layer_bus = np.zeros((rmx.total_samples, 2), dtype=np.float64)

    # Mesmo tom exato das fases (Si Dórico -> D5/F#5) para transição 100% contínua!
    fanfare = [
        (0, "B3", 1.3, 0.84), (2, "D4", 1.3, 0.86), (4, "E4", 1.3, 0.88),
        (6, "F#4", 1.3, 0.90), (8, "A4", 1.8, 0.92), (11, "B4", 6.2, 0.96),
    ]
    for s_m, n_m, d_m, v_m in fanfare:
        rmx.add(s_m, synth_sanfona_doce(note_freq(n_m), d_m * rmx.step_sec, vel=v_m, cutoff_hz=2150.0), pan=0.04, gain=1.12)
        rmx.add(s_m, synth_flauta_doce(note_freq(n_m) * 2.0, d_m * rmx.step_sec, vel=v_m * 0.52), pan=-0.10)

    rmx.add(0, synth_warm_bass(note_freq("B1"), 4.0 * rmx.step_sec, vel=0.72))
    rmx.add(11, synth_warm_bass(note_freq("B1"), 7.0 * rmx.step_sec, vel=0.78))
    rmx.add(0, synth_soft_cavaquinho(["B3", "D4", "F#4", "A4"], 3.0 * rmx.step_sec, vel=0.60, up=False), pan=-0.22)
    rmx.add(11, synth_soft_cavaquinho(["B3", "D4", "F#4", "B4"], 6.0 * rmx.step_sec, vel=0.66, up=False), pan=-0.22)

    for s_d in (0, 4, 8, 11):
        rmx.add(s_d, synth_soft_surdo(muted=(s_d != 11), vel=0.64))
        rmx.add(s_d, synth_soft_pandeiro("slap" if s_d in (4, 11) else "thumb", vel=0.56, seed=s_d + 9), pan=-0.25)
    rmx.add(11, synth_soft_triangle(open_ring=True, vel=0.68), pan=0.32)

    mix = rmx._gentle_room(rmx.layer_bus[: rmx.loop_samples], wet=0.12)
    fade_n = int(0.32 * SR)
    mix[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= (10.0 ** (-2.5 / 20.0)) / peak

    out_path = os.path.join(OUT_DIR, "jingle_fase_concluida.ogg")
    pcm = mix.astype(np.float32)
    with sf.SoundFile(out_path, "w", SR, 2, format="OGG", subtype="VORBIS") as wf:
        for i in range(0, len(pcm), 4096):
            wf.write(pcm[i : i + 4096])

    rms = float(np.sqrt(np.mean(mix ** 2)))
    return {
        "file": "jingle_fase_concluida.ogg",
        "duration_s": round(len(mix) / SR, 2),
        "size_kb": round(os.path.getsize(out_path) / 1024.0, 1),
        "peak_db": round(20.0 * math.log10(max(float(np.max(np.abs(mix))), 1e-8)), 2),
        "rms_db": round(20.0 * math.log10(max(rms, 1e-8)), 2),
    }


def build_vitoria_br() -> dict[str, float | str]:
    """
    bgm_vitoria_expediente.ogg — 112.0 BPM, Ré Maior / Si Dórico (MESMO TOM das fases!),
    8 compassos (~17.14s). Transição harmônica perfeita após derrotar o Boss!
    """
    bpm = 112.0
    bars = 8
    rmx = CleanBrazilianLoopBuilder(target_bpm=bpm, bars=bars, swing_amount=0.12)

    # Ré Maior / Si Menor (mesmas notas de Si Dórico com brilho solar de vitória: D - A7 - Bm7 - G!)
    voicings = {
        "D":   (["D2", "A2", "F#2"], ["D4", "F#4", "A4", "D5"]),
        "A7":  (["A1", "E2", "G2"],  ["A3", "C#4", "E4", "G4"]),
        "Bm7": (["B1", "F#2", "A1"], ["B3", "D4", "F#4", "A4"]),
        "G":   (["G1", "D2", "B1"],  ["G3", "B3", "D4", "G4"]),
        "Em7": (["E2", "B1", "G1"],  ["G3", "B3", "D4", "E4"]),
    }
    prog = ["D", "A7", "Bm7", "G", "Em7", "A7", "D", "A7"]

    # Meio termo doce-ensolarado (D4..F#5) no mesmo tom exato da corrida!
    mel_win = [
        (0, "F#4", 1.8, 0.86), (2, "A4", 1.6, 0.84), (4, "D5", 2.2, 0.88), (8, "B4", 1.8, 0.84), (11, "A4", 2.2, 0.84),
        (16, "G4", 1.8, 0.84), (18, "E4", 1.6, 0.82), (20, "C#4", 2.2, 0.82), (24, "E4", 2.2, 0.84), (28, "A4", 2.0, 0.86),
        (32, "B4", 1.8, 0.86), (34, "D5", 1.6, 0.86), (36, "F#5", 2.4, 0.90), (40, "D5", 2.0, 0.86), (44, "B4", 2.0, 0.84),
        (48, "G4", 2.0, 0.86), (51, "B4", 2.0, 0.86), (54, "D5", 2.2, 0.88), (58, "B4", 2.2, 0.84),
        (64, "E4", 1.8, 0.84), (66, "G4", 1.8, 0.84), (68, "B4", 2.2, 0.88), (72, "G4", 2.2, 0.84),
        (80, "A4", 1.8, 0.86), (82, "G4", 1.6, 0.82), (84, "E4", 2.2, 0.82), (88, "C#4", 2.4, 0.80),
        (96, "D4", 1.8, 0.84), (98, "F#4", 1.8, 0.86), (100, "A4", 2.4, 0.88), (104, "D5", 2.8, 0.90),
        (112, "C#5", 1.8, 0.86), (116, "A4", 2.0, 0.84), (120, "E4", 3.0, 0.82),
    ]

    for b, ch_name in enumerate(prog):
        base = b * 16
        bass_notes, cav_notes = voicings[ch_name]
        r_lo, fifth, third = bass_notes

        rmx.add(base + 0, synth_soft_surdo(muted=True, vel=0.58), pan=-0.06)
        rmx.add(base + 8, synth_soft_surdo(muted=False, vel=0.64), pan=-0.06)
        for s in range(0, 16, 2):
            if s in (0, 8):
                rmx.add(base + s, synth_soft_pandeiro("thumb", vel=0.54, seed=base + s), pan=-0.26)
            elif s in (4, 12):
                rmx.add(base + s, synth_soft_pandeiro("slap", vel=0.52, seed=base + s), pan=-0.26)
            else:
                rmx.add(base + s, synth_soft_pandeiro("tip", vel=0.40, seed=base + s), pan=-0.26)

        for s in range(0, 16, 2):
            rmx.add(base + s, synth_soft_triangle(open_ring=(s % 4 == 2), vel=0.48), pan=0.35)
        for s_ag, hi_ag in [(0, True), (3, False), (6, True), (10, False), (12, True)]:
            rmx.add(base + s_ag, synth_agogo_equilibrado(high=hi_ag, vel=0.44), pan=0.38)

        for s_b, n_b, d_b, v_b in [(0, r_lo, 2.8, 0.68), (6, fifth, 1.8, 0.56), (8, r_lo, 2.8, 0.66), (14, third, 1.8, 0.56)]:
            rmx.add(base + s_b, synth_warm_bass(note_freq(n_b), d_b * rmx.step_sec, vel=v_b), pan=0.0)

        for s_c, d_c, up_c, v_c in [(0, 1.4, False, 0.50), (6, 1.4, False, 0.54), (10, 1.1, True, 0.48), (14, 1.4, True, 0.54)]:
            rmx.add(base + s_c, synth_soft_cavaquinho(cav_notes, d_c * rmx.step_sec, vel=v_c, up=up_c), pan=-0.24)
        for s_ch in (2, 10):
            rmx.add(base + s_ch, synth_sanfona_acorde(cav_notes, 1.4 * rmx.step_sec, vel=0.40), pan=-0.20)

    for s_m, n_m, d_m, v_m in mel_win:
        rmx.add(s_m, synth_sanfona_doce(note_freq(n_m), d_m * rmx.step_sec, vel=v_m, cutoff_hz=2150.0), pan=0.06, gain=1.08)
        rmx.add(s_m, synth_flauta_doce(note_freq(n_m), d_m * rmx.step_sec, vel=v_m * 0.65), pan=-0.10)

    silent_stem = np.zeros((rmx.loop_samples, 2), dtype=np.float64)
    return rmx.render(silent_stem, "bgm_vitoria_expediente.ogg", stem_gain=0.0, target_peak_db=-3.0)


def build_turbo_transition_stinger() -> dict[str, float | str]:
    """sfx_turbo_transition.ogg — ~0.75s efeito de transição energética para o modo Turbo (Si Dórico)."""
    dur = 0.75
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # 1. Whoosh ascendente brilhante (ruído filtrado subindo de 400 Hz -> 5200 Hz)
    rng = np.random.default_rng(77)
    noise = rng.standard_normal(n)
    whoosh = np.zeros(n, dtype=np.float64)
    # Mistura de 3 bandas varrendo pra cima
    for fc0, fc1, bw, g in [(450.0, 2600.0, 180.0, 0.32), (1100.0, 5200.0, 320.0, 0.28)]:
        sos = sig.butter(2, [fc0, fc1], btype="bandpass", fs=SR, output="sos")
        band = sig.sosfilt(sos, noise)
        env = np.sin(np.pi * np.clip(t / 0.52, 0.0, 1.0)) ** 1.4
        whoosh += band * env * g

    # 2. Arpejo rápido pra cima em Si Dórico (B4 -> D5 -> F#5 -> B5) no timbre brilhante de sanfona/flauta
    arpeggio_bus = np.zeros((n, 2), dtype=np.float64)
    step_s = 0.075
    for idx, (note_name, pan) in enumerate([("B4", -0.18), ("D5", -0.06), ("F#5", 0.08), ("B5", 0.18)]):
        start_i = int(round((0.04 + idx * step_s) * SR))
        note_dur = max(0.18, dur - (0.04 + idx * step_s) - 0.02)
        tone = synth_sanfona_doce(note_freq(note_name), note_dur, vel=0.82 + 0.04 * idx, cutoff_hz=3200.0)
        end_i = min(n, start_i + len(tone))
        if end_i > start_i:
            l_gain = math.cos((pan + 1.0) * math.pi * 0.25)
            r_gain = math.sin((pan + 1.0) * math.pi * 0.25)
            seg = tone[: end_i - start_i]
            arpeggio_bus[start_i:end_i, 0] += seg * l_gain
            arpeggio_bus[start_i:end_i, 1] += seg * r_gain

    # 3. Golpe brilhante de triângulo + surdo no pico (0.30s) pra selar a virada
    hit_i = int(round(0.28 * SR))
    tri = synth_soft_triangle(open_ring=True, vel=0.78)
    end_t = min(n, hit_i + len(tri))
    if end_t > hit_i:
        arpeggio_bus[hit_i:end_t, 0] += tri[: end_t - hit_i] * 0.55
        arpeggio_bus[hit_i:end_t, 1] += tri[: end_t - hit_i] * 0.72

    mix = np.column_stack([whoosh, whoosh]) + arpeggio_bus * 0.85
    fade_n = int(0.14 * SR)
    mix[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= (10.0 ** (-2.0 / 20.0)) / peak

    out_path = os.path.join(OUT_DIR, "sfx_turbo_transition.ogg")
    pcm = mix.astype(np.float32)
    with sf.SoundFile(out_path, "w", SR, 2, format="OGG", subtype="VORBIS") as wf:
        for i in range(0, len(pcm), 4096):
            wf.write(pcm[i : i + 4096])

    rms = float(np.sqrt(np.mean(mix ** 2)))
    return {
        "file": "sfx_turbo_transition.ogg",
        "duration_s": round(len(mix) / SR, 2),
        "size_kb": round(os.path.getsize(out_path) / 1024.0, 1),
        "peak_db": round(20.0 * math.log10(max(float(np.max(np.abs(mix))), 1e-8)), 2),
        "rms_db": round(20.0 * math.log10(max(rms, 1e-8)), 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["all", "turbo-sfx"], default="all")
    args = parser.parse_args()

    if args.only == "turbo-sfx":
        stats = build_turbo_transition_stinger()
        print(
            f"[OK] {stats['file']:30s} | {stats['duration_s']:5.2f}s | "
            f"{stats['size_kb']:6.1f} KB | peak {stats['peak_db']:5.2f} dBFS | RMS {stats['rms_db']:6.2f} dBFS"
        )
        return 0
    if not os.path.exists(DEFAULT_SOURCE):
        print(f"[ERRO] Arquivo fonte não encontrado: {DEFAULT_SOURCE}")
        return 1

    orig_audio, orig_sr = sf.read(DEFAULT_SOURCE, dtype="float64", always_2d=True)
    if orig_audio.shape[1] == 1:
        orig_audio = np.repeat(orig_audio, 2, axis=1)
    elif orig_audio.shape[1] > 2:
        orig_audio = orig_audio[:, :2]
    if orig_sr != SR:
        n_out = int(round(len(orig_audio) * SR / orig_sr))
        xo = np.linspace(0.0, 1.0, len(orig_audio), endpoint=False)
        xn = np.linspace(0.0, 1.0, n_out, endpoint=False)
        orig_audio = np.column_stack([np.interp(xn, xo, orig_audio[:, 0]), np.interp(xn, xo, orig_audio[:, 1])])

    print(f"Gerando Stinger Épico do Boss, Jingle (Si Dórico) e Vitória (Ré Maior/Si Dórico) em: {OUT_DIR}\n")
    for fn, args in [
        (build_boss_transition_stinger, ()),
        (build_jingle_fase_br, ()),
        (build_vitoria_br, ()),
    ]:
        stats = fn(*args)
        print(
            f"[OK] {stats['file']:30s} | {stats['duration_s']:5.2f}s | "
            f"{stats['size_kb']:6.1f} KB | peak {stats['peak_db']:5.2f} dBFS | RMS {stats['rms_db']:6.2f} dBFS"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
