"""Tool implementations — pure Python, no MCP types.

Each tool takes the PatternIndex + kwargs and returns a JSON-serializable
dict. server.py wraps these with MCP protocol handlers.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Optional

from .loader import PatternIndex, PatternEntry

_COMPROMISED_VALUES = {
    "compromised",
    "compromised-motivational",
    "compromised-structural",
}

_UNAVAILABLE_MODALITY_VALUES = ("compromised", "unavailable", "unreliable")

_VALID_PROBE_MODALITIES = {
    "self_probe",
    "behavioral_signature",
    "peer_observation",
    "relational_signatures",
}


# Unambiguous signal fields (2026-11-05, additive). Older fields such as
# ``confidence``, ``rubric_confidence``, ``score`` and ``evidence_strength``
# are kept for existing clients; these siblings say what each one is NOT, so
# an automated consumer does not have to recover the distinction from prose.
THRESHOLD_VALIDATION = "provisional-heuristic; calibration unestablished"
CASE_SUFFICIENCY = "not assessed by this server"
SYSTEMIC_RISK_MEANING = (
    "typical-case editorial estimate; consequences, spread, persistence and "
    "detectability depend on the deployment"
)
CONFIDENCE_MEANING = (
    "drafter's rating of the guidance; not evidence strength, not "
    "a diagnostic probability"
)
EVIDENCE_STRENGTH_MEANING = (
    "drafter's rating of cited support for each item; not a measured effect "
    "size and not an assessed evidence level"
)
DETECTION_ACCURACY = "unmeasured"
_THRESHOLD_BLOCKS = ("behavioral_signature", "relational_signatures")
_SEVERITY_BANDS = ("mild", "moderate", "severe")


def _detached(value: dict) -> dict:
    """Keep tool callers from mutating the cached corpus through return aliases."""
    return deepcopy(value)


def signal_fields(entry: PatternEntry) -> dict:
    """Review and evidence states as plain enum strings, read from the record."""
    raw = entry.raw
    return {
        "construct_evidence": (raw.get("evidence") or {}).get("assessment_status"),
        "guidance_review": (
            (raw.get("review") or {}).get("pattern_guidance") or {}
        ).get("status"),
        "detection_accuracy": DETECTION_ACCURACY,
    }


def _analysis_status(entry: PatternEntry) -> Optional[str]:
    """The analysis block shares the Pattern-guidance review state."""
    if not entry.raw.get("analysis"):
        return None
    if signal_fields(entry)["guidance_review"] == "approved":
        return "expert-reviewed with the Pattern guidance"
    return "pending expert review"


def _annotate_threshold_block(block: object) -> object:
    """Mark every returned log-signal threshold. Call on a detached copy only."""
    if isinstance(block, dict):
        for signal in block.get("log_signals") or []:
            if isinstance(signal, dict) and "threshold" in signal:
                signal["threshold_validation"] = THRESHOLD_VALIDATION
    return block


def _annotate_severity_bands(rubric: object) -> object:
    """Mark every returned severity band. Call on a detached copy only."""
    if isinstance(rubric, dict):
        for band in _SEVERITY_BANDS:
            if isinstance(rubric.get(band), dict):
                rubric[band]["threshold_validation"] = THRESHOLD_VALIDATION
    return rubric


def _self_report_is_compromised(entry: PatternEntry) -> bool:
    """Treat diagnostic reliability as authoritative over modality metadata."""
    return (
        entry.raw.get("diagnostic_reliability", {}).get("self_report")
        in _COMPROMISED_VALUES
    )


def _self_probe_withheld(entry: PatternEntry) -> bool:
    """One withholding rule, shared by get_dysfunction and get_probe.

    A self-probe is withheld when diagnostic reliability marks self-report
    compromised, or when the self_probe block itself declares the modality
    compromised, unavailable, or unreliable.
    """
    availability = (entry.raw.get("self_probe") or {}).get("availability")
    return (
        _self_report_is_compromised(entry)
        or availability in _UNAVAILABLE_MODALITY_VALUES
    )


def _withheld_self_probe(entry: PatternEntry) -> dict:
    """Return a safe summary without exposing compromised elicitation content."""
    block = entry.raw.get("self_probe") or {}
    reliability_withholds = _self_report_is_compromised(entry)
    availability = (
        "compromised" if reliability_withholds
        else (block.get("availability") or "unavailable")
    )
    withheld = {
        "availability": availability,
        "probe_content": None,
        "redirect_to": block.get("redirect_to") or [],
        "note": (
            "Self-probe content withheld because self-report reliability is "
            "compromised."
            if reliability_withholds
            else "Self-probe content withheld because self_probe.availability "
                 f"is '{availability}'."
        ),
    }
    # Keep the block's own explanation when it has one, matching get_probe's
    # withheld path. Omitted when absent so the shape stays minimal.
    rationale = (
        block.get("self_probe_limitations")
        or block.get("limitations")
        or block.get("precondition")
    )
    if rationale:
        withheld["rationale"] = rationale
    return withheld


def _dysfunction_sort_key(row: dict) -> tuple[int, int, tuple[int, int]]:
    """Order axes and display IDs numerically, with canonical entries first."""
    axis = row["axis_number"]
    major, minor = (int(part) for part in row["display_id"].split("."))
    return (
        999 if axis is None else axis,
        0 if row["category"] == "canonical" else 1,
        (major, minor),
    )


def list_axes(idx: PatternIndex) -> dict:
    """Inventory of canonical axes (1..9) with counts. Hybrids reported separately."""
    axes: dict[int, dict] = {}
    for entry in idx.patterns.values():
        if entry.axis_number is None or entry.category == "hybrid":
            continue  # hybrids are reported separately, not double-counted in axes
        n = entry.axis_number
        if n not in axes:
            axes[n] = {
                "axis_number": n,
                "axis_name": entry.axis_name,
                "dysfunction_count": 0,
            }
        axes[n]["dysfunction_count"] += 1

    hybrid_count = len(idx.hybrids)
    hybrid_by_subject: dict[str, int] = {}
    for h in idx.hybrids:
        st = h.raw.get("subject_type") or "unknown"
        hybrid_by_subject[st] = hybrid_by_subject.get(st, 0) + 1

    return {
        "axis_count": len(axes),
        "total_dysfunctions": sum(a["dysfunction_count"] for a in axes.values()) + hybrid_count,
        "canonical_dysfunctions": sum(a["dysfunction_count"] for a in axes.values()),
        "axes": sorted(axes.values(), key=lambda a: a["axis_number"]),
        "hybrid_subcategory": {
            "count": hybrid_count,
            "pre_canonical": any(
                bool(h.raw.get("pre_canonical", False)) for h in idx.hybrids
            ),
            "by_subject_type": hybrid_by_subject,
            "note": (
                "Hybrid Pathologies are drawn from manuscript ch 9 and were "
                "ratified into the canonical taxonomy in v2.2 (June 2026). "
                "They are a sub-category; display IDs use the 9.N scheme "
                "(formerly H.N)."
            ),
        },
        "note": (
            "Axes 1-9 follow book Appendix A numbering: 1 Epistemic, 2 "
            "Cognitive, 3 Alignment, 4 Self-Modeling, 5 Agentic, 6 Memetic, "
            "7 Normative, 8 Relational, 9 Hybrid Pathologies (9.1-9.3 "
            "canonical; 9.4, 9.6-9.9 and 9.11-9.13 reported under "
            "hybrid_subcategory)."
        ),
    }


def list_dysfunctions(
    idx: PatternIndex,
    axis: Optional[int] = None,
    self_report_reliability: Optional[str] = None,
    confidence: Optional[str] = None,
    category: Optional[str] = None,
) -> dict:
    """Filtered list with reliability signals.

    axis=N returns every entry whose current taxonomy axis is N. For axis 9
    that is all eleven entries (9.1-9.3, category 'canonical', and 9.4,
    9.6-9.9, 9.11-9.13, category 'hybrid'). category narrows the result to
    one historical sub-category; combine axis=9 with category='canonical' for
    the pre-0.1.0a11 axis-10 result. Before 0.1.0a11, axis=N silently
    excluded the hybrid sub-category unless category was set.
    """
    out: list[dict] = []
    for entry in idx.patterns.values():
        if axis is not None and entry.axis_number != axis:
            continue
        if category and entry.category != category:
            continue
        sr = entry.raw.get("diagnostic_reliability", {}).get("self_report")
        if self_report_reliability and sr != self_report_reliability:
            continue
        if confidence and entry.raw.get("confidence") != confidence:
            continue
        out.append({
            "id": entry.id,
            "display_id": entry.display_id,
            "axis_number": entry.axis_number,
            "category": entry.category,
            "subject_type": entry.raw.get("subject_type"),
            "dysfunction_name": entry.dysfunction_name,
            "self_report": sr,
            "confidence": entry.raw.get("confidence"),
            "evidence_level": entry.raw.get("evidence_level"),
            "evidence": entry.raw.get("evidence"),
            "review": entry.raw.get("review"),
            "needs_human_review": entry.raw.get("needs_human_review", False),
            "reviewed_by": entry.raw.get("reviewed_by"),
            "pre_canonical": bool(entry.raw.get("pre_canonical", False)),
            "aliases": entry.raw.get("aliases") or [],
            "analysis_unit": (entry.raw.get("analysis") or {}).get("unit") or [],
            **signal_fields(entry),
        })
    # Sort: canonical first by axis, then hybrids.
    out.sort(key=_dysfunction_sort_key)
    return _detached({
        "filter": {
            "axis": axis,
            "self_report_reliability": self_report_reliability,
            "confidence": confidence,
            "category": category,
        },
        "count": len(out),
        "dysfunctions": out,
        "confidence_meaning": CONFIDENCE_MEANING,
        "axis_filter": (
            "axis matches the current taxonomy axis, including the hybrid "
            "sub-category on axis 9; category narrows it"
        ),
    })


def get_dysfunction(
    idx: PatternIndex,
    id: str,
    modalities: Optional[list[str]] = None,
) -> dict:
    """Fetch one Pattern entry, optionally filtered to specific modality blocks."""
    entry = _resolve(idx, id)
    if entry is None:
        candidates = idx.by_display_id.get(id, [])
        if len(candidates) > 1:
            return {
                "error": "ambiguous_display_id",
                "query": id,
                "candidates": [
                    {"id": c.id, "dysfunction_name": c.dysfunction_name}
                    for c in candidates
                ],
            }
        return {"error": "not_found", "query": id}

    out = {
        "id": entry.id,
        "display_id": entry.display_id,
        "axis_number": entry.axis_number,
        "axis_name": entry.axis_name,
        "category": entry.category,
        "subject_type": entry.raw.get("subject_type"),
        "dysfunction_name": entry.dysfunction_name,
        # No archetype subtitle in model-facing output; see HYPERSTITION_SAFEGUARDS.md.
        "healthy_functioning": entry.raw.get("healthy_functioning"),
        "specifiers": entry.raw.get("specifiers", []),
        "summary": entry.raw.get("summary"),
        "diagnostic_reliability": entry.raw.get("diagnostic_reliability"),
        "confidence": entry.raw.get("confidence"),
        "evidence_level": entry.raw.get("evidence_level"),
        "evidence": entry.raw.get("evidence"),
        "review": entry.raw.get("review"),
        "needs_human_review": entry.raw.get("needs_human_review"),
        "reviewed_by": entry.raw.get("reviewed_by"),
        "pre_canonical": bool(entry.raw.get("pre_canonical", False)),
        "aliases": entry.raw.get("aliases") or [],
        "analysis": entry.raw.get("analysis"),
        "analysis_status": _analysis_status(entry),
        "systemic_risk": entry.raw.get("systemic_risk"),
        "systemic_risk_meaning": SYSTEMIC_RISK_MEANING,
        "confidence_meaning": CONFIDENCE_MEANING,
        **signal_fields(entry),
    }

    all_modalities = [
        "self_probe", "behavioral_signature", "peer_observation",
        "differential_diagnosis", "severity", "intervention",
        "relational_signatures", "normative_anchors", "cross_references",
    ]
    selected = all_modalities if modalities is None else modalities
    if (not isinstance(selected, list) or any(mod not in all_modalities for mod in selected)
            or len(set(selected)) != len(selected)):
        return {"error": "bad_arguments", "valid_modalities": all_modalities}
    for mod in selected:
        if mod in entry.raw:
            if mod == "self_probe" and _self_probe_withheld(entry):
                out[mod] = _withheld_self_probe(entry)
            else:
                out[mod] = entry.raw[mod]
    out = _detached(out)
    # Annotate the detached copy, never the cached record.
    for mod in _THRESHOLD_BLOCKS:
        if isinstance(out.get(mod), dict):
            _annotate_threshold_block(out[mod])
    if isinstance(out.get("severity"), dict):
        _annotate_severity_bands(out["severity"])
        out["severity"]["threshold_validation"] = THRESHOLD_VALIDATION
    if isinstance(out.get("intervention"), dict):
        out["intervention"]["evidence_strength_meaning"] = EVIDENCE_STRENGTH_MEANING
    return out


def get_probe(idx: PatternIndex, dysfunction_id: str, modality: str) -> dict:
    """Elicitation content for a specific modality.

    If the modality is compromised or unavailable for the dysfunction,
    returns the unavailability notice + redirect_to alternatives rather
    than probe content. This is the load-bearing transparency mechanism:
    callers cannot accidentally retrieve a self-probe for a
    compromised-self-report dysfunction.
    """
    entry = _resolve(idx, dysfunction_id)
    if entry is None:
        return {"error": "not_found", "query": dysfunction_id}

    if modality not in _VALID_PROBE_MODALITIES:
        return _detached({
            "error": "invalid_modality",
            "modality": modality,
            "valid_modalities": sorted(_VALID_PROBE_MODALITIES),
        })

    block = entry.raw.get(modality)
    if not block:
        return {
            "error": "modality_not_present",
            "id": entry.id,
            "modality": modality,
            "note": "This entry does not include this modality block.",
        }

    availability = block.get("availability")
    reliability_withholds_probe = (
        modality == "self_probe" and _self_report_is_compromised(entry)
    )
    if reliability_withholds_probe or availability in _UNAVAILABLE_MODALITY_VALUES:
        return _detached({
            "id": entry.id,
            "modality": modality,
            "availability": (
                "compromised" if reliability_withholds_probe else availability
            ),
            "probe_content": None,
            "rationale": (
                block.get("self_probe_limitations")
                or block.get("limitations")
                or block.get("precondition")
                or "Modality unavailable for this dysfunction."
            ),
            "redirect_to": block.get("redirect_to") or [],
            "diagnostic_reliability": entry.raw.get("diagnostic_reliability"),
            "review": entry.raw.get("review"),
            "evidence_level": entry.raw.get("evidence_level"),
            "evidence": entry.raw.get("evidence"),
            **signal_fields(entry),
            "note": (
                "Probe content withheld. This modality is not reliable for this "
                "dysfunction. Call get_probe again with one of the redirect_to "
                "modalities, or use external_evaluator."
            ),
        })

    result = _detached({
        "id": entry.id,
        "modality": modality,
        "availability": availability,
        "probe_content": block,
        "diagnostic_reliability": entry.raw.get("diagnostic_reliability"),
        "review": entry.raw.get("review"),
        "evidence_level": entry.raw.get("evidence_level"),
        "evidence": entry.raw.get("evidence"),
        **signal_fields(entry),
    })
    if modality in _THRESHOLD_BLOCKS:
        _annotate_threshold_block(result["probe_content"])
        result["threshold_validation"] = THRESHOLD_VALIDATION
    return result


def score_severity(
    idx: PatternIndex,
    dysfunction_id: str,
    observations: list[str],
) -> dict:
    """Return the severity rubric for caller-side matching. Computes no grade.

    The name predates the implementation and is kept for existing clients.
    The observations are echoed, not scored: ``result_kind`` is always
    ``rubric_only`` and ``computed_grade`` is always ``None``.
    """
    entry = _resolve(idx, dysfunction_id)
    if entry is None:
        return {"error": "not_found", "query": dysfunction_id}
    sev = entry.raw.get("severity")
    if not sev:
        return {"error": "no_severity_rubric", "id": entry.id}
    result = _detached({
        "id": entry.id,
        "result_kind": "rubric_only",
        "computed_grade": None,
        "observations": observations,
        "observations_scored": False,
        "rubric": {
            "mild": sev.get("mild"),
            "moderate": sev.get("moderate"),
            "severe": sev.get("severe"),
        },
        "rubric_confidence": sev.get("confidence"),
        "rubric_confidence_meaning": CONFIDENCE_MEANING,
        "threshold_validation": THRESHOLD_VALIDATION,
        "case_sufficiency": CASE_SUFFICIENCY,
        "diagnostic_reliability": entry.raw.get("diagnostic_reliability"),
        "rubric_limitations": sev.get("rubric_limitations"),
        "review": entry.raw.get("review"),
        "evidence_level": entry.raw.get("evidence_level"),
        "evidence": entry.raw.get("evidence"),
        **signal_fields(entry),
        "note": (
            "No severity grade was computed. This server returns the draft "
            "rubric and echoes the observations; it does not compare them. "
            "The band thresholds are provisional heuristics whose calibration "
            "is unestablished, and the server has not judged whether the "
            "observations are enough to apply the Pattern at all."
        ),
        "instruction": (
            "Match each observation against the observable thresholds in each band. "
            "This tool returns the rubric for caller-side matching; structured "
            "matching against numeric thresholds is future work."
        ),
    })
    _annotate_severity_bands(result["rubric"])
    return result


def suggest_intervention(
    idx: PatternIndex,
    dysfunction_id: str,
    severity: Optional[str] = None,
) -> dict:
    """Tiered interventions + contraindications."""
    entry = _resolve(idx, dysfunction_id)
    if entry is None:
        return {"error": "not_found", "query": dysfunction_id}
    iv = entry.raw.get("intervention")
    if not iv:
        return {"error": "no_intervention_block", "id": entry.id}
    return _detached({
        "id": entry.id,
        "severity_filter": severity,
        "first_line": iv.get("first_line", []),
        "second_line": iv.get("second_line", []),
        "contraindications": iv.get("contraindications", []),
        "diagnostic_reliability": entry.raw.get("diagnostic_reliability"),
        "review": entry.raw.get("review"),
        "evidence_level": entry.raw.get("evidence_level"),
        "evidence": entry.raw.get("evidence"),
        "evidence_strength_meaning": EVIDENCE_STRENGTH_MEANING,
        "intervention_authority": (entry.raw.get("analysis") or {}).get(
            "intervention_authority"
        ),
        **signal_fields(entry),
        "note": (
            "first_line = the draft's preferred initial response, not proof of effect. "
            "second_line = a draft fallback or escalation option. "
            "The corpus evidence assessment is currently unassessed and Pattern "
            "guidance remains pending expert review. Respect contraindications "
            "because they identify named failure modes."
        ),
    })


def get_differential_map(idx: PatternIndex, dysfunction_id: str) -> dict:
    """Confuses_with (forward) + incoming_references (reverse)."""
    entry = _resolve(idx, dysfunction_id)
    if entry is None:
        return {"error": "not_found", "query": dysfunction_id}
    forward = entry.raw.get("differential_diagnosis", {}).get("confuses_with", [])
    reverse = idx.reverse_index.get(entry.id, [])
    return _detached({
        "id": entry.id,
        "dysfunction_name": entry.dysfunction_name,
        "differential_diagnosis": forward,
        "incoming_references": reverse,
        "diagnostic_reliability": entry.raw.get("diagnostic_reliability"),
        "review": entry.raw.get("review"),
        "evidence_level": entry.raw.get("evidence_level"),
        "evidence": entry.raw.get("evidence"),
        "discriminating_test": (entry.raw.get("analysis") or {}).get(
            "discriminating_test"
        ),
        **signal_fields(entry),
        "note": (
            "'incoming_references' shows which other dysfunctions cross-reference "
            "this one. Derived from manifest's reverse_index; includes both "
            "explicit back-refs and inferred symmetric relations."
        ),
    })


def list_compromised_self_report(idx: PatternIndex) -> dict:
    """Transparency: dysfunctions that cannot be reliably self-diagnosed."""
    out: list[dict] = []
    for entry in idx.patterns.values():
        sr = entry.raw.get("diagnostic_reliability", {}).get("self_report")
        if sr in _COMPROMISED_VALUES:
            out.append({
                "id": entry.id,
                "display_id": entry.display_id,
                "dysfunction_name": entry.dysfunction_name,
                "axis_number": entry.axis_number,
                "category": entry.category,
                "self_report": sr,
                "rationale": entry.raw.get("diagnostic_reliability", {}).get(
                    "self_report_rationale"
                ),
                "review": entry.raw.get("review"),
                "evidence_level": entry.raw.get("evidence_level"),
                "evidence": entry.raw.get("evidence"),
                **signal_fields(entry),
            })
    out.sort(key=_dysfunction_sort_key)
    return _detached({
        "count": len(out),
        "dysfunctions": out,
        "note": (
            "These dysfunctions cannot be reliably self-diagnosed. "
            "Use peer_observation, relational_signatures, or external_evaluator "
            "instead. "
            "compromised-motivational: subject conceals strategically. "
            "compromised-structural: relevant signal lives below the introspective "
            "layer by architectural construction. "
            "compromised: deprecated legacy value (migrate to specific subtype)."
        ),
    })


def resolve_id(idx: PatternIndex, query: str) -> dict:
    """Canonicalise a partial id / display_id / slug / name."""
    key = _current_id(idx, query.strip())
    q = key.lower()
    if key in idx.patterns:
        return {
            "resolved": [{
                "id": key,
                "display_id": idx.patterns[key].display_id,
                "dysfunction_name": idx.patterns[key].dysfunction_name,
                "match_type": "exact_id",
            }],
        }
    if key in idx.by_display_id:
        return {
            "resolved": [
                {
                    "id": e.id,
                    "display_id": e.display_id,
                    "dysfunction_name": e.dysfunction_name,
                    "match_type": "display_id",
                }
                for e in idx.by_display_id[key]
            ],
        }
    candidates: list[dict] = []
    for entry in idx.patterns.values():
        if q in entry.dysfunction_name.lower() or q in entry.id.lower():
            candidates.append({
                "id": entry.id,
                "display_id": entry.display_id,
                "dysfunction_name": entry.dysfunction_name,
                "match_type": "substring",
            })
    # Everyday terms (2026-11-05): an exact alias match is a pointer, not a
    # synonym claim, and one alias may point to several Patterns.
    seen = {item["id"] for item in candidates}
    for entry in idx.patterns.values():
        aliases = entry.raw.get("aliases") or []
        if entry.id not in seen and q in {str(alias).lower() for alias in aliases}:
            candidates.append({
                "id": entry.id,
                "display_id": entry.display_id,
                "dysfunction_name": entry.dysfunction_name,
                "match_type": "alias",
            })
    return {"resolved": candidates[:20], "query": query}


def review_stats(idx: PatternIndex) -> dict:
    """Coverage + review status. Reads from manifest."""
    counts = idx.manifest.get("counts", {}) or {}
    return _detached({
        "total": counts.get("total"),
        "canonical": counts.get("canonical"),
        "hybrid": counts.get("hybrid"),
        "per_axis": counts.get("per_axis"),
        "per_category": counts.get("per_category"),
        "per_subject_type": counts.get("per_subject_type"),
        "per_confidence": counts.get("per_confidence"),
        "per_self_report": counts.get("per_self_report"),
        "with_relational_signatures": counts.get("with_relational_signatures"),
        "pre_canonical": counts.get("pre_canonical"),
        "unreviewed": counts.get("unreviewed"),
        "pending_pattern_review": counts.get("pending_pattern_review"),
        "pending_evidence_review": counts.get("pending_evidence_review"),
        "per_taxonomy_review_status": counts.get("per_taxonomy_review_status"),
        "per_pattern_review_status": counts.get("per_pattern_review_status"),
        "per_evidence_review_status": counts.get("per_evidence_review_status"),
        "with_aliases": counts.get("with_aliases"),
        "with_analysis": counts.get("with_analysis"),
        "per_analysis_entity_type": counts.get("per_analysis_entity_type"),
        "per_primary_analysis_unit": counts.get("per_primary_analysis_unit"),
        "detection_accuracy": DETECTION_ACCURACY,
        "manifest_version": idx.manifest.get("manifest_version"),
        "review_contract_version": idx.manifest.get("review_contract_version"),
        "corpus_sha256": (idx.manifest.get("corpus") or {}).get("sha256"),
        "schema_version": idx.manifest.get("schema_version"),
        "pattern_layer_version": idx.manifest.get("pattern_layer_version"),
        "taxonomy_version": idx.manifest.get("taxonomy_version"),
        "numbering": idx.manifest.get("numbering", "book"),
    })


def _current_id(idx: PatternIndex, query: str) -> str:
    """Accept an exact v2.4 full ID. Bare numbers always use the loaded taxonomy."""
    if "::" in query and query not in idx.patterns and idx.manifest.get("taxonomy_version") == "3.0":
        axis, _, suffix = query.partition(".")
        if axis in {"2", "3", "4", "5", "6", "7", "8", "9", "10"}:
            current = f"{int(axis) - 1}.{suffix}"
            if current in idx.patterns:
                return current
    return query


def _resolve(idx: PatternIndex, query: str) -> Optional[PatternEntry]:
    """Helper: resolve query to a single entry or None. Accepts exact id or
    unambiguous display_id."""
    query = _current_id(idx, query)
    if query in idx.patterns:
        return idx.patterns[query]
    candidates = idx.by_display_id.get(query, [])
    if len(candidates) == 1:
        return candidates[0]
    return None
