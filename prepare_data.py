"""Produit data/chomage.json à partir des fichiers INSEE de data/raw/.

Usage : .venv\\Scripts\\python prepare_data.py

Les fichiers bruts ne sont jamais modifiés. Le script s'arrête sans rien écrire
si leur contenu n'a pas la forme attendue.
"""

import csv
import json
import re
import unicodedata
from datetime import date
from pathlib import Path

import xlrd

RACINE = Path(__file__).resolve().parent
RAW = RACINE / "data" / "raw"
SORTIE = RACINE / "data" / "chomage.json"

# À mettre à jour ensemble à chaque nouvelle publication de l'INSEE.
FICHIER_TAUX = RAW / "sl_etc_2026T3.xls"
DATE_PUBLICATION = "2026-12-18"  # « Paru le » sur la page INSEE
DERNIERE_PERIODE = "2026-T3"
PERIODES_PROVISOIRES = ["2026-T3"]  # signalées « (p) » sur la page INSEE
PAGE_TAUX = "https://www.insee.fr/fr/statistiques/2012804"

# Code officiel géographique : noms accentués et région de chaque département.
FICHIER_DEPARTEMENTS = RAW / "v_departement_2026.csv"
FICHIER_REGIONS = RAW / "v_region_2026.csv"
PAGE_COG = "https://www.insee.fr/fr/information/8740222"

SANS_DONNEES = {"976"}  # Mayotte : hors du champ de la source
REGIONS_SANS_DONNEES = {"06"}  # Mayotte aussi, avec son code de région
LIGNE_ENTETES = 3  # 4e ligne de la feuille


def verifier(condition, message):
    if not condition:
        raise SystemExit(f"ERREUR : {message}. Aucun fichier écrit.")


def simplifier(nom):
    """Nom en majuscules, sans accents ni ponctuation, pour comparer."""
    nom = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z]+", " ", nom.upper()).strip()


def lire_csv(chemin):
    with chemin.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def lire_periodes(entetes):
    periodes = []
    for entete in entetes:
        m = re.fullmatch(r"T([1-4])_(\d{4})", str(entete).strip())
        verifier(m, f"en-tête de trimestre inattendu : {entete!r}")
        periodes.append(f"{m[2]}-T{m[1]}")

    annee, trimestre = int(periodes[0][:4]), int(periodes[0][-1])
    for periode in periodes:
        verifier(periode == f"{annee}-T{trimestre}", f"trimestre manquant avant {periode}")
        annee, trimestre = (annee + 1, 1) if trimestre == 4 else (annee, trimestre + 1)
    return periodes


def lire_taux(cellule, repere):
    if cellule.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
        return None
    verifier(cellule.ctype == xlrd.XL_CELL_NUMBER, f"valeur non numérique ({repere})")
    taux = round(cellule.value, 1)
    verifier(abs(taux - cellule.value) < 1e-6, f"plus d'une décimale ({repere})")
    verifier(0 < taux < 100, f"taux hors limites ({repere})")
    return taux


def lire_code(cellule):
    """Le fichier INSEE mêle codes en texte (« 01 », « 2A ») et en nombre (10.0)."""
    if cellule.ctype == xlrd.XL_CELL_NUMBER:
        return f"{cellule.value:02.0f}"
    return str(cellule.value).strip()


def lire_feuille(nom_feuille):
    """Renvoie les périodes et {code: (nom INSEE, {période: taux})}.

    Les deux lignes nationales portent le même code « 00 » : leur nom sert de clé.
    """
    feuille = xlrd.open_workbook(FICHIER_TAUX).sheet_by_name(nom_feuille)
    entetes = feuille.row_values(LIGNE_ENTETES)
    verifier(entetes[:2] == ["Code", "Libellé"], "colonnes Code / Libellé introuvables")
    periodes = lire_periodes(entetes[2:])

    series = {}
    for i in range(LIGNE_ENTETES + 1, feuille.nrows):
        ligne = feuille.row(i)
        code = lire_code(ligne[0])
        if not re.fullmatch(r"\d{2,3}|2[AB]", code):
            continue  # ligne vide ou note de bas de tableau
        if code == "00":
            code = str(ligne[1].value).strip()
        verifier(code not in series, f"{nom_feuille} {code} en double")
        serie = {
            p: lire_taux(c, f"{code}, {p}") for p, c in zip(periodes, ligne[2:], strict=True)
        }
        series[code] = (ligne[1].value, serie)
    return periodes, series


