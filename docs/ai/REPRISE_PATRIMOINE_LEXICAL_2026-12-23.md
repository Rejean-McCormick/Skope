# Skope — accès aux index existants (23 décembre 2026)

**Navigation obligatoire.** Depuis C0 (kOA-Digital-Ecosystem/docs/inventory/repositories.json), résoudre le checkout diK et lire docs/ai/RESSOURCES_LEXICALES_LOCALISATION_ET_USAGE.md, son registre JSON daté et docs/PROPOSITION_COMPLEMENT_INDEX_INVERSE_V6.md. Leur emplacement local, leurs API et leurs limites ne sont pas une invitation à ouvrir une nouvelle base. Les guides propres à ce dépôt et les contrats/pins propriétaires gardent leur priorité. Toute consultation reste bornée, en lecture seule; séparer observations, alternatives, décisions et droits. L'état du 23/12 est distinct des rapports historiques.

## Schéma confirmé par inventaire

D:\EncyKlopedia\30_working\wikidata\wikidata.compact.sqlite (134 155 157 504 octets), schéma encyklopedia-wikidata-compact-index/v1, processed_entities=121780373 déclaré historiquement, langues fr/en/mul dans le catalogue. Confirmer les métadonnées de la génération réelle ; ne pas recalculer COUNT(*) ni hash intégral pour découvrir. entity(id,wid,kind,label_fr,label_en,label_mul,description_fr,description_en) et name(entity_id,lang,name_kind,value,norm), PK entity_id/lang/name_kind/value. Index idx_name_norm ON name(norm); name_kind 0 label, 1 alias selon le producteur. Les résultats SCAN de entity.label_fr/en dans INTAKE26 ne concernent pas cette table indexée.

Lecteur existant skope/db.py::connect/find/node ; normalisation _norm (NFKD, strip puis limite 120, marques combinantes retirées, casefold, ponctuation vers espaces); producteur encyk/00_system/tools/wikidata-manager/scripts/common.py::normalize_name (NFKD, suppression marques, casefold et espaces). Vérifier les différences de longueur, ne pas tronquer silencieusement. find utilise une égalité puis un préfixe avec cap et renvoie les nodes (fallback possible), **ne restitue pas tous les témoins de locale ni la troncature**. diK.consultation_pivot.find_local a le même rôle historique. Le futur lecteur strict doit préserver les lignes name exactes avant validation par entity.wid.

Exemple de plan de lecture à qualifier par le propriétaire, pas une commande de build :

    SELECT entity_id,lang,name_kind,value,norm
    FROM name INDEXED BY idx_name_norm
    WHERE norm=? AND lang=? LIMIT ?;

Le plan doit contraindre norm; lang filtre résiduel, budget VM/temps et cap. Pagination ou partiel explicite; préfixe en mode explicite, pas égalité. Vérifier ensuite par ID ponctuel et wid, jamais inférer l'identifiant par un autre codage. entity_edge inverse par idx_edge_target_property, agrégé (nombre déclarations, meilleur rang) et **pas** preuve de statement complète; ne pas charger toutes arêtes d'une entité très connectée. La source brute est sous l'autorité EncyK/Skope et du localisateur QID (pas inverse lexical).

Aucune seconde ingestion ni modification de Compact. Pack27 initial suspendu. Pack27.1 : recevoir et lire plans/rapports, puis exposer un chemin borné avec provenance et locale à diK/SenTient. Si cette route suffit au besoin, aucun nouveau sidecar V6 pour ce périmètre.
