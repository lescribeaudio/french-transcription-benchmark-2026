#!/usr/bin/env python3
"""
Lanceur contrôlé des moteurs API pour le Benchmark v2.0 (corpus Canal-U 3 x 10 min).
- Utilise strictement les fichiers neutres audio/sample_01..03.mp3 (sans métadonnées).
- Langue forcée 'fr', diarisation activée partout où supportée, zéro glossaire / context_bias.
- Mesure exacte du temps de traitement (time.perf_counter()) et mise à jour de runs_metadata.json.

Usage :
  backend/venv/bin/python3 open-science/benchmark-v2/scripts/run_api_models.py --models elevenlabs_scribe_v3 deepgram_nova_3 assemblyai_stt_3_7 speechmatics gladia microsoft_mai_transcribe_2 openai_gpt_transcribe_diarize
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

REPO_ROOT = Path(__file__).resolve().parents[3]
BASE_DIR = REPO_ROOT / "open-science" / "benchmark-v2"
AUDIO_DIR = BASE_DIR / "audio"
RAW_DIR = BASE_DIR / "raw_outputs"
RUNS_META_PATH = BASE_DIR / "runs_metadata.json"
SAMPLES = ["sample_01", "sample_02", "sample_03"]


def load_env_files() -> Dict[str, str]:
    env_map: Dict[str, str] = {}
    for env_path in (BASE_DIR / ".env.bench", REPO_ROOT / "backend" / ".env"):
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and v and not os.environ.get(k):
                os.environ[k] = v
            if k and v:
                env_map[k] = v
    return env_map


def update_runs_metadata(
    tool_id: str,
    processing_sec: Dict[str, float],
    engine_version: Optional[str] = None,
    notes_append: Optional[str] = None,
) -> None:
    meta = json.loads(RUNS_META_PATH.read_text(encoding="utf-8"))
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for t in meta["tools"]:
        if t["tool_id"] == tool_id:
            t["run_date"] = now_iso
            t["processing_sec"] = {k: round(v, 2) for k, v in processing_sec.items()}
            t["status"] = "completed"
            if engine_version:
                t["engine_version"] = engine_version
            if notes_append:
                base_notes = t.get("notes") or ""
                if notes_append not in base_notes:
                    t["notes"] = (base_notes + " | " + notes_append).strip(" |")
            break
    RUNS_META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def format_speaker_turns(turns: List[Tuple[str, str]]) -> str:
    """Regroupe les segments consécutifs d'un même locuteur sans altérer aucun mot."""
    spk_map: Dict[str, str] = {}
    lines: List[str] = []
    cur_spk: Optional[str] = None
    cur_parts: List[str] = []
    for raw_spk, text in turns:
        txt = (text or "").strip()
        if not txt:
            continue
        key = str(raw_spk if raw_spk is not None else "0")
        if key not in spk_map:
            spk_map[key] = f"Intervenant {len(spk_map) + 1}"
        spk = spk_map[key]
        if spk != cur_spk:
            if cur_spk and cur_parts:
                lines.append(f"{cur_spk} : {' '.join(cur_parts)}")
            cur_spk = spk
            cur_parts = [txt]
        else:
            cur_parts.append(txt)
    if cur_spk and cur_parts:
        lines.append(f"{cur_spk} : {' '.join(cur_parts)}")
    return "\n".join(lines).strip() + "\n"


