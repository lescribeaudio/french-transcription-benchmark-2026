#!/usr/bin/env python3
"""
Pipeline complet & reproductible — Benchmark v2.0 de Transcription Audio IA en Français
(Corpus Canal-U 3 x 10 min, cible : Transcription Lissée / Clean Verbatim).

Fonctions principales :
  1. --freeze-gold    : Gèle les empreintes SHA-256 des 3 vérités terrain dans corpus_manifest.json.
  2. (par défaut)     : Pré-normalise toutes les sorties brutes (txt/docx), génère les .docx
                        standardisés, calcule Révisions Word équivalentes, /1000 mots,
                        WER, CER, WER hors disfluences, Term Accuracy, IC 95% & p-value
                        (paired bootstrap 10 000 tirages), et produit les 4 exports (CSV, JSON,
                        Markdown, LaTeX).
  3. --word-compare   : Pilote Microsoft Word (macOS) pour exécuter `Révision > Comparer`,
                        relever les compteurs natifs exacts et exporter les rapports PDF annotés.

Zéro dépendance externe obligatoire (compatible Python 3.10+ ; utilise python-docx si présent).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import random
import re
import subprocess
import sys
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.etree import ElementTree as ET

BASE_DIR = Path(__file__).resolve().parent.parent
MANIFEST_PATH = BASE_DIR / "corpus_manifest.json"
RUNS_META_PATH = BASE_DIR / "runs_metadata.json"
TERMS_PATH = BASE_DIR / "domain_terms.json"
GOLD_DIR = BASE_DIR / "gold"
RAW_DIR = BASE_DIR / "raw_outputs"
NORM_DIR = BASE_DIR / "normalized_outputs"
WORD_REPORTS_DIR = BASE_DIR / "word_reports"
EXPORTS_DIR = BASE_DIR / "exports"
APPLESCRIPT_PATH = Path(__file__).resolve().parent / "word_compare_macos.applescript"

SAMPLE_IDS = ["sample_01", "sample_02", "sample_03"]

# Disfluences purement orales filtrées pour la métrique diagnostique "WER hors disfluences"
ORAL_DISFLUENCIES = {
    "euh", "euuh", "euhh", "hm", "hmm", "hmmm", "mh", "mhm",
    "bah", "ben", "heu", "heuu", "hum", "humm", "hein", "uh", "um",
}

# Patterns d'artefacts techniques d'export (jamais du contenu linguistique)
EXPORT_FOOTER_PATTERNS = [
    re.compile(r"transcription\s+g[ée]n[ée]r[ée]e\s+par\s+intelligence\s+artificielle.*$", re.I),
    re.compile(r"lescribeaudio\.com.*$", re.I),
    re.compile(r"^enregistrement\s*:.*$", re.I),
    re.compile(r"^dur[ée]e\s*:.*$", re.I),
    re.compile(r"^transcription\s*$", re.I),
    re.compile(r"^transcript\s*$", re.I),
    re.compile(r"^fichier\s+audio\b.*$", re.I),
    re.compile(r"^audio\s+file\b.*$", re.I),
    re.compile(r"^transcrit\s+avec\s+noscribe\b.*$", re.I),
    re.compile(r"^\(langue\s*:.*\|.*\)\s*$", re.I),
    re.compile(r"^sample[\s_-]*0?[123](?:\s+\d+)?(?:\.(?:mp3|wav|m4a|mp4))?\s*$", re.I),
    re.compile(r"^\[\d+\]\s*$"),
    re.compile(r"^\(?transcribed\s+by\s+.*\)?$", re.I),
    re.compile(r"^\(?generated\s+by\s+.*\)?$", re.I),
    re.compile(r"^\(?transcrit\s+par\s+turboscribe.*\)?$", re.I),
    re.compile(r"^\(?transcribed\s+by\s+turboscribe.*\)?$", re.I),
]

TIMESTAMP_RE = re.compile(
    r"(?:\[\s*\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d{1,3})?\s*(?:[-–—>]+\s*\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d{1,3})?)?\s*\])"
    r"|(?:\(\s*\d{1,2}:\d{2}(?::\d{2})?\s*\))"
    r"|(?:^\s*\d{1,2}:\d{2}(?::\d{2})?\s*[-–—:]?\s*)",
    re.MULTILINE,
)

_SPEAKER_LABEL_CORE = (
    r"(?:(?:intervenant|intervenante|locuteur|locutrice|speaker|pr[ée]sentateur|pr[ée]sentatrice|"
    r"participant|participante|intervieweur|intervieweuse|interview[ée]e?|"
    r"enqu[êe]teur|enqu[êe]trice|enqu[êe]t[ée]e?|"
    r"voix|personne|orateur|oratrice|h[ôo]te|invit[ée]e?)\s*[A-Za-z0-9_-]{0,4}"
    r"|S\d{1,2}"
    r"|(?:anne|marie|catherine|claire|jean|paul|sophie|m\.|mme|dr\.?)(?:\s+[A-ZÀ-Ÿ][a-zà-ÿ-]+)?)"
)

SPEAKER_PREFIX_RE = re.compile(
    r"^\s*(?:\*{1,2})?" + _SPEAKER_LABEL_CORE + r"(?:\*{1,2})?\s*:\s*(?:\*{1,2})?\s*",
    re.IGNORECASE,
)

SPEAKER_STANDALONE_RE = re.compile(
    r"^\s*(?:\*{1,2}|\[)?("
    r"(?:intervenant|intervenante|locuteur|locutrice|speaker|pr[ée]sentateur|pr[ée]sentatrice|"
    r"participant|participante|voix|personne|orateur|oratrice)\s*[A-Za-z0-9_-]{1,4}"
    r"|(?:intervieweur|intervieweuse|interview[ée]e?|enqu[êe]teur|enqu[êe]trice|enqu[êe]t[ée]e?)(?:\s*[A-Za-z0-9_-]{1,4})?"
    r"|marie,\s+chercheuse\s+en\s+postdoctorat\s+au\s+cnrs"
    r"|S\d{1,2}"
    r")(?:\*{1,2}|\])?\s*:?\s*$",
    re.IGNORECASE,
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text_or_docx(path: Path) -> str:
    """Lit un fichier .txt UTF-8 ou un .docx (sans dépendance obligatoire)."""
    if path.suffix.lower() == ".docx":
        with zipfile.ZipFile(path) as zf:
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paragraphs: List[str] = []
        for p in root.findall(".//w:p", ns):
            texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
            line = "".join(texts).strip()
            if line:
                paragraphs.append(line)
        return "\n".join(paragraphs)
    return path.read_text(encoding="utf-8-sig")


def write_standard_docx(text: str, out_path: Path) -> None:
    """Écrit un .docx strictement standardisé (police Calibri 11pt, sans en-tête ni pied de page)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from docx import Document  # type: ignore
        from docx.shared import Pt  # type: ignore

        doc = Document()
        style = doc.styles["Normal"]
        style.font.name = "Calibri"
        style.font.size = Pt(11)
        for para in [p.strip() for p in text.split("\n") if p.strip()]:
            doc.add_paragraph(para)
        doc.save(str(out_path))
        return
    except ImportError:
        pass

    # Fallback pure stdlib si python-docx absent
    from xml.sax.saxutils import escape

    paras_xml = "".join(
        f"<w:p><w:r><w:t xml:space=\"preserve\">{escape(p.strip())}</w:t></w:r></w:p>"
        for p in text.split("\n")
        if p.strip()
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{paras_xml}</w:body></w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)


