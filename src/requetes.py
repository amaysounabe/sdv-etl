import pandas as pd
from sqlalchemy import text

if __package__:
    from .connexion_sql import creer_moteur
else:
    from connexion_sql import creer_moteur

engine = creer_moteur()

requetes = {
    "Nombre de lignes par table": """
        SELECT 'clients' AS table_name, COUNT(*) AS nb FROM clients
        UNION ALL SELECT 'commandes', COUNT(*) FROM commandes
        UNION ALL SELECT 'produits', COUNT(*) FROM produits
    """,
    "Aperçu des commandes avec le client": """
        SELECT o.order_id, o.order_date, o.amount, c.first_name, c.last_name, c.city
        FROM commandes o JOIN clients c ON c.customer_id = o.customer_id
        ORDER BY o.order_id
    """,
    "Chiffre d'affaires par ville": """
        SELECT c.city, COUNT(*) AS nb_commandes, SUM(o.amount) AS chiffre_affaires
        FROM commandes o JOIN clients c ON c.customer_id = o.customer_id
        GROUP BY c.city ORDER BY chiffre_affaires DESC
    """,
    "Panier moyen par client": """
        SELECT customer_id, COUNT(*) AS nb_commandes, ROUND(AVG(amount), 2) AS panier_moyen
        FROM commandes GROUP BY customer_id ORDER BY panier_moyen DESC
    """,
    "Clients sans commande": """
        SELECT c.customer_id, c.first_name, c.last_name
        FROM clients c LEFT JOIN commandes o ON o.customer_id = c.customer_id
        WHERE o.order_id IS NULL
    """,
    "Produits les plus vendus": """
        SELECT p.name, COUNT(*) AS nb_ventes, SUM(o.amount) AS ca
        FROM commandes o JOIN produits p ON p.product_id = o.product_id
        GROUP BY p.name ORDER BY nb_ventes DESC
    """,
}

for titre, sql in requetes.items():
    print(f"\n--- {titre} ---")
    print(pd.read_sql(text(sql), engine))
