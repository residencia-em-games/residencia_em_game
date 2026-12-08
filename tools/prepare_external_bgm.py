"""
Utilitário Híbrido de Pós-Processamento de BGM Externa (Suno / Udio / DAW)
==========================================================================
Recorta, aplica crossfade equal-power para loop contínuo, normaliza para
-1.5 dBFS e exporta em Ogg Vorbis 44.1 kHz direto em `corrida-caldo-de-cana/assets/audio/`.

Uso:
    python tools/prepare_external_bgm.py <entrada.wav|ogg|flac> <saida.ogg> [opções]

Exemplos:
    python tools/prepare_external_bgm.py Downloads/piseiro_suno.wav bgm_corrida_piseiro_16bit.ogg --start 4.0 --duration 28.2 --crossfade 1.5
    python tools/prepare_external_bgm.py Downloads/jingle.wav jingle_fase_concluida.ogg --start 0.0 --duration 2.5 --no-loop
"""

from __future__ import annotations

import argparse
import os
import sys
import numpy as np
import soundfile as sf

TARGET_SR: int = 44100
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(REPO_ROOT, "corrida-caldo-de-cana", "assets", "audio")


def _resample_linear(data: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    if orig_sr == target_sr:
        return data
    n_out = int(round(len(data) * target_sr / orig_sr))
    x_old = np.linspace(0.0, 1.0, len(data), endpoint=False)
    x_new = np.linspace(0.0, 1.0, n_out, endpoint=False)
    out = np.empty((n_out, data.shape[1]), dtype=np.float64)
    for ch in range(data.shape[1]):
        out[:, ch] = np.interp(x_new, x_old, data[:, ch])
    return out


def prepare_bgm(
    input_path: str,
    output_name: str,
    start_sec: float = 0.0,
    duration_sec: float = 0.0,
    crossfade_sec: float = 1.2,
    loop: bool = True,
    target_peak_db: float = -1.5,
) -> str:
    data, sr = sf.read(input_path, dtype="float64", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    elif data.shape[1] > 2:
        data = data[:, :2]

    data = _resample_linear(data, sr, TARGET_SR)

    start_idx = max(0, int(round(start_sec * TARGET_SR)))
    if duration_sec > 0.0:
        end_idx = min(len(data), start_idx + int(round(duration_sec * TARGET_SR)))
    else:
        end_idx = len(data)

    clip = data[start_idx:end_idx].copy()
    if len(clip) < TARGET_SR // 4:
        raise ValueError("Trecho recortado curto demais (< 0.25s).")

    if loop and crossfade_sec > 0.0:
        xf_n = min(int(round(crossfade_sec * TARGET_SR)), len(clip) // 3)
        if xf_n > 32:
            # Equal-power crossfade usando a sobra anterior ou o próprio final sobreposto ao início
            pre_start = start_idx - xf_n
            if pre_start >= 0:
                tail_src = data[pre_start:start_idx]
            else:
                tail_src = clip[-xf_n:].copy()
                clip = clip[:-xf_n]
                xf_n = min(xf_n, len(clip))
                tail_src = tail_src[:xf_n]

            theta = np.linspace(0.0, np.pi / 2.0, xf_n)[:, None]
            fade_in = np.sin(theta)
            fade_out = np.cos(theta)
            # Mistura a cauda no início e no fim para transição contínua
            clip[:xf_n] = clip[:xf_n] * fade_in + tail_src * fade_out
    elif not loop:
        fade_n = min(len(clip), int(0.15 * TARGET_SR))
        clip[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]

    peak = float(np.max(np.abs(clip)))
    target_lin = 10.0 ** (target_peak_db / 20.0)
    if peak > 1e-6:
        clip *= target_lin / peak

    out_path = output_name if os.path.isabs(output_name) else os.path.join(AUDIO_DIR, output_name)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    pcm = clip.astype(np.float32)
    with sf.SoundFile(out_path, "w", TARGET_SR, 2, format="OGG", subtype="VORBIS") as wf:
        for i in range(0, len(pcm), 4096):
            wf.write(pcm[i : i + 4096])
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepara BGM externa em .ogg normalizado e loopável para Godot 4.")
    parser.add_argument("input", help="Arquivo de entrada (.wav, .ogg, .flac)")
    parser.add_argument("output", help="Nome do arquivo .ogg de saída (ex.: bgm_corrida_piseiro_16bit.ogg)")
    parser.add_argument("--start", type=float, default=0.0, help="Início do recorte em segundos")
    parser.add_argument("--duration", type=float, default=0.0, help="Duração em segundos (0 = até o fim)")
    parser.add_argument("--crossfade", type=float, default=1.2, help="Duração do crossfade de loop em segundos")
    parser.add_argument("--no-loop", action="store_true", help="Desativa crossfade de loop e aplica fade-out final")
    parser.add_argument("--peak-db", type=float, default=-1.5, help="Pico máximo em dBFS (padrão -1.5)")
    args = parser.parse_args()

    out = prepare_bgm(
        input_path=args.input,
        output_name=args.output,
        start_sec=args.start,
        duration_sec=args.duration,
        crossfade_sec=args.crossfade,
        loop=not args.no_loop,
        target_peak_db=args.peak_db,
    )
    print(f"[OK] Exportado para: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