def pre_normalize_text(raw: str, strip_speakers: bool = True) -> str:
    """
    Pré-normalisation purement technique (identique pour la vérité terrain et tous les moteurs) :
    - retire les artefacts d'export (pieds de page, horodatages, marqueurs markdown)
    - unifie la typographie pure (apostrophes, guillemets, espaces insécables, ellipses)
    - ne modifie JAMAIS les mots, les accords ni la ponctuation grammaticale.
    """
    text = unicodedata.normalize("NFC", raw)
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Normalisation typographique neutre
    text = (
        text.replace("’", "'")
        .replace("‘", "'")
        .replace("`", "'")
        .replace("«", '"')
        .replace("»", '"')
        .replace("“", '"')
        .replace("”", '"')
        .replace("…", "...")
        .replace("\u00a0", " ")
        .replace("\u202f", " ")
        .replace("\u2009", " ")
        .replace("—", "-")
        .replace("–", "-")
    )

    cleaned_lines: List[str] = []
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        # Suppression des blocs/artefacts techniques d'export
        if any(pat.search(s) for pat in EXPORT_FOOTER_PATTERNS):
            continue
        # Retrait du gras/italique Markdown résiduel
        s = re.sub(r"\*{1,3}([^*]+?)\*{1,3}", r"\1", s)
        # Retrait des horodatages
        s = TIMESTAMP_RE.sub("", s).strip()
        if not s:
            continue
        if strip_speakers:
            if SPEAKER_STANDALONE_RE.match(s):
                continue
            s = SPEAKER_PREFIX_RE.sub("", s).strip()
        # Espacement uniforme autour de la ponctuation
        s = re.sub(r"\s+([,.;:!?])", r"\1", s)
        s = re.sub(r"\s{2,}", " ", s).strip()
        if s:
            cleaned_lines.append(s)

    if strip_speakers:
        # Texte continu (évite les fausses révisions sur des sauts de paragraphe arbitraires)
        return " ".join(cleaned_lines)
    return "\n".join(cleaned_lines)


