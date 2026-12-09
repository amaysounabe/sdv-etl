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

df_commandes['order_date'] = pd.to_datetime(df_commandes['order_date'])
df_commandes['amount'] = pd.to_numeric(df_commandes['amount'], errors='coerce').fillna(0)

df_produits = df_produits.drop_duplicates(subset='product_id')
df_produits['price'] = pd.to_numeric(df_produits['price'], errors='coerce')
df_produits['price'] = df_produits['price'].fillna(df_produits['price'].mean())

nb_lus = {"clients": len(df_clients), "commandes": len(df_commandes), "produits": len(df_produits)}

print("=== CLIENTS ===")
print(df_clients.dtypes)
print('\n')
print(df_clients.isna().sum())
print('\n')
print("=== COMMANDES ===")
print(df_commandes.dtypes)
print('\n')
print(df_commandes.isna().sum())
print('\n')
print("=== PRODUITS ===")
print(df_produits.dtypes)
print('\n')
print(df_produits.isna().sum())
print('\n')
print(nb_lus)