from pathlib import Path

import pandas as pd


class Lecture:
    def __init__(self, dossier_donnees: Path = Path("data")):
        self.dossier_donnees = dossier_donnees

    def lire(self) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        df_clients = pd.read_excel(self.dossier_donnees / "clients.xlsx")
        df_commandes = pd.read_csv(self.dossier_donnees / "commandes.csv")
        df_produits = pd.read_json(self.dossier_donnees / "produits.json")
        return df_clients, df_commandes, df_produits


def main() -> None:
    df_clients, df_commandes, df_produits = Lecture().lire()
    for nom, df in (("clients", df_clients), ("commandes", df_commandes), ("produits", df_produits)):
        print(f"\n###### {nom.upper()} ######")
        print("Dimensions: ", df.shape)
        print("Colonnes :", list(df.columns))
        print("\nTypes :")
        print(df.dtypes)
        print("\nValeurs manquantes :")
        print(df.isna().sum())
        print("\nStatistiques descriptives :")
        print(df.describe(include="all"))


if __name__ == "__main__":
    main()
