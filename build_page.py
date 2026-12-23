"""Place dans index.html les taux depuis 2014 et les contours.

Usage : .venv\\Scripts\\python build_page.py   (après prepare_data.py)

Seul le contenu de <script id="donnees"> est remplacé. Les données sont dans la
page elle-même pour qu'elle s'ouvre par double-clic, sans serveur ni connexion.
"""

import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent
TAUX = RACINE / "data" / "chomage.json"
CONTOURS = RACINE / "data" / "raw" / "departements-1000m-2026.geojson"
PAGE = RACINE / "index.html"

# Premier trimestre où l'outre-mer et « France hors Mayotte » sont disponibles :
# avant, les courbes comparées n'auraient pas toutes le même champ.
DEBUT = "2014-T1"


def main():
    taux = json.loads(TAUX.read_text(encoding="utf-8"))
    contours = json.loads(CONTOURS.read_text(encoding="utf-8"))
    formes = {f["properties"]["code"]: f["geometry"] for f in contours["features"]}
    periode = taux["derniere_periode"]

    periodes = [p for p in taux["france"]["hors_mayotte"]["serie"] if p >= DEBUT]

    def valeurs(territoire):
        serie = [territoire["serie"][p] for p in periodes]
        if None in serie:
            raise SystemExit(f"ERREUR : valeur absente pour {territoire['nom']}. Page inchangée.")
        return serie

    departements = []
    for d in taux["departements"]:
        if d["code"] not in formes:
            raise SystemExit(f"ERREUR : pas de contour pour {d['code']}. Page inchangée.")
        departements.append({
            "code": d["code"],
            "nom": d["nom"],
            "region": d["region"]["code"],
            "serie": valeurs(d) if d["serie"] else None,
            "contour": formes[d["code"]],
        })

    donnees = {
        "periodes": periodes,
        "provisoires": taux["periodes_provisoires"],
        "publication": taux["derniere_mise_a_jour"],
        "url_source": taux["sources"][0]["url"],
        "departements": departements,
        "regions": {
            **{d["region"]["code"]: {"nom": d["region"]["nom"], "serie": None}
               for d in taux["departements"]},
            **{r["code"]: {"nom": r["nom"], "serie": valeurs(r)} for r in taux["regions"]},
        },
        "france": {
            "nom": taux["france"]["hors_mayotte"]["nom"],
            "serie": valeurs(taux["france"]["hors_mayotte"]),
        },
    }
    # « < » est échappé pour qu'aucun texte ne puisse fermer la balise <script>.
    texte = json.dumps(donnees, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    page, n = re.subn(
        r'(<script id="donnees" type="application/json">).*?(</script>)',
        lambda m: m[1] + texte + m[2],
        PAGE.read_text(encoding="utf-8"),
        flags=re.DOTALL,
    )
    if n != 1:
        raise SystemExit("ERREUR : balise des données introuvable. Page inchangée.")
    PAGE.write_text(page, encoding="utf-8")
    print(f"index.html : {len(departements)} départements, {periode}, {len(page) // 1024} Ko")


if __name__ == "__main__":
    main()
