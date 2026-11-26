#!/usr/bin/env python3
"""
Exécution locale contrôlée de NVIDIA Parakeet TDT v3 (nvidia/parakeet-tdt-0.6b-v3)
sur macOS Apple Silicon via onnx-asr (poids ONNX officiels FP32 + Silero VAD) pour le Benchmark v2.0.
- Charge le modèle et le VAD 1 fois en mémoire avant de chronométrer chaque fichier neutre (sample_01..03.mp3).
- Décodage 16 kHz mono PCM via ffmpeg avant inférence ONNX.
- Met à jour runs_metadata.json avec le contexte matériel exact et les temps mesurés.
"""

from __future__ import annotations

import json
import platform
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import onnx_asr

REPO_ROOT = Path(__file__).resolve().parents[3]
BASE_DIR = REPO_ROOT / "open-science" / "benchmark-v2"
AUDIO_DIR = BASE_DIR / "audio"
RAW_DIR = BASE_DIR / "raw_outputs" / "nvidia_parakeet_v3"
RUNS_META_PATH = BASE_DIR / "runs_metadata.json"
SAMPLES = ["sample_01", "sample_02", "sample_03"]
MODEL_NAME = "nemo-parakeet-tdt-0.6b-v3"


def get_mac_hardware() -> str:
    try:
        chip = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
        ram_bytes = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip())
        ram_gb = round(ram_bytes / (1024 ** 3))
        return f"Local macOS {platform.mac_ver()[0]} — {chip}, {ram_gb} Go RAM (onnx-asr CPU FP32 + Silero VAD)"
    except Exception:
        return "Local macOS Apple Silicon (onnx-asr CPU FP32 + Silero VAD)"


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[nvidia_parakeet_v3] Chargement du modèle ONNX officiel {MODEL_NAME} + Silero VAD...", flush=True)
    t_load0 = time.perf_counter()
    model = onnx_asr.load_model(MODEL_NAME, providers=["CPUExecutionProvider"])
    vad = onnx_asr.load_vad("silero")
    asr = model.with_vad(vad)
    load_sec = time.perf_counter() - t_load0
    print(f"[nvidia_parakeet_v3] Modèle + VAD chargés en {load_sec:.2f}s.", flush=True)

    timings = {}
    with tempfile.TemporaryDirectory() as tmpdir:
        for sid in SAMPLES:
            audio_path = AUDIO_DIR / f"{sid}.mp3"
            wav_path = Path(tmpdir) / f"{sid}_16k.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(audio_path), "-ar", "16000", "-ac", "1", str(wav_path), "-loglevel", "error"],
                check=True,
            )
            print(f"[nvidia_parakeet_v3] Transcription {audio_path.name} (ONNX FP32 + Silero VAD)...", flush=True)
            t0 = time.perf_counter()
            segs = list(asr.recognize(str(wav_path)))
            elapsed = time.perf_counter() - t0
            timings[sid] = elapsed

            segments_data = []
            parts = []
            for s in segs:
                txt = (getattr(s, "text", None) or "").strip()
                if txt:
                    parts.append(txt)
                segments_data.append({
                    "start": round(float(getattr(s, "start", 0.0)), 3),
                    "end": round(float(getattr(s, "end", 0.0)), 3),
                    "text": txt,
                })
            full_text = " ".join(parts).strip()
            (RAW_DIR / f"{sid}.txt").write_text(full_text + "\n", encoding="utf-8")
            raw_payload = {
                "model": MODEL_NAME,
                "runtime": "onnx-asr (CPUExecutionProvider FP32) + silero VAD",
                "processing_sec": round(elapsed, 3),
                "text": full_text,
                "segments": segments_data,
            }
            (RAW_DIR / f"{sid}_raw.json").write_text(
                json.dumps(raw_payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(
                f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, {len(segments_data)} segs, {len(full_text)} chars)",
                flush=True,
            )

    meta = json.loads(RUNS_META_PATH.read_text(encoding="utf-8"))
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    hw = get_mac_hardware()
    for t in meta["tools"]:
        if t["tool_id"] == "nvidia_parakeet_v3":
            t["run_date"] = now_iso
            t["engine_version"] = "nvidia/parakeet-tdt-0.6b-v3 (ONNX FP32 + Silero VAD, sans diarisation)"
            t["hardware_or_network_context"] = hw
            t["processing_sec"] = {k: round(v, 2) for k, v in timings.items()}
            t["status"] = "completed"
            break
    RUNS_META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[nvidia_parakeet_v3] Terminé ! Temps : {timings} | Matériel : {hw}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
