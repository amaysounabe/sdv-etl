import pandas as pd
import sys

path_clients = 'data/clients.xlsx'
path_commandes = 'data/commandes.csv'
path_produits = 'data/produits.json'

df_clients = pd.read_excel(path_clients)
df_commandes = pd.read_csv(path_commandes)
df_produits = pd.read_json(path_produits)

for nom, df in {"clients": df_clients, "commandes": df_commandes, "produits": df_produits}.items():
    print(f"\n###### {nom.upper()} ######")
    print("Dimensions: ", df.shape)
    print("Colonnes :", list(df.columns))
    print("\nTypes :")
    print(df.dtypes)
    print("\nValeurs manquantes :")
    print(df.isna().sum())
    print("\nStatistiques descriptives :")
    print(df.describe(include="all"))