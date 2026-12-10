import pandas as pd
from tools import get_engine, marquer, separer, upsert
import logging

logging.basicConfig(
    filename="pipeline_logs.txt",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    filemode="a",
    encoding="utf-8"
)
engine = get_engine()

def traiter_magasins(engine):

    # on importe les données
    df_magasins = pd.read_excel('data/magasins.xlsx')

    # on initialise le df_rejets
    lues = len(df_magasins)
    df_magasins["raison_rejet"] = ""

    # nettoyage espaces et mise en majuscule pour store_id
    df_magasins['nom_magasin'] = df_magasins['nom_magasin'].str.strip()
    df_magasins['store_id'] = df_magasins['store_id'].str.strip().str.upper()

    # separation des horaires avec h_ouverture + h_fermture
    df_magasins['heure_ouverture'] = df_magasins['horaires'].str[:2]
    df_magasins['heure_fermeture'] = df_magasins['horaires'].str[3:]
    # on enleve les H et on passe en int
    df_magasins['heure_ouverture'] = df_magasins[
        'heure_ouverture'].astype("string").str.replace(r"\D", "", regex=True).astype("Int64")
    df_magasins['heure_fermeture'] = df_magasins[
        'heure_fermeture'].astype("string").str.replace(r"\D", "", regex=True).astype("Int64")

    # separation des elements de l'adresse. cible : adresse + zipcode + ville + dpt
    df_magasins[["numero", "rue", "code_postal", "ville"]] = df_magasins["adresse"].str.extract(
        r"^\s*(\d+)\s+(.*?)\s*,\s*(?:(\d{5})\s+)?(.+?)\s*$")
    df_magasins['ville'] = df_magasins['ville'].str.strip().str.capitalize()

    df_magasins["adresse"] = (
            df_magasins["numero"].astype("string").fillna("").str.strip()
            + " " +
            df_magasins["rue"].fillna("").str.strip()
    ).str.strip()


    # on mappe la ville et le cp pour remplir les cp manquants
    mapping_cp = df_magasins.dropna(subset=["code_postal"]).drop_duplicates(
        subset=["ville"]).set_index("ville")["code_postal"].to_dict()

    # remplissage des zipcodes manquants
    df_magasins["code_postal"] = df_magasins["code_postal"].fillna(df_magasins["ville"].map(mapping_cp))

    marquer(df_magasins, df_magasins["code_postal"].isna(), "adresse sans code postal")

    # creation de la variable departement
    df_magasins["departement"] = df_magasins["code_postal"].astype("string").str.zfill(5).str[:2]

    # on nettoie description (" ; " -> ', ')
    df_magasins["description"] = df_magasins["description"].str.replace(r"\s*[,;]\s*", ", ", regex=True).str.strip()

    # on nettoie les colonnes manager
    colonnes = ["manager", "manager_adjoint"]
    df_magasins[colonnes] = df_magasins[colonnes].replace(r"^\s*$", pd.NA, regex=True)
    df_magasins["manager"] = df_magasins["manager"].fillna(df_magasins["manager_adjoint"])
    df_magasins["manager_adjoint"] = df_magasins["manager_adjoint"].fillna(df_magasins["manager"])

    # on nettoie superficie_m2
    df_magasins["superficie_m2"] = df_magasins["superficie_m2"].astype("string").str.split("m").str[0].str.strip()
    df_magasins["superficie_m2"] = pd.to_numeric(df_magasins["superficie_m2"], errors="coerce")
    marquer(df_magasins,
            df_magasins["superficie_m2"].isna() | (df_magasins["superficie_m2"] <= 0), "superficie invalide")

    # on cree la colonne 'responsable'
    df_magasins['responsable'] = df_magasins['manager']

    # on convertit date_maj en datetime
    df_magasins['date_maj'] = pd.to_datetime(df_magasins['date_maj'], format="%Y-%m-%d")

    colonnes_a_ecrire = [
        'store_id', 'nom_magasin', 'adresse', 'code_postal', 'departement', 'ville',
        'description', 'heure_ouverture', 'heure_fermeture', 'jours_ouverture', 'manager',
        'manager_adjoint', 'responsable', 'superficie_m2', 'date_maj'
    ]

    for dept in ['75', '77', '78', '91', '92', '93', '94']:
        df_magasins.loc[df_magasins['departement'] == dept, 'heure_ouverture'] = 7
        df_magasins.loc[df_magasins['departement'] == dept, 'heure_fermeture'] = 20
        df_magasins.loc[df_magasins['departement'] == dept, 'jours_ouverture'] = 'lundi-samedi'

    df_magasins = df_magasins.sort_values("date_maj")
    marquer(df_magasins, df_magasins.duplicated(
        "store_id", keep="last"), "doublon : version plus ancienne")

    # séparer lignes valides et lignes rejetées
    valides, rejets = separer(df_magasins, "magasins.xlsx", "store_id")

    # Exporter les rejets
    rejets.to_csv("rejets_stores.csv", index=False, sep=";", encoding="utf-8-sig")

    # Insertion et mise à jour en base
    valides = valides[colonnes_a_ecrire].copy()
    inserees, mises_a_jour = upsert(engine, valides, "stores", ["store_id"])

    stats = {
        "source": "stores",
        "lues": lues,
        "rejetees": len(rejets),
        "inserees": inserees,
        "mises_a_jour": mises_a_jour
    }

    # Écriture des logs
    logging.info(
        f"STORES | Lues : {lues} | "
        f"Rejetées : {len(rejets)} | "
        f"Insérées : {inserees} | "
        f"Mises à jour : {mises_a_jour}"
    )

    # Détail des motifs de rejet
    for raison, nombre in rejets["raison"].value_counts().items():
        logging.warning(f"STORES | {raison} : {nombre}")

    return stats, rejets

if __name__ == "__main__":
    stats, rejets = traiter_magasins(get_engine())
    print(stats)
    print(rejets["raison"].value_counts())
