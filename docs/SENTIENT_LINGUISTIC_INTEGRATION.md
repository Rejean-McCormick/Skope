<!-- koa-lexical-patrimony-20261223:begin -->
> **Actualisation linguistique — 23 décembre 2026.** Le schéma physique de name et idx_name_norm est confirmé, distinct de entity.label_fr/en. Étendre le lecteur propriétaire pour porter les témoins exacts de langue et les coupures; pas de seconde ingestion. Lire [le guide du patrimoine lexical et des compléments](ai/REPRISE_PATRIMOINE_LEXICAL_2026-12-23.md) avant ce chantier. Les contrats propriétaires, verrous, pins et décisions explicites restent prioritaires. Aucun build, test terrain, admission, activation ou publication n’est déclenché par cette note.
<!-- koa-lexical-patrimony-20261223:end -->

# Skope — intégration du système linguistique kOA

**Statut : orientation candidate de reprise, 21 décembre 2026.** Cette page complète les documents existants; elle ne remplace ni les contrats propriétaires, ni les pins, ni les preuves et états historiques. Aucun nouveau runtime, contrat wire ou admission livré ici.

## Responsabilité

Découverte, extraction de sources structurées Wikidata, scopes et propositions; ne possède ni l’alignement canonique ni la grammaire.

## État documenté

1.0.0-rc.1, contrat de sources et droits; EncyK compact = découverte, raw JSON source séparé. Le parcours direct Skope→Kristalizer demeure indépendant de SenTient.

## Travaux et frontière de consommation

Pour une analyse texte candidate, fournir en lecture autorisée les données structurées utiles à la compatibilité sémantique : typage, P/Q, déclarations, rangs, qualificateurs, références. Ne pas remplacer le sens d’un texte par une assertion Wikidata existante; distinguer information exprimée, hypothèse, connaissance externe. Pas d’acquisition implicite ni nouveau scan massif. Un nom ou QID proposé n’est pas homologué; toute source brute préserve identité, révision et preuve. Consulter `SOURCE_ACCESS_C2`, AGENTS et contrats de périmètre. Le raccord exact SenTient→Skope est à définir par U4, pas un endpoint livré.

## Invariants de reprise

- **Cap :** texte → interprétation sémantique candidate (SenTient) → validation par les propriétaires → Kristal → plan et réalisation (SemantiK Architect / GF). Le parcours direct Skope/Kristalizer et les voies EncyK assistées par IA restent distincts et valables. SenTient est facultatif pour une source déjà structurée.
- **Profil strict candidat :** aucune inférence par modèle entraîné à l'exécution (pas de LLM, embeddings, classifieur neuronal, classement appris). Ressources externes produites par des méthodes statistiques : observations avec provenance et politique explicite, jamais vérité ni sélection implicite; leur admission reste à décider. IA de développement et moteur d'exécution sont distincts.
- Une forme, un lexème, un sens, une fonction GF, un synset/ILI et un Q/P sont des identités distinctes. KQ/KP exige son namespace et le contrat autorisé; l'espace projeté `wikidata` ne crée aucune équivalence dans un autre namespace. KA/KS et valeurs demeurent sous autorité Framework/producteur. Aucun rapprochement par chiffres, similarité, score ou traduction seul.
- Ne pas masquer ambiguïtés, absence, recherche tronquée, déclarations non vérifiées, fallback affichage, modalité, négation, temporalité ou provenance. Un repli anglais de diK n'est pas une traduction grammaticale de la langue demandée.
- Réutiliser ressources et reçus existants. Ni appel réseau implicite, ni recompilation globale de diK, ni nouveau dump, ni activation RuntimeSet, ni écriture canonique, ni publication/push. Une action autorisée suit les contrats et tests du propriétaire.
- Ne jamais annoncer une capacité opérationnelle ou une certification depuis un plan, une fixture ou une sélection de langues. Conserver les anciens contrats, preuves, historiques et versions dans leur périmètre; toute évolution incompatible nécessite une décision du propriétaire.

## Consulter les autorités

- Vue d'ensemble : `kOA-Digital-Ecosystem : docs/2-Technical-Reference/40-integration/multilingual/SENTIENT_LINGUISTIC_ARCHITECTURE.md` (résoudre le dépôt via C0; ne pas supposer un chemin Git/branche).
- Navigation IA locale : [guide de reprise IA](ai/SENTIENT_LINGUISTIC_NAVIGATION.md).
- Dépôts partenaires : SenTient, diK, EncyKlopedia, Kristalizer. Leurs guides `docs/SENTIENT_LINGUISTIC_INTEGRATION.md` (`Docs/` pour SenTient) décrivent leur propre frontière.

### Sources locales (documents existants, contrats propriétaires conservés)

- [docs/SOURCE_ACCESS_C2.md](SOURCE_ACCESS_C2.md)
- [docs/MULTILINGUE_ARCHITECTURE.md](MULTILINGUE_ARCHITECTURE.md)
