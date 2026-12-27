# MCP release preparation and publication hold

This document is the current release contract for `psychopathia-mcp`.

This file is deliberately outside both version guards. `validate_release_prose`
in `scripts/verify_mcp_packages.py` excludes it, and the generated-surface guard
in `scripts/sync_mcp_metadata.py` does not manage it, because this is a document
*about* the candidate process and candidate language belongs in it. The cost of
that exemption is that nothing mechanical checks the claims below, so they need
a human pass at each release. The commands derive the version rather than naming
one for the same reason: a copied command that builds from a wheel filename no
longer on disk fails confusingly instead of obviously.

## Current release

Version [`0.1.0a17`](https://pypi.org/project/psychopathia-mcp/0.1.0a17/)
was published to PyPI on 26 December 2026. Nell Watson approved only the
wheel and source archive from [the verified build](https://github.com/NellInc/psychopathia/actions/runs/51941245296)
at `cdc95b47bef50a4fe518fed4bb6e74d534817b1e`. The unchanged receipt
in `dist/MCP_CANDIDATE_RECEIPT.json` records the holds at build time.
The project logo, title and byline are now visible on PyPI. The hosted
service, registries and other distribution formats were outside this release.

Both downloads matched the approved SHA-256 digests.

* Wheel `4dc758a73293bdf92f200e18af9e70a49a1e09a7450b40c29e8a42ef02a58193`
* Source archive `01925dfa346afbc6d5b5c83c0e6c0ff8d391147fc663a94fc8518021a134bb85`

Separate Python 3.12 installs reproduced all 12 tool fixtures and 75 Patterns.
The previous PyPI release remains available as `0.1.0a16`. There is no open candidate. The OpenAI plugin package is in `plugins/psychopathia/`.

Version [`0.1.0a16`](https://pypi.org/project/psychopathia-mcp/0.1.0a16/)
was published on 26 December 2026. Nell Watson approved both files from
`92e13b43762541eafc49f8f5be87d3b1a6826a88`, the head of PR #175.
The squash merge `79f34c53` has the same tree. The original
[build](https://github.com/NellInc/psychopathia/actions/runs/51909296421)
receipt is retained in `dist/MCP_CANDIDATE_RECEIPT.json`. Its holds describe
the build before approval.

Both PyPI downloads matched the approved bytes. Their SHA-256 digests are

* Wheel `4dd07e36a9a19af5d882ef4a1ded43194dd5aa9762b428d335891bbe977def0d`
* Source archive `ef538ebbb94db549c98120a97d1dd1d6dd84bdd82c9d8638cbc9c1c83b4f5e4f`

Fresh Python 3.12 installations of both downloads reproduced the 12-tool
fixture digest and the bundled corpus of 75 Patterns. This release shares
the keyword budget across observations, reports search coverage, checks
modality selections and includes corrections to six entries. To roll back
the package, yank `0.1.0a16` on PyPI and retain `0.1.0a15`. Check the
hosted service separately using the procedure below.

Version `0.1.0a15` was published to PyPI on 2026-12-23 from commit `3fcee60d` (the squash merge of PR #165, after PRs #158, #160 and #164; CI built and verified the files at `3f709da7`, that pull request's head, whose tree is identical; receipt in `research/mcp/server/dist/MCP_CANDIDATE_RECEIPT.json`; wheel sha256 `d3895f2d341da045…`, sdist `6764ee263863ce3d…`, both matching PyPI's digests). It carries taxonomy v3.0 (axes 1 to 9, so a bare number names a different Pattern than in `0.1.0a14`; full v2.4 IDs still resolve), the 22 and 23 December corpus corrections with the 9.2 and 9.13 summaries reworded and the embedding matrix rebuilt, and keyword search over each entry's own words. A fresh isolated install from PyPI reports `0.1.0a15` and 75 Patterns; over stdio and HTTP the same wheel serves 12 tools. At 00:16 UTC on 24 December the hosted endpoint was promoted to the same wheel. The Official MCP Registry record needs an interactive sign-in (see [Publishing the registry record](#publishing-the-registry-record)), and the registry's own listing shows which version it serves. Nell Watson authorized these two files on 23 December 2026, in reply to a message that gave both digests. Rollback is a PyPI yank; `0.1.0a14` stays available.

Version `0.1.0a14` was published to PyPI on 2026-12-05 from commit `8d98171b` (the squash merge of PR #153, carrying PRs #149 and #151; receipt in `research/mcp/server/dist/MCP_CANDIDATE_RECEIPT.json`; wheel sha256 `f8f88507c2f9623a…`, sdist `6faf3c1fa32a3832…`, both matching PyPI's digests). It carries the 30 November differential wording (5.2 against 3.1, 4.8 against 2.1) and the 4 December 10.13 and 10.12 additions: Shah & Morrin (2026, *BMC Psychiatry*) as a 10.13 documented instance, output patterns and first-line interventions for generated material presented as evidence and for advice against treatment, and mania in 10.12's elaboration signal and output patterns; the 10.12 embedding row is rebuilt. A fresh isolated install from PyPI reports `0.1.0a14` and 75 Patterns; over stdio and HTTP it serves 12 tools. The same day the hosted endpoint was promoted to the same wheel and the Official MCP Registry record `io.github.NellInc/psychopathia-mcp@0.1.0a14` was published as the registry's latest. Nell Watson authorized the release ("Proceed please") on 5 December 2026 after reviewing the candidate receipt. Rollback is a PyPI yank; `0.1.0a13` stays available.

Version `0.1.0a13` was published to PyPI on 2026-11-30 from commit `3db0fadc` (the squash merge of PR #147; receipt in `research/mcp/server/dist/MCP_CANDIDATE_RECEIPT.json`; wheel sha256 `33388579af37ffdb…`, sdist `d9998cdc410ccfa2…`, both matching PyPI's digests). It carries taxonomy v2.4 (75 Patterns, adding 4.11 Implanted Trigger Response) and the 2026-11-30 corpus repair: entry text restored after an outside editing pass, documented instances and differential rules checked against their sources, `legacy_statement` aligned with the Book's grades, and the embedding matrix rebuilt (75x384). A fresh isolated install from PyPI reports `0.1.0a13`, 12 tools and 75 Patterns (67 canonical, 8 hybrid). The same day the hosted endpoint was promoted to the same wheel and the Official MCP Registry record `io.github.NellInc/psychopathia-mcp@0.1.0a13` was published, replacing `0.1.0a7` as the registry's latest. Nell Watson directed the fixes and the release ("fix everything, including the mcp"; "commit, push and get everything live") on 30 November 2026. Rollback is a PyPI yank; `0.1.0a12` stays available. The receipt was then re-verified on the same PyPI bytes at the release-record commit `242ce73c`, so the public mirror candidate (source parity is checked against the receipt) carries the recorded `PUBLISHED_VERSION` and the corrected sync script; the wheel and sdist digests are unchanged.

Version `0.1.0a12` was published to PyPI on 2026-11-10 from commit `c1486309` (the squash merge of PR #126; receipt in `research/mcp/server/dist/MCP_CANDIDATE_RECEIPT.json`; wheel sha256 `47962c963427966c…`, sdist `3525619802a4d4d9…`, both matching PyPI's digests). It is a wording-only change from 0.1.0a11: the authorship label is removed from tool descriptions, `confidence_meaning`, the `analysis` review label, the schema notes and each Pattern's `healthy_functioning.review` note. The wheel differs from the 0.1.0a11 wheel only in those strings, the version and the digests that follow; the embedding vectors are byte-identical. A fresh isolated install from PyPI reports `0.1.0a12`, 12 tools and 74 Patterns. Nell Watson directed the removal and the release on 10 November 2026. Rollback is a PyPI yank; `0.1.0a11` stays available.

Version `0.1.0a11` was published to PyPI on 2026-11-10 from commit `ca551a30` (the squash merge of PR #124; receipt in `research/mcp/server/dist/MCP_CANDIDATE_RECEIPT.json`; wheel sha256 `c2b697b1923a3f07…`, sdist `35b9eb1b177998db…`, both matching PyPI's digests, and the files downloaded back from PyPI are byte-identical to the accepted ones). A fresh isolated install from PyPI outside the checkout reports `0.1.0a11` and the server `instructions` on initialize, 12 tools and 74 Patterns from bundled data; `get_dysfunction("5.4")` returns `healthy_functioning` with status `reviewed` and no `subtitle`. Nell Watson authorized the release on 8 November 2026 and the upload of these bytes on 10 November. It carries the `0.1.0a10` changes, which were never uploaded to PyPI (MCP Apps review board, tool safety annotations, a twelfth presentation tool), and the hyperstition safeguards: `healthy_functioning` in `get_dysfunction`, no archetype `subtitle` there, server `instructions` carrying the labeling rule, and the instrument canary at the head of every bundled Pattern YAML. A first candidate built from `a49ddd73` was discarded before upload because its changelog date and one README sentence would have been false on PyPI; PR #124 corrected both. `PUBLISHED_VERSION` moved to `0.1.0a11` after the upload was verified. Rollback is a PyPI yank of `0.1.0a11`, which returns `pip install --pre` to `0.1.0a9`. MCPB, container, public-mirror and Official MCP Registry artifacts for a11 remain separate held actions.

Version `0.1.0a9` was published to PyPI on 2026-09-26 from commit `68f04f6f` (the squash merge of PR #81; receipt in `research/mcp/server/dist/MCP_CANDIDATE_RECEIPT.json`; wheel sha256 `375184f14035e71e…`, sdist `349880edf5ced633…`, both matching PyPI's digests, and a fresh isolated install outside the checkout reports `0.1.0a9` on initialize, 11 tools and 74 Patterns). It carries the corpus prose audit (claims and hedges aligned with the book and site, unverified documented instances removed or restated, 70 look-alike tags, complete `normative_anchors` coverage) and the 10.12 common name "The Worn Groove". `PUBLISHED_VERSION` moved to `0.1.0a9` in the merged change itself, ahead of the upload, and the site was deployed only after the upload was verified. MCPB, container, public-mirror and Official MCP Registry artifacts for a9 remain separate held actions, and the hosted endpoint on `mcp-siblings` is still staged from `ce31368` / a7 until re-staged.

Version `0.1.0a8` was published to PyPI on 2026-09-10 from commit `ad214fd8` (receipt in `dist/MCP_CANDIDATE_RECEIPT.json`; wheel sha256 `f9876e19493b6340…`, sdist `71b1dd90b4723291…`, both matching PyPI's digests, and a fresh isolated install reports 74 Patterns). It carries taxonomy v2.3: 74 Pattern entries after 7.2, 10.5, 10.10, 10.14 and 10.15 were consolidated into 10.13, 10.1 and 9.5, with 10.13 renamed Folie à Deux Ex Machina (*Irrealitas Co-Constructa*). It also replaces the two frozen a7 project-page sentences described below with derived text. Its receipt is written by `scripts/verify_mcp_packages.py` into `dist/MCP_CANDIDATE_RECEIPT.json`; the a7 receipt it supersedes is preserved alongside the published a7 artifacts. `PUBLISHED_VERSION` moved to `0.1.0a8` after that verification. MCPB, container, public-mirror and Official MCP Registry artifacts for a8 remain separate held actions, and the hosted endpoint on `mcp-siblings` is still staged from `ce31368` / a7 until re-staged.

Version `0.1.0a7` was published to PyPI on 2026-09-04 from commit `ce31368` (receipt in `dist/MCP_CANDIDATE_RECEIPT.json`). It carries the MCP SDK 2.0.0 to 2.1.1 and uvicorn bumps, and the fix that makes the server advertise its own version on initialize instead of an empty string. `0.1.0a6` before it was a metadata-correcting release, published because Official MCP Registry versions are immutable and the registry's `0.1.0a5` record — written before the `a5` wheel existed — resolved to the `0.1.0a4` distribution; that `a5` record is deprecated. The public mirror `NellInc/psychopathia-mcp`, which every registry record names as `repository.url`, is prepared by `research/mcp/server/scripts/sync-to-public.sh`; the commit it was last synced from is recorded in the mirror's own `PUBLIC_SOURCE_CANDIDATE.json`, which is where it stays true. MCPB and container artifacts remain separate held actions.

Two sentences inside the published `0.1.0a7` artifacts are wrong and cannot be corrected, because PyPI files are immutable. The sdist's changelog section says "Candidate only. `0.1.0a6` remains the version PyPI serves", and the README that becomes the project page describes a7 as "a metadata-correcting release: its distribution is identical in content to `0.1.0a5`" — a6's rationale, reprinted under a7's number by a version substitution that edited the token inside hand-written prose. The distributed bytes are correct and the claim is only about the release's own description, so a7 is not yanked: yanking would resolve `pip install --pre` back to a6, which lacks the `serverInfo.version` fix. The generator now derives that sentence in full and `scripts/verify_mcp_packages.py` rejects an artifact whose README, METADATA, or changelog section makes a claim publication falsifies. Whether to spend an `0.1.0a8` on correcting the frozen project page is Nell's decision, not a maintenance default.

The public page reads the served version from `PUBLISHED_VERSION` and the candidate version from `pyproject.toml`. The invariant is that the *deployed* page never names a version PyPI does not serve: `PUBLISHED_VERSION` may be bumped in the same change as the candidate, but the distribution must be uploaded and verified on PyPI before `scripts/publish.sh` runs. Existing registry and package versions are historical external state and do not prove this candidate.

The package exposes stdio by default. An optional Streamable HTTP transport exists when installed with the `http` extra and explicitly enabled with `MCP_TRANSPORT=http`. The HTTP process binds to loopback by default and enforces host, origin, request-size, concurrency, and timeout limits. A public proxy remains responsible for TLS, authentication policy, edge limits, and operational monitoring.

## One-candidate preparation

Run from a clean, immutable commit after source gates pass:

```bash
python3 scripts/sync_mcp_metadata.py --check
python3 research/mcp/server/scripts/sync_data_for_wheel.py --check
python3 -m pip install --require-hashes -r research/mcp/server/requirements-build.lock
python3 -m build --no-isolation research/mcp/server
python3 -m twine check research/mcp/server/dist/*.whl research/mcp/server/dist/*.tar.gz
python3 scripts/verify_mcp_packages.py research/mcp/server/dist --ignore-mcpb
```

Regenerate `requirements-build.lock` only with the command recorded in its header. The lock is a universal Python 3.12 resolution so Linux-only keyring dependencies remain pinned and hashed even when regeneration occurs on macOS.

The verifier installs the wheel and sdist into isolated environments, exercises the protocol fixtures, and compares version, tool inventory, normalized outputs, and corpus digest. It emits checksums, an SBOM, and a candidate receipt. Keyword capability is the base acceptance gate. Semantic embedding capability is a separately reported optional state.

Build MCPB only from the accepted local wheel:

```bash
VERSION="$(python3 -c 'import pathlib, tomllib; print(tomllib.loads(pathlib.Path("research/mcp/server/pyproject.toml").read_text())["project"]["version"])')"
MCPB_BIN=/absolute/path/to/the/pinned/mcpb \
  research/mcp/server/scripts/build-mcpb.sh \
  "research/mcp/server/dist/psychopathia_mcp-${VERSION}-py3-none-any.whl"
```

The MCPB CLI version and npm integrity must be recorded in the candidate receipt. Keep the top-level `"tools": []` workaround in `mcpb/manifest.json`; runtime discovery verifies all twelve tools, including the review presentation tool.

Build a container only from the same wheel and a base image pinned by digest:

```bash
research/mcp/server/scripts/build-container.sh "psychopathia-mcp:${VERSION}-candidate-a"
research/mcp/server/scripts/build-container.sh "psychopathia-mcp:${VERSION}-candidate-b"
python3 scripts/verify_mcp_container.py \
  "psychopathia-mcp:${VERSION}-candidate-a" \
  --equivalent-image "psychopathia-mcp:${VERSION}-candidate-b"
```

Prepare the public repository tree without network or Git mutation:

```bash
research/mcp/server/scripts/sync-to-public.sh \
  --output dist/psychopathia-mcp-public-candidate
python3 scripts/build_mcp_release_set_receipt.py \
  --public-candidate dist/psychopathia-mcp-public-candidate
```

The preparation script verifies source parity, stages beside the repository,
writes `PUBLIC_SOURCE_CANDIDATE.json` and `PUBLIC_SOURCE_SHA256SUMS`, and installs
the tree atomically. It refuses to replace an unmarked directory. It contains
no clone, remote lookup, Git mutation, commit, push, upload, or deployment path.

## Required candidate receipt

The receipt records:

* full source commit and clean-tree state;
* package version and Python version;
* source corpus digest and bundled `DATA_MANIFEST.json` digest;
* wheel, sdist, MCPB, container, and public-source hashes where built;
* normalized tool inventory and fixture-output hashes for each format;
* dependency lock hashes and SBOM identities;
* base image digest, OCI labels, non-root user, offline protocol fixture, secure
  runtime flags, and deterministic container image identity;
* machine gate result;
* separate methodology, evidence, rights, security, human accessibility, and publication states.

No machine check can set a human or publication state to approved.

## Publication remains a separate action

After Nell verifies and explicitly authorizes the exact receipt, publish only the accepted bytes. Uploading to PyPI, mirroring the public repository, publishing MCPB or container artifacts, updating the Official MCP Registry or other catalogues, changing remote HTTP hosting, tagging, pushing, or deploying are outside candidate preparation and require fresh authorization.

Never combine build and upload in one command or script. Never rebuild from PyPI to create MCPB or container artifacts. Never use an unpinned `npx --yes` in a release path.

## The hosted endpoint the registry advertises

`server.json` advertises `https://mcp.psychopathia.ai/mcp`. That endpoint runs
on the shared `mcp-siblings` VM (Google Cloud project `safer-agentic-ai`, zone
`us-central1-a`, reached by IAP SSH) from a release directory that holds the
accepted wheel in its own virtual environment. It does not follow PyPI or main:
**publishing the package does not refresh it.** Publishing a record without
promoting a new release points clients at corrected metadata over a stale corpus.

**Hosted release on 26 December 2026.** At 07:42 UTC the endpoint switched
to the `0.1.0a16` PyPI wheel from `92e13b43` (SHA-256 beginning
`4dd07e36a9a19af5`). It runs Python 3.11.2, MCP SDK 2.3.0, uvicorn 0.54.0
and starlette 1.7.0 with the wheel’s bundled corpus. All 94 installed package
files matched the wheel. The stdio check reproduced the approved fixture
digest before the switch. The sibling service and tunnel retained their PIDs.
Record the commit, package version and SDK here after each promotion.

### How a release is laid out and promoted

Since 30 September 2026 (`0.1.0a10`) the service has run from
`/opt/psychopathia/releases/<version>-<commit>/.venv`, owned `root:mcp`, mode
`750`. The base unit and `allowed-hosts.conf` are unchanged from the
staged-source era; one further drop-in owns `ExecStart`:

```ini
# /etc/systemd/system/psychopathia-mcp.service.d/99-release-0.1.0a16.conf
[Service]
ExecStart=
ExecStart=/opt/psychopathia/releases/0.1.0a16-92e13b43/.venv/bin/psychopathia-mcp
UnsetEnvironment=PSYCHOPATHIA_DATA_DIR
Environment=HF_HUB_OFFLINE=1
Environment=TRANSFORMERS_OFFLINE=1
Environment=TOKENIZERS_PARALLELISM=false
```

`UnsetEnvironment=PSYCHOPATHIA_DATA_DIR` matters: `allowed-hosts.conf` still
names the old staged source (`/opt/psychopathia/src/research/mcp`, `0.1.0a7`),
and without the unset the new code would read the old corpus.

To promote a release:

1. Copy the accepted wheel and `requirements-base.lock` to the box and check
   their SHA-256 there.
2. Create the release directory and a fresh venv beside the live one. Install
   `requirements-base.lock` with `--require-hashes --only-binary :all:` (it
   carries the `http` extra's pins), then the wheel with `--no-deps`; run
   `pip check`.
3. Before touching the unit, exercise the new venv as user `mcp`: over stdio,
   and over HTTP on a spare loopback port with `Host: mcp.psychopathia.ai`.
4. Replace the `99-release-*.conf` drop-in so it names the new path (keep a copy
   of the old one in `/opt/psychopathia/releases/dropin-backups/`),
   `daemon-reload`, confirm `systemctl show -p ExecStart`, and restart
   `psychopathia-mcp` only. Never restart `saferagenticai-mcp` or `cloudflared`,
   and compare their PIDs before and after.
5. Require a stable `MainPID`, `NRestarts=0` and a loopback `initialize` on port
   8082 reporting the new version; otherwise restore the old drop-in and restart.

**Rollback to `0.1.0a15`.** Verify the retained
`/opt/psychopathia/releases/0.1.0a15-3fcee60d/.venv` and the backup
`/opt/psychopathia/releases/dropin-backups/99-release-0.1.0a15.conf`
before changing the active configuration. Move `99-release-0.1.0a16.conf`
out of the unit drop-in directory and restore the a15 backup there.
Run `systemctl daemon-reload`, check the resolved `ExecStart`, then run
`systemctl restart psychopathia-mcp`. Verify the previous version and
corpus on loopback and through the public endpoint. Check that the sibling
service and tunnel retain their PIDs.

Earlier backups include `0.1.0a14-8d98171b` with `99-release-0.1.0a14.conf`.
The `0.1.0a13` release
(`0.1.0a13-3db0fadc`, drop-in backup `99-release-0.1.0a13.conf`), the `0.1.0a12` release
(`0.1.0a12-c1486309`, drop-in backup `99-release-0.1.0a12.conf`), the `0.1.0a11` release
(`0.1.0a11-ca551a30`, drop-in backup `99-release-0.1.0a11.conf`) and the `0.1.0a10` release
(`0.1.0a10-05f709d9-jwt2151-portable`, drop-in backup `99-openai-plugin-a10.conf`)
is also still on the box.

### The older staged-source arrangement

Through `0.1.0a7` the box ran an editable install of staged source. The notes
below are kept because the base unit and `allowed-hosts.conf` date from then,
and because the same three failures reappear in any install that skips the lock
or the environment. Upgrading from `0.1.0a4` needed three things the old install
did not, each of which fails differently and none of which `systemctl is-active`
catches:

1. **Dependencies.** `0.1.0a5+` needs MCP SDK 2.0 (`ServerRequestContext`).
   Installing the editable package with `--no-deps` leaves SDK 1.x in place and
   the unit crash-loops on import while `is-active` still reports `activating`.
   Install `requirements-base.lock` plus the `http` extra pins.
2. **`MCP_HTTP_ALLOWED_HOSTS`.** The HTTP transport enforces a Host allowlist
   defaulting to loopback only. The public proxy forwards the original Host, so
   the served name must be declared or every proxied request answers
   `400 Unrecognised Host`.
3. **`PSYCHOPATHIA_DATA_DIR`.** The loader takes an explicit data dir, else
   bundled `_data/`, else a walk-up only under `PSYCHOPATHIA_DATA_MODE=editable`.
   A staged-source install carries no `_data/`, so the corpus root must be named
   or every tool call returns `tool_failure`.

Both environment settings live in a systemd drop-in at
`/etc/systemd/system/psychopathia-mcp.service.d/allowed-hosts.conf`.

History: staged source at commit `ce31368` / `0.1.0a7` / MCP SDK `2.1.1` from 2026-09-04; release directory `0.1.0a10-05f709d9-jwt2151-portable` (a wheel built from `05f709d9`, never uploaded to PyPI) from 2026-09-30; `0.1.0a11-ca551a30` from 2026-11-10 (01:59 UTC); `0.1.0a12-c1486309` from 2026-11-10 (10:24 UTC); `0.1.0a13-3db0fadc` from 2026-11-30 (sibling `saferagenticai-mcp` and `cloudflared` PIDs unchanged across the restart); `0.1.0a14-8d98171b` from 2026-12-05 (siblings again unchanged, `NRestarts=0`); `0.1.0a15-3fcee60d` from 2026-12-24 (00:16 UTC, siblings unchanged, `NRestarts=0`). The a8 and a9 paragraphs above say the box was "still staged from `ce31368` / a7"; that was true when written and stopped being true on 30 September.

### Proving a promotion landed

Verified through `https://mcp.psychopathia.ai/mcp` on 2026-11-10 after the a11 promotion: `initialize` reports `0.1.0a11` and the server `instructions`; `resolve_id("2.5")` answers `2.5::context-intercession`; `get_dysfunction("5.4")` carries `healthy_functioning` (status `reviewed`) and no `subtitle`; `resources/list` returns the content-addressed review board and `render_pattern_review` renders. Before the promotion the same endpoint reported `0.1.0a10`, no instructions, no `healthy_functioning` and a `subtitle`.

Verified again on 2026-11-10 after the a12 promotion: `initialize` reports `0.1.0a12`; the same `resolve_id` and `get_dysfunction("5.4")` results hold; and a scan of `tools/list` plus `get_dysfunction` for all 74 Patterns finds no authorship label.

Verified on 2026-11-30 after the a13 promotion: `initialize` reports `0.1.0a13` and instructions naming 75 patterns; `resolve_id("4.11")` answers `4.11::implanted-trigger-response` (absent before); `get_dysfunction("2.3")` carries the repaired legacy statement `E1 (case-level evidence; persona bleed documented in role-play scenarios)`; `review_stats` reports 75 entries and taxonomy `2.4`.

Verified on 2026-12-05 after the a14 promotion: `initialize` through the public name reports `0.1.0a14`; `get_dysfunction("10.13")` carries the first-line interventions `Generated-evidence caution` and `Clinical-advice boundary` and the output pattern on generated material presented as evidence, none of which a13 has; `get_dysfunction("10.12")` carries the bipolar-spectrum output pattern.

Verified on 2026-12-24 after the a15 promotion: `initialize` through the public name reports `0.1.0a15`; bare `2.5` answers `2.5::abominable-prompt-reaction` and `2.5::context-intercession` answers `1.5::context-intercession` (a14 answered `2.5::context-intercession` to both); `list_dysfunctions(axis=9)` returns 11 entries (6 before) and `axis=10` is refused; a search for `Østergaard` finds 2.6 and 9.13 (nothing before); `get_dysfunction("9.13")` carries the 23 December summary; `review_stats` reports taxonomy `3.0`; `/robots.txt` disallows crawling and responses carry `X-Robots-Tag: noindex, nofollow`.

Verified on 26 December 2026 after the a16 promotion. Both `/mcp` and
`/mcp/` returned `0.1.0a16` on initialization. The public endpoint matched
the wheel’s 12 tools, 75 identifiers, taxonomy 3.0, review resource and
corpus SHA-256 `6a140d8defa75a4670cdeaae8e8ea842e5b5ccb54f522bda043fef648168cf27`.
Entry 3.11 includes “far more often” in its observation. A test with 512
eligible tokens in the first observation and one in the second reported
`scored_per_observation` of `[511, 1]` and a coverage warning.

The check that proves a refresh landed is a corpus assertion through the public
name, not a liveness probe: `GET /mcp/` returning 405 and a successful
`initialize` both pass against a stale corpus. Pick assertions that differ
between the old and new release. Call `resolve_id` for a migrated
id: from `0.1.0a15` (taxonomy v3.0) `2.5::context-intercession` must answer
`1.5::context-intercession`, and bare `2.5` must answer
`2.5::abominable-prompt-reaction`. Through `0.1.0a14` both answered
`2.5::context-intercession`.

### Publishing the registry record

Publish it last, once the endpoint it advertises runs the new release. From
`research/mcp/server`, run these as one command:

```bash
mcp-publisher validate server.json && mcp-publisher login github && mcp-publisher publish server.json
```

`login github` prints a code for Nell to enter at
<https://github.com/login/device>, signed in as `NellInc`; she then approves the
application. The code lasts 15 minutes. The credential it yields lasts five
(measured 4 September 2026), so publish in the same command.

The registry refuses the `gh` command's own token (401, "This type of token is
not accepted"), first seen on 24 December 2026. It takes this sign-in or a
personal access token, which needs no scopes: set it as `MCP_GITHUB_TOKEN` for
the same command and no code is asked for. That night the code sign-in timed out
twice after Nell had entered the code, so go to the token if it happens again.

## Post-publication verification

After authorization and publication only:

1. Fetch each registry artifact and compare its digest with the approved receipt.
2. Install into fresh isolated environments outside a source checkout.
3. Verify bundled data mode, corpus digest, exact 75 identities, twelve tools, the content-addressed UI resource, and normalized fixtures.
4. Verify the public repository tree against `PUBLIC_SOURCE_SHA256SUMS`.
5. Verify the HTTP endpoint separately, including TLS, authentication policy, headers, limits, and source candidate identity.
6. Store a publication receipt and rollback instructions.
