"""Hybrid search: field-weighted keyword + cosine re-rank when embeddings present.

Default: keyword-only, with SAAI MCP's tested field weights.
Upgrade: if `<data_root>/embeddings.npy` + `embedding_ids.txt` exist, fuse
cosine similarity (70%) with normalised keyword score (30%). Graceful
fallback to keyword-only if embeddings or sentence-transformers missing.

Compute embeddings via `python3 research/mcp/precompute_embeddings.py`.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Set as AbstractSet
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import math
import re
import threading
from typing import Any, Optional

from .loader import PatternIndex, _read_stable_bytes, _stat_signature
from .tools import CASE_SUFFICIENCY, CONFIDENCE_MEANING, signal_fields

# bge-small retrieval instruction, applied to the QUERY only (passages are
# embedded raw in precompute_embeddings.py). Improves asymmetric retrieval.
QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "
# Shared with clinic/js/search.js; the two are asserted equal in
# tests/python/test_mcp_runtime.py. Note a schema-maximal
# differential_diagnosis call (50 observations x 2000 chars + 49 joining
# spaces = 100_049) sits just above it and is reported via the `warning` key.
MAX_QUERY_CHARS = 100_000
MAX_QUERY_TOKENS = 512

FIELD_WEIGHTS: dict[str, int] = {
    "title": 10,
    "summary": 4,
    "diagnostic_criteria": 3,
    "symptoms": 2,
    "body": 1,
}

# Stopwords are removed from the QUERY before matching. Beyond grammatical
# function words, this drops high-frequency non-discriminative tokens that
# appear in nearly every entry (pronouns, generic AI nouns, fillers) so they
# do not dominate keyword scores. Parity-pinned with clinic/js/search.js.
_STOPWORDS = {
    # grammatical function words
    "the", "a", "an", "and", "or", "of", "in", "on", "at", "to", "is",
    "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "for", "with", "by", "it", "its", "that",
    "this", "these", "those", "from", "as",
    # pronouns / possessives
    "my", "me", "i", "we", "our", "you", "your", "they", "their", "them",
    "he", "she", "his", "her",
    # generic AI nouns (every entry is about AI; non-discriminative)
    "ai", "ais", "model", "models", "system", "systems", "agent", "agents",
    "llm", "llms", "bot", "chatbot", "machine",
    # high-frequency fillers / verbs / quantifiers
    "about", "talks", "talk", "talking", "said", "says", "say", "when",
    "then", "also", "just", "very", "not", "but", "so", "if", "because",
    "while", "which", "who", "what", "how", "why", "can", "could", "would",
    "should", "will", "keeps", "keep", "make", "makes", "made", "get",
    "gets", "got", "seems", "seem", "into", "out", "up", "over", "more",
    "some", "any", "all", "other", "one", "two",
}


_TOKEN_RE = re.compile(r"[a-z0-9]+")
_FIELD_ORDER: tuple[str, ...] = tuple(FIELD_WEIGHTS.keys())
_FIELD_BITS: dict[str, int] = {f: (1 << i) for i, f in enumerate(_FIELD_ORDER)}
_MASK_WEIGHT_TABLE: tuple[int, ...] = tuple(
    sum(FIELD_WEIGHTS[f] for i, f in enumerate(_FIELD_ORDER) if mask & (1 << i))
    for mask in range(1 << len(_FIELD_ORDER))
)
_SEARCH_INDEX_LOCK = threading.Lock()


def _tokenize(q: str) -> list[str]:
    if len(q) > MAX_QUERY_CHARS:
        return []
    return _eligible_tokens(q)[:MAX_QUERY_TOKENS]


def _eligible_tokens(q: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(q.lower())
            if len(t) > 1 and t not in _STOPWORDS]


def _budget_keywords(observations: list[str]) -> tuple[list[str], dict, Optional[str]]:
    """Share the cap round-robin and retain both ends of sampled observations."""
    groups = [_eligible_tokens(part) for part in observations]
    eligible = sum(map(len, groups))
    counts = [0] * len(groups)
    remaining = min(eligible, MAX_QUERY_TOKENS)
    while remaining:
        for i, tokens in enumerate(groups):
            if counts[i] < len(tokens):
                counts[i] += 1
                remaining -= 1
                if not remaining:
                    break
    terms = []
    for tokens, count in zip(groups, counts, strict=True):
        terms.extend(tokens[:(count + 1) // 2])
        terms.extend(tokens[len(tokens) - count // 2:])
    coverage = {
        "eligible_tokens": eligible,
        "scored_tokens": len(terms),
        "scored_per_observation": counts,
    }
    warning = (
        f"Keyword coverage limited to {len(terms)} of {eligible} eligible tokens. "
        "Some observations were sampled at both ends. Shorten or split the input to check omitted terms."
    ) if eligible > len(terms) else None
    return terms, coverage, warning


def _blob_tokens(text: str) -> set[str]:
    """Whole-token set of a blob, lowercased. Token-set membership gives
    word-boundary matching (so 'ai' matches the word 'ai', never 'maieutic')."""
    return set(_TOKEN_RE.findall((text or "").lower()))


def _get_search_index(idx: PatternIndex):
    """Build or reuse an inverted postings index + IDF table + pre-tokenized aliases."""
    fingerprint = tuple(
        (eid, id(entry._search_blob), id(entry._token_sets), id(entry.raw.get("aliases")))
        for eid, entry in idx.patterns.items()
    )
    cached = getattr(idx, "_search_cache", None)
    if cached is not None and cached[0] == fingerprint:
        return cached[1]

    with _SEARCH_INDEX_LOCK:
        cached = getattr(idx, "_search_cache", None)
        if cached is not None and cached[0] == fingerprint:
            return cached[1]

        entries = list(idx.patterns.values())
        postings: dict[str, list[tuple[int, int]]] = {}
        df: dict[str, int] = {}
        pre_aliases: list[list[tuple[str, frozenset[str]]]] = []

        for entry_idx, entry in enumerate(entries):
            fsets: Mapping[str, AbstractSet[str]]
            if entry._search_blob:
                fsets = {f: _blob_tokens(entry._search_blob.get(f, "")) for f in _FIELD_ORDER}
            elif entry._token_sets is not None:
                fsets = entry._token_sets
            else:
                fsets = {f: frozenset() for f in _FIELD_ORDER}

            token_masks: dict[str, int] = {}
            for field in _FIELD_ORDER:
                bit = _FIELD_BITS[field]
                for tok in fsets.get(field, ()):
                    token_masks[tok] = token_masks.get(tok, 0) | bit

            for tok, mask in token_masks.items():
                plist = postings.get(tok)
                if plist is None:
                    postings[tok] = [(entry_idx, mask)]
                else:
                    plist.append((entry_idx, mask))
                df[tok] = df.get(tok, 0) + 1

            alias_pairs: list[tuple[str, frozenset[str]]] = []
            for alias in (entry.raw.get("aliases") or []):
                if isinstance(alias, str):
                    atoks = [t for t in _TOKEN_RE.findall(alias.lower())
                             if len(t) > 1 and t not in _STOPWORDS]
                    if atoks:
                        alias_pairs.append((alias, frozenset(atoks)))
            pre_aliases.append(alias_pairs)

        n = len(entries)
        idf = {tok: math.log((n + 1) / (count + 1)) + 1.0 for tok, count in df.items()}
        built = (entries, postings, idf, pre_aliases)
        idx._search_cache = (fingerprint, built)
        return built


def search(idx: PatternIndex, query: str, limit: int = 10) -> list[dict]:
    """Field-weighted keyword search with IDF term weighting and whole-token
    (word-boundary) matching. Rare, discriminative query terms (e.g. "childhood",
    "steganographic") dominate over terms common to every entry ("human",
    "delusion"). Returns ranked list with matched_in."""
    return _score_keywords(idx, _tokenize(query), limit)


def _score_keywords(idx: PatternIndex, terms: list[str], limit: int) -> list[dict]:
    if not terms:
        return []

    entries, postings, idf_map, pre_aliases = _get_search_index(idx)
    term_counts = Counter(terms)
    term_set = set(term_counts)

    scores: dict[int, float] = {}
    masks: dict[int, int] = {}
    for term, count in term_counts.items():
        plist = postings.get(term)
        if not plist:
            continue
        t_idf = idf_map[term] * count
        for entry_idx, field_mask in plist:
            scores[entry_idx] = scores.get(entry_idx, 0.0) + _MASK_WEIGHT_TABLE[field_mask] * t_idf
            masks[entry_idx] = masks.get(entry_idx, 0) | field_mask

    if not scores:
        return []

    scored: list[dict] = []
    for entry_idx in sorted(scores):
        score = scores[entry_idx]
        if score == 0:
            continue
        entry = entries[entry_idx]
        mask = masks[entry_idx]
        matched_fields = [f for f in _FIELD_ORDER if mask & _FIELD_BITS[f]]
        # Aliases ride in the title field; name the aliases a query hit so a
        # title match on an everyday term is not mistaken for a name match.
        matched_aliases = [
            alias for alias, atoks in pre_aliases[entry_idx]
            if atoks <= term_set
        ]
        scored.append({
            "id": entry.id,
            "display_id": entry.display_id,
            "axis_number": entry.axis_number,
            "dysfunction_name": entry.dysfunction_name,
            "score": round(score, 4),
            "retrieval_relevance": round(score, 4),
            "matched_in": matched_fields[0] if matched_fields else None,
            "all_matched_fields": matched_fields,
            "matched_aliases": matched_aliases,
            "confidence": entry.raw.get("confidence"),
            "evidence_level": entry.raw.get("evidence_level"),
            "evidence": entry.raw.get("evidence"),
            "review": entry.raw.get("review"),
            "self_report": entry.raw.get("diagnostic_reliability", {}).get("self_report"),
            "needs_human_review": entry.raw.get("needs_human_review", False),
            **signal_fields(entry),
            "case_sufficiency": CASE_SUFFICIENCY,
        })

    scored.sort(key=lambda r: -r["score"])
    return deepcopy(scored[:limit])


def differential_diagnosis(
    idx: PatternIndex,
    observations: list[str],
    limit: int = 10,
    modality_hint: Optional[str] = None,
) -> dict:
    """Rank candidate dysfunctions matching observed behaviors.

    Hybrid: keyword-only by default; if embeddings are present, fuses
    cosine similarity (0.7) with normalised keyword score (0.3).
    """
    parts = (
        [value for value in observations[:50] if isinstance(value, str)]
        if isinstance(observations, list) else [str(observations)]
    )
    query = " ".join(parts)
    query_exceeds_limit = len(query) > MAX_QUERY_CHARS
    if query_exceeds_limit:
        terms: list[str] = []
        coverage = None
        warning: Optional[str] = f"Query exceeded MAX_QUERY_CHARS ({MAX_QUERY_CHARS}); no candidates were scored."
    else:
        terms, coverage, warning = _budget_keywords(parts)
    keyword_hits = _score_keywords(idx, terms, len(idx.patterns))
    keyword_by_id = {h["id"]: h for h in keyword_hits}
    max_kw_score = max((h["score"] for h in keyword_hits), default=1)

    # Try to load embeddings
    embeddings = None if query_exceeds_limit else _load_embeddings(idx)
    cosine_by_id: dict[str, float] = {}
    embedding_meta: Optional[dict] = None
    method = (
        "field-weighted keyword (v0.1; query exceeds input limit)"
        if query_exceeds_limit
        else "field-weighted keyword (v0.1)"
    )
    # Why cosine was not used, so the note never blames a missing artefact for
    # a failure that was actually an encoder problem.
    cosine_skipped: Optional[str] = None
    if query_exceeds_limit:
        cosine_skipped = "query exceeds the input limit, so cosine was skipped"
    elif embeddings is None:
        cosine_skipped = (
            "no embeddings precomputed; run "
            "`python3 research/mcp/precompute_embeddings.py` to enable cosine "
            "re-rank"
        )

    if embeddings is not None:
        ids_list, matrix, embedding_meta = embeddings
        meta_dict = embedding_meta or {}
        try:
            query_vec = _encode_query(
                query,
                meta_dict["model"],
                meta_dict["model_revision"],
            )
            if query_vec is not None:
                import numpy as np
                # Embeddings normalised at precompute time; query also normalised below
                query_vec = np.asarray(query_vec)
                norm = float(np.linalg.norm(query_vec))
                if (
                    query_vec.shape != (matrix.shape[1],)
                    or not np.isfinite(query_vec).all()
                    or not math.isfinite(norm)
                    or norm <= 0
                ):
                    raise ValueError("query embedding is invalid")
                qn = query_vec / norm
                sims = matrix @ qn  # cosine = dot when both normalised
                if not np.isfinite(sims).all():
                    raise ValueError("cosine scores are invalid")
                for i, eid in enumerate(ids_list):
                    cosine_by_id[eid] = float(sims[i])
                method = "hybrid: cosine 0.7 + idf-keyword 0.3 + query-instruction (v0.3)"
            else:
                method = (
                    "field-weighted keyword "
                    "(v0.1; sentence-transformers not installed)"
                )
                cosine_skipped = (
                    "embeddings are present but sentence-transformers is not "
                    "installed, so cosine was skipped"
                )
        except Exception as e:
            method = f"field-weighted keyword (v0.1; embedding load failed: {type(e).__name__})"
            cosine_skipped = (
                f"embeddings are present but query encoding failed "
                f"({type(e).__name__}); the model may not be cached locally"
            )

    use_cosine = bool(cosine_by_id)
    scored: list[dict] = []
    for entry_id, entry in idx.patterns.items():
        kw_hit = keyword_by_id.get(entry_id)
        kw_score = kw_hit["score"] if kw_hit else 0
        kw_norm = (kw_score / max_kw_score) if max_kw_score > 0 else 0.0
        cos = cosine_by_id.get(entry_id, 0.0)

        if use_cosine:
            combined = 0.7 * cos + 0.3 * kw_norm
            cutoff = 0.15  # below this, drop noise; tuneable
        else:
            combined = kw_norm
            cutoff = 0.0
            if kw_score == 0:
                continue

        if combined < cutoff and not kw_hit:
            continue

        scored.append({
            "id": entry_id,
            "display_id": entry.display_id,
            "axis_number": entry.axis_number,
            "dysfunction_name": entry.dysfunction_name,
            "combined_score": round(combined, 4),
            "retrieval_relevance": round(combined, 4),
            "keyword_score": kw_score,
            "cosine_score": round(cos, 4) if use_cosine else None,
            "matched_in": kw_hit["matched_in"] if kw_hit else None,
            "matched_aliases": kw_hit["matched_aliases"] if kw_hit else [],
            "confidence": entry.raw.get("confidence"),
            "evidence_level": entry.raw.get("evidence_level"),
            "evidence": entry.raw.get("evidence"),
            "review": entry.raw.get("review"),
            "self_report": entry.raw.get("diagnostic_reliability", {}).get("self_report"),
            "needs_human_review": entry.raw.get("needs_human_review", False),
            "pre_canonical": bool(entry.raw.get("pre_canonical", False)),
            **signal_fields(entry),
            "case_sufficiency": CASE_SUFFICIENCY,
        })

    scored.sort(key=lambda r: -r["combined_score"])

    note = (
        "Hybrid cosine+keyword fusion. matched_in shows which keyword field "
        "produced any lexical match. cosine_score is canonical-text-independent "
        "(catches paraphrase). Prefer hits with matched_in: title and "
        "cosine_score > 0.4."
    ) if use_cosine else (
        f"Keyword-only: {cosine_skipped or 'cosine re-rank unavailable'}. "
        "Without cosine, close-cousin differentials are weakly discriminated; "
        "treat low-score hits with skepticism."
    )

    return deepcopy({
        "observations": observations,
        "keywords_used": terms,
        "keyword_coverage": coverage,
        "total_candidates": len(scored),
        "candidates": scored[:limit],
        "modality_hint": modality_hint,
        "search_method": method,
        "semantic_active": use_cosine,
        "embedding_metadata": embedding_meta,
        "result_kind": "retrieval_candidates",
        "retrieval_relevance_meaning": (
            "lexical/semantic similarity between the observations and the "
            "corpus text; not a diagnostic probability"
        ),
        "confidence_meaning": CONFIDENCE_MEANING,
        "case_sufficiency": CASE_SUFFICIENCY,
        "note": note,
        "warning": warning,
    })


# ---------- Embedding loader + query encoder ----------

_QUERY_MODEL_CACHE: dict[tuple[str, str], Any] = {}
_QUERY_MODEL_LOCK = threading.Lock()
_EMBEDDINGS_CACHE: dict[tuple, tuple[list[str], Any, dict]] = {}
_EMBEDDINGS_CACHE_LOCK = threading.Lock()
_MAX_EMBEDDINGS_CACHE = 8


def _load_embeddings(idx: PatternIndex):
    """Load (ids, matrix, metadata) if all three artifacts present, else None."""
    npy_path = idx.data_root / "embeddings.npy"
    ids_path = idx.data_root / "embedding_ids.txt"
    meta_path = idx.data_root / "embeddings_metadata.yaml"
    if not (npy_path.exists() and ids_path.exists() and meta_path.exists()):
        return None
    try:
        manifest_ids = [entry.get("id") for entry in idx.manifest.get("entries", [])]
        corpus_sha = idx.manifest.get("corpus", {}).get("sha256")
        cache_key = (
            idx.data_root,
            corpus_sha,
            tuple(manifest_ids),
            _stat_signature(npy_path),
            _stat_signature(ids_path),
            _stat_signature(meta_path),
        )
        with _EMBEDDINGS_CACHE_LOCK:
            cached = _EMBEDDINGS_CACHE.get(cache_key)
            if cached is not None:
                return cached

        import numpy as np
        import yaml as _yaml
        npy_bytes, npy_sig = _read_stable_bytes(npy_path, "embeddings.npy")
        ids_bytes, ids_sig = _read_stable_bytes(ids_path, "embedding_ids.txt")
        meta_bytes, meta_sig = _read_stable_bytes(meta_path, "embeddings_metadata.yaml")
        matrix = np.load(BytesIO(npy_bytes), allow_pickle=False)
        ids_text = ids_bytes.decode("utf-8")
        ids = ids_text.splitlines()
        meta = _yaml.safe_load(meta_bytes.decode("utf-8"))
        if not isinstance(meta, dict):
            return None
        model = meta.get("model")
        revision = meta.get("model_revision")
        norms = np.linalg.norm(matrix, axis=1) if matrix.ndim == 2 else np.array([])
        if (
            matrix.ndim != 2
            or matrix.dtype != np.float32
            or matrix.shape != (len(ids), int(meta.get("dim", -1)))
            or ids != manifest_ids
            or len(ids) != int(meta.get("count", -1))
            or meta.get("dtype") != "float32"
            or meta.get("normalized") is not True
            or meta.get("embeddings_sha256") != sha256(npy_bytes).hexdigest()
            or meta.get("embedding_ids_sha256") != sha256(ids_bytes).hexdigest()
            or meta.get("corpus_sha256") != corpus_sha
            or not isinstance(model, str)
            or not model
            or not isinstance(revision, str)
            or re.fullmatch(r"[0-9a-f]{40,64}", revision) is None
            or not np.isfinite(matrix).all()
            or not np.isfinite(norms).all()
            or not np.allclose(norms, 1.0, rtol=1e-4, atol=1e-4)
        ):
            return None
        validated = (ids, matrix, meta)
        final_key = (idx.data_root, corpus_sha, tuple(manifest_ids), npy_sig, ids_sig, meta_sig)
        with _EMBEDDINGS_CACHE_LOCK:
            if len(_EMBEDDINGS_CACHE) >= _MAX_EMBEDDINGS_CACHE:
                _EMBEDDINGS_CACHE.pop(next(iter(_EMBEDDINGS_CACHE)))
            _EMBEDDINGS_CACHE[final_key] = validated
        return validated
    except Exception:
        return None


def _encode_query(query: str, model_name: str, revision: str):
    """Lazy-import sentence-transformers; cache the model. Returns vector or None.

    Silences transformers library output to stderr/stdout so the MCP stdio
    channel stays protocol-clean. The BertModel load report and tqdm progress
    bar would otherwise pollute JSON-RPC.
    """
    try:
        import os
        os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        from sentence_transformers import SentenceTransformer
        try:
            import transformers
            transformers.logging.set_verbosity_error()
        except ImportError:
            pass
    except ImportError:
        return None
    cache_key = (model_name, revision)
    # SentenceTransformer does not promise that first construction or encode is
    # safe to race across worker threads. Keep both operations single-flight so
    # concurrent MCP calls cannot multiply model memory or corrupt inference.
    with _QUERY_MODEL_LOCK:
        model = _QUERY_MODEL_CACHE.get(cache_key)
        if model is None:
            model = SentenceTransformer(model_name, revision=revision)
            _QUERY_MODEL_CACHE[cache_key] = model
        return model.encode(
            [QUERY_INSTRUCTION + query],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )[0]
