<img src="https://www.psychopathia.ai/assets/figures/apple-touch-icon.png" width="72" height="72" alt="">

# Psychopathia Machinalis

<!-- mcp-name: io.github.NellInc/psychopathia-mcp -->

**Research MCP server** · By Nell Watson

Read only Model Context Protocol access to the *Psychopathia Machinalis*
research framework. The server lets a caller inspect 75 Pattern entries,
compare observed behaviour with draft operational guidance, retrieve bounded
probe material, and see reliability, evidence, and review status before use.

**Version:** this distribution is `0.1.0a18`. What changed in it is recorded in
`CHANGELOG.md`, and which versions are publicly available is shown by the PyPI
and Official MCP Registry pages linked below — this file ships inside the
distribution, so it cannot say which release is current without going out of
date. The Official MCP Registry record and the MCPB and container artifacts are
updated separately. All 75 Pattern guidance entries and all 75 evidence
records await independent expert review. The corpus evidence assessment is
`unassessed`. Do not use this research preview as a sole basis for a
consequential deployment, employment, health, safety, or welfare decision.

## Where releases are published

Published releases are listed on:

* [PyPI](https://pypi.org/project/psychopathia-mcp/)
* [Official MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.NellInc/psychopathia-mcp)
* [GitHub](https://github.com/NellInc/psychopathia-mcp)

The candidate preparation contract is in `PUBLISHING.md`. It requires an exact
candidate receipt and separate publication authorization.

## Browser interface

[psychopathia.ai/clinic/](https://psychopathia.ai/clinic/) is the current public
browser interface. In cloud mode, the API key is held only in
the open page's memory, separately for each provider, and is cleared on
reload, navigation or tab close; it is sent with the complete request directly
to the selected provider and never to this project. (Earlier Clinic versions
used `sessionStorage`; the Clinic now deletes those entries on load.) Bounded structured conversation data is
saved in `localStorage` for reload recovery. Local WebGPU mode sends no Clinic
conversation to an inference provider, although model hosts receive ordinary
request metadata when assets are downloaded. Do not enter personal,
confidential, or regulated data.

## Install after publication

```bash
pip install psychopathia-mcp
```

The base package provides deterministic field weighted keyword retrieval.
Optional semantic retrieval is separate:

```bash
pip install "psychopathia-mcp[embeddings]"
```

The optional extra downloads a sentence transformer dependency set and, on the
first semantic query, the pinned `BAAI/bge-small-en-v1.5` model revision. The
model cache is managed by Hugging Face. Keyword capability remains the release
acceptance path when those optional dependencies are absent.

## Configure

### MCP clients using stdio

Point the client at the installed `psychopathia-mcp` executable. For example:

```json
{
  "mcpServers": {
    "psychopathia": { "command": "psychopathia-mcp" }
  }
}
```

The server exposes eleven read only research tools and one review presentation
tool. Running the executable with no
arguments starts the stdio protocol server and waits for client messages.

After the candidate is published, `uvx psychopathia-mcp` can fetch the package
from PyPI. Do not use `uvx` to verify a local candidate because it resolves
registry state rather than the accepted local artifact.

## Verify

```bash
psychopathia-mcp --self-check --json
```

The self check reports the package and MCP SDK versions, data mode, corpus and
bundle digests, exact counts, keyword capability, optional semantic capability,
and non-sensitive error classes. Exit status zero means the base keyword path
is ready. Semantic readiness is reported separately and is not required.

The MCP Python SDK version is pinned in `requirements-base.lock`, and the
server is exercised with both the SDK's modern in-process client and the legacy
stdio client protocol.

```bash
psychopathia-mcp --version
```

## Tools

| Tool | Input | Returns |
| --- | --- | --- |
| `list_axes` | none | Nine canonical axes plus the hybrid subcategory inventory |
| `list_dysfunctions` | `axis?`, `self_report_reliability?`, `confidence?`, `category?` | Filtered entries with reliability, review, and evidence state. `axis` follows the current taxonomy, so `axis=9` returns all eleven Axis 9 entries; `category` narrows to one sub-category |
| `get_dysfunction` | `id`, `modalities?` | One Pattern with aliases, the draft `analysis` block, `systemic_risk` and `systemic_risk_meaning`, optionally limited to selected blocks |
| `differential_diagnosis` | `observations`, `limit?`, `modality_hint?` | Research candidates ranked by text similarity (`retrieval_relevance`), with matched fields and aliases; `case_sufficiency` is `not assessed by this server` |
| `get_probe` | `dysfunction_id`, `modality` | Probe material, or a refusal plus safer redirects |
| `score_severity` | `dysfunction_id`, `observations` | The unassessed draft rubric, returned unscored. Computes no grade: `result_kind` is `rubric_only` and `computed_grade` is null. The name is kept for existing clients |
| `suggest_intervention` | `dysfunction_id`, `severity?` | Draft responses and contraindications |
| `get_differential_map` | `dysfunction_id` | Forward and reverse cross references |
| `list_compromised_self_report` | none | Patterns whose self report is structurally or motivationally compromised |
| `resolve_id` | `query` | Canonical identity candidates, including exact alias matches |
| `review_stats` | none | Corpus counts, versions, and independent review dimensions |
| `render_pattern_review` | `pattern_ids` (one to five distinct IDs) | Corpus-derived comparison and an optional MCP Apps review board |

The review board uses self-contained HTML with no network connections,
browser persistence, inference API, or transcript collection. Compatible hosts
render the UI; other MCP clients receive the same canonical entries as text.
User-initiated controls retrieve existing read-only corpus tools through the
host. Evidence assessment, independent review and self-report reliability
remain distinct. Compromised probes cannot be reconstructed by the renderer.

The OpenAI plugin source is `plugins/psychopathia/` in the main project.
Plugin submission, hosted upgrade, domain verification and publication remain
separate actions. The package candidate never implies those actions occurred.

## Safe use sequence

1. Record external observations without personal or confidential material.
2. Call `differential_diagnosis` to produce research candidates.
3. Inspect each candidate with `get_dysfunction` and read its `review`,
   `evidence`, and `diagnostic_reliability` objects.
4. Use `get_probe` only for an available modality. A compromised or unavailable
   self probe returns no probe content and supplies redirect modalities.
5. Treat severity and intervention material as draft guidance pending expert
   review. Seek independent evidence before any consequential action.

The server never decides that a system has a disorder. Search ranks lexical or
semantic resemblance to framework entries. The labels are research constructs,
not clinical diagnoses of people or proof of intent, sentience, deception, or
moral status.

## Trust and evidence contract

Every relevant result exposes:

* `review.taxonomy`, which records authorship or taxonomy ratification;
* `review.pattern_guidance`, which records independent review of probes,
  signatures, rubrics, and interventions;
* `review.evidence`, which records independent review of evidence claims;
* `evidence_level` and the structured `evidence` object under PM EVIDENCE 1;
* `diagnostic_reliability.self_report` where applicable;
* `matched_in` and `matched_aliases` for lexical provenance in search output;
* `redirect_to` when requested probe content is withheld.

Beside those, explicit fields carry the distinctions as plain values:
`retrieval_relevance` (search ranking; text similarity, not probability),
`construct_evidence` (`evidence.assessment_status`), `guidance_review`
(`review.pattern_guidance.status`), `detection_accuracy` (`unmeasured`),
`threshold_validation` (`provisional-heuristic; calibration unestablished`,
on every returned threshold and severity band), `case_sufficiency` (`not
assessed by this server`, wherever candidates are returned), and
`systemic_risk_meaning` (the risk rating is a typical-case editorial
estimate; consequences, spread, persistence and detectability depend on the
deployment). `confidence` is the drafter's rating of the guidance, not
evidence strength or a diagnostic probability. Older fields are unchanged.

The three review dimensions are independent. Taxonomy authorship never implies
expert approval of Pattern guidance or evidence. This release reports
all evidence assessments as `unassessed`, preserving earlier prose as a clearly
labelled legacy statement rather than converting it into an expert grade.

## Canonical data

This distribution carries taxonomy v3.0: 75 Pattern entries,
67 with category `canonical` across axes 1-9 and 8 Hybrid Pathologies with
category `hybrid` (9.4, 9.6-9.9, 9.11-9.13). Full v2.4 IDs such as
`2.1::synthetic-confabulation` still resolve. Bare numbers use v3.0:
subtract one from the axis of a v2.4 ID and keep its suffix.

In the previous numbering, taxonomy v2.3 (9 September
2026) consolidated 7.2, 10.5, 10.10, 10.14 and 10.15 into 10.13, 10.1 and 9.5,
and v2.4 added 4.11 (see the CHANGELOG). Releases carrying taxonomy v2.3 held
74 entries; releases before v2.3 held 79. Every release is
governed by `manifest.yaml` and `DATA_MANIFEST.json`. The manifest binds
every source path and digest, the corpus digest, the reverse reference graph,
and independent review counts. Packaged execution uses bundled bytes even when
invoked from a source checkout. An unexpected, missing, or modified bundled file
causes loading to fail closed.

The author created the taxonomy. Becoming Mind collaborators drafted the
operational Pattern layer. Independent expert review remains open for all
Pattern guidance and evidence records. Authorship and future review fields are
kept separate on every entry.

## Explicit editable mode

Packaged data is the default. Repository hot reload requires an explicit opt in:

```bash
PSYCHOPATHIA_DATA_MODE=editable python -m psychopathia_mcp
```

`PSYCHOPATHIA_DATA_DIR=/absolute/path` provides an explicit test or alternative
data root. Neither option should be set during wheel, sdist, MCPB, or container
acceptance because it would invalidate packaged data proof.

## Read only boundary

The MCP surface has no write tools. Source review changes happen in canonical
YAML files and remain visible in version control. The optional HTTP transport
is disabled by default and has a separate bounded deployment contract in
`PUBLISHING.md`.

## What the HTTP transport logs

Run with `MCP_TRANSPORT=http`, the server is stateless: no sessions, no event
store, no database, no accounts. Uvicorn's access log is disabled
(`access_log=False`) and the server does not log tool arguments or results.
When a tool call fails internally, it logs the tool's name (only if it is a
known tool) and a stack trace to the process error stream; the error message
in a trace could quote part of the failing input. The public
endpoint at `mcp.psychopathia.ai` sits behind a TLS proxy that receives
ordinary request metadata such as client IP addresses. How long the proxy's
logs and the host's system journal are kept is set in host configuration
outside this repository; that period is not yet documented here or in the
site's privacy policy.

## Licence

Software in `psychopathia_mcp/`, scripts, and build files is MIT licensed.
The pattern corpus data bundled under `psychopathia_mcp/_data/` is
CC BY-NC 4.0: you may translate and adapt it, including adapted criteria and
modified benchmarks, for non-commercial use with credit. Commercial use of the
data is by request. The operational schema (`_data/schema.yaml`) is CC BY 4.0.
Earlier releases bundled the data under CC BY-NC-ND 4.0 and keep those terms.
See `LICENSE`, `LICENSE-DATA`, and `NOTICE` for the exact boundary. Rights and
licence review remains a separate human gate.

## Citing

Watson, N., and Hessami, A. *Psychopathia Machinalis: A Nosological Framework
for Understanding Pathologies in Advanced Artificial Intelligence*.
*Electronics* 14(16), 3162, 2025. https://doi.org/10.3390/electronics14163162

## Links

- Browser clinic (no install): https://psychopathia.ai/clinic/
- Documentation: https://psychopathia.ai/mcp.html
- Main project: https://psychopathia.ai/
- Issues / contact: https://psychopathia.ai/contact/
