# Carte du chômage par département (version bêta)

Projet étudiant en version bêta, réalisé par Ethan Obert.

Une page web qui affiche le taux de chômage de chaque département français et son évolution depuis 2014, comparée à la région et à la France. Tous les taux viennent de l'Insee.

Pour la voir, ouvrez `index.html` par un double-clic. Il ne faut ni serveur ni connexion internet.

- **Données affichées :** 3e trimestre 2026 (provisoires), publiées par l'Insee le 18/12/2026

## Comment ça marche

### D'où viennent les chiffres

L'Insee publie chaque trimestre un fichier Excel avec le taux de chômage de chaque département et de chaque région. Ce projet le télécharge, le met en forme et l'affiche. Aucun taux n'est estimé ni corrigé : quand l'Insee ne donne pas de valeur, la page écrit « Donnée non disponible ».

Un seul calcul est fait ici : les écarts en points sur un trimestre et sur un an, à partir des taux arrondis publiés.

```
Fichiers Insee ──> prepare_data.py ──> data/chomage.json ──┐
                                                           ├──> build_page.py ──> index.html
Contours des départements ─────────────────────────────────┘
```

### Ce que fait chaque script

- **`prepare_data.py`** lit les fichiers de l'Insee et écrit `data/chomage.json`. Il vérifie les noms, les codes et les trimestres. En cas d'incohérence, il s'arrête sans rien écrire.
- **`build_page.py`** place les taux depuis 2014 et les contours dans `index.html`. Il ne change que le bloc de données, pas les textes ni la mise en page.

### Ce que contient chaque fichier

| Fichier | Contenu |
|---|---|
| `index.html` | La page : textes, mise en forme, carte, graphique et données |
| `prepare_data.py`, `build_page.py` | Les deux scripts décrits ci-dessus |
| `data/chomage.json` | Taux par trimestre depuis 1982 : départements, régions et France |
| `data/raw/sl_etc_2026T3.xls` | Taux de chômage, fichier d'origine de l'Insee |
| `data/raw/v_departement_2026.csv` | Noms des départements et région de chacun (Insee) |
| `data/raw/v_region_2026.csv` | Noms des régions (Insee) |
| `data/raw/departements-1000m-2026.geojson` | Contours des départements |
| `CLAUDE.md` | Règles de travail du projet |
| `.venv/` | Python et la bibliothèque `xlrd`, qui lit le fichier Excel |

Les fichiers de `data/raw/` sont des originaux : ne les modifiez pas.

**Deux de ces fichiers ne sont pas dans le dépôt**, car la page n'en a pas besoin pour s'afficher : `sl_etc_2026T3.xls` et `departements-1000m-2026.geojson`. Ils sont nécessaires seulement pour relancer les scripts. Pour les ajouter :

