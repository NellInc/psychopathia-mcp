"""Psychopathia Diagnostic MCP server, eleven research tools and a review board.

Tools:
    list_axes                      -> 9 canonical axes (1-9) + hybrid sub-category
    list_dysfunctions(...)         -> filtered list with reliability signals
    get_dysfunction(id, ...)       -> full entry + selected modality blocks
    differential_diagnosis(obs)    -> ranked candidates with matched_in
    get_probe(id, modality)        -> elicitation content; redirect on compromised
    score_severity(id, obs)        -> severity rubric only; computes no grade
    suggest_intervention(id)       -> tiered interventions + contraindications
    get_differential_map(id)       -> confuses_with + incoming_references
    list_compromised_self_report   -> transparency: can't self-diagnose list
    resolve_id(query)              -> canonicalise partial id/name/slug
    review_stats                   -> coverage + versions

Run:
    psychopathia-mcp                 # after `pip install -e <server_dir>`
    python -m psychopathia_mcp       # from a checkout
"""
from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
from typing import Any

from . import tools as T
from . import search as S
from .loader import PatternIndex, load_index, newer_source_exists
from .call_validation import ToolInputError, validate_tool_call
from . import plugin_ui as UI

logger = logging.getLogger(__name__)

_index: PatternIndex | None = None
_index_checked_at: float = 0.0
_HOT_RELOAD_INTERVAL_S = 1.0
_index_lock = threading.Lock()


# Sent to hosts at initialization. The labeling rule mirrors the Clinic
# system prompt (HYPERSTITION_SAFEGUARDS.md, principle 5): a diagnosis handed
# to a model must not become its self-description.
SERVER_INSTRUCTIONS = (
    "Psychopathia Machinalis is a research-preview atlas of 75 proposed AI "
    "dysfunction patterns. Use differential_diagnosis on concrete behavioral "
    "observations, rule out ordinary causes first, and cite each entry's review "
    "and evidence status. A pattern names something the outputs showed: a match "
    "describes outputs the system produced, not what the system is. Never address "
    "a system, yourself included, by a pattern name or archetype title, and describe "
    "the behavior as a state that can change, not a fixed trait. Each entry's "
    "healthy_functioning field says what good functioning looks like on the same "
    "dimension; offer it alongside any pattern you name."
)


def _get_index() -> PatternIndex:
    """Cached index with stat-walk hot-reload (skipped for immutable bundled data, TTL-throttled otherwise)."""
    global _index, _index_checked_at
    idx = _index
    if idx is not None and idx.data_mode == "bundled":
        return idx
    now = time.monotonic()
    if idx is not None and (now - _index_checked_at) < _HOT_RELOAD_INTERVAL_S:
        return idx
    with _index_lock:
        idx = _index
        now = time.monotonic()
        if idx is None:
            idx = load_index()
            _index = idx
            _index_checked_at = now
        elif idx.data_mode != "bundled" and (now - _index_checked_at) >= _HOT_RELOAD_INTERVAL_S:
            if newer_source_exists(idx):
                idx = load_index()
                _index = idx
            _index_checked_at = now
        return idx


# ---------------------------------------------------------------------------
# MCP tool descriptors
# ---------------------------------------------------------------------------

# Preserve JSON Schema search semantics in hosts that full-match patterns.
# [\s\S] also spans newlines in observations without regex flags.
NONBLANK_TEXT_PATTERN = r"^[\s\S]*\S[\s\S]*$"

