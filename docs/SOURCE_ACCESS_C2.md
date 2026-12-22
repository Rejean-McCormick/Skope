<!-- koa-sentient-linguistic-20261221:begin -->
> **Cap linguistique — 21 décembre 2026 (cible candidate).** Découverte, extraction de sources structurées Wikidata, scopes et propositions; ne possède ni l’alignement canonique ni la grammaire. Consulter [l’intégration et l’état réel](SENTIENT_LINGUISTIC_INTEGRATION.md) et [les routes de navigation IA](ai/SENTIENT_LINGUISTIC_NAVIGATION.md) avant toute nouvelle intervention sur ce sujet.
<!-- koa-sentient-linguistic-20261221:end -->

# Source-first producer adapter

`skope.source_access` exposes read-only indexed Wikidata graph discovery and full-record access via the existing `db`, `scope_common` and `fastio` implementations, plus exact Wikipedia page/revision access adapted from EncyK V9 `References.read`. Indexed XML is verified against its page ID, title, namespace, revision and bytes. No source or index writes, no sequential dump fallback. Aggregated edges are discovery evidence only. Explicit JSONL source reuse is bounded by the caller's prior verified campaign; it is not an automatic scan fallback. Source files remain pinned by metadata during reads, and records/documents are content-hashed by the producer.
