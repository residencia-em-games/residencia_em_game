"""
Gerador & Compositor 16-bit Autoral — Corrida do Caldo de Cana (Issue #10)
==========================================================================
Compõe e sintetiza em áudio estéreo 44.1 kHz (.ogg Ogg Vorbis) as 5 faixas
oficiais definidas em `docs/PLANO_SOUND_DESIGN.md`, com loop matematicamente
contínuo (wrap-around de cauda de reverb/notas) para uso direto na Godot 4:

1. bgm_menu_manha.ogg             (114 BPM, Sol Maior, 8 compassos, loop)
2. bgm_corrida_piseiro_16bit.ogg  (136 BPM, Sol Maior/Mixolídio, 16 compassos, loop)
3. bgm_boss_critico_16bit.ogg     (148 BPM, Ré Menor Harmônica, 16 compassos, loop)
4. jingle_fase_concluida.ogg      (142 BPM, Sol Maior, ~2.5s one-shot)
5. bgm_vitoria_expediente.ogg     (122 BPM, Dó Maior, 8 compassos, loop)

Uso:
    python tools/generate_bgm_16bit.py
"""

from __future__ import annotations

import os
import math
import numpy as np
import soundfile as sf

SR: int = 44100
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "corrida-caldo-de-cana", "assets", "audio")

NOTE_OFFSETS = {
    "C": 0, "C#": 1, "Db": 1,
    "D": 2, "D#": 3, "Eb": 3,
    "E": 4,
    "F": 5, "F#": 6, "Gb": 6,
    "G": 7, "G#": 8, "Ab": 8,
    "A": 9, "A#": 10, "Bb": 10,
    "B": 11,
}


def note_freq(name: str) -> float:
    """Converte notação científica (ex.: 'G4', 'F#5', 'Bb3') em frequência Hz."""
    if len(name) >= 3 and name[1] in ("#", "b"):
        pitch, octave = name[:2], int(name[2:])
    else:
        pitch, octave = name[:1], int(name[1:])
    midi = (octave + 1) * 12 + NOTE_OFFSETS[pitch]
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _adsr(n_samples: int, attack: float, decay: float, sustain: float, release: float) -> np.ndarray:
    a = min(n_samples, max(1, int(attack * SR)))
    r = min(n_samples - a, max(1, int(release * SR)))
    d = min(max(0, n_samples - a - r), int(decay * SR))
    s = max(0, n_samples - a - d - r)

    parts = [np.linspace(0.0, 1.0, a, endpoint=False)]
    if d > 0:
        parts.append(np.linspace(1.0, sustain, d, endpoint=False))
    if s > 0:
        parts.append(np.full(s, sustain))
    if r > 0:
        end_level = sustain if (d > 0 or s > 0) else 1.0
        parts.append(np.linspace(end_level, 0.0, r, endpoint=True))
    env = np.concatenate(parts)
    if len(env) < n_samples:
        env = np.pad(env, (0, n_samples - len(env)))
    return env[:n_samples].astype(np.float64)


# =============================================================================
# Síntese de Instrumentos 16-bit (SNES / Mega Drive)
# =============================================================================

def synth_sanfona(freq: float, dur: float, vel: float = 0.85, musette: bool = False) -> np.ndarray:
    """Sanfona 16-bit (ou Acordeão Musette francês quando musette=True)."""
    rel = 0.065
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    vib_fade = np.clip((t - 0.08) / 0.12, 0.0, 1.0)
    vib = np.sin(2.0 * np.pi * 5.6 * t) * 0.0038 * vib_fade

    detunes = (0.0, 16.0, -15.0) if musette else (0.0, 8.5, -7.5)
    sig = np.zeros(n, dtype=np.float64)
    for cents in detunes:
        f = freq * (2.0 ** (cents / 1200.0)) * (1.0 + vib)
        phase = 2.0 * np.pi * np.cumsum(f) / SR
        voice = (
            1.00 * np.sin(phase)
            + 0.50 * np.sin(2.0 * phase)
            + 0.34 * np.sin(3.0 * phase)
            + 0.18 * np.sin(4.0 * phase)
            + 0.09 * np.sin(5.0 * phase)
        )
        sig += voice

    if musette:
        # Palheta aguda sutil típica de acordeão parisiense
        p_hi = 2.0 * np.pi * np.cumsum(freq * 2.0 * (1.0 + vib)) / SR
        sig += 0.45 * (np.sin(p_hi) + 0.35 * np.sin(2.0 * p_hi))

    sig /= (3.45 if musette else 3.0)
    env = _adsr(n, attack=0.018, decay=0.06, sustain=0.84, release=rel)
    return sig * env * (vel * 0.36)


def synth_flauta(freq: float, dur: float, vel: float = 0.9, rng: np.random.Generator | None = None) -> np.ndarray:
    """Flauta/ocarina 16-bit saltitante (espírito matinal estilo Konoha)."""
    rel = 0.055
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    vib_fade = np.clip((t - 0.06) / 0.10, 0.0, 1.0)
    vib = np.sin(2.0 * np.pi * 6.0 * t) * 0.0055 * vib_fade

    # Leve portamento ascendente inicial de 12 ms para soar expressivo
    glide = 1.0 - 0.018 * np.exp(-t / 0.010)
    f = freq * glide * (1.0 + vib)
    phase = 2.0 * np.pi * np.cumsum(f) / SR

    tone = 1.00 * np.sin(phase) + 0.24 * np.sin(2.0 * phase) + 0.08 * np.sin(3.0 * phase)
    if rng is None:
        rng = np.random.default_rng(1)
    breath = rng.normal(0.0, 1.0, n) * np.exp(-t / 0.018) * 0.14
    env = _adsr(n, attack=0.014, decay=0.05, sustain=0.82, release=rel)
    return (tone + breath) * env * (vel * 0.34)


