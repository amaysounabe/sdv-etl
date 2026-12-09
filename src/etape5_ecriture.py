from pandas import DataFrame
from sqlalchemy import text
from sqlalchemy.engine import Engine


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


class EcritureSQL:
    def __init__(self, engine: Engine):
        self.engine = engine

    def ecrire(
        self, df_clients: DataFrame, df_commandes: DataFrame, df_produits: DataFrame
    ) -> None:
        with self.engine.begin() as conn:  # begin() = validation automatique (commit)
            conn.execute(text(SQL_TABLES))

        print("Tables créées")

        df_clients.to_sql(
            'clients', self.engine, if_exists='append', index=False
        )

        df_produits.to_sql(
            'produits', self.engine, if_exists='append', index=False
        )

        df_commandes.to_sql(
            'commandes', self.engine, if_exists='append', index=False
        )

        print("Données écrites")
