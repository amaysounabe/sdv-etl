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

STATUTS = pd.DataFrame({
    "statut_en": ["PLACED", "PAID", "SHIPPED", "DELIVERED", "CANCELLED"],
    "statut": ["commandée", "payée", "expédiée", "livrée", "annulée"],
})


def traiter_commandes(engine):
    logging.info("ORDERS | Début du traitement")
    df_orders = pd.read_json("data/commandes.json", dtype=False, convert_dates=False)
    lues = len(df_orders)
    df_orders["raison_rejet"] = ""

    # marquage doublons
    marquer(df_orders, df_orders.duplicated(keep="first"), "doublon exact")


    # nettoyage basique
    df_orders['numero_commande'] = df_orders['numero_commande'].str.strip().str.lower()
    df_orders['code_barres'] = df_orders['code_barres'].str.strip()
    df_orders['statut'] = df_orders['statut'].str.strip().str.upper()

    # on split
    parties = df_orders["numero_commande"].str.split("_")
    format_ok = parties.str.len() == 4
    marquer(df_orders, ~format_ok, "numéro de commande mal formé")
    df_orders["email"] = parties.str[2].str.lower()
    df_orders['numero_commande'] = parties.str[2].str.lower()

    # timestamp to date
    df_orders["timestamp"] = pd.to_numeric(df_orders["timestamp"], errors="coerce")
    df_orders["date_commande"] = pd.to_datetime(df_orders["timestamp"], unit="s", utc=True, errors="coerce")
    df_orders["jour"] = df_orders["date_commande"].dt.tz_convert("Europe/Paris").dt.date
    limite = (pd.Timestamp(DATE_REFERENCE) + pd.Timedelta(days=1)).date()
    marquer(df_orders, df_orders["jour"] >= limite, "date dans le futur")

    # statuts anglais -> français (table de mapping)
    STATUTS.to_sql("ref_statuses", engine, if_exists="replace", index=False)
    df_orders["statut_en"] = df_orders["statut"].str.strip().str.upper()
    df_orders = df_orders.drop(columns="statut").merge(STATUTS, on="statut_en", how="left")
    marquer(df_orders, df_orders["statut"].isna(), "statut inconnu")

    # quantité
    df_orders["quantite"] = pd.to_numeric(df_orders["quantite"], errors="coerce")
    marquer(df_orders, df_orders["quantite"].isna() | (df_orders["quantite"] <= 0), "quantité invalide")

    # verification client et produit
    customers = pd.read_sql("SELECT email FROM customers", engine)
    products = pd.read_sql("SELECT code_barres FROM products", engine)
    marquer(df_orders, ~df_orders["email"].isin(customers["email"]), "client inconnu")
    marquer(df_orders, ~df_orders["code_barres"].isin(products["code_barres"]), "produit inconnu")

    # Séparation des lignes valides et rejetées
    valides, rejets = separer(df_orders, "commandes.json", "numero_commande")

    # Export des rejets
    rejets.to_csv("rejets_orders.csv", index=False, sep=";", encoding="utf-8-sig")

    # Chargement SQL en delta
    valides = valides[[
        "numero_commande", "email", "code_barres",
        "quantite", "statut", "date_commande"
    ]].copy()

    valides["quantite"] = valides["quantite"].astype(int)

    inserees, mises_a_jour = upsert(engine, valides, "orders", ["numero_commande"])

    # Statistiques
    stats = {
        "source": "orders",
        "lues": lues,
        "rejetees": len(rejets),
        "inserees": inserees,
        "mises_a_jour": mises_a_jour
    }

    # Écriture des logs
    logging.info(
        f"ORDERS | Lues : {lues} | "
        f"Rejetées : {len(rejets)} | "
        f"Insérées : {inserees} | "
        f"Mises à jour : {mises_a_jour}"
    )

    # Détail des motifs de rejet
    for raison, nombre in rejets["raison"].value_counts().items():
        logging.warning(f"ORDERS | {raison} : {nombre}")

    logging.info("ORDERS | Fin du traitement")

    return stats, rejets


if __name__ == "__main__":
    try:
        stats, rejets = traiter_commandes(get_engine())

        print(stats)
        print(rejets["raison"].value_counts())

    except Exception:
        logging.exception("ORDERS | Échec du traitement")
        raise



