# DaAT 0.4.3 — snapshot owner interface observation (2026-11-14)

**Status: `OBSERVED_SNAPSHOT` / not an adopted wire contract.** The corresponding machine-readable checklist is `owner-observation.json`. This addition is read-only, does not change normative schemas, does not make a canonical Kristal, and does not authorize publication.

## Owner and observed local interfaces

**Owner:** discovery and external evidence proposals.

Verified snapshot markers (file presence is not functional execution):
- `VERSION`
- `AGENTS.md`
- `tests/test_mediatheque_receipt_correlation.py`
- `tests/test_portfolio_015.py`


## Trust boundary

A discovered/aggregated QID or Skope portfolio preview is not original full-source evidence. Only verified full-source extraction can substantiate a claim.

**Unresolved owner gate:** Skope owner adopts evidence-transfer mapping to DaAT, with exact source pins and verified receiving permissions.

## Next independent proof

1. Name an owner-ratified, versioned producer/consumer contract and exact revisions; the DaAT `daat.kristal-review-handoff/0.1.0-prototype` is **not** that contract.
2. Check exact source rights, reviewer authentication, provenance and semantic identity decisions where applicable.
3. Run positive and negative bilateral tests with each owner, including truncated inputs, changed bytes, duplicate IDs and denied permissions. Store exact versions and outcomes; an SHA-256 is not a digital signature.
4. Keep authoring, publication and activation separate and off by default.

The C0 `scripts/daat_owner_readiness.py` audit can collect local marker, Framework/Kit and diK parity evidence; a successful local read does **not** satisfy the above gates.
