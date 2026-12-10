import pandas as pd
import logging
from sqlalchemy import text
from tools import DATE_REFERENCE, get_engine, marquer, separer

logging.basicConfig(
    filename="pipeline_logs.txt",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    filemode="a",
    encoding="utf-8"
)


def traiter_clients(engine):

    logging.info("CUSTOMERS | Début du traitement")

    df_clients = pd.read_csv("data/clients.csv")
    lues = len(df_clients)
    df_clients["raison_rejet"] = ""

    # Nettoyage des variables str
    df_clients["client_id"] = df_clients["client_id"].str.strip().str.upper()
    df_clients["prenom"] = df_clients["prenom"].str.strip().str.capitalize()
    df_clients["nom"] = df_clients["nom"].str.strip().str.capitalize()
    df_clients["email"] = df_clients["email"].str.strip().str.lower()

    # Anomalies mail
    marquer(df_clients, df_clients["email"].isna(), "e-mail manquant")

    marquer(
        df_clients,
        df_clients["email"].notna()
        & ~df_clients["email"].fillna("").str.match(r"^[\w.+-]+@[\w-]+\.[\w.]+$"),
        "e-mail invalide"
    )

    # Date de naissance
    date_fr = pd.to_datetime(
        df_clients["date_naissance"], format="%d/%m/%Y", errors="coerce"
    )

    date_iso = pd.to_datetime(
        df_clients["date_naissance"], format="%Y-%m-%d", errors="coerce"
    )

    df_clients["date_naissance"] = date_fr.fillna(date_iso)

    # Anomalies date de naissance
    marquer(df_clients, df_clients["date_naissance"].isna(),
            "date de naissance invalide")

    # Création de la variable age
    today = pd.Timestamp(DATE_REFERENCE)
    naissance = df_clients["date_naissance"]
    age = today.year - naissance.dt.year

    anniversaire_non_passe = (
        (today.month < naissance.dt.month)
        | ((today.month == naissance.dt.month) & (today.day < naissance.dt.day))
    )

    df_clients["age"] = (age - anniversaire_non_passe).astype("Int64")

    # Anomalies d'âge
    marquer(
        df_clients,
        (df_clients["age"] < 16) | (df_clients["age"] > 100),
        "âge invalide"
    )

    # Création de la variable tranche_age
    df_clients["tranche_age"] = pd.cut(
        df_clients["age"],
        bins=[16, 20, 30, 45, 101],
        labels=["16-20", "20-30", "30-45", "45-100"],
        right=False
    )

    # Conversion de date_maj et tri
    df_clients["date_maj"] = pd.to_datetime(
        df_clients["date_maj"], format="%Y-%m-%d %H:%M:%S", errors="coerce"
    )

    df_clients = df_clients.sort_values("date_maj", na_position="first")

    # Anomalies doublons mail
    marquer(
        df_clients,
        df_clients.duplicated("email", keep="last")
        & df_clients["email"].notna(),
        "doublon e-mail"
    )

    # Séparation des lignes valides et rejetées
    valides, rejets = separer(df_clients, "clients.csv", "client_id")

    # Export des rejets
    rejets.to_csv(
        "rejets_customers.csv",
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    # Chargement en annule et remplace
    colonnes = [
        "email", "client_id", "prenom", "nom",
        "date_naissance", "age", "tranche_age", "date_maj"
    ]

    valides = valides[colonnes].copy()
    valides["age"] = valides["age"].astype("Int64")
    valides["tranche_age"] = valides["tranche_age"].astype("string")

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE customers"))
        valides.to_sql("customers", conn, if_exists="append", index=False)

    # Statistiques
    stats = {
        "source": "customers",
        "lues": lues,
        "rejetees": len(rejets),
        "inserees": len(valides),
        "mises_a_jour": 0
    }

    # Écriture des logs
    logging.info(
        f"CUSTOMERS | Lues : {lues} | "
        f"Rejetées : {len(rejets)} | "
        f"Insérées : {len(valides)} | "
        f"Mises à jour : 0"
    )

    # Détail des motifs de rejet
    for raison, nombre in rejets["raison"].value_counts().items():
        logging.warning(f"CUSTOMERS | {raison} : {nombre}")

    logging.info("CUSTOMERS | Fin du traitement")
    print(df_clients['date_maj'].isna().sum())
    return stats, rejets


if __name__ == "__main__":
    try:
        stats, rejets = traiter_clients(get_engine())

        print(stats)
        print(rejets["raison"].value_counts())

    except Exception:
        logging.exception("CUSTOMERS | Échec du traitement")
        raise