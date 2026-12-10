import pandas as pd
from tools import envoyer_alerte, get_engine, marquer, separer, upsert
import logging

logging.basicConfig(
    filename="pipeline_logs.txt",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    filemode="a",
    encoding="utf-8"
)

def traiter_stock(engine):
    logging.info("STOCK | Début du traitement")
    df_stock = pd.read_csv('data/stock.csv', dtype = str)
    lues = len(df_stock)
    df_stock["raison_rejet"] = ""

    # nettoyage basique
    df_stock['store_id'] = df_stock['store_id'].str.strip().str.upper()
    df_stock['code_barres'] = df_stock['code_barres'].str.strip().str.upper()

    code_ok = df_stock["code_barres"].str.fullmatch(r"\d{13}").fillna(False).astype(bool)
    marquer(df_stock, ~code_ok, "code-barres invalide")

    df_stock["quantite"] = pd.to_numeric(df_stock["quantite"], errors="coerce")
    df_stock["date_maj"] = pd.to_datetime(df_stock["date_maj"], errors="coerce")
    marquer(df_stock, df_stock["quantite"].isna(), "quantité invalide")
    marquer(df_stock, df_stock["quantite"].notna() & (df_stock["quantite"] % 1 != 0),
            "quantité non entière")

    # on retire les produits et magasins inconnus

    stores = pd.read_sql("SELECT store_id, responsable FROM stores", engine)
    products = pd.read_sql("SELECT code_barres FROM products", engine)
    marquer(df_stock, ~df_stock["store_id"].isin(stores["store_id"]), "magasin inconnu")
    marquer(df_stock, ~df_stock["code_barres"].isin(products["code_barres"]), "produit inconnu")

    # doublons (on garde la ligne la plus récente)
    df_stock = df_stock.sort_values("date_maj")
    marquer(df_stock, df_stock["date_maj"].isna(), "date de mise à jour invalide")
    marquer(df_stock, df_stock.duplicated(["store_id", "code_barres"], keep="last"), "doublon : version plus ancienne")

    # alertes (stock <= 0), une par magasin
    a_alerter = df_stock[(df_stock["raison_rejet"] == "") & (df_stock["quantite"] <= 0)]
    nb_alertes = 0
    for store_id, groupe in a_alerter.groupby("store_id"):
        responsable = stores.loc[stores["store_id"] == store_id, "responsable"].iloc[0]
        if pd.isna(responsable):
            continue  # ni manager ni adjoint : personne à prévenir
        code = envoyer_alerte(responsable, f"Stock à zéro ou négatif - {store_id}",
                              f"{len(groupe)} références concernées")
        if code == 200:
            nb_alertes += 1
            logging.info(f"STOCK | Alerte envoyée | {store_id} | {len(groupe)} références")
        else:
            logging.warning(f"STOCK | Échec de l'alerte | {store_id} | Code : {code}")

    # rejet stock negatif
    marquer(df_stock, df_stock["quantite"] < 0, "stock négatif")

    # Séparation des lignes valides et rejetées
    valides, rejets = separer(df_stock, "stock.csv", "store_id")

    # Export des rejets
    rejets.to_csv("rejets_stock.csv", index=False, sep=";", encoding="utf-8-sig")

    # Chargement en delta
    valides = valides[["store_id", "code_barres", "quantite", "date_maj"]].copy()
    valides["quantite"] = valides["quantite"].astype(int)

    inserees, mises_a_jour = upsert(engine, valides, "stock", ["store_id", "code_barres"])

    # Statistiques
    stats = {
        "source": "stock",
        "lues": lues,
        "rejetees": len(rejets),
        "inserees": inserees,
        "mises_a_jour": mises_a_jour,
        "alertes": int(nb_alertes)
    }

    # Écriture des logs
    logging.info(
        f"STOCK | Lues : {lues} | "
        f"Rejetées : {len(rejets)} | "
        f"Insérées : {inserees} | "
        f"Mises à jour : {mises_a_jour} | "
        f"Alertes envoyées : {nb_alertes}"
    )

    # Détail des motifs de rejet
    for raison, nombre in rejets["raison"].value_counts().items():
        logging.warning(f"STOCK | {raison} : {nombre}")

    logging.info("STOCK | Fin du traitement")

    return stats, rejets


if __name__ == "__main__":
    try:
        stats, rejets = traiter_stock(get_engine())

        print(stats)
        print(rejets["raison"].value_counts())

    except Exception:
        logging.exception("STOCK | Échec du traitement")
        raise
