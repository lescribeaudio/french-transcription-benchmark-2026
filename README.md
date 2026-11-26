---
license: cc-by-4.0
language:
  - fr
pretty_name: "Benchmark Officiel v2.0 de Précision des IA de Transcription en Français (20 Systèmes, 60 PDF Word)"
size_categories:
  - n<1K
task_categories:
  - automatic-speech-recognition
tags:
  - french
  - speech-to-text
  - asr-benchmark
  - whisper
  - voxtral
  - diarization
  - cpwer
  - canal-u
  - shs
---

# Benchmark v2.0 — Transcription Audio IA en Français (20 Systèmes, Corpus Canal-U, Vérité Terrain Lissée)

[![DOI v2.0.0](https://zenodo.org/badge/DOI/10.5281/zenodo.24561004.svg)](https://doi.org/10.5281/zenodo.24561004)
[![Concept DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24087382.svg)](https://doi.org/10.5281/zenodo.24087382)
[![HAL](https://img.shields.io/badge/CNRS_HAL-hal--05865820-1e3a8a.svg)](https://hal.science/hal-05865820)
[![License: CC BY 4.0](https://img.shields.io/badge/Data-CC_BY_4.0-blue.svg)](https://creativecommons.org/licenses/by/4.0/)
[![License: MIT](https://img.shields.io/badge/Scripts-MIT-green.svg)](./LICENSE)

> **Statut : `v2.0.0` complet, publié et figé** — Toutes les transcriptions des **20 systèmes** (10 logiciels clé en main + 10 moteurs API / open-weights) ont été générées le **25 novembre 2026** sur les mêmes 3 extraits neutres de **10 minutes d'enregistrement** (`30 min` cumulées, `4 121` mots de vérité terrain frappée intégralement au clavier en vidéo), produisant **60 rapports PDF natifs Microsoft Word** (`Révision > Comparer`).

- **DOI officiel CERN / Zenodo (`v2.0.0`)** : [https://doi.org/10.5281/zenodo.24561004](https://doi.org/10.5281/zenodo.24561004) *(DOI conceptuel toutes versions : `10.5281/zenodo.24087382` · archive `v1.1.0` : `10.5281/zenodo.24215193`)*
- **Archive Ouverte Nationale CNRS HAL** : [https://hal.science/hal-05865820](https://hal.science/hal-05865820)
- **Portail Open Data France (`data.gouv.fr`)** : [https://www.data.gouv.fr/datasets/benchmark-officiel-v2-0-de-precision-des-20-ia-de-transcription-audio-en-francais-2026-60-rapports-word-pdf](https://www.data.gouv.fr/datasets/benchmark-officiel-v2-0-de-precision-des-20-ia-de-transcription-audio-en-francais-2026-60-rapports-word-pdf)
- **Vidéo de présentation Benchmark v2.0 (1 min 59)** : [https://youtu.be/Cu4zz2zdyPQ](https://youtu.be/Cu4zz2zdyPQ)
- **Page canonique, explorateur interactif & consultation directe des 60 PDF** : [https://lescribeaudio.com/benchmarks-precision-transcription-ia-francais](https://lescribeaudio.com/benchmarks-precision-transcription-ia-francais)
- **Rapport scientifique PDF complet (`v2.0.0`)** : [french-transcription-benchmark-2026-v2.0.0.pdf](./french-transcription-benchmark-2026-v2.0.0.pdf)
- **Auteur & éditeur** : **Jérémie Terral** (`ORCID 0009-0005-9574-5236`) — **LE SCRIBE AUDIO** (35650 Le Rheu, France — `info@lescribeaudio.com` — `+33 9 61 44 46 64`)
- **Licences** : **CC-BY-4.0** (données, vérités terrain, sorties brutes/normalisées, rapports PDF Word) et **MIT** (scripts d'évaluation et connecteurs).

---

## Academic Abstract (English)

**Title:** *Open Benchmark v2.0 of French Automatic Speech Recognition and AI Transcription Systems (2026): 20 Commercial & Open-Weights Systems Evaluated via Microsoft Word Track Changes, WER, cpWER and Domain Terminology.*

**Abstract:** Synchronous (executed November 25, 2026), open, and fully reproducible benchmark comparing **20 French AI transcription systems**—10 turnkey software platforms (*Le Scribe Audio*, *Noota*, *MacWhisper*, *TurboScribe*, *Good Tape*, *noScribe v0.8*, *Happy Scribe*, *Sonix*, *Microsoft Word 365*, *AmberScript*) and 10 cloud API / open-weights models (*Mistral Voxtral Small Transcribe 3*, *Google Gemini 3.5 Transcribe*, *AssemblyAI STT-3.7*, *Speechmatics Ursa 2*, *ElevenLabs Scribe v3*, *OpenAI GPT-4o Transcribe Diarize*, *Gladia Solaria 3*, *Deepgram Nova-3*, *Microsoft MAI-Transcribe-2*, *NVIDIA Parakeet TDT v3*)—across three public French research interviews from the **Canal-U** higher-education archive (3 × 10 minutes, 4,121 words, neutral metadata-stripped filenames). To eliminate anchoring bias, each clean-verbatim gold standard was typed manually from scratch with timestamped screen-capture video proofs and frozen SHA-256 hashes prior to evaluation. Using **60 native Microsoft Word Track Changes PDF reports** and an MIT-licensed Python pipeline separating substantive word edits from punctuation/case variations, sequential two-pass multimodal inference (*Le Scribe Audio*, Google Cloud Vertex AI Europe under Zero Data Retention, OVHcloud France AES-256 storage) ranks **#1/20 across all quality metrics** with **82.0 true word edits per 10 minutes** (**71 word substitutions across 30 min**, 2.5× fewer than the 179.5 average of the other 19 systems; **97.2%** accuracy across 40 domain acronyms; **7.88% cpWER**). In editorial workflows where manual transcription from scratch requires **4 to 7 hours per audio hour**, two-pass pre-transcription reduces full ear-checked editing on a 100% editable `.docx` file to **2 to 3 hours per audio hour** (cutting drafting time in half).

---

## 1. Classement définitif (20 systèmes — 25 novembre 2026, sur 10 min par extrait)

| Rang | Solution | Catégorie | Rév. Word vrais mots (moy.) | Ratio mots | Éch. 1 / 2 / 3 *(mots)* | Ponct./casse | Rév. Word totales | WER | WER hors disfl. | Subst. (S) | cpWER (diar.) | Sigles (40) | RTF moy. | p-value |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | **Le Scribe Audio** *(Passe 2 Gemini 4 Hydrogen Low)* | Logiciel | **82,0** | **1,00×** | `99 / 97 / 50` | 124,0 | **206,0** | **7,88 %** | **7,85 %** | **71** | **7,88 %** | **97,2 %** | 0,134 | Réf. |
| **2** | **Mistral Voxtral Small Transcribe 3** | API | **95,0** | 1,16× | `107 / 118 / 60` | 131,0 | 226,0 | 8,41 % | 8,41 % | 117 | 8,43 % | 82,9 % | 0,029 | `0,7686` |
| **3** | **Noota** | Logiciel | **101,7** | 1,24× | `105 / 115 / 85` | 128,0 | 229,7 | 8,60 % | 8,48 % | 114 | 10,17 % | 88,1 % | 0,095 | `0,0006` |
| **4** | **Google Gemini 3.5 Transcribe** *(mode Smart)* | API | **108,0** | 1,32× | `123 / 109 / 92` | 109,7 | 217,7 | 10,11 % | 10,02 % | 131 | 18,04 % | 87,7 % | 0,015 | `0,0056` |
| **5** | **MacWhisper** *(Large v3 WhisperKit + Speaker Rec.)* | Logiciel | **116,3** | 1,42× | `112 / 155 / 82` | 122,7 | 239,0 | 9,62 % | 9,62 % | 152 | 9,75 % | 80,1 % | 0,416 | `0,1388` |
| **6** | **TurboScribe** *(Mode Baleine)* | Logiciel | **118,3** | 1,44× | `122 / 152 / 81` | 149,3 | 267,7 | 10,39 % | 10,39 % | 152 | 10,96 % | 80,6 % | 0,163 | `0,3846` |
| **7** | **Good Tape** | Logiciel | **122,3** | 1,49× | `113 / 151 / 103` | 134,3 | 256,7 | 9,72 % | 9,50 % | 139 | 9,89 % | 75,4 % | 0,069 | `0,1046` |
| **8** | **noScribe v0.8** *(Large v3 + Pyannote, 2 loc.)* | Logiciel | **125,3** | 1,53× | `145 / 131 / 100` | 142,3 | 267,7 | 9,72 % | 9,58 % | 136 | 9,99 % | 80,6 % | 0,518 | `<0,0001` |
| **9** | **Happy Scribe** | Logiciel | **129,0** | 1,57× | `127 / 142 / 118` | 144,0 | 273,0 | 10,89 % | 10,09 % | 121 | 10,89 % | 78,2 % | 0,081 | `0,0004` |
| **10** | **AssemblyAI STT-3.7** | API | **138,0** | 1,68× | `133 / 139 / 142` | 125,0 | 263,0 | 12,55 % | 11,25 % | 120 | 14,06 % | 92,9 % | 0,013 | `<0,0001` |
| **11** | **Sonix** | Logiciel | **141,3** | 1,72× | `139 / 172 / 113` | 168,0 | 309,3 | 12,83 % | 12,75 % | 173 | 16,71 % | 87,7 % | 0,083 | `<0,0001` |
| **12** | **Speechmatics Ursa 2** *(EU1 Enhanced)* | API | **141,7** | 1,73× | `138 / 172 / 115` | 167,3 | 309,0 | 12,79 % | 12,72 % | 173 | 16,67 % | 87,7 % | 0,151 | `<0,0001` |
| **13** | **ElevenLabs Scribe v3** | API | **153,3** | 1,87× | `157 / 143 / 160` | 102,7 | 256,0 | 14,95 % | 11,79 % | 107 | 14,95 % | 87,7 % | 0,017 | `<0,0001` |
| **14** | **OpenAI GPT-4o Transcribe Diarize** | API | **160,3** | 1,96× | `173 / 177 / 131` | 134,3 | 294,7 | 15,91 % | 15,28 % | 326 | 29,63 % | 73,0 % | 0,430 | `<0,0001` |
| **15** | **Microsoft Word 365** *(Transcrire)* | Logiciel | **161,0** | 1,96× | `168 / 145 / 170` | 143,3 | 304,3 | 14,44 % | 13,92 % | 188 | 14,75 % | 82,9 % | 0,040 | `<0,0001` |
| **16** | **AmberScript** | Logiciel | **162,7** | 1,98× | `175 / 180 / 133` | 166,3 | 329,0 | 15,00 % | 14,88 % | 231 | 18,13 % | 69,8 % | 0,044 | `<0,0001` |
| **17** | **Gladia** *(Solaria 3)* | API | **179,0** | 2,18× | `178 / 203 / 156` | 145,3 | 324,3 | 14,60 % | 14,08 % | 215 | 15,79 % | 75,0 % | 0,018 | `<0,0001` |
| **18** | **Deepgram Nova-3** | API | **182,0** | 2,22× | `189 / 214 / 143` | 123,3 | 305,3 | 15,55 % | 15,55 % | 200 | 16,84 % | 72,6 % | **0,008** | `<0,0001` |
| **19** | **Microsoft MAI-Transcribe-2** *(Azure East US)* | API | **211,7** | 2,58× | `206 / 212 / 217` | 106,3 | 318,0 | 20,77 % | 15,20 % | 140 | 46,72 % | 87,7 % | 0,009 | `<0,0001` |
| **20** | **NVIDIA Parakeet TDT v3** *(Open-Weights local)* | API | **220,3** | 2,69× | `225 / 216 / 220` | 134,0 | 354,3 | 26,53 % | 25,26 % | 475 | 35,45 % | 70,2 % | 0,155 | `<0,0001` |

---

## 2. Preuves vidéo d'indépendance de la vérité terrain (frappe au clavier depuis zéro)

- **Échantillon 1 (`sample_01.mp3`, ARAPI / GIS Autisme)** — `34 min 43 s` : https://youtu.be/C4l52mTF6wY
- **Échantillon 2 (`sample_02.mp3`, Marie Collin — CEMHTI / CNRS Orléans)** — `39 min 19 s` : https://youtu.be/2XBsBGLTrV4
- **Échantillon 3 (`sample_03.mp3`, Catherine Boisneau — Univ. de Tours / CITERES)** — `37 min 53 s` : https://youtu.be/7WBY18tkcxE

---

## 3. Arborescence du package Open Science (`v2.0.0`)

```text
french-transcription-benchmark-2026/
├── README.md                                  # Vue d'ensemble, classement 20/20 et guide de reproduction
├── PROTOCOLE_SCIENTIFIQUE.md                  # Méthodologie complète (FR, date unique 25/11/2026, biais, limites, COI)
├── ANALYSE_TECHNIQUE_ERREURS_20_SYSTEMES.md   # Cartographie SaaS ↔ APIs & typologie forensique des erreurs ASR
├── CHARTE_VERITE_TERRAIN.md                   # 6 règles strictes du Verbatim lissé + diarisation
├── corpus_manifest.json                       # URL Canal-U, commande ffmpeg, SHA-256 audio & gold, liens YouTube
├── runs_metadata.json                         # Registre complet des 20 systèmes (versions, dates, temps, matériel)
├── domain_terms.json                          # Liste figée des 40 sigles et noms propres scientifiques
├── gold/                                      # Les 3 vérités terrain lissées uniques (.docx, gelées SHA-256)
├── raw_outputs/<tool_id>/                     # Sorties 100 % brutes des 20 systèmes (60 fichiers + JSON API)
├── normalized_outputs/<tool_id>/              # Sorties pré-normalisées identiquement (texte seul + diarisé)
├── word_reports/                              # 60 PDF natifs Microsoft Word + 60 .docx comparés (barré rouge)
├── exports/                                   # Tableaux prêts pour le site, Zenodo & HAL
│   ├── benchmark_v2_summary.csv               # Tableau consolidé CSV (20 systèmes)
│   ├── benchmark_v2_complete.json             # Payload JSON complet (Next.js + Zenodo)
│   ├── benchmark_v2_table.md                  # Tableau Markdown (GitHub / blog / README)
│   └── benchmark_v2_latex.tex                 # Tableau LaTeX booktabs (HAL / article scientifique)
└── scripts/
    ├── run_benchmark_eval.py                  # Pipeline complet (gel SHA-256, WER/cpWER/Sigles, bootstrap, Word)
    ├── run_api_models.py                      # Connecteurs contrôlés pour les 9 API cloud
    ├── run_parakeet_local.py                  # Exécution locale ONNX FP32 + Silero VAD pour Parakeet v3
    └── word_compare_macos.applescript         # Automatisation Microsoft Word macOS (Révision > Comparer → PDF)
```

---

## 4. Reproduire l'évaluation en 1 commande

```bash
# Recalcul complet des métriques, bootstrap (10 000 tirages) et exports CSV/JSON/MD/LaTeX
python3 open-science/benchmark-v2/scripts/run_benchmark_eval.py --word-compare

# Forcer la régénération intégrale des 60 PDF Microsoft Word (macOS) sans cache
python3 open-science/benchmark-v2/scripts/run_benchmark_eval.py --word-compare --force-word-compare
```
