import pandas as pd

if __package__:
    from .etape3_lecture import Lecture
else:
    from etape3_lecture import Lecture


class Nettoyage:
    @staticmethod
    def nettoyer_clients(df_clients: pd.DataFrame) -> pd.DataFrame:
        df_clients['email'] = df_clients['email'].str.strip().str.lower()
        df_clients['first_name'] = df_clients['first_name'].str.strip()
        df_clients['last_name'] = df_clients['last_name'].str.strip()
        df_clients['email'] = df_clients['email'].fillna(
            df_clients['first_name'].str.lower() + '.' +
            df_clients['last_name'].str.lower() + '@mail.com'
        )

        df_clients = df_clients.drop_duplicates(subset=df_clients.columns.drop('customer_id'))
        df_clients['city'] = df_clients['city'].str.strip().str.capitalize()
        return df_clients

    @staticmethod
    def nettoyer_commandes(df_commandes: pd.DataFrame) -> pd.DataFrame:
        df_commandes['order_date'] = pd.to_datetime(df_commandes['order_date'])
        df_commandes['amount'] = pd.to_numeric(df_commandes['amount'], errors='coerce').fillna(0)
        return df_commandes

    @staticmethod
    def nettoyer_produits(df_produits: pd.DataFrame) -> pd.DataFrame:
        df_produits = df_produits.drop_duplicates(subset='product_id')
        df_produits['price'] = pd.to_numeric(df_produits['price'], errors='coerce')
        df_produits['price'] = df_produits['price'].fillna(df_produits['price'].mean())
        return df_produits

    def nettoyer_pour_sql(
        self,
        df_clients: pd.DataFrame,
        df_commandes: pd.DataFrame,
        df_produits: pd.DataFrame,
    ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        df_clients = self.nettoyer_clients(df_clients)

        df_commandes = df_commandes.drop_duplicates(subset=['order_id'])
        df_commandes = self.nettoyer_commandes(df_commandes)
        df_commandes = df_commandes[
            df_commandes['customer_id'].isin(df_clients['customer_id'])
        ]

        df_produits = self.nettoyer_produits(df_produits)
        return df_clients, df_commandes, df_produits


def main() -> None:
    df_clients, df_commandes, df_produits = Lecture().lire()
    nettoyage = Nettoyage()
    df_clients = nettoyage.nettoyer_clients(df_clients)
    df_commandes = nettoyage.nettoyer_commandes(df_commandes)
    df_produits = nettoyage.nettoyer_produits(df_produits)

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


if __name__ == "__main__":
    main()
