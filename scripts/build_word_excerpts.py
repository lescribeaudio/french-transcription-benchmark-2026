"""Build frontend/src/data/benchmarkV2WordExcerpts.json from the real Benchmark v2.0 outputs."""
import csv, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from word_excerpts_lib import extract  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
CSV = ROOT / "frontend/public/docs/benchmark-v2/benchmark_v2_summary.csv"
OUT = ROOT / "frontend/src/data/benchmarkV2WordExcerpts.json"

LABELS = {
    "lescribe_g4h": "Le Scribe Audio",
    "mistral_voxtral_3": "Mistral Voxtral 3",
    "noota": "Noota",
    "google_gemini_3_5_transcribe": "Google Gemini 3.5 Transcribe",
    "macwhisper": "MacWhisper (Whisper Large v3)",
    "turboscribe": "TurboScribe (Whisper Large v3)",
    "goodtape": "Good Tape",
    "noscribe": "noScribe v0.8 (Whisper Large v3)",
    "happyscribe": "Happy Scribe",
    "assemblyai_stt_3_7": "AssemblyAI STT-3.7",
    "sonix": "Sonix",
    "speechmatics": "Speechmatics Ursa 2",
    "elevenlabs_scribe_v3": "ElevenLabs Scribe v3",
    "openai_gpt_transcribe_diarize": "OpenAI gpt-4o-transcribe-diarize",
    "microsoft_word_365": "Microsoft Word 365",
    "amberscript": "AmberScript",
    "gladia": "Gladia Solaria 3",
    "deepgram_nova_3": "Deepgram Nova-3",
    "microsoft_mai_transcribe_2": "Microsoft MAI-Transcribe-2",
    "nvidia_parakeet_v3": "NVIDIA Parakeet TDT v3",
}

SAMPLES = [
    {
        "key": "sample_01",
        "tabLabel": "Éch. 1 · Médecine & autisme",
        "title": "Médecine & autisme — entretien semi-directif de recherche (Canal-U, sample_01)",
        "defaultCompetitor": "mistral_voxtral_3",
        "passages": [
            ("Alors, au début, on était dans un chalet du CNRS", "à Port aux Rocs"),
            ("Par rapport à la création de l'ARAPI", "recherche stricto sensu"),
        ],
    },
    {
        "key": "sample_02",
        "tabLabel": "Éch. 2 · Physique-chimie & patrimoine",
        "title": "Physique-chimie & patrimoine — entretien semi-directif de recherche (Canal-U, sample_02)",
        "defaultCompetitor": "turboscribe",
        "passages": [
            ("Dans le cadre de ce master 2", "d'étudier des matières premières"),
            ("J'ai une amie notamment", "concours dans les écoles"),
        ],
    },
    {
        "key": "sample_03",
        "tabLabel": "Éch. 3 · Écologie & hydrobiologie",
        "title": "Écologie & hydrobiologie — entretien semi-directif de recherche (Canal-U, sample_03)",
        "defaultCompetitor": "microsoft_word_365",
        "passages": [
            ("Et puis, à la fin de cette maîtrise", "du côté de Poitiers"),
            ("Et là, le stage de DEA", "poissons migrateurs"),
        ],
    },
]


def main():
    rows = {r["tool_id"]: r for r in csv.DictReader(CSV.open(encoding="utf-8"))}
    systems = [
        {"id": tid, "label": LABELS[tid], "rank": int(rows[tid]["rank"]),
         "meanWordRevisions": float(rows[tid]["mean_word_revisions"])}
        for tid in sorted(LABELS, key=lambda t: int(rows[t]["rank"]))
    ]
    out_samples = []
    for i, s in enumerate(SAMPLES, start=1):
        passages = []
        for a, b in s["passages"]:
            ex = extract(f"0{i}", a, b, verbose=False)
            passages.append({
                "reference": ex["gold"],
                "referenceWords": ex["goldWords"],
                "systems": {tid: ex["systems"][tid] for tid in LABELS},
            })
        out_samples.append({
            "key": s["key"],
            "tabLabel": s["tabLabel"],
            "title": s["title"],
            "defaultCompetitor": s["defaultCompetitor"],
            "sampleWordRevisions": {tid: int(rows[tid][f"s{i}_word_revs"]) for tid in LABELS},
            "passages": passages,
        })
    data = {
        "edition": "Benchmark v2.0 — 25 novembre 2026",
        "note": "Généré par open-science/benchmark-v2/scripts/build_word_excerpts.py à partir de normalized_outputs/ (texte de référence tapé à la main vs sortie brute de chaque système).",
        "systems": systems,
        "samples": out_samples,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    for s in out_samples:
        for p in s["passages"]:
            lsa = p["systems"]["lescribe_g4h"]["revisions"]
            comp = p["systems"][s["defaultCompetitor"]]["revisions"]
            print(s["key"], p["referenceWords"], "mots | LSA", lsa, "|", s["defaultCompetitor"], comp)
    print("wrote", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
