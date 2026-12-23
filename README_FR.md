# Skope 1.0 RC1 — recherche et acquisition unifiées

Skope réunit la recherche Wikidata, la sélection des périmètres, la revue des identités, les extractions de preuves et le moteur EncyK de préparation des transmissions à Médiathèque kOA.

- Lancer `Start_Skope.cmd` puis ouvrir `http://127.0.0.1:21140`.
- Pour le gestionnaire EncyK avancé, vérifier **explicitement** les jonctions de données avant `Start_EncyK_Manager.cmd`.
- Le contenu sur `D:\EncyKlopedia` reste en place; aucune migration automatique des données.
- Portfolio est toujours accessible et les approbations humaines ne sont pas contournées.

Lire [`README_FUSION_1_0_FR.md`](README_FUSION_1_0_FR.md) pour l'installation et les limites de cette RC; [`docs/README_FR_STANDALONE_ARCHIVE.md`](docs/README_FR_STANDALONE_ARCHIVE.md) conserve les instructions historiques des versions antérieures.

### Inventaires de dictionnaires sur Windows

Portfolio emploie le séparateur `/` pour les références aux dictionnaires des
répertoires et des archives ZIP. Par défaut, une entrée de `metadata-*.json`
est comptée dans `metadata_disabled`, même si son libellé est également présent
dans un autre dictionnaire. L’inclusion explicite reste possible.

Une ancienne collecte Windows à partir de dossiers contenant ces fichiers a pu
intégrer des libellés de métadonnées ou les compter parmi les doublons. Refaire
l’inventaire dans un dossier de travail neuf et vérifier les propositions avant
réutilisation. La reprise de cet ancien inventaire est refusée sans modifier
sa base ni ses décisions. Les empreintes de la source restent inchangées.
