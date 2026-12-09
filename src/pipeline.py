from sqlalchemy import create_engine, text

engine = create_engine(
    "postgresql+psycopg2://adrien:E9EJ9psQs47m2e@127.0.0.1:5433/testdb"
)

import pandas as pd

path_clients = 'data/clients.xlsx'
path_commandes = 'data/commandes.csv'
path_produits = 'data/produits.json'

df_clients = pd.read_excel(path_clients)
df_commandes = pd.read_csv(path_commandes)
df_produits = pd.read_json(path_produits)

df_clients['email'] = df_clients['email'].str.strip().str.lower()
df_clients['first_name'] = df_clients['first_name'].str.strip()
df_clients['last_name'] = df_clients['last_name'].str.strip()
df_clients['email'] = df_clients['email'].fillna(
    df_clients['first_name'].str.lower() + '.' +
    df_clients['last_name'].str.lower() + '@mail.com'
)

df_clients = df_clients.drop_duplicates(subset=df_clients.columns.drop('customer_id'))
df_clients['city'] = df_clients['city'].str.strip().str.capitalize()

df_commandes = df_commandes.drop_duplicates(subset=['order_id'])
df_commandes['order_date'] = pd.to_datetime(df_commandes['order_date'])
df_commandes['amount'] = pd.to_numeric(df_commandes['amount'], errors='coerce').fillna(0)
df_commandes = df_commandes[
    df_commandes['customer_id'].isin(df_clients['customer_id'])
]

df_produits = df_produits.drop_duplicates(subset=['product_id'])
df_produits['price'] = pd.to_numeric(df_produits['price'], errors='coerce')
df_produits['price'] = df_produits['price'].fillna(df_produits['price'].mean())

SQL_TABLES = """
DROP TABLE IF EXISTS commandes;
DROP TABLE IF EXISTS produits;
DROP TABLE IF EXISTS clients;

CREATE TABLE clients (
    customer_id     VARCHAR(10) PRIMARY KEY,
    first_name      VARCHAR(50),
    last_name       VARCHAR(50),
    email           VARCHAR(100),
    city            VARCHAR(50)
);

CREATE TABLE produits (
    product_id      VARCHAR(10) PRIMARY KEY,
    name            VARCHAR(100),
    category        VARCHAR(50),
    price           NUMERIC(10,2) NOT NULL
);

CREATE TABLE commandes (
    order_id     VARCHAR(10) PRIMARY KEY,
    customer_id  VARCHAR(10) NOT NULL REFERENCES clients(customer_id),
    product_id   VARCHAR(10) REFERENCES produits(product_id),
    order_date   DATE,
    amount       NUMERIC(10,2) NOT NULL,
    status       VARCHAR(20)
);
"""

with engine.begin() as conn:  # begin() = validation automatique (commit)
    conn.execute(text(SQL_TABLES))

print("Tables créées")

df_clients.to_sql(
    'clients', engine, if_exists='append', index=False
)

df_produits.to_sql(
    'produits', engine, if_exists='append', index=False
)

df_commandes.to_sql(
    'commandes', engine, if_exists='append', index=False
)

print("Données écrites")