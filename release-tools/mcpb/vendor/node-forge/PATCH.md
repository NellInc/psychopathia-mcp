# node-forge security fork

Source: npm node-forge 1.4.0 package, copied from the pinned MCPB lock.
Upstream tarball: https://registry.npmjs.org/node-forge/-/node-forge-1.4.0.tgz
Integrity: `sha512-LarFH0+6VfriEhqMMcLX2F7SwSXeWwnEAJEsYm5QKWchiVYVvJyV9v7UDvUv+w5HO23ZpQTXDv/GxdDdMyOuoQ==`.
License: BSD-3-Clause or GPL-2.0, see LICENSE.
Patch: enforce the exact child count of the nested DigestAlgorithm sequence
in RSA PKCS#1 v1.5 DigestInfo validation. This follows the proposed upstream
fix at https://github.com/digitalbazaar/forge/pull/1152 (commit `ceba344`) for
GHSA-86w9-cpqp-85rv. The local version is 1.4.1-pm.1, not an upstream release.

Only the Node.js `lib` entrypoint is vendored because this dependency is used
solely by the Node-based MCPB release tool. Upstream browser bundles,
development tooling, and the unused `index.all`, `form`, `http`, `socket`,
`tlssocket`, and `xhr` browser extension modules are intentionally omitted.
The optional `prime.worker.js` source is retained because `prime.js` references
it. No module reachable from the Node entrypoint was removed.

The local PEM decoder uses a forward boundary scanner, backward whitespace
trimming, and linear header parsing instead of the upstream backtracking
regular expressions flagged by CodeQL. Boundary delimiters are recognized
explicitly; malformed nested BEGIN candidates cannot repeatedly rescan a
suffix. Canonical PEM labels, inline bodies, CRLF/LF, multiple blocks, folded
headers, and the certificate-request alias remain supported. Labels containing
the boundary delimiter itself are rejected as ambiguous.

The root Node test suite exercises malformed RSA signatures, valid signatures,
PEM backtracking inputs, and ordinary/encrypted key and certificate imports.
Refresh only after reviewing an upstream fix and rerunning both tests and
the dependency audit.

Audit matching does not establish this fork's safety. Track future upstream
advisories against the original 1.4.0 source as well as the local patch.
Replace the fork once a reviewed upstream release contains this fix.