def synth_cravo(freq: float, dur: float, vel: float = 0.8) -> np.ndarray:
    """Cravo FM 16-bit para arpejos barrocos/dramáticos do Boss."""
    rel = 0.08
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    mod_idx = 2.4 * np.exp(-t / 0.12) + 0.35
    mod = mod_idx * np.sin(2.0 * np.pi * (freq * 2.0) * t)
    car = np.sin(2.0 * np.pi * freq * t + mod) + 0.25 * np.sin(2.0 * np.pi * freq * 3.0 * t)
    env = np.exp(-t / max(0.14, dur * 0.9)) * _adsr(n, 0.003, 0.04, 0.75, rel)
    return car * env * (vel * 0.26)


def synth_baixo_piseiro(freq: float, dur: float, vel: float = 0.95) -> np.ndarray:
    """Baixo FM estilo Mega Drive / teclado de piseiro com ataque estalado e grave firme."""
    rel = 0.035
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    mod_idx = 1.8 * np.exp(-t / 0.045) + 0.25
    mod = mod_idx * np.sin(2.0 * np.pi * (freq * 2.0) * t)
    body = 0.85 * np.sin(2.0 * np.pi * freq * t + mod) + 0.45 * np.sin(2.0 * np.pi * freq * t)
    env = _adsr(n, attack=0.004, decay=0.09, sustain=0.62, release=rel)
    return body * env * (vel * 0.44)


def synth_teclado_brega(freqs: list[float], dur: float, vel: float = 0.7) -> np.ndarray:
    """Acorde rítmico curto de teclado/órgão brega 16-bit."""
    rel = 0.045
    n = int((dur + rel) * SR)
    t = np.arange(n, dtype=np.float64) / SR
    sig = np.zeros(n, dtype=np.float64)
    for f in freqs:
        p = 2.0 * np.pi * f * t
        sig += 0.7 * np.sin(p) + 0.35 * np.sin(2.0 * p) + 0.14 * np.sin(3.0 * p)
    sig /= max(1, len(freqs))
    env = _adsr(n, attack=0.006, decay=0.07, sustain=0.45, release=rel)
    return sig * env * (vel * 0.24)


# =============================================================================
# Kit de Percussão Piseiro & Forró 16-bit
# =============================================================================

def synth_kick(vel: float = 1.0) -> np.ndarray:
    dur = 0.18
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = 46.0 + 105.0 * np.exp(-t / 0.022)
    phase = 2.0 * np.pi * np.cumsum(f) / SR
    punch = np.sin(phase) * np.exp(-t / 0.075)
    click = np.sin(2.0 * np.pi * 1600.0 * t) * np.exp(-t / 0.004) * 0.18
    return np.tanh((punch + click) * 1.25) * (vel * 0.62)


def synth_snare(vel: float = 0.85, seed: int = 7) -> np.ndarray:
    dur = 0.16
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    f = 135.0 + 75.0 * np.exp(-t / 0.015)
    body = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.045) * 0.55
    noise = rng.normal(0.0, 1.0, n)
    # High-pass simples por diferença finita para brilho limpo
    hp = np.concatenate([[noise[0]], np.diff(noise)])
    snap = hp * np.exp(-t / 0.055) * 0.48
    return (body + snap) * (vel * 0.45)


def synth_triangle(open_ring: bool = False, vel: float = 0.7) -> np.ndarray:
    """Triângulo nordestino metálico (fechado 'tchic' ou aberto 'tiiing')."""
    dur = 0.26 if open_ring else 0.065
    decay = 0.095 if open_ring else 0.018
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    base = 2480.0
    ratios = (1.0, 2.13, 3.37, 4.82)
    sig = np.zeros(n, dtype=np.float64)
    for idx, r in enumerate(ratios):
        sig += (0.55 ** idx) * np.sin(2.0 * np.pi * base * r * t)
    env = np.exp(-t / decay) * (1.0 - np.exp(-t / 0.0015))
    return sig * env * (vel * 0.18)


def synth_shaker(vel: float = 0.5, seed: int = 19) -> np.ndarray:
    dur = 0.05
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, 1.0, n)
    hp = np.diff(noise, prepend=noise[0])
    hp2 = np.diff(hp, prepend=hp[0])
    return hp2 * np.exp(-t / 0.014) * (vel * 0.10)


def synth_agogo(high: bool = True, vel: float = 0.7) -> np.ndarray:
    dur = 0.22
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = 1046.5 if high else 784.0
    sig = np.sin(2.0 * np.pi * f * t) + 0.35 * np.sin(2.0 * np.pi * (f * 2.02) * t)
    env = np.exp(-t / 0.065) * (1.0 - np.exp(-t / 0.002))
    return sig * env * (vel * 0.20)


# =============================================================================
# Motor de Sequenciamento, Mixagem Estéreo e Loop Perfeito
# =============================================================================