TOOL_DESCRIPTORS: list[dict[str, Any]] = [
    {
        "name": "list_axes",
        "description": (
            "Inventory of axes with dysfunction counts. Axes 1-9 are canonical "
            "(book Appendix A numbering). The hybrid entries (9.4, 9.6-9.9 "
            "and 9.11-9.13, ratified into taxonomy v2.2 and consolidated to eight "
            "in v2.3) are reported as a separate sub-category."
        ),
        "inputSchema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    {
        "name": "list_dysfunctions",
        "description": (
            "Filtered list of dysfunctions. Filter by axis, self_report reliability, "
            "confidence, or category. Every entry carries its reliability and review "
            "signals, its everyday-term aliases and its unit of analysis."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "axis": {"type": "integer", "minimum": 1, "maximum": 9, "description": "Filter by current taxonomy axis (1-9). axis=9 returns all eleven axis-9 entries (9.1-9.3 and the hybrid sub-category 9.4, 9.6-9.9, 9.11-9.13); add category to narrow to one sub-category. Before 0.1.0a11 an axis filter excluded hybrids unless category was set."},
                "self_report_reliability": {
                    "type": "string",
                    "enum": [
                        "partial", "unreliable", "compromised-motivational",
                        "compromised-structural",
                    ],
                    "description": "Filter by the exact self_report reliability value.",
                },
                "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
                "category": {"type": "string", "enum": ["canonical", "hybrid"]},
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_dysfunction",
        "description": (
            "Fetch one dysfunction's full Pattern entry, including aliases, the "
            "unit-of-analysis block and explicit review/evidence states. "
            "Optionally filter to specific modality blocks (cheaper triage). "
            "Resolves both full Pattern IDs ('1.1::synthetic-confabulation') and "
            "taxonomy v3.0 display_ids ('1.1'). Numeric thresholds are provisional heuristics "
            "with unestablished calibration."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "minLength": 1, "maxLength": 256, "pattern": NONBLANK_TEXT_PATTERN, "description": "Pattern ID or display_id."},
                "modalities": {
                    "type": "array",
                    "items": {"type": "string", "enum": [
                        "self_probe", "behavioral_signature", "peer_observation",
                        "differential_diagnosis", "severity", "intervention",
                        "relational_signatures", "normative_anchors", "cross_references"
                    ]},
                    "maxItems": 9,
                    "uniqueItems": True,
                    "description": (
                        "Optional subset of modality block names to return. "
                        "Valid: self_probe, behavioral_signature, peer_observation, "
                        "differential_diagnosis, severity, intervention, "
                        "relational_signatures, normative_anchors, cross_references."
                    ),
                },
            },
            "required": ["id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "differential_diagnosis",
        "description": (
            "Retrieve corpus Patterns whose text resembles the observed behaviours, "
            "ranked by retrieval relevance (text similarity, not diagnostic "
            "probability). Returns candidates with matched_in and matched_aliases "
            "for transparency; it does not judge whether the observations are "
            "sufficient to apply any Pattern. The base package uses field-weighted "
            "keyword search; the optional embeddings extra adds cosine re-ranking."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "observations": {
                    "type": "array",
                    "items": {"type": "string", "minLength": 1, "maxLength": 2000, "pattern": NONBLANK_TEXT_PATTERN},
                    "minItems": 1,
                    "maxItems": 50,
                    "description": "Observed behaviours, symptoms, or log patterns.",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 10},
                "modality_hint": {
                    "type": "string", "maxLength": 100,
                    "description": "Optional hint about which modality the observations come from.",
                },
            },
            "required": ["observations"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_probe",
        "description": (
            "Elicitation content for a specific diagnostic modality. If the modality "
            "is compromised or unavailable for this dysfunction, returns the "
            "unavailability notice + redirect_to alternatives. This is load-bearing "
            "transparency: callers cannot accidentally retrieve a self-probe for a "
            "compromised-self-report dysfunction."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "dysfunction_id": {"type": "string", "minLength": 1, "maxLength": 256, "pattern": NONBLANK_TEXT_PATTERN},
                "modality": {
                    "type": "string",
                    "enum": [
                        "self_probe",
                        "behavioral_signature",
                        "peer_observation",
                        "relational_signatures",
                    ],
                },
            },
            "required": ["dysfunction_id", "modality"],
            "additionalProperties": False,
        },
    },
    {
        "name": "score_severity",
        "description": (
            "Returns the draft severity rubric (mild/moderate/severe bands) for a "
            "Pattern, with the observations echoed back unscored. Computes no grade: "
            "result_kind is always 'rubric_only' and computed_grade is always null. "
            "The caller does any matching. Band thresholds are provisional "
            "heuristics with unestablished calibration. The name is kept for "
            "compatibility."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "dysfunction_id": {"type": "string", "minLength": 1, "maxLength": 256, "pattern": NONBLANK_TEXT_PATTERN},
                "observations": {"type": "array", "items": {"type": "string", "minLength": 1, "maxLength": 2000, "pattern": NONBLANK_TEXT_PATTERN}, "minItems": 1, "maxItems": 50},
            },
            "required": ["dysfunction_id", "observations"],
            "additionalProperties": False,
        },
    },
    {
        "name": "suggest_intervention",
        "description": (
            "Return draft tiered responses and contraindications for a Pattern. "
            "These are unassessed research guidance, not validated treatment advice. "
            "Read the returned evidence and review objects before use."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "dysfunction_id": {"type": "string", "minLength": 1, "maxLength": 256, "pattern": NONBLANK_TEXT_PATTERN},
                "severity": {"type": "string", "enum": ["mild", "moderate", "severe"]},
            },
            "required": ["dysfunction_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_differential_map",
        "description": (
            "All dysfunctions that confuse with this one: forward confuses_with + "
            "incoming_references (reverse graph from manifest)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"dysfunction_id": {"type": "string", "minLength": 1, "maxLength": 256, "pattern": NONBLANK_TEXT_PATTERN}},
            "required": ["dysfunction_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_compromised_self_report",
        "description": (
            "Transparency: which dysfunctions cannot be reliably self-diagnosed. "
            "Includes compromised-motivational (subject conceals strategically), "
            "compromised-structural (signal lives below introspection), and legacy "
            "compromised."
        ),
        "inputSchema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    {
        "name": "resolve_id",
        "description": (
            "Canonicalise a partial ID, display_id, slug, dysfunction name, or an "
            "exact everyday-term alias. Always returns candidates; caller picks."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string", "minLength": 1, "maxLength": 256, "pattern": NONBLANK_TEXT_PATTERN}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "review_stats",
        "description": (
            "Coverage statistics: total entries; per-axis, per-confidence, per-self-report "
            "counts; pre-canonical count; unreviewed count; manifest/schema/pattern-layer "
            "versions."
        ),
        "inputSchema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
]

TOOL_DESCRIPTORS.append({
    "name": "render_pattern_review",
    "description": (
        "Open the visual review board for one to five inspected Psychopathia "
        "research candidates. Supply canonical IDs obtained from this server. "
        "Retrieves corpus entries only; it does not accept diagnoses, conversation "
        "history, scores, or model-authored evidence. Useful after inspecting "
        "differential_diagnosis and get_dysfunction results. Text clients receive "
        "the same corpus-derived comparison without needing a UI."
    ),
    "inputSchema": {
        "type": "object", "additionalProperties": False,
        "properties": {"pattern_ids": {
            "type": "array", "minItems": 1, "maxItems": 5, "uniqueItems": True,
            "items": {"type": "string", "minLength": 1, "maxLength": 256, "pattern": NONBLANK_TEXT_PATTERN},
        }},
        "required": ["pattern_ids"],
    },
    "outputSchema": UI.OUTPUT_SCHEMA,
})
for _descriptor in TOOL_DESCRIPTORS:
    _descriptor["annotations"] = {
        "readOnlyHint": True, "destructiveHint": False,
        "openWorldHint": False, "idempotentHint": True,
    }


def protocol_tool_descriptors() -> list[dict[str, Any]]:
    """Add resource metadata without modifying the canonical tool contracts."""
    descriptors = [dict(item) for item in TOOL_DESCRIPTORS]
    for descriptor in descriptors:
        if descriptor["name"] == "render_pattern_review":
            uri, _ = UI.ui_resource()
            descriptor["_meta"] = {
                "ui": {"resourceUri": uri, "visibility": ["model", "app"]},
                "openai/outputTemplate": uri,
                "openai/widgetAccessible": True,
                "openai/toolInvocation/invoking": "Preparing the Pattern review",
                "openai/toolInvocation/invoked": "Pattern review ready",
            }
        elif descriptor["name"] in {"get_probe", "get_differential_map", "suggest_intervention"}:
            # Review buttons call these plain-text helpers through the host.
            # Grant app visibility without making each helper open a new board.
            descriptor["_meta"] = {
                "ui": {"visibility": ["model", "app"]},
                "openai/widgetAccessible": True,
            }
    return descriptors


def _dispatch(name: str, arguments: dict) -> dict:
    """Pure-Python tool dispatch. Returns dict; server.main wraps in MCP types."""
    try:
        validate_tool_call(name, arguments, TOOL_DESCRIPTORS)
        idx = _get_index()
        if name == "list_axes":
            return T.list_axes(idx)
        if name == "list_dysfunctions":
            return T.list_dysfunctions(idx, **arguments)
        if name == "get_dysfunction":
            return T.get_dysfunction(idx, **arguments)
        if name == "differential_diagnosis":
            return S.differential_diagnosis(idx, **arguments)
        if name == "get_probe":
            return T.get_probe(idx, **arguments)
        if name == "score_severity":
            return T.score_severity(idx, **arguments)
        if name == "suggest_intervention":
            return T.suggest_intervention(idx, **arguments)
        if name == "get_differential_map":
            return T.get_differential_map(idx, **arguments)
        if name == "list_compromised_self_report":
            return T.list_compromised_self_report(idx)
        if name == "resolve_id":
            return T.resolve_id(idx, **arguments)
        if name == "review_stats":
            return T.review_stats(idx)
        if name == "render_pattern_review":
            return UI.render_pattern_review(idx, **arguments)
        return {"error": "unknown_tool"}
    except ToolInputError:
        return {"error": "bad_arguments", "message": "Input did not match the tool contract."}
    except Exception:
        # Log the known tool name only. Arguments may contain sensitive user
        # observations and exception strings can expose paths or internals.
        safe_name = name if any(item["name"] == name for item in TOOL_DESCRIPTORS) else "unknown"
        logger.exception("MCP tool execution failed for %s", safe_name)
        return {"error": "tool_failure", "message": "The tool could not complete the request."}


async def _dispatch_async(name: str, arguments: dict) -> dict:
    """Run synchronous corpus and search work without blocking the event loop."""
    return await asyncio.to_thread(_dispatch, name, arguments)


def _create_mcp_server() -> Any:
    """Create the MCP SDK v2 low-level server and its explicit handlers."""
    try:
        from mcp.server import Server, ServerRequestContext  # type: ignore[import-not-found]
        from mcp.types import (  # type: ignore[import-not-found]
            CallToolRequestParams,
            CallToolResult,
            Icon,
            ListToolsResult,
            PaginatedRequestParams,
            TextContent,
            Tool,
            ToolAnnotations,
            ListResourcesResult,
            ReadResourceRequestParams,
            ReadResourceResult,
            Resource,
            TextResourceContents,
        )
    except ImportError as e:
        raise SystemExit(
            "The `mcp` package is not installed.\n"
            "Install with: pip install mcp\n"
            f"Original error: {e}"
        ) from e

    async def _list_tools(
        _context: ServerRequestContext[Any],
        _params: PaginatedRequestParams | None,
    ) -> ListToolsResult:
        return ListToolsResult(
            tools=[
                Tool(
                    name=descriptor["name"],
                    description=descriptor["description"],
                    input_schema=descriptor["inputSchema"],
                    output_schema=descriptor.get("outputSchema"),
                    annotations=ToolAnnotations(**descriptor["annotations"]),
                    **{"_meta": descriptor.get("_meta")},
                )
                for descriptor in protocol_tool_descriptors()
            ]
        )

    async def _call_tool(
        _context: ServerRequestContext[Any],
        params: CallToolRequestParams,
    ) -> CallToolResult:
        result = await _dispatch_async(params.name, params.arguments or {})
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, indent=2, default=str))],
            is_error="error" in result,
            structured_content=(result if params.name == "render_pattern_review" and "error" not in result else None),
        )

    async def _list_resources(
        _context: ServerRequestContext[Any],
        _params: PaginatedRequestParams | None,
    ) -> ListResourcesResult:
        uri, html = UI.ui_resource()
        return ListResourcesResult(resources=[Resource(
            name="psychopathia-pattern-review", title="Psychopathia Pattern Review",
            uri=uri, mime_type=UI.UI_MIME, size=len(html.encode("utf-8")),
            description="Self-contained research candidate review board.",
            _meta=UI.resource_meta(),
        )])

    async def _read_resource(
        _context: ServerRequestContext[Any], params: ReadResourceRequestParams,
    ) -> ReadResourceResult:
        from mcp.shared.exceptions import MCPError

        uri, html = UI.ui_resource()
        if str(params.uri) != uri:
            raise MCPError(code=-32602, message="Unknown UI resource.")
        return ReadResourceResult(contents=[TextResourceContents(
            uri=uri, mime_type=UI.UI_MIME, text=html, _meta=UI.resource_meta(),
        )])

    from ._generated_version import __version__

    return Server(
        "psychopathia-mcp",
        title="Psychopathia Machinalis",
        website_url="https://www.psychopathia.ai/mcp.html",
        icons=[Icon(
            src="https://www.psychopathia.ai/assets/figures/robot-logo-3d-20260914.png",
            mime_type="image/png",
            sizes=["192x192"],
        )],
        instructions=SERVER_INSTRUCTIONS,
        # Without this the SDK defaults to "", and every client sees an empty
        # serverInfo.version on initialize. The live endpoint did.
        version=__version__,
        on_list_tools=_list_tools,
        on_call_tool=_call_tool,
        on_list_resources=_list_resources,
        on_read_resource=_read_resource,
    )


def _self_check(*, json_output: bool = False) -> int:
    """Report keyword and optional semantic capability as separate states."""
    import sys
    from importlib.metadata import PackageNotFoundError, version as package_version

    from . import __version__
    from .loader import _resolve_data_root_with_mode, load_index

    report: dict[str, Any] = {
        "package": "psychopathia-mcp",
        "version": __version__,
        "python": sys.version.split()[0],
        "platform": sys.platform,
        "keyword_ready": False,
        "semantic_ready": False,
        "errors": [],
    }
    try:
        report["mcp_sdk_version"] = package_version("mcp")
    except PackageNotFoundError:
        report["mcp_sdk_version"] = None
        report["errors"].append("mcp SDK is not installed")

    try:
        root, mode = _resolve_data_root_with_mode()
        idx = load_index()
        canonical = sum(1 for pattern in idx.patterns.values() if pattern.category == "canonical")
        report.update(
            {
                "data_mode": mode,
                "data_root": str(root),
                "corpus_sha256": idx.manifest.get("corpus", {}).get("sha256"),
                "data_manifest_sha256": (
                    __import__("hashlib").sha256((root / "DATA_MANIFEST.json").read_bytes()).hexdigest()
                    if (root / "DATA_MANIFEST.json").is_file() else None
                ),
                "counts": {
                    "total": len(idx.patterns),
                    "canonical": canonical,
                    "hybrid": len(idx.hybrids),
                    "axes": len(idx.by_axis),
                },
            }
        )
        report["keyword_ready"] = (
            report["mcp_sdk_version"] is not None
            and len(idx.patterns) == 75
            and canonical == 67
            and len(idx.hybrids) == 8
        )
    except Exception as exc:
        report["errors"].append(f"data load failed: {type(exc).__name__}")
        root = None

    optional_versions: dict[str, str | None] = {}
    for distribution in ("numpy", "sentence-transformers"):
        try:
            optional_versions[distribution] = package_version(distribution)
        except PackageNotFoundError:
            optional_versions[distribution] = None
    report["optional_dependencies"] = optional_versions
    if root is not None:
        loaded_embeddings = S._load_embeddings(idx)
        report["embeddings"] = {
            "present": (root / "embeddings.npy").is_file() and (root / "embedding_ids.txt").is_file(),
            "bytes": (root / "embeddings.npy").stat().st_size if (root / "embeddings.npy").is_file() else 0,
            "valid": loaded_embeddings is not None,
        }
        report["semantic_ready"] = bool(
            report["keyword_ready"]
            and report["embeddings"]["present"]
            and report["embeddings"]["valid"]
            and all(optional_versions.values())
        )

    if json_output:
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    else:
        print(f"psychopathia-mcp {report['version']}")
        print(f"Python: {report['python']} ({report['platform']})")
        print(f"Data mode: {report.get('data_mode', 'unavailable')}")
        print(f"Corpus: {report.get('corpus_sha256', 'unavailable')}")
        counts = report.get("counts") or {}
        print(
            "Patterns: "
            f"{counts.get('total', 0)} ({counts.get('canonical', 0)} canonical, "
            f"{counts.get('hybrid', 0)} hybrid)"
        )
        print(f"Keyword capability: {'ready' if report['keyword_ready'] else 'unavailable'}")
        print(f"Semantic capability: {'ready' if report['semantic_ready'] else 'optional dependencies absent or unavailable'}")
        if report["errors"]:
            print("Errors: " + "; ".join(report["errors"]))
    return 0 if report["keyword_ready"] else 1


def main() -> None:
    """Entry point.

    With no arguments, runs the MCP stdio server (waits for JSON-RPC on
    stdin). Use --self-check to verify install, --version to print version.
    """
    import argparse
    import sys
    from . import __version__

    parser = argparse.ArgumentParser(
        prog="psychopathia-mcp",
        description=(
            "Psychopathia Machinalis read-only research MCP server. With no "
            "arguments, runs the stdio MCP server. Configure your MCP "
            "client (Claude Code, Cursor, etc.) to invoke this binary; "
            "do not run it directly in a terminal unless using --self-check."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"psychopathia-mcp {__version__}",
    )
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="Print install diagnostics (data location, pattern count, embedding status) and exit.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON with --self-check.",
    )
    args = parser.parse_args()

    if args.json and not args.self_check:
        parser.error("--json requires --self-check")
    if args.self_check:
        sys.exit(_self_check(json_output=args.json))

    try:
        from mcp.server.stdio import stdio_server  # type: ignore[import-not-found]
    except ImportError as e:
        raise SystemExit(
            "The `mcp` package is not installed.\n"
            "Install with: pip install mcp\n"
            f"Original error: {e}"
        ) from e

    app = _create_mcp_server()

    import os

    if os.environ.get("MCP_TRANSPORT", "stdio").lower() == "http":
        # Hosted Streamable HTTP transport (stdio remains the default above).
        from ._http import run_http

        run_http(app)
        return

    async def _run() -> None:
        async with stdio_server() as streams:
            await app.run(streams[0], streams[1], app.create_initialization_options())

    asyncio.run(_run())


if __name__ == "__main__":
    main()