1. Téléchargez [`sl_etc_2026T3.xls`](https://www.insee.fr/fr/statistiques/fichier/2012804/sl_etc_2026T3.xls) depuis la [page de l'Insee](https://www.insee.fr/fr/statistiques/2012804) (Licence Ouverte 2.0). Placez-le dans `data/raw/` sans changer son nom.
2. Téléchargez [`departements-1000m.geojson`](https://contours-administratifs.s3.rbx.io.cloud.ovh.net/2026/geojson/departements-1000m.geojson), nommé « Départements 2026 1000m (format GeoJSON) » sur la [page de data.gouv.fr](https://www.data.gouv.fr/datasets/contours-administratifs) (licence ODbL 1.0). Placez-le dans `data/raw/` et renommez-le `departements-1000m-2026.geojson`.

Si le navigateur affiche le contenu au lieu de le télécharger, faites un clic droit sur le lien, puis « Enregistrer le lien sous ».

### Comment la couleur est choisie

Chaque taux est rangé dans l'une des sept classes délimitées par les seuils 6, 7, 8, 9, 10 et 12 %. Plus la couleur est foncée, plus le taux est élevé. Ces seuils sont un choix de ce projet, pas de l'Insee.

## Mettre à jour chaque trimestre

1. Ouvrez la [page de l'Insee](https://www.insee.fr/fr/statistiques/2012804). Vérifiez le trimestre dans le titre et notez la date « Paru le ».
2. Téléchargez le fichier xls « série longue depuis 1982 » dans `data/raw/`, sans le renommer. Gardez l'ancien.
3. En haut de `prepare_data.py`, modifiez ces quatre lignes :
   - `FICHIER_TAUX` : le nom du nouveau fichier
   - `DATE_PUBLICATION` : la date « Paru le », au format `2026-12-18`
   - `DERNIERE_PERIODE` : le dernier trimestre, au format `2026-T3`
   - `PERIODES_PROVISOIRES` : les trimestres marqués « (p) » sur la page de l'Insee
4. Dans PowerShell, depuis le dossier du projet :

   ```powershell
   .venv\Scripts\python prepare_data.py
   .venv\Scripts\python build_page.py
   ```

5. Ouvrez `index.html` et comparez quelques départements avec la page de l'Insee, dont un d'outre-mer.
6. Dans ce README, mettez à jour les données affichées, les noms de fichiers et les dates de téléchargement.

**Une fois par an**, vérifiez si l'Insee et data.gouv.fr ont publié une nouvelle liste des départements et de nouveaux contours. L'année 2026 est écrite dans les deux scripts et en bas de `index.html`.

**Si `.venv` manque** (par exemple sur un autre ordinateur), recréez-le avec Python :

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install xlrd
```

## Limites

### Données

- **Données provisoires.** Le dernier trimestre peut être révisé par l'Insee. Exemple à surveiller : la Guyane passe de 20,4 % au 2e trimestre 2026 à 27,1 % au 3e (provisoire).
- **Mayotte est absente** de la source.
- **Outre-mer à partir de 2014 seulement.** Le graphique commence donc en 2014 pour tous les départements.
- **La carte simplifie.** Deux départements de même couleur peuvent avoir des taux différents : la dernière classe va de 12,2 % à 27,1 %. La valeur exacte figure dans le tableau.

### Niveaux géographiques non comparables

- Département, région, zone d'emploi et commune sont des niveaux différents. Leurs taux ne doivent pas être mélangés dans une carte, un classement ou une comparaison sans avertissement.
- Le graphique d'évolution réunit département, région et France : un avertissement est affiché à côté. Le taux d'une région n'est pas la moyenne simple des taux de ses départements.
- Le chômage mesuré par le recensement suit une autre définition. Il n'est pas comparable à ces taux.
- Un même code peut désigner deux territoires : `02` est l'Aisne (département) et la Martinique (région).

### Tests

- La page a été testée uniquement dans Chrome sur ordinateur, avec des largeurs d'écran de téléphone simulées.
- Elle n'a **pas** été testée sur un vrai téléphone, ni dans Firefox, ni dans Safari.
- Elle n'a pas été testée avec un lecteur d'écran.

### Interprétation

La page décrit des chiffres. Elle n'explique pas leurs causes et ne les relie à aucune loi, aucun vote ni aucun parti.

## Sources et licences

| Source | Fichiers | Version | Licence | Dernier téléchargement |
|---|---|---|---|---|
| [Insee, Taux de chômage localisés au 3e trimestre 2026](https://www.insee.fr/fr/statistiques/2012804) | `sl_etc_2026T3.xls` | Publié le 18/12/2026 | [Licence Ouverte 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0) | 23/12/2026 |
| [Insee, Code officiel géographique](https://www.insee.fr/fr/information/8740222) | `v_departement_2026.csv`, `v_region_2026.csv` | Au 1er janvier 2026 | [Licence Ouverte 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0) | 23/12/2026 |
| [data.gouv.fr, Contours administratifs](https://www.data.gouv.fr/datasets/contours-administratifs), d'après IGN Admin Express | `departements-1000m-2026.geojson` | 2026, fichier du 04/05/2026 | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) | 23/12/2026 |

- **Licence Ouverte 2.0 :** réutilisation libre, à condition de citer « Source : Insee », d'indiquer la date de mise à jour des données et de ne pas en altérer le sens ([mentions légales de l'Insee](https://www.insee.fr/fr/information/2008466)).
- **ODbL :** la source doit être citée. Si vous diffusez une version modifiée de la base des contours, elle doit rester sous la même licence.

Définition du chômage utilisée dans la page : [Insee, chômeur au sens du BIT](https://www.insee.fr/fr/metadonnees/definition/c1129), page consultée le 23/12/2026.