class Sequencer16Bit:
    def __init__(self, bpm: float, bars: int, is_loop: bool = True, extra_tail_bars: int = 2) -> None:
        self.bpm = bpm
        self.bars = bars
        self.is_loop = is_loop
        self.step_sec = 60.0 / bpm / 4.0  # Semicolcheia (16 steps por compasso 4/4)
        self.bar_sec = self.step_sec * 16.0
        self.loop_samples = int(round(bars * self.bar_sec * SR))
        self.total_samples = self.loop_samples + int(round(extra_tail_bars * self.bar_sec * SR))
        self.buf = np.zeros((self.total_samples, 2), dtype=np.float64)
        self.rng = np.random.default_rng(42)

    def add(self, sample_pos: int, mono: np.ndarray, pan: float = 0.0, gain: float = 1.0) -> None:
        if sample_pos < 0 or sample_pos >= self.total_samples:
            return
        end = min(self.total_samples, sample_pos + len(mono))
        seg = mono[: end - sample_pos] * gain
        # Panning de potência constante (-1 esquerda .. +1 direita)
        angle = (np.clip(pan, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
        self.buf[sample_pos:end, 0] += seg * math.cos(angle)
        self.buf[sample_pos:end, 1] += seg * math.sin(angle)

    def place_note(self, step: float, inst: str, note: str, steps_dur: float,
                   vel: float = 0.85, pan: float = 0.0, gain: float = 1.0) -> None:
        pos = int(round(step * self.step_sec * SR))
        dur = max(0.03, steps_dur * self.step_sec)
        f = note_freq(note)
        if inst == "sanfona":
            wave = synth_sanfona(f, dur, vel, musette=False)
        elif inst == "musette":
            wave = synth_sanfona(f, dur, vel, musette=True)
        elif inst == "flauta":
            wave = synth_flauta(f, dur, vel, self.rng)
        elif inst == "cravo":
            wave = synth_cravo(f, dur, vel)
        elif inst == "baixo":
            wave = synth_baixo_piseiro(f, dur, vel)
        else:
            wave = synth_flauta(f, dur, vel, self.rng)
        self.add(pos, wave, pan=pan, gain=gain)

    def place_chord(self, step: float, notes: list[str], steps_dur: float,
                    vel: float = 0.72, pan: float = 0.25, gain: float = 1.0) -> None:
        pos = int(round(step * self.step_sec * SR))
        dur = max(0.03, steps_dur * self.step_sec)
        freqs = [note_freq(n) for n in notes]
        wave = synth_teclado_brega(freqs, dur, vel)
        self.add(pos, wave, pan=pan, gain=gain)

    def place_drum(self, step: float, kind: str, vel: float = 0.9, pan: float = 0.0) -> None:
        pos = int(round(step * self.step_sec * SR))
        if kind == "kick":
            w = synth_kick(vel)
        elif kind == "snare":
            w = synth_snare(vel, seed=pos % 997)
        elif kind == "tri_open":
            w = synth_triangle(open_ring=True, vel=vel)
        elif kind == "tri_closed":
            w = synth_triangle(open_ring=False, vel=vel)
        elif kind == "shaker":
            w = synth_shaker(vel, seed=pos % 991)
        elif kind == "agogo_hi":
            w = synth_agogo(high=True, vel=vel)
        elif kind == "agogo_lo":
            w = synth_agogo(high=False, vel=vel)
        else:
            return
        self.add(pos, w, pan=pan)

    def _apply_room_reverb(self, audio: np.ndarray, wet: float = 0.14) -> np.ndarray:
        """Reverb estéreo leve com multi-taps e amortecimento para colar o mix 16-bit."""
        taps_l = [(0.023, 0.38), (0.041, 0.27), (0.067, 0.19), (0.097, 0.12)]
        taps_r = [(0.029, 0.36), (0.047, 0.25), (0.073, 0.18), (0.109, 0.11)]
        rev = np.zeros_like(audio)
        for d_sec, g in taps_l:
            d = int(d_sec * SR)
            if d < len(audio):
                rev[d:, 0] += audio[:-d, 1] * g
        for d_sec, g in taps_r:
            d = int(d_sec * SR)
            if d < len(audio):
                rev[d:, 1] += audio[:-d, 0] * g
        # Amortecimento suave (média móvel simples) para tirar aspereza metálica do reverb
        rev[1:] = 0.55 * rev[1:] + 0.45 * rev[:-1]
        return audio + rev * wet

    def render_and_export(self, filename: str, target_peak_db: float = -1.5, reverb_wet: float = 0.13) -> dict[str, float | str]:
        processed = self._apply_room_reverb(self.buf, wet=reverb_wet)

        if self.is_loop:
            # Wrap-around matemático: soma a cauda além de `loop_samples` no início da faixa
            overflow = processed[self.loop_samples :]
            final = processed[: self.loop_samples].copy()
            wrap_len = min(len(overflow), len(final))
            final[:wrap_len] += overflow[:wrap_len]
        else:
            # One-shot: corta após fade-out natural da última nota
            final = processed[: self.loop_samples].copy()
            fade_n = min(len(final), int(0.18 * SR))
            final[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]

        # Saturação analógica sutil + normalização segura para -1.5 dBFS
        final = np.tanh(final * 1.12)
        peak = float(np.max(np.abs(final)))
        target_lin = 10.0 ** (target_peak_db / 20.0)
        if peak > 1e-6:
            final = final * (target_lin / peak)

        out_path = os.path.join(OUT_DIR, filename)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        pcm = final.astype(np.float32)
        with sf.SoundFile(out_path, "w", SR, 2, format="OGG", subtype="VORBIS") as wf:
            for i in range(0, len(pcm), 4096):
                wf.write(pcm[i : i + 4096])

        rms = float(np.sqrt(np.mean(final ** 2)))
        rms_db = 20.0 * math.log10(max(rms, 1e-8))
        peak_db = 20.0 * math.log10(max(float(np.max(np.abs(final))), 1e-8))
        size_kb = os.path.getsize(out_path) / 1024.0
        duration = len(final) / SR
        return {
            "file": filename,
            "duration_s": round(duration, 2),
            "size_kb": round(size_kb, 1),
            "peak_db": round(peak_db, 2),
            "rms_db": round(rms_db, 2),
        }


# =============================================================================
# Padrões Rítmicos Brasileiros (Piseiro / Baião / Brega 16-bit)
# =============================================================================

def add_piseiro_drums(seq: Sequencer16Bit, bars: int, energy: float = 1.0, use_agogo: bool = False) -> None:
    """Adiciona groove de Piseiro + Triângulo Nordestino por `bars` compassos."""
    for b in range(bars):
        base = b * 16
        # Bumbo piseiro: 1, e-do-2 (step 6), 3, e-do-4 (step 14) -> batida dançante
        for s, v in [(0, 1.0), (6, 0.78), (8, 0.95), (14, 0.80)]:
            seq.place_drum(base + s, "kick", vel=v * energy)
        # Caixa seca no contratempo (2 e 4) + ghost note no final da frase
        seq.place_drum(base + 4, "snare", vel=0.82 * energy, pan=-0.08)
        seq.place_drum(base + 12, "snare", vel=0.86 * energy, pan=-0.08)
        if b % 4 == 3:
            seq.place_drum(base + 14, "snare", vel=0.58 * energy, pan=-0.08)
            seq.place_drum(base + 15, "snare", vel=0.72 * energy, pan=-0.08)

        # Triângulo nordestino clássico (tchic-tchic-tiing-tchic)
        for s in range(16):
            if s % 4 == 2:
                seq.place_drum(base + s, "tri_open", vel=0.78 * energy, pan=0.28)
            elif s % 2 == 0:
                seq.place_drum(base + s, "tri_closed", vel=0.62 * energy, pan=0.28)
            else:
                seq.place_drum(base + s, "shaker", vel=0.42 * energy, pan=-0.28)

        if use_agogo:
            seq.place_drum(base + 0, "agogo_hi", vel=0.55, pan=0.35)
            seq.place_drum(base + 3, "agogo_lo", vel=0.52, pan=0.35)
            seq.place_drum(base + 6, "agogo_hi", vel=0.55, pan=0.35)
            seq.place_drum(base + 10, "agogo_lo", vel=0.52, pan=0.35)
            seq.place_drum(base + 12, "agogo_hi", vel=0.58, pan=0.35)


def add_piseiro_bass_and_chords(seq: Sequencer16Bit, progression: list[tuple[str, str, list[str]]],
                                bass_oct: int = 2, chord_gain: float = 0.85) -> None:
    """Escreve linha de baixo piseiro sincopada + acordes off-beat para uma lista de (root, fifth, chord_notes)."""
    for b, (root, fifth, chord_notes) in enumerate(progression):
        base = b * 16
        r_lo = f"{root}{bass_oct}"
        r_hi = f"{root}{bass_oct + 1}"
        f_lo = f"{fifth}{bass_oct}"

        # Baixo piseiro dançante
        seq.place_note(base + 0, "baixo", r_lo, 2.2, vel=0.95)
        seq.place_note(base + 3, "baixo", r_hi, 1.4, vel=0.78)
        seq.place_note(base + 6, "baixo", f_lo, 1.6, vel=0.86)
        seq.place_note(base + 8, "baixo", r_lo, 2.2, vel=0.94)
        seq.place_note(base + 11, "baixo", r_hi, 1.4, vel=0.78)
        seq.place_note(base + 14, "baixo", f_lo, 1.5, vel=0.84)

        # Chops rítmicos de teclado brega no contratempo (steps 2, 6, 10, 14)
        for s in (2, 6, 10, 14):
            seq.place_chord(base + s, chord_notes, 1.4, vel=0.72, pan=0.22, gain=chord_gain)


def write_melody(seq: Sequencer16Bit, start_bar: int, inst: str,
                 events: list[tuple[float, str, float, float]], pan: float = -0.1, gain: float = 1.0) -> None:
    base = start_bar * 16
    for step_offset, note, dur_steps, vel in events:
        seq.place_note(base + step_offset, inst, note, dur_steps, vel=vel, pan=pan, gain=gain)


# =============================================================================
# Composição das 5 Faixas Oficiais
# =============================================================================

def build_bgm_corrida_piseiro() -> dict[str, float | str]:
    """1. Tema Principal (Fases 1–3): 'Manhã Caótica de Pastelaria' — Brega-Piseiro 16-bit (136 BPM)."""
    seq = Sequencer16Bit(bpm=136.0, bars=16, is_loop=True)

    # Progressão Sol Maior / Mixolídio Nordestino (16 compassos)
    prog = [
        ("G", "D", ["G4", "B4", "D5"]),
        ("D", "A", ["F#4", "A4", "D5"]),
        ("E", "B", ["G4", "B4", "E5"]),
        ("C", "G", ["G4", "C5", "E5"]),
        ("G", "D", ["G4", "B4", "D5"]),
        ("D", "A", ["F#4", "A4", "D5"]),
        ("C", "G", ["G4", "C5", "E5"]),
        ("D", "A", ["F#4", "A4", "C5"]),  # D7 abrindo pro B
        ("E", "B", ["G4", "B4", "E5"]),
        ("B", "F#", ["F#4", "B4", "D5"]),
        ("C", "G", ["G4", "C5", "E5"]),
        ("G", "D", ["G4", "B4", "D5"]),
        ("A", "E", ["A4", "C5", "E5"]),
        ("F", "C", ["F4", "A4", "C5"]),   # Sabor nordestino Mixolídio!
        ("C", "G", ["G4", "C5", "E5"]),
        ("D", "A", ["F#4", "A4", "D5"]),
    ]
    add_piseiro_drums(seq, bars=16, energy=1.0)
    add_piseiro_bass_and_chords(seq, prog, bass_oct=2, chord_gain=0.85)

    # Parte A (Bars 0–3): Flauta matinal saltitante (espírito "só mais um dia comum")
    mel_a = [
        (0, "D5", 1.5, 0.92), (2, "E5", 1.5, 0.88), (4, "G5", 2.0, 0.95), (7, "E5", 1.0, 0.82),
        (8, "D5", 1.8, 0.90), (10, "B4", 1.6, 0.84), (12, "G4", 2.5, 0.88),
        (16, "A4", 1.5, 0.88), (18, "B4", 1.5, 0.88), (20, "D5", 2.0, 0.94), (23, "A4", 1.0, 0.80),
        (24, "F#4", 2.0, 0.86), (27, "A4", 1.5, 0.84), (30, "D5", 1.5, 0.90),
        (32, "E5", 1.5, 0.92), (34, "G5", 1.5, 0.95), (36, "E5", 1.5, 0.88), (38, "D5", 1.5, 0.86),
        (40, "B4", 2.0, 0.88), (43, "G4", 1.5, 0.82), (46, "B4", 1.5, 0.86),
        (48, "C5", 1.8, 0.90), (50, "D5", 1.6, 0.88), (52, "E5", 2.2, 0.94), (55, "G5", 1.2, 0.92),
        (56, "E5", 2.0, 0.90), (59, "D5", 1.5, 0.86), (62, "C5", 1.5, 0.84),
    ]
    write_melody(seq, 0, "flauta", mel_a, pan=-0.12, gain=1.0)

    # Parte A' (Bars 4–7): Sanfona 16-bit responde com mais energia
    mel_a2 = [
        (0, "G5", 1.5, 0.94), (2, "F#5", 1.2, 0.88), (4, "G5", 2.0, 0.95), (7, "D5", 1.0, 0.84),
        (8, "B4", 1.6, 0.88), (10, "D5", 1.6, 0.90), (12, "G5", 2.5, 0.95),
        (16, "F#5", 1.6, 0.92), (18, "E5", 1.6, 0.88), (20, "D5", 2.2, 0.92), (24, "A4", 2.0, 0.86),
        (27, "B4", 1.5, 0.84), (30, "D5", 1.5, 0.88),
        (32, "E5", 1.6, 0.92), (34, "F5", 1.5, 0.90), (36, "E5", 1.6, 0.88), (38, "C5", 1.6, 0.86),
        (40, "G4", 2.0, 0.86), (43, "C5", 1.6, 0.88), (46, "E5", 1.5, 0.90),
        (48, "D5", 2.0, 0.92), (51, "C5", 1.5, 0.86), (54, "B4", 1.5, 0.86), (56, "A4", 4.5, 0.90),
    ]
    write_melody(seq, 4, "sanfona", mel_a2, pan=0.08, gain=1.05)

    # Parte B (Bars 8–15): Puxada de sanfona + flauta dobrando no final
    mel_b = [
        (0, "E5", 2.0, 0.92), (3, "G5", 1.5, 0.92), (6, "F#5", 1.6, 0.90), (8, "E5", 2.2, 0.90),
        (11, "B4", 1.6, 0.84), (14, "E5", 1.5, 0.88),
        (16, "D5", 2.0, 0.90), (19, "F#5", 1.5, 0.90), (22, "E5", 1.6, 0.88), (24, "D5", 2.4, 0.90),
        (28, "B4", 2.0, 0.86),
        (32, "C5", 1.6, 0.90), (34, "E5", 1.6, 0.92), (36, "G5", 2.0, 0.96), (40, "E5", 2.0, 0.90),
        (43, "C5", 1.5, 0.86), (46, "E5", 1.5, 0.88),
        (48, "D5", 1.8, 0.92), (50, "B4", 1.6, 0.88), (52, "G4", 2.2, 0.88), (56, "B4", 2.0, 0.86),
        (59, "D5", 2.0, 0.90),
        # Compassos 12–15: virada Mixolídia (F natural) voltando pro Sol
        (64, "E5", 1.6, 0.92), (66, "C5", 1.6, 0.88), (68, "A4", 2.0, 0.88), (72, "C5", 2.0, 0.90),
        (75, "E5", 2.0, 0.92),
        (80, "F5", 2.0, 0.95), (83, "E5", 1.5, 0.90), (86, "D5", 1.8, 0.90), (88, "C5", 2.2, 0.88),
        (92, "A4", 2.0, 0.86),
        (96, "C5", 1.6, 0.90), (98, "D5", 1.6, 0.92), (100, "E5", 2.2, 0.95), (104, "G5", 2.2, 0.96),
        (108, "E5", 2.0, 0.90),
        (112, "F#5", 2.2, 0.95), (115, "E5", 1.6, 0.90), (118, "D5", 2.0, 0.92), (122, "B4", 1.6, 0.86),
        (125, "A4", 1.8, 0.88),
    ]
    write_melody(seq, 8, "sanfona", mel_b, pan=0.06, gain=1.02)
    # Dobra em terças de flauta nos últimos 4 compassos para dar clímax antes do loop
    write_melody(seq, 12, "flauta", [
        (0, "C5", 1.6, 0.72), (4, "E5", 2.0, 0.75), (8, "A4", 2.0, 0.72),
        (16, "C5", 2.0, 0.76), (22, "A4", 1.8, 0.72), (24, "F4", 2.0, 0.70),
        (32, "E5", 1.6, 0.78), (36, "G5", 2.2, 0.82), (40, "E5", 2.0, 0.78),
        (48, "D5", 2.2, 0.80), (54, "B4", 2.0, 0.76), (60, "D5", 1.8, 0.78),
    ], pan=-0.18, gain=0.85)

    return seq.render_and_export("bgm_corrida_piseiro_16bit.ogg")


def build_bgm_menu_manha() -> dict[str, float | str]:
    """2. Tema do Menu: versão leve e acolhedora de manhã na calçada (114 BPM)."""
    seq = Sequencer16Bit(bpm=114.0, bars=8, is_loop=True)
    prog = [
        ("G", "D", ["G4", "B4", "D5"]),
        ("D", "A", ["F#4", "A4", "D5"]),
        ("E", "B", ["G4", "B4", "E5"]),
        ("C", "G", ["G4", "C5", "E5"]),
        ("G", "D", ["G4", "B4", "D5"]),
        ("C", "G", ["G4", "C5", "E5"]),
        ("A", "E", ["A4", "C5", "E5"]),
        ("D", "A", ["F#4", "A4", "D5"]),
    ]
    # Percussão bem leve (triângulo + shaker + bumbo macio)
    for b in range(8):
        base = b * 16
        seq.place_drum(base + 0, "kick", vel=0.55)
        seq.place_drum(base + 8, "kick", vel=0.48)
        for s in range(16):
            if s % 4 == 2:
                seq.place_drum(base + s, "tri_open", vel=0.48, pan=0.25)
            elif s % 2 == 0:
                seq.place_drum(base + s, "shaker", vel=0.36, pan=-0.25)

    add_piseiro_bass_and_chords(seq, prog, bass_oct=2, chord_gain=0.62)

    mel_menu = [
        (0, "D5", 2.0, 0.82), (3, "E5", 1.8, 0.80), (6, "G5", 3.0, 0.86), (10, "D5", 2.2, 0.78),
        (16, "A4", 2.0, 0.78), (19, "B4", 1.8, 0.78), (22, "D5", 3.2, 0.84),
        (32, "E5", 2.0, 0.84), (35, "G5", 1.8, 0.86), (38, "E5", 2.2, 0.80), (42, "B4", 2.4, 0.78),
        (48, "C5", 2.0, 0.82), (51, "D5", 1.8, 0.82), (54, "E5", 3.5, 0.86), (60, "C5", 2.0, 0.78),
        (64, "D5", 2.0, 0.84), (67, "G5", 2.2, 0.88), (70, "F#5", 1.8, 0.82), (72, "D5", 3.0, 0.84),
        (80, "C5", 2.0, 0.82), (83, "E5", 2.0, 0.84), (86, "G5", 3.0, 0.88),
        (96, "E5", 2.2, 0.84), (100, "C5", 2.0, 0.80), (104, "A4", 3.0, 0.80),
        (112, "F#5", 2.4, 0.86), (116, "D5", 2.4, 0.84), (120, "A4", 3.5, 0.80),
    ]
    write_melody(seq, 0, "flauta", mel_menu, pan=-0.10, gain=0.95)
    return seq.render_and_export("bgm_menu_manha.ogg", target_peak_db=-2.5, reverb_wet=0.18)


def build_bgm_boss_critico() -> dict[str, float | str]:
    """3. Tema do Boss: 'Crítico Gastronômico' — Forró-Piseiro + Acordeão Francês 16-bit (148 BPM)."""
    seq = Sequencer16Bit(bpm=148.0, bars=16, is_loop=True)
    # Ré Menor Harmônica (C# dando tensão teatral Jacquin/Anton Ego)
    prog = [
        ("D", "A", ["D4", "F4", "A4"]),
        ("G", "D", ["G4", "Bb4", "D5"]),
        ("A", "E", ["E4", "G4", "C#5"]),
        ("D", "A", ["D4", "F4", "A4"]),
        ("Bb", "F", ["D4", "F4", "Bb4"]),
        ("G", "D", ["G4", "Bb4", "D5"]),
        ("E", "Bb", ["E4", "G4", "Bb4"]),
        ("A", "E", ["E4", "A4", "C#5"]),
        ("D", "A", ["D4", "F4", "A4"]),
        ("D", "A", ["D4", "F4", "A4"]),
        ("G", "D", ["G4", "Bb4", "D5"]),
        ("G", "D", ["G4", "Bb4", "D5"]),
        ("Bb", "F", ["D4", "F4", "Bb4"]),
        ("A", "E", ["E4", "G4", "C#5"]),
        ("D", "A", ["D4", "F4", "A4"]),
        ("A", "E", ["E4", "G4", "C#5"]),
    ]
    add_piseiro_drums(seq, bars=16, energy=1.08)

    # Baixo galopante urgente de boss (semicolcheias firmes)
    for b, (root, fifth, chord_notes) in enumerate(prog):
        base = b * 16
        r2, f2, r3 = f"{root}2", f"{fifth}2", f"{root}3"
        for s in (0, 2, 4, 6, 8, 10, 12, 14):
            note = r2 if s in (0, 4, 8, 12) else (r3 if s in (2, 10) else f2)
            seq.place_note(base + s, "baixo", note, 1.3, vel=0.95 if s % 4 == 0 else 0.78)
        for s in (2, 6, 10, 14):
            seq.place_chord(base + s, chord_notes, 1.1, vel=0.78, pan=0.25, gain=0.80)

    # Acordeão Musette Francês dramático (Bars 0–7)
    musette_a = [
        (0, "A5", 2.0, 0.94), (3, "Bb5", 1.5, 0.90), (6, "A5", 1.6, 0.90), (8, "F5", 2.2, 0.88),
        (12, "D5", 2.0, 0.88),
        (16, "G5", 2.0, 0.92), (19, "A5", 1.5, 0.90), (22, "Bb5", 1.6, 0.94), (24, "G5", 2.4, 0.90),
        (32, "E5", 1.8, 0.92), (34, "G5", 1.6, 0.90), (36, "C#6", 2.2, 0.96), (40, "A5", 2.2, 0.92),
        (44, "E5", 2.0, 0.86),
        (48, "F5", 2.0, 0.92), (51, "G5", 1.5, 0.90), (54, "A5", 2.0, 0.94), (58, "D5", 3.0, 0.90),
        # Bars 4–7
        (64, "Bb5", 2.0, 0.94), (67, "A5", 1.5, 0.90), (70, "G5", 1.6, 0.90), (72, "F5", 2.4, 0.90),
        (80, "G5", 2.0, 0.92), (83, "F5", 1.5, 0.88), (86, "E5", 1.6, 0.88), (88, "D5", 2.4, 0.90),
        (96, "E5", 1.8, 0.90), (98, "G5", 1.6, 0.90), (100, "Bb5", 2.2, 0.94), (104, "G5", 2.2, 0.90),
        (112, "A5", 2.5, 0.96), (116, "G5", 1.6, 0.90), (118, "E5", 1.6, 0.88), (120, "C#5", 3.5, 0.94),
    ]
    write_melody(seq, 0, "musette", musette_a, pan=-0.08, gain=1.02)

    # Parte B (Bars 8–15): Arpejos de Cravo Barroco + Acordeão respondendo!
    arp_patterns = [
        (["D5", "F5", "A5", "D6"], 8),
        (["D5", "F5", "A5", "D6"], 9),
        (["G5", "Bb5", "D6", "G5"], 10),
        (["G5", "Bb5", "D6", "G5"], 11),
        (["F5", "Bb5", "D6", "Bb5"], 12),
        (["E5", "A5", "C#6", "A5"], 13),
        (["D5", "F5", "A5", "D6"], 14),
        (["E5", "A5", "C#6", "E6"], 15),
    ]
    for arp, bar_idx in arp_patterns:
        base = bar_idx * 16
        for s in range(0, 16, 2):
            seq.place_note(base + s, "cravo", arp[(s // 2) % 4], 1.4, vel=0.78, pan=0.22, gain=0.95)

    write_melody(seq, 8, "musette", [
        (0, "D6", 3.0, 0.95), (6, "C#6", 2.0, 0.92), (8, "D6", 3.5, 0.96),
        (16, "A5", 3.0, 0.92), (22, "F5", 2.0, 0.88), (24, "D5", 4.0, 0.90),
        (32, "G5", 2.5, 0.92), (36, "Bb5", 2.5, 0.95), (40, "D6", 4.0, 0.96),
        (48, "C#6", 2.5, 0.94), (52, "Bb5", 2.5, 0.92), (56, "G5", 4.0, 0.90),
        (64, "F5", 2.5, 0.92), (68, "Bb5", 2.5, 0.95), (72, "D6", 3.5, 0.96),
        (80, "C#6", 2.5, 0.95), (84, "A5", 2.5, 0.92), (88, "E5", 3.5, 0.90),
        (96, "D5", 2.0, 0.92), (98, "F5", 2.0, 0.92), (100, "A5", 2.5, 0.95), (104, "D6", 3.5, 0.96),
        (112, "C#6", 2.5, 0.95), (116, "A5", 2.0, 0.92), (120, "E5", 3.5, 0.92),
    ], pan=-0.12, gain=1.0)

    return seq.render_and_export("bgm_boss_critico_16bit.ogg")


def build_jingle_fase_concluida() -> dict[str, float | str]:
    """4. Vinheta de Fim de Fase (~2.5s one-shot comemorativo em Sol Maior)."""
    seq = Sequencer16Bit(bpm=142.0, bars=1, is_loop=False, extra_tail_bars=1)
    # 1 compasso rápido + resolução no downbeat seguinte (~2.3–2.5s total)
    notes = [
        (0, "G4", 1.2, 0.88), (2, "B4", 1.2, 0.90), (4, "D5", 1.2, 0.92), (6, "G5", 1.4, 0.95),
        (8, "E5", 1.2, 0.90), (10, "F#5", 1.2, 0.92), (12, "G5", 1.8, 0.96), (14, "A5", 1.4, 0.94),
        (16, "B5", 5.5, 1.00),
    ]
    write_melody(seq, 0, "sanfona", notes, pan=0.05, gain=1.05)
    write_melody(seq, 0, "flauta", [
        (0, "D5", 1.2, 0.80), (4, "G5", 1.2, 0.85), (8, "G5", 1.2, 0.86), (12, "B5", 1.8, 0.90),
        (16, "D6", 5.5, 0.96),
    ], pan=-0.15, gain=0.9)
    seq.place_note(0, "baixo", "G2", 6.0, vel=0.95)
    seq.place_note(12 * seq.step_sec * 0 + 12, "baixo", "D3", 3.0, vel=0.9)
    seq.place_note(16, "baixo", "G2", 6.0, vel=1.0)
    seq.place_chord(16, ["G4", "B4", "D5"], 5.0, vel=0.9, pan=0.2)

    for s in (0, 4, 8, 12, 14, 15, 16):
        seq.place_drum(s, "snare" if s in (12, 14, 15) else "kick", vel=0.9)
    seq.place_drum(16, "tri_open", vel=0.95, pan=0.25)

    # Ajusta janela exata de ~2.55s para a vinheta fechar limpo com cauda
    seq.loop_samples = int(2.55 * SR)
    return seq.render_and_export("jingle_fase_concluida.ogg", target_peak_db=-1.5, reverb_wet=0.16)


def build_bgm_vitoria_expediente() -> dict[str, float | str]:
    """5. Tema de Vitória: 'Pastelaria Aberta a Tempo!' — Dó Maior ensolarado (122 BPM)."""
    seq = Sequencer16Bit(bpm=122.0, bars=8, is_loop=True)
    prog = [
        ("C", "G", ["E4", "G4", "C5"]),
        ("G", "D", ["D4", "G4", "B4"]),
        ("A", "E", ["E4", "A4", "C5"]),
        ("F", "C", ["F4", "A4", "C5"]),
        ("D", "A", ["F4", "A4", "C5"]),
        ("G", "D", ["F4", "G4", "B4"]),
        ("C", "G", ["E4", "G4", "C5"]),
        ("G", "D", ["F4", "G4", "B4"]),
    ]
    add_piseiro_drums(seq, bars=8, energy=0.88, use_agogo=True)
    add_piseiro_bass_and_chords(seq, prog, bass_oct=2, chord_gain=0.78)

    mel_win = [
        (0, "G5", 1.8, 0.92), (2, "E5", 1.6, 0.88), (4, "C5", 2.2, 0.90), (8, "E5", 1.8, 0.88),
        (11, "G5", 2.2, 0.92),
        (16, "F5", 1.8, 0.90), (18, "D5", 1.6, 0.86), (20, "B4", 2.2, 0.86), (24, "D5", 2.2, 0.88),
        (28, "G5", 2.0, 0.92),
        (32, "E5", 1.8, 0.90), (34, "C5", 1.6, 0.86), (36, "A4", 2.4, 0.88), (40, "C5", 2.0, 0.88),
        (44, "E5", 2.0, 0.90),
        (48, "F5", 2.0, 0.92), (51, "A5", 2.0, 0.95), (54, "G5", 2.2, 0.92), (58, "F5", 2.2, 0.88),
        (64, "D5", 1.8, 0.88), (66, "F5", 1.8, 0.90), (68, "A5", 2.2, 0.94), (72, "F5", 2.2, 0.90),
        (80, "G5", 1.8, 0.92), (82, "F5", 1.6, 0.88), (84, "D5", 2.2, 0.88), (88, "B4", 2.4, 0.86),
        (96, "C5", 1.8, 0.90), (98, "E5", 1.8, 0.92), (100, "G5", 2.4, 0.96), (104, "C6", 3.2, 0.98),
        (112, "B5", 2.0, 0.92), (116, "G5", 2.0, 0.90), (120, "D5", 3.0, 0.88),
    ]
    write_melody(seq, 0, "flauta", mel_win, pan=-0.12, gain=0.95)
    # Harmonia de sanfona em terças nos últimos 2 compassos
    write_melody(seq, 6, "sanfona", [
        (0, "E5", 1.8, 0.78), (2, "G5", 1.8, 0.80), (4, "E5", 2.4, 0.84), (8, "G5", 3.2, 0.88),
        (16, "G5", 2.0, 0.84), (20, "D5", 2.0, 0.80), (24, "B4", 3.0, 0.78),
    ], pan=0.14, gain=0.88)

    return seq.render_and_export("bgm_vitoria_expediente.ogg", target_peak_db=-2.0, reverb_wet=0.15)


def main() -> None:
    print(f"Gerando trilhas 16-bit em: {OUT_DIR}\n")
    builders = [
        build_bgm_menu_manha,
        build_bgm_corrida_piseiro,
        build_bgm_boss_critico,
        build_jingle_fase_concluida,
        build_bgm_vitoria_expediente,
    ]
    for fn in builders:
        stats = fn()
        print(
            f"[OK] {stats['file']:30s} | {stats['duration_s']:5.2f}s | "
            f"{stats['size_kb']:6.1f} KB | peak {stats['peak_db']:5.2f} dBFS | RMS {stats['rms_db']:6.2f} dBFS"
        )


if __name__ == "__main__":
    main()
