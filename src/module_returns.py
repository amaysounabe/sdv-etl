import pandas as pd
from tools import DATE_REFERENCE, get_engine, marquer, separer, upsert
import logging

logging.basicConfig(
    filename="pipeline_logs.txt",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    filemode="a",
    encoding="utf-8"
)

def traiter_retours(engine):
    logging.info("RETURNS | Début du traitement")
    df_returns = pd.read_csv("data/retours.csv", dtype=str)
    lues = len(df_returns)
    df_returns["raison_rejet"] = ""

    # nettoyage basique
    df_returns['id_retour'] = df_returns['id_retour'].str.strip()
    df_returns["motif"] = df_returns["motif"].str.strip().str.lower()
    df_returns["date_retour"] = pd.to_datetime(pd.to_numeric(df_returns["timestamp"], errors="coerce"), unit="s", utc=True)
    marquer(df_returns, df_returns["date_retour"].isna(), "date invalide")
    limite = pd.Timestamp(DATE_REFERENCE, tz="Europe/Paris") + pd.Timedelta(days=1)
    marquer(df_returns, df_returns["date_retour"] >= limite, "date dans le futur")

    # commande existante
    orders = pd.read_sql("SELECT numero_commande, statut, date_commande FROM orders", engine)
    df_returns = df_returns.merge(orders, on="numero_commande", how="left")
    marquer(df_returns, df_returns["statut"].isna(), "commande inconnue")

    # pas de retour avant commande ou commande annulee
    marquer(df_returns, df_returns["date_retour"] < df_returns["date_commande"], "retour avant la commande")
    marquer(df_returns, df_returns["statut"] == "annulée", "commande annulée")

    # doublons retours
    deja_ok = df_returns[df_returns["raison_rejet"] == ""].sort_values("date_retour")
    doublons = deja_ok[deja_ok.duplicated("numero_commande", keep="first")].index
    marquer(df_returns, df_returns.index.isin(doublons), "retour en double")
    marquer(df_returns, df_returns.duplicated("id_retour", keep="first"), "doublon id_retour")

    # Séparation des lignes valides et rejetées
    valides, rejets = separer(df_returns, "retours.csv", "id_retour")

    # Export des rejets
    rejets.to_csv("rejets_returns.csv", index=False, sep=";", encoding="utf-8-sig")

    # Chargement en delta
    valides = valides[[
        "id_retour", "numero_commande", "motif", "date_retour"
    ]].copy()

    inserees, mises_a_jour = upsert(engine, valides, "returns", ["id_retour"])

    # Statistiques
    stats = {
        "source": "returns",
        "lues": lues,
        "rejetees": len(rejets),
        "inserees": inserees,
        "mises_a_jour": mises_a_jour
    }

    # Écriture des logs
    logging.info(
        f"RETURNS | Lues : {lues} | "
        f"Rejetées : {len(rejets)} | "
        f"Insérées : {inserees} | "
        f"Mises à jour : {mises_a_jour}"
    )

    # Détail des motifs de rejet
    for raison, nombre in rejets["raison"].value_counts().items():
        logging.warning(f"RETURNS | {raison} : {nombre}")

    logging.info("RETURNS | Fin du traitement")

    return stats, rejets


if __name__ == "__main__":
    try:
        stats, rejets = traiter_retours(get_engine())

        print(stats)
        print(rejets["raison"].value_counts())

    except Exception:
        logging.exception("RETURNS | Échec du traitement")
        raise




