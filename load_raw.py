"""EL (Extract + Load) : charge les 8 fichiers bruts, sans aucune transformation,
dans le schéma `raw` de PostgreSQL. Toutes les colonnes sont chargées en texte."""
from datetime import datetime, timezone

import pandas as pd
from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, URL

load_dotenv("env.env")

DB_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
    database=os.getenv("DB_NAME")
)


FICHIERS = {
    "magasins": lambda: pd.read_excel("data/magasins.xlsx", dtype=str),
    "clients": lambda: pd.read_csv("data/clients.csv", dtype=str),
    "produits_a": lambda: pd.read_csv("data/produits_fournisseur_a.csv", sep=";", dtype=str),
    "produits_b": lambda: pd.read_json("data/produits_fournisseur_b.json", dtype=False).astype("string"),
    "produits_c": lambda: pd.read_excel("data/produits_fournisseur_c.xlsx", dtype=str),
    "stock": lambda: pd.read_csv("data/stock.csv", dtype=str),
    "commandes": lambda: pd.read_json("data/commandes.json", dtype=False).astype("string"),
    "retours": lambda: pd.read_csv("data/retours.csv", dtype=str),
}


def charger_raw():
    engine = create_engine(DB_URL)
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS raw"))
    charge_le = datetime.now(timezone.utc)
    for table, lire in FICHIERS.items():
        df = lire()
        df.insert(0, "_ligne", range(1, len(df) + 1))   # ordre des lignes dans le fichier
        df["_charge_le"] = charge_le                     # date de chargement (fraîcheur)
        with engine.begin() as conn:
            # CASCADE : supprime aussi les vues dbt qui lisent cette table (dbt les recrée au prochain run)
            conn.execute(text(f"DROP TABLE IF EXISTS raw.{table} CASCADE"))
        df.to_sql(table, engine, schema="raw", index=False)
        print(f"raw.{table:<12} {len(df):>5} lignes")


if __name__ == "__main__":
    charger_raw()
