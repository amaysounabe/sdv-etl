import pandas as pd

from tools import get_engine, marquer, separer, upsert

import logging

logging.basicConfig(
    filename="pipeline_logs.txt",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    filemode="a",
    encoding="utf-8"
)

COLONNES = ["code_barres", "libelle", "marque", "categorie", "taille_eu", "prix_catalogue",
            "en_remise", "taux_remise", "prix_remise", "fournisseur"]


def lire_fournisseur_a():

    df_produits = pd.read_csv("data/produits_fournisseur_a.csv", sep=";", dtype=str)
    df_produits["raison_rejet"] = ""

    # nettoyage basique
    df_produits['code_barres'] = df_produits['code_barres'].str.strip().str.upper()
    code_ok = df_produits["code_barres"].str.fullmatch(r"\d{13}").fillna(False).astype(bool)
    marquer(df_produits, ~code_ok, "code-barres invalide")

    df_produits['libelle'] = df_produits['libelle'].str.strip().str.capitalize()
    df_produits['marque'] = df_produits['marque'].str.strip().str.capitalize()
    df_produits['categorie'] = df_produits['categorie'].str.strip().str.capitalize()

    marquer(df_produits, df_produits["libelle"].isna(), "libellé manquant")

    # nettoyage des prix
    df_produits["prix_catalogue"] = pd.to_numeric(df_produits["prix"].str.replace(",", ".", regex=False), errors="coerce")
    marquer(df_produits, df_produits["prix_catalogue"].isna() | (df_produits["prix_catalogue"] <= 0), "prix invalide")

    # nettoyage remise
    df_produits['en_remise'] = ""
    df_produits['remise'] = df_produits['remise'].str.strip().str.lower()
    df_produits.loc[df_produits['remise'] == 'oui', 'en_remise'] = str(1)
    df_produits.loc[df_produits['remise'] == 'non', 'en_remise'] = str(0)

    df_produits['en_remise'] = df_produits['en_remise'].astype('Int64')

    df_produits['taux_remise'] = df_produits['taux_remise'].str.replace('%', '').str.strip()
    df_produits.loc[df_produits["en_remise"] == 0, "taux_remise"] = str(0)
    df_produits["taux_remise"] = pd.to_numeric(
        df_produits["taux_remise"], errors="coerce"
    )
    df_produits['taux_remise'] = round(df_produits['taux_remise'] / 100, 2)

    taux_brut = df_produits["taux_remise"].copy()

    taux_invalide = (taux_brut.notna() & df_produits["taux_remise"].isna()) | (df_produits["taux_remise"] < 0) | (df_produits["taux_remise"] > 0.8)
    marquer(df_produits, taux_invalide, "taux de remise invalide")

    df_produits['prix_remise'] = df_produits['prix_catalogue'] * (1 - df_produits['taux_remise'])

    # nettoyage des tailles
    df_produits["taille_eu"] = pd.to_numeric(df_produits["taille"], errors="coerce")
    marquer(df_produits, df_produits["taille_eu"].isna() & (df_produits["categorie"] != "Accessoires"), "taille invalide")

    # --- 3.7 : doublons dans le fichier (on garde la première ligne)
    marquer(df_produits, df_produits.duplicated("code_barres", keep="first"), "doublon dans le fichier")
    df_produits["fournisseur"] = "A"

    return df_produits


def traiter_produits(engine):

    logging.info("PRODUCTS | Début du traitement")

    df = lire_fournisseur_a()
    lues = len(df)

    # Séparation des lignes valides et rejetées
    valides, rejets = separer(df, "produits_fournisseur_a.csv", "code_barres")

    # Export des rejets
    rejets.to_csv("rejets_produits.csv", index=False, sep=";", encoding="utf-8-sig")

    # Chargement en delta
    valides = valides[COLONNES].copy()
    valides["taille_eu"] = valides["taille_eu"].astype("Int64")
    valides["en_remise"] = valides["en_remise"].astype(bool)

    inserees, mises_a_jour = upsert(engine, valides, "products", ["code_barres"])

    # Statistiques
    stats = {
        "source": "products",
        "lues": lues,
        "rejetees": len(rejets),
        "inserees": inserees,
        "mises_a_jour": mises_a_jour
    }

    # Écriture des logs
    logging.info(
        f"PRODUCTS | Lues : {lues} | "
        f"Rejetées : {len(rejets)} | "
        f"Insérées : {inserees} | "
        f"Mises à jour : {mises_a_jour}"
    )

    # Détail des motifs de rejet
    for raison, nombre in rejets["raison"].value_counts().items():
        logging.warning(f"PRODUCTS | {raison} : {nombre}")

    logging.info("PRODUCTS | Fin du traitement")

    return stats, rejets


if __name__ == "__main__":
    try:
        stats, rejets = traiter_produits(get_engine())

        print(stats)
        print(rejets["raison"].value_counts())

    except Exception:
        logging.exception("PRODUCTS | Échec du traitement")
        raise