def run_mistral_voxtral_3() -> None:
    tool_id = "mistral_voxtral_3"
    api_key = os.environ.get("MISTRAL_API_KEY") or os.environ.get("VOXTRAL_API_KEY")
    if not api_key:
        raise RuntimeError("MISTRAL_API_KEY / VOXTRAL_API_KEY manquante.")

    out_dir = RAW_DIR / tool_id
    out_dir.mkdir(parents=True, exist_ok=True)
    url = "https://api.mistral.ai/v1/audio/transcriptions"
    headers = {"Authorization": f"Bearer {api_key}"}

    timings: Dict[str, float] = {}
    for sid in SAMPLES:
        audio_path = AUDIO_DIR / f"{sid}.mp3"
        print(f"[{tool_id}] Envoi {audio_path.name} à voxtral-small-transcribe-3...", flush=True)
        file_bytes = audio_path.read_bytes()
        files = {"file": (audio_path.name, file_bytes, "audio/mpeg")}
        data_payload = {
            "model": "voxtral-small-transcribe-3",
            "diarize": "true",
            "timestamp_granularities": "segment",
            "language": "fr",
        }
        t0 = time.perf_counter()
        with httpx.Client(timeout=360.0) as client:
            resp = client.post(url, headers=headers, files=files, data=data_payload)
            if resp.status_code == 422:
                data_no_lang = {k: v for k, v in data_payload.items() if k != "language"}
                t0 = time.perf_counter()
                resp = client.post(url, headers=headers, files=files, data=data_no_lang)
        elapsed = time.perf_counter() - t0
        if resp.status_code != 200:
            raise RuntimeError(f"Erreur Mistral ({resp.status_code}): {resp.text[:500]}")

        res = resp.json()
        timings[sid] = elapsed
        (out_dir / f"{sid}_raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

        segments = res.get("segments") or []
        if segments:
            turns = [
                (str(seg.get("speaker_id") or seg.get("speaker") or seg.get("speaker_label") or "0"), seg.get("text") or "")
                for seg in segments
            ]
            final_text = format_speaker_turns(turns)
        else:
            final_text = (res.get("text") or "").strip() + "\n"

        (out_dir / f"{sid}.txt").write_text(final_text, encoding="utf-8")
        print(f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, {len(final_text)} chars)", flush=True)

    update_runs_metadata(tool_id, timings)
    print(f"[{tool_id}] Terminé ! Temps : {timings}", flush=True)


def run_gemini_3_5_transcribe() -> None:
    tool_id = "google_gemini_3_5_transcribe"
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY manquante.")

    from google import genai  # type: ignore

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    out_dir = RAW_DIR / tool_id
    out_dir.mkdir(parents=True, exist_ok=True)

    timings: Dict[str, float] = {}
    used_mode = "interactions_v1beta_smart_fr"

    for sid in SAMPLES:
        audio_path = AUDIO_DIR / f"{sid}.mp3"
        print(f"[{tool_id}] Upload {audio_path.name} vers Google Files API...", flush=True)
        uploaded = client.files.upload(file=str(audio_path))
        try:
            while getattr(uploaded, "state", None) and str(uploaded.state.name) == "PROCESSING":
                time.sleep(1.0)
                uploaded = client.files.get(name=uploaded.name)

            file_uri = getattr(uploaded, "uri", None) or f"https://generativelanguage.googleapis.com/v1beta/{uploaded.name}"
            url = "https://generativelanguage.googleapis.com/v1beta/interactions"
            headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
            payload = {
                "model": "gemini-3.5-transcribe",
                "input": [{"type": "audio", "uri": file_uri, "mime_type": "audio/mpeg"}],
                "generation_config": {
                    "transcription_config": {
                        "language_codes": ["fr-FR"],
                        "mode": "smart",
                    }
                },
            }

            print(f"[{tool_id}] Inférence gemini-3.5-transcribe (mode=smart, fr-FR) sur {sid}...", flush=True)
            t0 = time.perf_counter()
            with httpx.Client(timeout=360.0) as hclient:
                resp = hclient.post(url, headers=headers, json=payload)
            elapsed = time.perf_counter() - t0
            if resp.status_code != 200:
                raise RuntimeError(f"Erreur gemini-3.5-transcribe ({resp.status_code}): {resp.text[:800]}")

            res = resp.json()
            timings[sid] = elapsed
            (out_dir / f"{sid}_raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

            extracted_parts: List[str] = []
            for st in res.get("steps") or []:
                for c in st.get("content") or []:
                    if isinstance(c, dict) and c.get("text"):
                        extracted_parts.append(str(c["text"]).strip())
            if not extracted_parts:
                for o in res.get("outputs") or []:
                    if isinstance(o, dict) and o.get("text"):
                        extracted_parts.append(str(o["text"]).strip())
            final_text = "\n".join(extracted_parts).strip() or json.dumps(res, ensure_ascii=False)
            (out_dir / f"{sid}.txt").write_text(final_text + "\n", encoding="utf-8")
            print(f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, {len(final_text)} chars)", flush=True)
        finally:
            try:
                client.files.delete(name=uploaded.name)
            except Exception:
                pass

    update_runs_metadata(tool_id, timings, notes_append=f"mode={used_mode}")
    print(f"[{tool_id}] Terminé ! Temps : {timings}", flush=True)


def run_elevenlabs_scribe_v3() -> None:
    tool_id = "elevenlabs_scribe_v3"
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY manquante.")

    out_dir = RAW_DIR / tool_id
    out_dir.mkdir(parents=True, exist_ok=True)
    url = "https://api.elevenlabs.io/v1/speech-to-text"
    headers = {"xi-api-key": api_key}

    timings: Dict[str, float] = {}
    used_model = "scribe_v3"
    for sid in SAMPLES:
        audio_path = AUDIO_DIR / f"{sid}.mp3"
        print(f"[{tool_id}] Envoi {audio_path.name} à ElevenLabs ({used_model}, fra, diarize=true)...", flush=True)
        file_bytes = audio_path.read_bytes()
        files = {"file": (audio_path.name, file_bytes, "audio/mpeg")}
        data_payload = {
            "model_id": used_model,
            "language_code": "fra",
            "diarize": "true",
            "tag_audio_events": "false",
        }
        t0 = time.perf_counter()
        with httpx.Client(timeout=360.0) as client:
            resp = client.post(url, headers=headers, files=files, data=data_payload)
            if resp.status_code in (400, 404, 422) and "scribe_v3" in resp.text:
                used_model = "scribe_v2"
                data_payload["model_id"] = used_model
                print(f"  -> Fallback sur {used_model}...", flush=True)
                t0 = time.perf_counter()
                resp = client.post(url, headers=headers, files=files, data=data_payload)
        elapsed = time.perf_counter() - t0
        if resp.status_code != 200:
            raise RuntimeError(f"Erreur ElevenLabs ({resp.status_code}): {resp.text[:800]}")

        res = resp.json()
        timings[sid] = elapsed
        (out_dir / f"{sid}_raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

        # Reconstruction exacte depuis words[] avec speaker_id
        words = res.get("words") or []
        if words and any(w.get("speaker_id") for w in words):
            spk_map: Dict[str, str] = {}
            lines: List[str] = []
            cur_spk: Optional[str] = None
            cur_buf: List[str] = []
            for w in words:
                wtype = w.get("type", "word")
                txt = w.get("text") or ""
                if wtype == "audio_event":
                    continue
                raw_spk = w.get("speaker_id")
                if raw_spk:
                    if raw_spk not in spk_map:
                        spk_map[raw_spk] = f"Intervenant {len(spk_map) + 1}"
                    spk = spk_map[raw_spk]
                    if cur_spk is None:
                        cur_spk = spk
                    elif spk != cur_spk and wtype == "word":
                        line = "".join(cur_buf).strip()
                        if line:
                            lines.append(f"{cur_spk} : {line}")
                        cur_spk = spk
                        cur_buf = []
                cur_buf.append(txt)
            if cur_spk and cur_buf:
                line = "".join(cur_buf).strip()
                if line:
                    lines.append(f"{cur_spk} : {line}")
            final_text = "\n".join(lines).strip() + "\n"
        else:
            final_text = (res.get("text") or "").strip() + "\n"

        (out_dir / f"{sid}.txt").write_text(final_text, encoding="utf-8")
        print(f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, {len(final_text)} chars)", flush=True)

    update_runs_metadata(tool_id, timings, engine_version=f"{used_model} (language=fra, diarize=true)")
    print(f"[{tool_id}] Terminé ! Temps : {timings}", flush=True)


def run_deepgram_nova_3() -> None:
    tool_id = "deepgram_nova_3"
    api_key = os.environ.get("DEEPGRAM_API_KEY")
    if not api_key:
        raise RuntimeError("DEEPGRAM_API_KEY manquante.")

    out_dir = RAW_DIR / tool_id
    out_dir.mkdir(parents=True, exist_ok=True)
    url = "https://api.deepgram.com/v1/listen"
    params = {
        "model": "nova-3",
        "language": "fr",
        "smart_format": "true",
        "punctuate": "true",
        "diarize": "true",
        "utterances": "true",
    }
    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": "audio/mpeg",
    }

    timings: Dict[str, float] = {}
    for sid in SAMPLES:
        audio_path = AUDIO_DIR / f"{sid}.mp3"
        print(f"[{tool_id}] Envoi {audio_path.name} à Deepgram Nova-3 (fr, smart_format, diarize)...", flush=True)
        file_bytes = audio_path.read_bytes()
        t0 = time.perf_counter()
        with httpx.Client(timeout=360.0) as client:
            resp = client.post(url, params=params, headers=headers, content=file_bytes)
        elapsed = time.perf_counter() - t0
        if resp.status_code != 200:
            raise RuntimeError(f"Erreur Deepgram ({resp.status_code}): {resp.text[:800]}")

        res = resp.json()
        timings[sid] = elapsed
        (out_dir / f"{sid}_raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

        utterances = (res.get("results") or {}).get("utterances") or []
        if utterances:
            turns = [(str(u.get("speaker", 0)), u.get("transcript") or "") for u in utterances]
            final_text = format_speaker_turns(turns)
        else:
            alt = (((res.get("results") or {}).get("channels") or [{}])[0].get("alternatives") or [{}])[0]
            final_text = (alt.get("transcript") or "").strip() + "\n"

        (out_dir / f"{sid}.txt").write_text(final_text, encoding="utf-8")
        print(f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, {len(final_text)} chars)", flush=True)

    update_runs_metadata(tool_id, timings, engine_version="nova-3 (fr, smart_format=true, diarize=true)")
    print(f"[{tool_id}] Terminé ! Temps : {timings}", flush=True)


def run_assemblyai_stt_3_7() -> None:
    tool_id = "assemblyai_stt_3_7"
    api_key = os.environ.get("ASSEMBLYAI_API_KEY")
    if not api_key:
        raise RuntimeError("ASSEMBLYAI_API_KEY manquante.")

    out_dir = RAW_DIR / tool_id
    out_dir.mkdir(parents=True, exist_ok=True)
    headers = {"authorization": api_key}

    timings: Dict[str, float] = {}
    used_model = "assemblyai-stt-3-7"
    with httpx.Client(timeout=360.0) as client:
        for sid in SAMPLES:
            audio_path = AUDIO_DIR / f"{sid}.mp3"
            print(f"[{tool_id}] Upload {audio_path.name} vers AssemblyAI...", flush=True)
            up_resp = client.post(
                "https://api.assemblyai.com/v2/upload",
                headers={**headers, "content-type": "application/octet-stream"},
                content=audio_path.read_bytes(),
            )
            if up_resp.status_code != 200:
                raise RuntimeError(f"Erreur AssemblyAI upload ({up_resp.status_code}): {up_resp.text[:500]}")
            audio_url = up_resp.json()["upload_url"]

            payload = {
                "audio_url": audio_url,
                "speech_models": [used_model],
                "language_code": "fr",
                "speaker_labels": True,
                "punctuate": True,
                "format_text": True,
            }
            print(f"[{tool_id}] Lancement transcription {used_model} sur {sid}...", flush=True)
            t0 = time.perf_counter()
            job_resp = client.post("https://api.assemblyai.com/v2/transcript", headers=headers, json=payload)
            if job_resp.status_code in (400, 422):
                # Fallback vers universal-3-pro ou universal-2 si nom non accepté
                for fallback_m in ("universal-3-pro", "universal-2"):
                    payload["speech_models"] = [fallback_m]
                    t0 = time.perf_counter()
                    job_resp = client.post("https://api.assemblyai.com/v2/transcript", headers=headers, json=payload)
                    if job_resp.status_code == 200:
                        used_model = fallback_m
                        break
            if job_resp.status_code != 200:
                raise RuntimeError(f"Erreur AssemblyAI job ({job_resp.status_code}): {job_resp.text[:800]}")
            job_id = job_resp.json()["id"]

            while True:
                poll = client.get(f"https://api.assemblyai.com/v2/transcript/{job_id}", headers=headers)
                if poll.status_code != 200:
                    raise RuntimeError(f"Erreur AssemblyAI poll ({poll.status_code}): {poll.text[:500]}")
                res = poll.json()
                status = res.get("status")
                if status == "completed":
                    break
                if status == "error":
                    raise RuntimeError(f"Erreur AssemblyAI transcription: {res.get('error')}")
                time.sleep(1.0)
            elapsed = time.perf_counter() - t0
            timings[sid] = elapsed
            (out_dir / f"{sid}_raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

            utterances = res.get("utterances") or []
            if utterances:
                turns = [(str(u.get("speaker") or "A"), u.get("text") or "") for u in utterances]
                final_text = format_speaker_turns(turns)
            else:
                final_text = (res.get("text") or "").strip() + "\n"

            (out_dir / f"{sid}.txt").write_text(final_text, encoding="utf-8")
            print(f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, model={used_model}, {len(final_text)} chars)", flush=True)

    update_runs_metadata(tool_id, timings, engine_version=f"{used_model} (fr, speaker_labels=true)")
    print(f"[{tool_id}] Terminé ! Temps : {timings}", flush=True)


def run_gladia() -> None:
    tool_id = "gladia"
    api_key = os.environ.get("GLADIA_API_KEY")
    if not api_key:
        raise RuntimeError("GLADIA_API_KEY manquante.")

    out_dir = RAW_DIR / tool_id
    out_dir.mkdir(parents=True, exist_ok=True)
    headers = {"x-gladia-key": api_key}

    timings: Dict[str, float] = {}
    used_model = "solaria-3"
    with httpx.Client(timeout=360.0) as client:
        for sid in SAMPLES:
            audio_path = AUDIO_DIR / f"{sid}.mp3"
            print(f"[{tool_id}] Upload {audio_path.name} vers Gladia...", flush=True)
            up_resp = client.post(
                "https://api.gladia.io/v2/upload",
                headers=headers,
                files={"audio": (audio_path.name, audio_path.read_bytes(), "audio/mpeg")},
            )
            if up_resp.status_code not in (200, 201):
                raise RuntimeError(f"Erreur Gladia upload ({up_resp.status_code}): {up_resp.text[:800]}")
            audio_url = up_resp.json()["audio_url"]

            payload: Dict[str, Any] = {
                "audio_url": audio_url,
                "model": used_model,
                "language_config": {"languages": ["fr"]},
                "diarization": True,
            }
            print(f"[{tool_id}] Lancement transcription Gladia ({used_model}, fr, diarization=true) sur {sid}...", flush=True)
            t0 = time.perf_counter()
            job_resp = client.post("https://api.gladia.io/v2/pre-recorded", headers=headers, json=payload)
            if job_resp.status_code in (400, 422):
                payload.pop("model", None)
                used_model = "default"
                t0 = time.perf_counter()
                job_resp = client.post("https://api.gladia.io/v2/pre-recorded", headers=headers, json=payload)
            if job_resp.status_code not in (200, 201):
                raise RuntimeError(f"Erreur Gladia job ({job_resp.status_code}): {job_resp.text[:800]}")
            job_data = job_resp.json()
            result_url = job_data.get("result_url") or f"https://api.gladia.io/v2/pre-recorded/{job_data['id']}"

            while True:
                poll = client.get(result_url, headers=headers)
                if poll.status_code != 200:
                    raise RuntimeError(f"Erreur Gladia poll ({poll.status_code}): {poll.text[:500]}")
                res = poll.json()
                status = res.get("status")
                if status == "done":
                    break
                if status == "error":
                    raise RuntimeError(f"Erreur Gladia transcription: {res}")
                time.sleep(1.0)
            elapsed = time.perf_counter() - t0
            timings[sid] = elapsed
            (out_dir / f"{sid}_raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

            trans = (res.get("result") or {}).get("transcription") or {}
            utterances = trans.get("utterances") or []
            if utterances:
                turns = [(str(u.get("speaker", 0)), u.get("text") or "") for u in utterances]
                final_text = format_speaker_turns(turns)
            else:
                final_text = (trans.get("full_transcript") or "").strip() + "\n"

            (out_dir / f"{sid}.txt").write_text(final_text, encoding="utf-8")
            print(f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, model={used_model}, {len(final_text)} chars)", flush=True)

    update_runs_metadata(tool_id, timings, engine_version=f"Gladia {used_model} (fr, diarization=true)")
    print(f"[{tool_id}] Terminé ! Temps : {timings}", flush=True)


def run_speechmatics() -> None:
    tool_id = "speechmatics"
    api_key = os.environ.get("SPEECHMATICS_API_KEY")
    if not api_key:
        raise RuntimeError("SPEECHMATICS_API_KEY manquante.")

    out_dir = RAW_DIR / tool_id
    out_dir.mkdir(parents=True, exist_ok=True)
    base_url = "https://eu1.asr.api.speechmatics.com/v2"
    headers = {"Authorization": f"Bearer {api_key}"}

    timings: Dict[str, float] = {}
    with httpx.Client(timeout=360.0) as client:
        for sid in SAMPLES:
            audio_path = AUDIO_DIR / f"{sid}.mp3"
            config = {
                "type": "transcription",
                "transcription_config": {
                    "language": "fr",
                    "operating_point": "enhanced",
                    "diarization": "speaker",
                },
            }
            print(f"[{tool_id}] Envoi {audio_path.name} à Speechmatics EU1 (enhanced, fr, diarization=speaker)...", flush=True)
            t0 = time.perf_counter()
            job_resp = client.post(
                f"{base_url}/jobs/",
                headers=headers,
                files={"data_file": (audio_path.name, audio_path.read_bytes(), "audio/mpeg")},
                data={"config": json.dumps(config)},
            )
            if job_resp.status_code not in (200, 201):
                raise RuntimeError(f"Erreur Speechmatics job ({job_resp.status_code}): {job_resp.text[:800]}")
            job_id = job_resp.json()["id"]

            while True:
                st_resp = client.get(f"{base_url}/jobs/{job_id}", headers=headers)
                if st_resp.status_code != 200:
                    raise RuntimeError(f"Erreur Speechmatics status ({st_resp.status_code}): {st_resp.text[:500]}")
                st_data = st_resp.json().get("job") or st_resp.json()
                status = st_data.get("status")
                if status == "done":
                    break
                if status in ("rejected", "deleted", "error"):
                    raise RuntimeError(f"Erreur Speechmatics job: {st_data}")
                time.sleep(1.5)

            tr_resp = client.get(f"{base_url}/jobs/{job_id}/transcript?format=json-v2", headers=headers)
            if tr_resp.status_code != 200:
                raise RuntimeError(f"Erreur Speechmatics transcript ({tr_resp.status_code}): {tr_resp.text[:500]}")
            elapsed = time.perf_counter() - t0
            res = tr_resp.json()
            timings[sid] = elapsed
            (out_dir / f"{sid}_raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

            # Reconstruction fidèle depuis results[] (words + punctuation avec attaches_to)
            results = res.get("results") or []
            spk_map: Dict[str, str] = {}
            lines: List[str] = []
            cur_spk: Optional[str] = None
            cur_tokens: List[str] = []
            for item in results:
                itype = item.get("type")
                alts = item.get("alternatives") or []
                if not alts:
                    continue
                alt = alts[0]
                content = alt.get("content") or ""
                if not content:
                    continue
                raw_spk = alt.get("speaker")
                if itype == "word" and raw_spk and raw_spk != "UU":
                    if raw_spk not in spk_map:
                        spk_map[raw_spk] = f"Intervenant {len(spk_map) + 1}"
                    spk = spk_map[raw_spk]
                    if cur_spk is None:
                        cur_spk = spk
                    elif spk != cur_spk:
                        if cur_tokens:
                            lines.append(f"{cur_spk} : {''.join(cur_tokens).strip()}")
                        cur_spk = spk
                        cur_tokens = []
                if itype == "punctuation":
                    attaches_to = item.get("attaches_to", "previous")
                    if attaches_to == "previous":
                        cur_tokens.append(content)
                    else:
                        if cur_tokens and not cur_tokens[-1].endswith(" "):
                            cur_tokens.append(" ")
                        cur_tokens.append(content)
                else:
                    if cur_tokens and not cur_tokens[-1].endswith((" ", "'", "’", "-", "(")):
                        cur_tokens.append(" ")
                    cur_tokens.append(content)
            if cur_spk and cur_tokens:
                lines.append(f"{cur_spk} : {''.join(cur_tokens).strip()}")
            elif cur_tokens:
                lines.append("".join(cur_tokens).strip())
            final_text = "\n".join(lines).strip() + "\n"

            (out_dir / f"{sid}.txt").write_text(final_text, encoding="utf-8")
            print(f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, {len(final_text)} chars)", flush=True)

    update_runs_metadata(tool_id, timings, engine_version="Speechmatics Ursa 2 (EU1, enhanced, fr, speaker diarization)")
    print(f"[{tool_id}] Terminé ! Temps : {timings}", flush=True)


def run_microsoft_mai_transcribe_2() -> None:
    tool_id = "microsoft_mai_transcribe_2"
    api_key = os.environ.get("AZURE_SPEECH_KEY")
    endpoint = (os.environ.get("AZURE_SPEECH_ENDPOINT") or "").rstrip("/")
    if not api_key or not endpoint:
        raise RuntimeError("AZURE_SPEECH_KEY ou AZURE_SPEECH_ENDPOINT manquante.")

    out_dir = RAW_DIR / tool_id
    out_dir.mkdir(parents=True, exist_ok=True)
    url = f"{endpoint}/speechtotext/transcriptions:transcribe?api-version=2025-10-15"
    headers = {"Ocp-Apim-Subscription-Key": api_key}

    timings: Dict[str, float] = {}
    used_def_mode = "MAI-Transcribe-2+diarization"
    with httpx.Client(timeout=360.0) as client:
        for sid in SAMPLES:
            audio_path = AUDIO_DIR / f"{sid}.mp3"
            definition = {
                "enhancedMode": {"enabled": True, "model": "MAI-Transcribe-2"},
                "diarization": {"enabled": True},
                "locales": ["fr-FR"],
            }
            print(f"[{tool_id}] Envoi {audio_path.name} à Azure Speech MAI-Transcribe-2 (fr-FR, diarization)...", flush=True)
            file_bytes = audio_path.read_bytes()
            t0 = time.perf_counter()
            resp = client.post(
                url,
                headers=headers,
                files={"audio": (audio_path.name, file_bytes, "audio/mpeg")},
                data={"definition": json.dumps(definition)},
            )
            if resp.status_code in (400, 422) and "diarization" in resp.text.lower():
                definition.pop("diarization", None)
                used_def_mode = "MAI-Transcribe-2_no_diarization"
                t0 = time.perf_counter()
                resp = client.post(
                    url,
                    headers=headers,
                    files={"audio": (audio_path.name, file_bytes, "audio/mpeg")},
                    data={"definition": json.dumps(definition)},
                )
            elapsed = time.perf_counter() - t0
            if resp.status_code != 200:
                raise RuntimeError(f"Erreur Azure MAI-Transcribe-2 ({resp.status_code}): {resp.text[:800]}")

            res = resp.json()
            timings[sid] = elapsed
            (out_dir / f"{sid}_raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

            phrases = res.get("phrases") or []
            if phrases and any("speaker" in p for p in phrases):
                turns = [(str(p.get("speaker", 0)), p.get("text") or "") for p in phrases]
                final_text = format_speaker_turns(turns)
            else:
                comb = res.get("combinedPhrases") or []
                final_text = "\n".join((c.get("text") or "").strip() for c in comb if c.get("text")).strip() + "\n"

            (out_dir / f"{sid}.txt").write_text(final_text, encoding="utf-8")
            print(f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, {len(final_text)} chars)", flush=True)

    update_runs_metadata(tool_id, timings, engine_version=f"MAI-Transcribe-2 (Azure Fast Transcription 2025-10-15, {used_def_mode})")
    print(f"[{tool_id}] Terminé ! Temps : {timings}", flush=True)


def run_openai_gpt_transcribe_diarize() -> None:
    tool_id = "openai_gpt_transcribe_diarize"
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY manquante.")

    out_dir = RAW_DIR / tool_id
    out_dir.mkdir(parents=True, exist_ok=True)
    url = "https://api.openai.com/v1/audio/transcriptions"
    headers = {"Authorization": f"Bearer {api_key}"}

    timings: Dict[str, float] = {}
    with httpx.Client(timeout=360.0) as client:
        for sid in SAMPLES:
            audio_path = AUDIO_DIR / f"{sid}.mp3"
            print(f"[{tool_id}] Envoi {audio_path.name} à OpenAI gpt-4o-transcribe-diarize (fr, diarized_json)...", flush=True)
            file_bytes = audio_path.read_bytes()
            files = {"file": (audio_path.name, file_bytes, "audio/mpeg")}
            data_payload = {
                "model": "gpt-4o-transcribe-diarize",
                "language": "fr",
                "response_format": "diarized_json",
                "chunking_strategy": "auto",
            }
            t0 = time.perf_counter()
            resp = client.post(url, headers=headers, files=files, data=data_payload)
            elapsed = time.perf_counter() - t0
            if resp.status_code != 200:
                raise RuntimeError(f"Erreur OpenAI ({resp.status_code}): {resp.text[:800]}")

            res = resp.json()
            timings[sid] = elapsed
            (out_dir / f"{sid}_raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

            segments = res.get("segments") or []
            if segments:
                turns = [(str(seg.get("speaker") or "A"), seg.get("text") or "") for seg in segments]
                final_text = format_speaker_turns(turns)
            else:
                final_text = (res.get("text") or "").strip() + "\n"

            (out_dir / f"{sid}.txt").write_text(final_text, encoding="utf-8")
            print(f"  -> OK {sid} en {elapsed:.2f}s (RTF={elapsed/600.0:.4f}, {len(final_text)} chars)", flush=True)

    update_runs_metadata(tool_id, timings, engine_version="gpt-4o-transcribe-diarize (fr, diarized_json)")
    print(f"[{tool_id}] Terminé ! Temps : {timings}", flush=True)


RUNNERS = {
    "mistral_voxtral_3": run_mistral_voxtral_3,
    "google_gemini_3_5_transcribe": run_gemini_3_5_transcribe,
    "elevenlabs_scribe_v3": run_elevenlabs_scribe_v3,
    "deepgram_nova_3": run_deepgram_nova_3,
    "assemblyai_stt_3_7": run_assemblyai_stt_3_7,
    "gladia": run_gladia,
    "speechmatics": run_speechmatics,
    "microsoft_mai_transcribe_2": run_microsoft_mai_transcribe_2,
    "openai_gpt_transcribe_diarize": run_openai_gpt_transcribe_diarize,
}


def main() -> int:
    load_env_files()
    parser = argparse.ArgumentParser(description="Exécution contrôlée des modèles API pour Benchmark v2.0")
    parser.add_argument(
        "--models",
        nargs="+",
        required=True,
        choices=list(RUNNERS.keys()),
        help="Modèles API à lancer.",
    )
    parser.add_argument(
        "--continue-on-error",
        action="store_true",
        help="Continue avec les modèles suivants en cas d'erreur sur un fournisseur.",
    )
    args = parser.parse_args()
    errors: Dict[str, str] = {}
    for m in args.models:
        try:
            RUNNERS[m]()
        except Exception as exc:
            print(f"[ERREUR] {m}: {exc}", file=sys.stderr, flush=True)
            errors[m] = str(exc)
            if not args.continue_on_error:
                return 1
    if errors:
        print("\nRésumé des erreurs :", json.dumps(errors, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
