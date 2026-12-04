"""Télécharge les fichiers d'ensemble des populations de l'Insee (non commités).

Usage : PYTHONPATH=src python -m factcheck.insee_download 2022 2023

Les archives vont dans data/raw/ (ignoré par Git) ; le script affiche les colonnes de chaque
fichier CSV. Les noms de colonnes n'ont pas encore été observés : aucun croisement n'est tiré
de ces fichiers pour l'instant.
"""

import argparse
import io
import zipfile

import requests

from factcheck.client import DATA_DIR, USER_AGENT

# Adresses lues le 2026-12-04 sur les pages https://www.insee.fr/fr/statistiques/<numéro>.
FILES = {2022: "https://www.insee.fr/fr/statistiques/fichier/8290591/ensemble.zip",
         2023: "https://www.insee.fr/fr/statistiques/fichier/8680726/ensemble.zip"}


def download(year, folder=DATA_DIR / "raw", session=None):
    """Chemin de l'archive ; elle n'est pas redemandée si elle est déjà là. Aucun réessai."""
    path = folder / f"insee_populations_{year}.zip"
    if path.exists():
        return path
    response = (session or requests).get(FILES[year], headers={"User-Agent": USER_AGENT},
                                         timeout=60)
    if response.status_code != 200 or not zipfile.is_zipfile(io.BytesIO(response.content)):
        raise RuntimeError(f"Téléchargement en échec (HTTP {response.status_code}) : {FILES[year]}")
    folder.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)
    return path


def headers(path):
    """Première ligne de chaque CSV de l'archive."""
    with zipfile.ZipFile(path) as archive:
        return {name: archive.open(name).readline().decode("utf-8-sig").strip()
                for name in archive.namelist() if name.lower().endswith(".csv")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annees", nargs="+", type=int, choices=sorted(FILES))
    for year in parser.parse_args().annees:
        path = download(year)
        print(path)
        for name, line in headers(path).items():
            print("  ", name, ":", line)


if __name__ == "__main__":
    main()