def verifier_nom(code, nom_source, nom_cog):
    verifier(
        simplifier(nom_source) == simplifier(nom_cog),
        f"noms différents pour {code} : {nom_source} / {nom_cog}",
    )


def main():
    periodes, series = lire_feuille("Département")
    periodes_regions, series_regions = lire_feuille("Région")
    verifier(periodes == periodes_regions, "trimestres différents entre les deux feuilles")
    verifier(
        periodes[-1] == DERNIERE_PERIODE,
        f"dernier trimestre du fichier : {periodes[-1]}, attendu : {DERNIERE_PERIODE}",
    )

    regions = {r["REG"]: r["LIBELLE"] for r in lire_csv(FICHIER_REGIONS)}
    cog = {d["DEP"]: d for d in lire_csv(FICHIER_DEPARTEMENTS)}
    verifier(
        set(cog) == set(series) | SANS_DONNEES and not SANS_DONNEES & set(series),
        f"départements différents entre les sources : {set(cog) ^ set(series)}",
    )

    departements = []
    for code, infos in cog.items():
        entree = {
            "code": code,
            "nom": infos["LIBELLE"],
            "region": {"code": infos["REG"], "nom": regions[infos["REG"]]},
        }
        if code in SANS_DONNEES:
            entree["serie"] = None
            entree["note"] = "Donnée non disponible : département hors du champ de la source."
        else:
            nom_source, entree["serie"] = series[code]
            verifier_nom(code, nom_source, infos["LIBELLE"])
        departements.append(entree)

    france = {
        "hors_mayotte": {
            "nom": "France hors Mayotte",
            "serie": series_regions.pop("FRANCE (HORS MAYOTTE)")[1],
        },
        "metropolitaine": {
            "nom": "France métropolitaine",
            "serie": series_regions.pop("FRANCE METROPOLITAINE")[1],
        },
    }
    verifier(
        set(series_regions) == set(regions) - REGIONS_SANS_DONNEES,
        "régions différentes entre les sources",
    )
    for code, (nom_source, _) in series_regions.items():
        verifier_nom(code, nom_source, regions[code])

    resultat = {
        "titre": "Taux de chômage localisés par département",
        "derniere_mise_a_jour": DATE_PUBLICATION,
        "fichier_genere_le": date.today().isoformat(),
        "avertissement_niveaux": (
            "Les listes departements, regions et france sont trois niveaux "
            "géographiques distincts, à ne pas mélanger sans avertissement. "
            "Un même code peut désigner un département et une région."
        ),
        "unite": "%",
        "mesure": "Données corrigées des variations saisonnières, en moyenne trimestrielle",
        "champ": (
            "France métropolitaine avant le 1er trimestre 2014 ; "
            "France hors Mayotte à partir du 1er trimestre 2014"
        ),
        "premiere_periode": periodes[0],
        "derniere_periode": periodes[-1],
        "periodes_provisoires": PERIODES_PROVISOIRES,
        "sources": [
            {
                "contenu": "Taux de chômage",
                "nom": "Insee, estimations de taux de chômage localisés "
                "et taux de chômage au sens du BIT",
                "url": PAGE_TAUX,
                "date_publication": DATE_PUBLICATION,
                "fichier": FICHIER_TAUX.name,
            },
            {
                "contenu": "Noms et régions des départements",
                "nom": "Insee, Code officiel géographique au 1er janvier 2026",
                "url": PAGE_COG,
                "fichiers": [FICHIER_DEPARTEMENTS.name, FICHIER_REGIONS.name],
            },
        ],
        "departements": departements,
        "regions": [
            {"code": code, "nom": regions[code], "serie": serie}
            for code, (_, serie) in sorted(series_regions.items())
        ],
        "france": france,
    }
    SORTIE.write_text(
        json.dumps(resultat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(f"{SORTIE.name} : {len(departements)} départements, "
          f"{len(series_regions)} régions, "
          f"{periodes[0]} à {periodes[-1]} ({len(periodes)} trimestres)")


if __name__ == "__main__":
    main()
