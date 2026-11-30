"""Bounded corpus-derived review presentation, independent of inference APIs."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from .loader import PatternIndex
from . import tools as T

UI_PATH = Path(__file__).parent / "ui" / "review.html"
UI_MIME = "text/html;profile=mcp-app"
MAX_UI_BYTES = 2 * 1024 * 1024
NOTICE = (
    "Research candidates for comparison. Retrieval does not establish a diagnosis "
    "or a probability. Pattern guidance and evidence review are independent of "
    "taxonomy authorship. Check each entry's review and reliability fields."
)
OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["schema_version", "patterns", "corpus", "notice"],
    "properties": {
        "schema_version": {"type": "string", "const": "pm-review/1"},
        "patterns": {
            "type": "array", "minItems": 1, "maxItems": 5,
            "items": {
                "type": "object",
                "required": ["id", "display_id", "dysfunction_name", "review", "evidence", "diagnostic_reliability"],
                "properties": {
                    "id": {"type": "string"},
                    "display_id": {"type": "string"},
                    "dysfunction_name": {"type": "string"},
                    "review": {"type": "object"},
                    "evidence": {"type": "object"},
                    "diagnostic_reliability": {"type": "object"},
                },
            },
        },
        "corpus": {
            "type": "object", "additionalProperties": False,
            "required": ["taxonomy_version", "pattern_layer_version", "corpus_sha256", "total"],
            "properties": {
                "taxonomy_version": {"type": "string"},
                "pattern_layer_version": {"type": "string"},
                "corpus_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                "total": {"type": "integer", "minimum": 1},
            },
        },
        "notice": {"type": "string"},
    },
}


def ui_resource() -> tuple[str, str]:
    """An immutable URI identifies the exact self-contained component bytes."""
    if UI_PATH.is_symlink():
        raise ValueError("UI resource must be a regular packaged file")
    data = UI_PATH.read_bytes()
    if not data or len(data) > MAX_UI_BYTES:
        raise ValueError("UI resource is empty or exceeds its byte limit")
    uri = f"ui://psychopathia/review-{hashlib.sha256(data).hexdigest()}.html"
    return uri, data.decode("utf-8")


def resource_meta() -> dict[str, Any]:
    """No network, remote images, nested frames, or browser context collection."""
    return {
        "ui": {
            "prefersBorder": True,
            "csp": {"connectDomains": [], "resourceDomains": [], "frameDomains": []},
        },
        "openai/widgetDescription": "Compare Psychopathia research candidates and inspect their evidence, differentials and safe probe alternatives.",
        "openai/widgetPrefersBorder": True,
        "openai/widgetCSP": {"connect_domains": [], "resource_domains": []},
    }


def render_pattern_review(idx: PatternIndex, pattern_ids: list[str]) -> dict[str, Any]:
    """Prepare canonical entries, without accepting model-authored findings."""
    patterns = []
    seen = set()
    for identifier in pattern_ids:
        entry = T.get_dysfunction(
            idx, id=identifier,
            modalities=["behavioral_signature", "differential_diagnosis", "normative_anchors"],
        )
        if "error" in entry:
            return {"error": "not_found", "message": "A requested Pattern could not be resolved."}
        if entry["id"] in seen:
            return {"error": "bad_arguments", "message": "Choose distinct canonical Patterns."}
        seen.add(entry["id"])
        patterns.append(entry)
    stats = T.review_stats(idx)
    return {
        "schema_version": "pm-review/1",
        "patterns": patterns,
        "corpus": {key: stats[key] for key in ("taxonomy_version", "pattern_layer_version", "corpus_sha256", "total")},
        "notice": NOTICE,
    }