def tokenize_normalized_asr(text: str, remove_disfluencies: bool = False) -> List[str]:
    cleaned = text.lower().replace("’", "'").replace("œ", "oe").replace("æ", "ae")
    cleaned = re.sub(r"[^\w\s'-]", " ", cleaned, flags=re.UNICODE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    tokens = [t for t in cleaned.split(" ") if t]
    if remove_disfluencies:
        tokens = [t for t in tokens if t not in ORAL_DISFLUENCIES]
    return tokens


def tokenize_strict_word(text: str) -> List[str]:
    normalized_quotes = text.replace("’", "'")
    return re.findall(r"\w+(?:['-]\w+)*|[^\w\s]", normalized_quotes, flags=re.UNICODE)


def levenshtein_distance_exact_fast(ref: Sequence[Any], hyp: Sequence[Any]) -> int:
    """Distance de Levenshtein 100 % exacte, accélérée par bande adaptative (Ukkonen) pour longues chaînes (CER)."""
    n, m = len(ref), len(hyp)
    if n == 0:
        return m
    if m == 0:
        return n
    if n > m:
        ref, hyp = hyp, ref
        n, m = m, n

    diff = m - n
    band = max(32, diff * 2 + 32)
    INF = n + m + 1
    while True:
        if band >= m:
            prev = list(range(m + 1))
            for i in range(1, n + 1):
                r_tok = ref[i - 1]
                curr = [i] + [0] * m
                for j in range(1, m + 1):
                    if r_tok == hyp[j - 1]:
                        curr[j] = prev[j - 1]
                    else:
                        a = prev[j - 1]
                        b = prev[j]
                        c = curr[j - 1]
                        curr[j] = (a if a < b and a < c else (b if b < c else c)) + 1
                prev = curr
            return prev[m]

        prev = [INF] * (m + 1)
        for j in range(min(m, band) + 1):
            prev[j] = j
        for i in range(1, n + 1):
            r_tok = ref[i - 1]
            j_start = max(1, i - band)
            j_end = min(m, i + band)
            curr = [INF] * (m + 1)
            if j_start == 1:
                curr[0] = i
            for j in range(j_start, j_end + 1):
                if r_tok == hyp[j - 1]:
                    curr[j] = prev[j - 1]
                else:
                    a = prev[j - 1]
                    b = prev[j]
                    c = curr[j - 1]
                    curr[j] = (a if a < b and a < c else (b if b < c else c)) + 1
            prev = curr
        dist = prev[m]
        if dist <= band:
            return dist
        band *= 2


def levenshtein_counts(ref: Sequence[str], hyp: Sequence[str]) -> Tuple[int, int, int, int]:
    """(substitutions, deletions, insertions, hits) 100 % exact via bande adaptative + backtrace léger."""
    n, m = len(ref), len(hyp)
    if n == 0:
        return 0, 0, m, 0
    if m == 0:
        return 0, n, 0, 0

    # Utilisation de 4 tableaux d'entiers plats (beaucoup plus rapide que des tuples en Python)
    # Avec bande adaptative exacte lorsque les séquences dépassent 300 tokens.
    band = max(64, abs(n - m) * 2 + 64) if max(n, m) > 300 else max(n, m) + 1
    INF = n + m + 1
    while True:
        if band >= max(n, m):
            prev_c = list(range(m + 1))
            prev_s = [0] * (m + 1)
            prev_d = [0] * (m + 1)
            prev_i = list(range(m + 1))
            for i in range(1, n + 1):
                r_tok = ref[i - 1]
                curr_c = [i] + [0] * m
                curr_s = [0] * (m + 1)
                curr_d = [i] + [0] * m
                curr_i = [0] * (m + 1)
                for j in range(1, m + 1):
                    if r_tok == hyp[j - 1]:
                        curr_c[j] = prev_c[j - 1]
                        curr_s[j] = prev_s[j - 1]
                        curr_d[j] = prev_d[j - 1]
                        curr_i[j] = prev_i[j - 1]
                    else:
                        sc = prev_c[j - 1] + 1
                        dc = prev_c[j] + 1
                        ic = curr_c[j - 1] + 1
                        if sc <= dc and sc <= ic:
                            curr_c[j] = sc
                            curr_s[j] = prev_s[j - 1] + 1
                            curr_d[j] = prev_d[j - 1]
                            curr_i[j] = prev_i[j - 1]
                        elif dc <= ic:
                            curr_c[j] = dc
                            curr_s[j] = prev_s[j]
                            curr_d[j] = prev_d[j] + 1
                            curr_i[j] = prev_i[j]
                        else:
                            curr_c[j] = ic
                            curr_s[j] = curr_s[j - 1]
                            curr_d[j] = curr_d[j - 1]
                            curr_i[j] = curr_i[j - 1] + 1
                prev_c, prev_s, prev_d, prev_i = curr_c, curr_s, curr_d, curr_i
            subs, dels, ins = prev_s[m], prev_d[m], prev_i[m]
            return subs, dels, ins, max(0, n - subs - dels)

        # DP en bande exacte (vérifie dist <= band avant de retourner)
        prev_c_d = {j: j for j in range(min(m, band) + 1)}
        prev_s_d = {j: 0 for j in range(min(m, band) + 1)}
        prev_d_d = {j: 0 for j in range(min(m, band) + 1)}
        prev_i_d = {j: j for j in range(min(m, band) + 1)}
        for i in range(1, n + 1):
            r_tok = ref[i - 1]
            j_start = max(1, i - band)
            j_end = min(m, i + band)
            curr_c_d: Dict[int, int] = {}
            curr_s_d: Dict[int, int] = {}
            curr_d_d: Dict[int, int] = {}
            curr_i_d: Dict[int, int] = {}
            if j_start == 1:
                curr_c_d[0] = i
                curr_s_d[0] = 0
                curr_d_d[0] = i
                curr_i_d[0] = 0
            for j in range(j_start, j_end + 1):
                if r_tok == hyp[j - 1]:
                    curr_c_d[j] = prev_c_d.get(j - 1, INF)
                    curr_s_d[j] = prev_s_d.get(j - 1, 0)
                    curr_d_d[j] = prev_d_d.get(j - 1, 0)
                    curr_i_d[j] = prev_i_d.get(j - 1, 0)
                else:
                    sc = prev_c_d.get(j - 1, INF) + 1
                    dc = prev_c_d.get(j, INF) + 1
                    ic = curr_c_d.get(j - 1, INF) + 1
                    if sc <= dc and sc <= ic:
                        curr_c_d[j] = sc
                        curr_s_d[j] = prev_s_d.get(j - 1, 0) + 1
                        curr_d_d[j] = prev_d_d.get(j - 1, 0)
                        curr_i_d[j] = prev_i_d.get(j - 1, 0)
                    elif dc <= ic:
                        curr_c_d[j] = dc
                        curr_s_d[j] = prev_s_d.get(j, 0)
                        curr_d_d[j] = prev_d_d.get(j, 0) + 1
                        curr_i_d[j] = prev_i_d.get(j, 0)
                    else:
                        curr_c_d[j] = ic
                        curr_s_d[j] = curr_s_d.get(j - 1, 0)
                        curr_d_d[j] = curr_d_d.get(j - 1, 0)
                        curr_i_d[j] = curr_i_d.get(j - 1, 0) + 1
            prev_c_d, prev_s_d, prev_d_d, prev_i_d = curr_c_d, curr_s_d, curr_d_d, curr_i_d
        dist = prev_c_d.get(m, INF)
        if dist <= band:
            subs, dels, ins = prev_s_d[m], prev_d_d[m], prev_i_d[m]
            return subs, dels, ins, max(0, n - subs - dels)
        band *= 2


SPEAKER_CAPTURE_RE = re.compile(
    r"^\s*(?:\*{1,2})?(" + _SPEAKER_LABEL_CORE + r")(?:\*{1,2})?\s*:\s*(?:\*{1,2})?\s*(.*)$",
    re.IGNORECASE,
)


def parse_diarized_speaker_tokens(diarized_text: str) -> Dict[str, List[str]]:
    """
    Extrait les mots concaténés par locuteur depuis un texte diarisé pré-normalisé.
    Gère à la fois 'Intervenant 1 : texte' / 'S00: texte' et les lignes d'en-tête seules ('Speaker 1', 'Présentateur 1').
    """
    by_speaker: Dict[str, List[str]] = {}
    current_spk: Optional[str] = None
    for raw_line in diarized_text.split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        m_alone = SPEAKER_STANDALONE_RE.match(line)
        if m_alone:
            current_spk = re.sub(r"\s+", " ", m_alone.group(1).strip().lower())
            continue
        m = SPEAKER_CAPTURE_RE.match(line)
        if m:
            spk_label = re.sub(r"\s+", " ", m.group(1).strip().lower())
            content = m.group(2).strip()
            current_spk = spk_label
        else:
            content = line
            if current_spk is None:
                current_spk = "__speaker_0__"
        toks = tokenize_normalized_asr(content, remove_disfluencies=False)
        if toks:
            by_speaker.setdefault(current_spk, []).extend(toks)
    return by_speaker


def compute_cpwer(ref_diarized: str, hyp_diarized: str) -> Dict[str, Any]:
    """
    Calcule le cpWER (Concatenated minimum-Permutation Word Error Rate), standard académique
    Interspeech/CHiME pour évaluer conjointement la précision textuelle et la diarisation.
    """
    ref_map = parse_diarized_speaker_tokens(ref_diarized)
    hyp_map = parse_diarized_speaker_tokens(hyp_diarized)

    total_ref_words = sum(len(v) for v in ref_map.values())
    if total_ref_words == 0 or not ref_map or not hyp_map:
        return {"cpwer_pct": None, "ref_speakers": len(ref_map), "hyp_speakers": len(hyp_map), "speaker_mapping": {}}

    ref_keys = list(ref_map.keys())
    hyp_keys = list(hyp_map.keys())
    k = max(len(ref_keys), len(hyp_keys))

    # Matrice de distances d'édition (ref_i vs hyp_j), avec locuteurs vides si cardinal différent
    cost = [[0] * k for _ in range(k)]
    for i in range(k):
        r_toks = ref_map[ref_keys[i]] if i < len(ref_keys) else []
        for j in range(k):
            h_toks = hyp_map[hyp_keys[j]] if j < len(hyp_keys) else []
            if not r_toks:
                cost[i][j] = len(h_toks)
            elif not h_toks:
                cost[i][j] = len(r_toks)
            else:
                cost[i][j] = levenshtein_distance_exact_fast(r_toks, h_toks)

    best_err: Optional[int] = None
    best_perm: Tuple[int, ...] = tuple(range(k))
    if k <= 7:
        for perm in itertools.permutations(range(k)):
            err = sum(cost[i][perm[i]] for i in range(k))
            if best_err is None or err < best_err:
                best_err = err
                best_perm = perm
    else:
        # Fallback glouton si > 7 locuteurs
        used = set()
        perm_list = []
        err_acc = 0
        for i in range(k):
            j_best = min((j for j in range(k) if j not in used), key=lambda j: cost[i][j])
            used.add(j_best)
            perm_list.append(j_best)
            err_acc += cost[i][j_best]
        best_err = err_acc
        best_perm = tuple(perm_list)

    mapping = {}
    for i, r_key in enumerate(ref_keys):
        j = best_perm[i]
        mapping[r_key] = hyp_keys[j] if j < len(hyp_keys) else None

    cpwer = (best_err or 0) / max(1, total_ref_words)
    return {
        "cpwer_pct": round(cpwer * 100.0, 2),
        "ref_speakers": len(ref_keys),
        "hyp_speakers": len(hyp_keys),
        "speaker_mapping": mapping,
    }


def compute_term_accuracy(ref_text: str, hyp_text: str, terms: Sequence[str]) -> Dict[str, Any]:
    """Vérifie le taux de restitution des sigles/termes scientifiques présents dans la référence (insensible aux tirets/espaces)."""
    def _norm(s: str) -> str:
        return re.sub(r"\s+", " ", s.lower().replace("-", " ").replace("’", "'"))

    ref_low = _norm(ref_text)
    hyp_low = _norm(hyp_text)
    present_in_ref = [t for t in terms if _norm(t) in ref_low]
    if not present_in_ref:
        return {"terms_tested": 0, "terms_found": 0, "term_accuracy_pct": None, "missed_terms": []}
    found = [t for t in present_in_ref if _norm(t) in hyp_low]
    missed = [t for t in present_in_ref if _norm(t) not in hyp_low]
    return {
        "terms_tested": len(present_in_ref),
        "terms_found": len(found),
        "term_accuracy_pct": round(100.0 * len(found) / len(present_in_ref), 1),
        "missed_terms": missed,
    }


def split_chunks_for_bootstrap(tokens: Sequence[str], chunk_size: int = 25) -> List[List[str]]:
    return [list(tokens[i : i + chunk_size]) for i in range(0, len(tokens), chunk_size) if tokens[i : i + chunk_size]]


def align_hyp_to_ref_chunks(ref_tokens: Sequence[str], hyp_tokens: Sequence[str], chunk_size: int = 25) -> List[Tuple[int, int]]:
    """
    Aligne approximativement par fenêtres proportionnelles (ou exactes si court) pour obtenir
    des paires (erreurs_fenêtre, n_mots_fenêtre) destinées au paired bootstrap.
    """
    n_ref = len(ref_tokens)
    n_hyp = len(hyp_tokens)
    if n_ref == 0:
        return []
    n_chunks = max(1, math.ceil(n_ref / chunk_size))
    out: List[Tuple[int, int]] = []
    for k in range(n_chunks):
        r0 = k * chunk_size
        r1 = min(n_ref, (k + 1) * chunk_size)
        h0 = int(round((r0 / n_ref) * n_hyp))
        h1 = int(round((r1 / n_ref) * n_hyp))
        s, d, ins, _ = levenshtein_counts(ref_tokens[r0:r1], hyp_tokens[h0:h1])
        out.append((s + d + ins, r1 - r0))
    return out


def paired_bootstrap_ci(
    leader_units: Sequence[Tuple[int, int]],
    other_units: Sequence[Tuple[int, int]],
    n_resamples: int = 10000,
    seed: int = 42,
) -> Dict[str, Optional[float]]:
    """Calcule l'IC 95 % de la différence de taux d'erreur (other - leader) et la p-value bilatérale."""
    n = min(len(leader_units), len(other_units))
    if n < 5:
        return {"diff_pct": None, "ci95_low_pct": None, "ci95_high_pct": None, "p_value": None}

    rng = random.Random(seed)
    diffs: List[float] = []
    count_le_zero = 0
    count_ge_zero = 0

    for _ in range(n_resamples):
        l_err = l_tot = o_err = o_tot = 0
        for _j in range(n):
            idx = rng.randrange(n)
            le, lt = leader_units[idx]
            oe, ot = other_units[idx]
            l_err += le
            l_tot += lt
            o_err += oe
            o_tot += ot
        diff = (o_err / max(1, o_tot) - l_err / max(1, l_tot)) * 100.0
        diffs.append(diff)
        if diff <= 0:
            count_le_zero += 1
        if diff >= 0:
            count_ge_zero += 1

    diffs.sort()
    obs_l = sum(x[0] for x in leader_units[:n]) / max(1, sum(x[1] for x in leader_units[:n]))
    obs_o = sum(x[0] for x in other_units[:n]) / max(1, sum(x[1] for x in other_units[:n]))
    obs_diff = (obs_o - obs_l) * 100.0
    p_two_sided = min(1.0, 2.0 * min(count_le_zero, count_ge_zero) / n_resamples)
    return {
        "diff_pct": round(obs_diff, 2),
        "ci95_low_pct": round(diffs[int(0.025 * n_resamples)], 2),
        "ci95_high_pct": round(diffs[int(0.975 * n_resamples)], 2),
        "p_value": round(p_two_sided, 5),
    }


def evaluate_sample(
    ref_norm_text: str,
    hyp_norm_text: str,
    sample_terms: Sequence[str],
    ref_diarized: Optional[str] = None,
    hyp_diarized: Optional[str] = None,
) -> Dict[str, Any]:
    ref_w = tokenize_normalized_asr(ref_norm_text, remove_disfluencies=False)
    hyp_w = tokenize_normalized_asr(hyp_norm_text, remove_disfluencies=False)
    s_w, d_w, i_w, h_w = levenshtein_counts(ref_w, hyp_w)
    wer = (s_w + d_w + i_w) / max(1, len(ref_w))

    ref_wd = tokenize_normalized_asr(ref_norm_text, remove_disfluencies=True)
    hyp_wd = tokenize_normalized_asr(hyp_norm_text, remove_disfluencies=True)
    s_wd, d_wd, i_wd, _ = levenshtein_counts(ref_wd, hyp_wd)
    wer_no_disf = (s_wd + d_wd + i_wd) / max(1, len(ref_wd))

    ref_c = " ".join(ref_w)
    hyp_c = " ".join(hyp_w)
    cer_dist = levenshtein_distance_exact_fast(ref_c, hyp_c)
    cer = cer_dist / max(1, len(ref_c))

    ref_st = tokenize_strict_word(ref_norm_text)
    hyp_st = tokenize_strict_word(hyp_norm_text)
    s_st, d_st, i_st, _ = levenshtein_counts(ref_st, hyp_st)
    word_equiv_revs = i_st + d_st + (2 * s_st)
    revs_per_1k = (word_equiv_revs / max(1, len(ref_w))) * 1000.0

    term_stats = compute_term_accuracy(ref_norm_text, hyp_norm_text, sample_terms)
    cpwer_stats = compute_cpwer(ref_diarized, hyp_diarized) if (ref_diarized and hyp_diarized) else {
        "cpwer_pct": None, "ref_speakers": 0, "hyp_speakers": 0, "speaker_mapping": {}
    }

    return {
        "ref_words": len(ref_w),
        "hyp_words": len(hyp_w),
        "wer_pct": round(wer * 100.0, 2),
        "wer_no_disfluencies_pct": round(wer_no_disf * 100.0, 2),
        "cpwer_pct": cpwer_stats["cpwer_pct"],
        "diarization": cpwer_stats,
        "cer_pct": round(cer * 100.0, 2),
        "wer_detail": {"S": s_w, "D": d_w, "I": i_w, "H": h_w},
        "word_equiv_revisions": word_equiv_revs,
        "word_equiv_per_1000_words": round(revs_per_1k, 1),
        "word_native_revisions": None,
        "word_native_insertions": None,
        "word_native_deletions": None,
        "word_native_per_1000_words": None,
        "word_pdf_path": None,
        "term_accuracy": term_stats,
        "_bootstrap_units": align_hyp_to_ref_chunks(ref_w, hyp_w, chunk_size=25),
    }


def find_sample_file(directory: Path, stem: str) -> Optional[Path]:
    for ext in (".txt", ".docx"):
        cand = directory / f"{stem}{ext}"
        if cand.exists():
            return cand
    return None


def freeze_gold_hashes() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    missing = []
    for item in manifest["samples"]:
        sid = item["sample_id"]
        gold_path = find_sample_file(GOLD_DIR, f"gold_{sid}")
        if not gold_path:
            missing.append(f"gold/gold_{sid}.txt|.docx")
            continue
        item["gold_file"] = str(gold_path.relative_to(BASE_DIR))
        item["gold_sha256"] = sha256_file(gold_path)
        item["gold_frozen_at"] = datetime.now(timezone.utc).isoformat()
    if missing:
        print("Fichiers de vérité terrain manquants :")
        for m in missing:
            print(f"  - {m}")
        return 1
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Empreintes SHA-256 des 3 vérités terrain gelées dans corpus_manifest.json :")
    for item in manifest["samples"]:
        print(f"  - {item['sample_id']}: {item['gold_file']} -> {item['gold_sha256']}")
    return 0


WORD_CACHE_PATH = EXPORTS_DIR / "word_compare_cache.json"


def load_word_cache() -> Dict[str, Any]:
    if WORD_CACHE_PATH.exists():
        try:
            return json.loads(WORD_CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_word_cache(cache: Dict[str, Any]) -> None:
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    WORD_CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def decompose_word_docx_revisions(cmp_docx: Path) -> Tuple[int, int, int, int]:
    """
    Décompose les révisions XML natives d'un fichier Word Compare (.docx) en :
    (insertions, suppressions, revisions_vrais_mots, revisions_ponctuation_ou_casse).
    """
    if not cmp_docx.exists():
        return 0, 0, 0, 0
    try:
        with zipfile.ZipFile(cmp_docx) as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
    except Exception:
        return 0, 0, 0, 0

    events: List[Tuple[str, str]] = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("ins", "del"):
            events.append((tag, "".join(el.itertext())))

    ins_count = sum(1 for t, _ in events if t == "ins")
    del_count = sum(1 for t, _ in events if t == "del")
    norm = lambda s: re.sub(r"[^a-zà-ÿ0-9]+", " ", s.lower()).strip()

    punct_revs = 0
    word_revs = 0
    i = 0
    while i < len(events):
        t, txt = events[i]
        if not norm(txt):
            punct_revs += 1
            i += 1
        elif i + 1 < len(events) and events[i + 1][0] != t and norm(events[i + 1][1]) == norm(txt):
            punct_revs += 2
            i += 2
        else:
            word_revs += 1
            i += 1
    return ins_count, del_count, word_revs, punct_revs


def run_word_compare(
    orig_docx: Path,
    rev_docx: Path,
    out_pdf: Path,
    cache_key: Optional[str] = None,
    content_sig: Optional[str] = None,
    word_cache: Optional[Dict[str, Any]] = None,
    force: bool = False,
) -> Tuple[int, int, int, int, int]:
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    cmp_docx = out_pdf.with_suffix(".docx")
    if (
        not force
        and cache_key
        and content_sig
        and word_cache is not None
        and out_pdf.exists()
        and cmp_docx.exists()
    ):
        entry = word_cache.get(cache_key)
        if isinstance(entry, dict) and entry.get("sig") == content_sig:
            if "word_revs" in entry and "punct_revs" in entry:
                return (
                    int(entry["total"]),
                    int(entry["ins"]),
                    int(entry["del"]),
                    int(entry["word_revs"]),
                    int(entry["punct_revs"]),
                )
            ins_c, del_c, word_r, punct_r = decompose_word_docx_revisions(cmp_docx)
            entry.update({"ins": ins_c, "del": del_c, "word_revs": word_r, "punct_revs": punct_r})
            save_word_cache(word_cache)
            return int(entry["total"]), ins_c, del_c, word_r, punct_r

    # Supprime les fichiers préexistants pour éviter tout blocage d'écrasement PDF dans Word macOS
    out_pdf.unlink(missing_ok=True)
    cmp_docx.unlink(missing_ok=True)
    res = subprocess.check_output(
        [
            "osascript",
            str(APPLESCRIPT_PATH),
            str(orig_docx.resolve()),
            str(rev_docx.resolve()),
            str(out_pdf.resolve()),
            str(cmp_docx.resolve()),
        ],
        text=True,
    ).strip()
    total = int(res.split(",")[0].strip())
    ins_count, del_count, word_revs, punct_revs = decompose_word_docx_revisions(cmp_docx)
    if cache_key and content_sig and word_cache is not None:
        word_cache[cache_key] = {
            "sig": content_sig,
            "total": total,
            "ins": ins_count,
            "del": del_count,
            "word_revs": word_revs,
            "punct_revs": punct_revs,
        }
        save_word_cache(word_cache)
    return total, ins_count, del_count, word_revs, punct_revs


def export_markdown_table(summary_rows: List[Dict[str, Any]], use_word_native: bool) -> str:
    if use_word_native:
        lines = [
            "| Rang | Solution | Catégorie | Rév. Word vrais mots (moy.) | Ratio mots | Éch. 1 / 2 / 3 (mots) | Ponct./casse | Rév. Word totales (moy.) | WER (%) | WER hors disfl. | Subst. (S) | cpWER (%) | Sigles (%) | RTF moy. | p-value vs 1er |",
            "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
        for r in summary_rows:
            cat = "Logiciel" if r["category"] == "software" else "API"
            pval = "Réf." if r["is_leader"] else (f"{r['p_value_vs_leader']:.4f}" if r["p_value_vs_leader"] is not None else "—")
            terms = f"{r['mean_term_accuracy_pct']:.1f} %" if r["mean_term_accuracy_pct"] is not None else "—"
            cpwer = f"{r['mean_cpwer_pct']:.2f} %" if r["mean_cpwer_pct"] is not None else "—"
            rtf = f"{r['mean_rtf']:.3f}" if r["mean_rtf"] is not None else "—"
            lines.append(
                f"| **{r['rank']}** | **{r['display_name']}** | {cat} | "
                f"**{r['mean_word_revisions']:.1f}** | {r['word_error_ratio_vs_leader']:.2f}× | "
                f"{r['s1_word_revs']} / {r['s2_word_revs']} / {r['s3_word_revs']} | "
                f"{r['mean_punct_revisions']:.1f} | {r['mean_revisions']:.1f} | "
                f"{r['mean_wer_pct']:.2f} % | {r['mean_wer_no_disf_pct']:.2f} % | {r['total_substitutions']} | "
                f"{cpwer} | {terms} | {rtf} | {pval} |"
            )
        return "\n".join(lines) + "\n"

    lines = [
        "| Rang | Solution | Catégorie | Éch. 1 | Éch. 2 | Éch. 3 | Révisions éq. Word (moy.) | / 1 000 mots | WER (%) | Subst. (S) | Omiss. (D) | Ins. (I) | cpWER (%) | CER (%) | Sigles (%) | RTF moy. | p-value vs 1er |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in summary_rows:
        cat = "Logiciel" if r["category"] == "software" else "API"
        pval = "Réf." if r["is_leader"] else (f"{r['p_value_vs_leader']:.4f}" if r["p_value_vs_leader"] is not None else "—")
        terms = f"{r['mean_term_accuracy_pct']:.1f} %" if r["mean_term_accuracy_pct"] is not None else "—"
        cpwer = f"{r['mean_cpwer_pct']:.2f} %" if r["mean_cpwer_pct"] is not None else "—"
        rtf = f"{r['mean_rtf']:.3f}" if r["mean_rtf"] is not None else "—"
        lines.append(
            f"| **{r['rank']}** | **{r['display_name']}** | {cat} | "
            f"{r['s1_revs']} | {r['s2_revs']} | {r['s3_revs']} | "
            f"**{r['mean_revisions']:.1f}** | {r['revisions_per_1000_words']:.1f} | "
            f"{r['mean_wer_pct']:.2f} % | {r['total_substitutions']} | {r['total_deletions']} | {r['total_insertions']} | "
            f"{cpwer} | {r['mean_cer_pct']:.2f} % | {terms} | {rtf} | {pval} |"
        )
    return "\n".join(lines) + "\n"


def export_latex_table(summary_rows: List[Dict[str, Any]], use_word_native: bool) -> str:
    lines = [
        "% Tableau prêt pour article scientifique / prépublication HAL (package booktabs requis)",
        "\\begin{table}[htbp]",
        "\\centering",
        "\\caption{Benchmark v2.0 de précision des IA de transcription en français (3 extraits Canal-U de 10 min, vérité terrain lissée).}",
        "\\label{tab:benchmark_fr_v2}",
        "\\begin{tabular}{clrrrrrrrrr}",
        "\\toprule",
        "Rang & Solution & Cat. & Rév. mots & Rév. tot. & WER (\\%) & WER sans disf. (\\%) & cpWER (\\%) & Sigles (\\%) & RTF \\\\",
        "\\midrule",
    ]
    for r in summary_rows:
        cat = "Logiciel" if r["category"] == "software" else "API"
        name = r["short_name"].replace("_", "\\_").replace("&", "\\&")
        cpwer = f"{r['mean_cpwer_pct']:.2f}" if r["mean_cpwer_pct"] is not None else "--"
        terms = f"{r['mean_term_accuracy_pct']:.1f}" if r["mean_term_accuracy_pct"] is not None else "--"
        rtf = f"{r['mean_rtf']:.3f}" if r["mean_rtf"] is not None else "--"
        w_rev = r["mean_word_revisions"] if use_word_native and r.get("mean_word_revisions") is not None else r["mean_revisions"]
        lines.append(
            f"{r['rank']} & {name} & {cat} & {w_rev:.1f} & {r['mean_revisions']:.1f} & "
            f"{r['mean_wer_pct']:.2f} & {r['mean_wer_no_disf_pct']:.2f} & {cpwer} & {terms} & {rtf} \\\\"
        )
    lines.extend([
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
    ])
    return "\n".join(lines) + "\n"


def run_evaluation(do_word_compare: bool, force_word_compare: bool = False) -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    runs_meta = json.loads(RUNS_META_PATH.read_text(encoding="utf-8"))
    terms_cfg = json.loads(TERMS_PATH.read_text(encoding="utf-8"))
    word_cache = load_word_cache() if do_word_compare else {}

    # 1. Charger et pré-normaliser les 3 vérités terrain
    gold_texts: Dict[str, str] = {}
    gold_diarized: Dict[str, str] = {}
    gold_docx_paths: Dict[str, Path] = {}
    for sid in SAMPLE_IDS:
        gp = find_sample_file(GOLD_DIR, f"gold_{sid}")
        if not gp:
            print(f"Erreur : vérité terrain introuvable ({GOLD_DIR / ('gold_' + sid + '.txt|.docx')}).")
            print("Déposez les 3 vérités terrain lissées dans gold/ puis relancez.")
            return 1
        raw_gold = read_text_or_docx(gp)
        norm_text = pre_normalize_text(raw_gold, strip_speakers=True)
        norm_diar = pre_normalize_text(raw_gold, strip_speakers=False)
        gold_texts[sid] = norm_text
        gold_diarized[sid] = norm_diar
        out_txt = NORM_DIR / "gold" / f"gold_{sid}.txt"
        out_txt.parent.mkdir(parents=True, exist_ok=True)
        out_txt.write_text(norm_text, encoding="utf-8")
        (NORM_DIR / "gold" / f"gold_{sid}_diarized.txt").write_text(norm_diar, encoding="utf-8")
        out_docx = NORM_DIR / "gold" / f"gold_{sid}.docx"
        write_standard_docx(norm_text, out_docx)
        gold_docx_paths[sid] = out_docx

    # 2. Évaluer tous les outils disposant des 3 sorties brutes
    tool_results: List[Dict[str, Any]] = []
    bootstrap_by_tool: Dict[str, List[Tuple[int, int]]] = {}

    for tool in runs_meta["tools"]:
        tid = tool["tool_id"]
        tdir = RAW_DIR / tid
        if not tdir.exists():
            continue
        files = {sid: find_sample_file(tdir, sid) for sid in SAMPLE_IDS}
        if not all(files.values()):
            missing_s = [sid for sid, p in files.items() if p is None]
            print(f"[Ignoré] {tid} : sorties incomplètes (manque {', '.join(missing_s)})")
            continue

        print(f"[Eval] {tid}...", flush=True)
        samples_eval: Dict[str, Any] = {}
        all_units: List[Tuple[int, int]] = []
        for sid in SAMPLE_IDS:
            raw_txt = read_text_or_docx(files[sid])  # type: ignore[arg-type]
            norm_text = pre_normalize_text(raw_txt, strip_speakers=True)
            norm_diar = pre_normalize_text(raw_txt, strip_speakers=False)

            out_dir = NORM_DIR / tid
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / f"{sid}_text_only.txt").write_text(norm_text, encoding="utf-8")
            (out_dir / f"{sid}_diarized.txt").write_text(norm_diar, encoding="utf-8")
            hyp_docx = out_dir / f"{sid}_text_only.docx"
            write_standard_docx(norm_text, hyp_docx)

            metrics = evaluate_sample(
                gold_texts[sid],
                norm_text,
                terms_cfg["samples"].get(sid, []),
                ref_diarized=gold_diarized[sid],
                hyp_diarized=norm_diar,
            )
            all_units.extend(metrics.pop("_bootstrap_units"))

            if do_word_compare:
                pdf_out = WORD_REPORTS_DIR / f"{tid}-{sid}.pdf"
                sig = hashlib.sha256((norm_text + "\n===GOLD===\n" + gold_texts[sid]).encode("utf-8")).hexdigest()
                total_r, ins_r, del_r, word_r, punct_r = run_word_compare(
                    hyp_docx,
                    gold_docx_paths[sid],
                    pdf_out,
                    cache_key=f"{tid}-{sid}",
                    content_sig=sig,
                    word_cache=word_cache,
                    force=force_word_compare,
                )
                metrics["word_native_revisions"] = total_r
                metrics["word_native_insertions"] = ins_r
                metrics["word_native_deletions"] = del_r
                metrics["word_native_word_revisions"] = word_r
                metrics["word_native_punct_revisions"] = punct_r
                metrics["word_native_per_1000_words"] = round((total_r / max(1, metrics["ref_words"])) * 1000.0, 1)
                metrics["word_native_word_per_1000_words"] = round((word_r / max(1, metrics["ref_words"])) * 1000.0, 1)
                metrics["word_pdf_path"] = str(pdf_out.relative_to(BASE_DIR))

            samples_eval[sid] = metrics

        bootstrap_by_tool[tid] = all_units
        tool_results.append({"meta": tool, "samples": samples_eval})

    if not tool_results:
        print(f"Aucune sortie complète trouvée dans {RAW_DIR}/<tool_id>/sample_01..03.(txt|docx).")
        return 1

    # 3. Agrégation, classement et bootstrap apparié vs leader
    use_word_native = do_word_compare and all(
        tr["samples"]["sample_01"]["word_native_revisions"] is not None for tr in tool_results
    )
    rev_key = "word_native_revisions" if use_word_native else "word_equiv_revisions"

    summary_rows: List[Dict[str, Any]] = []
    for tr in tool_results:
        meta = tr["meta"]
        s = tr["samples"]
        revs = [s[sid][rev_key] for sid in SAMPLE_IDS]
        word_revs_list = (
            [s[sid]["word_native_word_revisions"] for sid in SAMPLE_IDS]
            if use_word_native
            else revs
        )
        punct_revs_list = (
            [s[sid]["word_native_punct_revisions"] for sid in SAMPLE_IDS]
            if use_word_native
            else [0, 0, 0]
        )
        total_ref_words = sum(s[sid]["ref_words"] for sid in SAMPLE_IDS)
        mean_rev = sum(revs) / 3.0
        mean_word_rev = sum(word_revs_list) / 3.0
        mean_punct_rev = sum(punct_revs_list) / 3.0
        revs_per_1k = (sum(revs) / max(1, total_ref_words)) * 1000.0
        word_revs_per_1k = (sum(word_revs_list) / max(1, total_ref_words)) * 1000.0
        mean_wer = sum(s[sid]["wer_pct"] for sid in SAMPLE_IDS) / 3.0
        mean_wer_nd = sum(s[sid]["wer_no_disfluencies_pct"] for sid in SAMPLE_IDS) / 3.0
        total_s = sum(s[sid]["wer_detail"]["S"] for sid in SAMPLE_IDS)
        total_d = sum(s[sid]["wer_detail"]["D"] for sid in SAMPLE_IDS)
        total_i = sum(s[sid]["wer_detail"]["I"] for sid in SAMPLE_IDS)
        cpwer_vals = [s[sid]["cpwer_pct"] for sid in SAMPLE_IDS if s[sid]["cpwer_pct"] is not None]
        mean_cpwer = round(sum(cpwer_vals) / len(cpwer_vals), 2) if cpwer_vals else None
        mean_cer = sum(s[sid]["cer_pct"] for sid in SAMPLE_IDS) / 3.0
        term_vals = [s[sid]["term_accuracy"]["term_accuracy_pct"] for sid in SAMPLE_IDS if s[sid]["term_accuracy"]["term_accuracy_pct"] is not None]
        mean_term = round(sum(term_vals) / len(term_vals), 1) if term_vals else None

        audio_dur = float(runs_meta.get("audio_duration_sec_per_sample", 600.0))
        proc_map = meta.get("processing_sec") or {}
        proc_vals = [float(proc_map[sid]) for sid in SAMPLE_IDS if proc_map.get(sid) is not None]
        if proc_vals:
            rtf_vals = sorted(v / audio_dur for v in proc_vals)
            mean_rtf = round(sum(rtf_vals) / len(rtf_vals), 4)
            median_rtf = round(rtf_vals[len(rtf_vals) // 2], 4)
            speed_x = round(1.0 / max(1e-6, mean_rtf), 1)
        else:
            mean_rtf = median_rtf = speed_x = None

        summary_rows.append(
            {
                "tool_id": meta["tool_id"],
                "display_name": meta["display_name"],
                "short_name": meta["short_name"],
                "category": meta["category"],
                "engine_version": meta["engine_version"],
                "run_date": meta["run_date"],
                "s1_revs": revs[0],
                "s2_revs": revs[1],
                "s3_revs": revs[2],
                "mean_revisions": round(mean_rev, 2),
                "s1_word_revs": word_revs_list[0],
                "s2_word_revs": word_revs_list[1],
                "s3_word_revs": word_revs_list[2],
                "mean_word_revisions": round(mean_word_rev, 2),
                "mean_punct_revisions": round(mean_punct_rev, 2),
                "word_revisions_per_1000_words": round(word_revs_per_1k, 1),
                "total_ref_words": total_ref_words,
                "revisions_per_1000_words": round(revs_per_1k, 1),
                "mean_wer_pct": round(mean_wer, 2),
                "mean_wer_no_disf_pct": round(mean_wer_nd, 2),
                "total_substitutions": total_s,
                "total_deletions": total_d,
                "total_insertions": total_i,
                "mean_cpwer_pct": mean_cpwer,
                "mean_cer_pct": round(mean_cer, 2),
                "mean_term_accuracy_pct": mean_term,
                "mean_rtf": mean_rtf,
                "median_rtf": median_rtf,
                "speed_factor_x": speed_x,
                "rtf_measurement_mode": meta.get("rtf_measurement_mode"),
                "hardware_or_network_context": meta.get("hardware_or_network_context"),
                "samples": s,
            }
        )

    summary_rows.sort(
        key=lambda r: (r["mean_word_revisions"] if use_word_native else r["mean_revisions"], r["mean_wer_pct"])
    )
    leader_id = summary_rows[0]["tool_id"]
    leader_mean = max(1e-9, summary_rows[0]["mean_revisions"])
    leader_word_mean = max(1e-9, summary_rows[0]["mean_word_revisions"])

    for idx, r in enumerate(summary_rows, start=1):
        r["rank"] = idx
        r["is_leader"] = r["tool_id"] == leader_id
        r["error_ratio_vs_leader"] = round(r["mean_revisions"] / leader_mean, 2)
        r["word_error_ratio_vs_leader"] = round(r["mean_word_revisions"] / leader_word_mean, 2)
        if r["is_leader"]:
            r["wer_diff_ci95_vs_leader"] = None
            r["p_value_vs_leader"] = None
        else:
            boot = paired_bootstrap_ci(bootstrap_by_tool[leader_id], bootstrap_by_tool[r["tool_id"]])
            r["wer_diff_ci95_vs_leader"] = [boot["ci95_low_pct"], boot["ci95_high_pct"]]
            r["p_value_vs_leader"] = boot["p_value"]

    # 4. Exports réutilisables (CSV, JSON, Markdown, LaTeX)
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

    csv_fields = [
        "rank", "tool_id", "display_name", "category", "engine_version", "run_date",
        "s1_word_revs", "s2_word_revs", "s3_word_revs", "mean_word_revisions", "word_error_ratio_vs_leader",
        "word_revisions_per_1000_words", "mean_punct_revisions",
        "s1_revs", "s2_revs", "s3_revs", "mean_revisions", "error_ratio_vs_leader",
        "revisions_per_1000_words", "mean_wer_pct", "mean_wer_no_disf_pct",
        "total_substitutions", "total_deletions", "total_insertions",
        "mean_cpwer_pct", "mean_cer_pct", "mean_term_accuracy_pct",
        "mean_rtf", "median_rtf", "speed_factor_x", "p_value_vs_leader",
    ]
    with (EXPORTS_DIR / "benchmark_v2_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(summary_rows)

    complete_payload = {
        "benchmark_version": "2.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "metric_source": "microsoft_word_native" if use_word_native else "python_word_equivalent",
        "corpus": manifest,
        "results": summary_rows,
    }
    (EXPORTS_DIR / "benchmark_v2_complete.json").write_text(
        json.dumps(complete_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (EXPORTS_DIR / "benchmark_v2_table.md").write_text(
        export_markdown_table(summary_rows, use_word_native), encoding="utf-8"
    )
    (EXPORTS_DIR / "benchmark_v2_latex.tex").write_text(
        export_latex_table(summary_rows, use_word_native), encoding="utf-8"
    )

    print(f"Exports v2.0 générés avec succès dans {EXPORTS_DIR} ({len(summary_rows)} systèmes évalués).")
    print(export_markdown_table(summary_rows, use_word_native))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pipeline d'évaluation scientifique — Benchmark v2.0")
    parser.add_argument("--freeze-gold", action="store_true", help="Gèle les SHA-256 des 3 vérités terrain.")
    parser.add_argument(
        "--word-compare",
        action="store_true",
        help="Pilote Microsoft Word (macOS) pour exécuter Révision > Comparer et exporter les PDF annotés (avec cache SHA-256).",
    )
    parser.add_argument(
        "--force-word-compare",
        action="store_true",
        help="Force la régénération complète de tous les rapports Word même si déjà en cache.",
    )
    args = parser.parse_args(argv)
    if args.freeze_gold:
        return freeze_gold_hashes()
    return run_evaluation(do_word_compare=args.word_compare, force_word_compare=args.force_word_compare)


if __name__ == "__main__":
    sys.exit(main())
