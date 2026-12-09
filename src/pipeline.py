if __package__:
    from .connexion_sql import creer_moteur
    from .etape3_lecture import Lecture
    from .etape4_nettoyage import Nettoyage
    from .etape5_ecriture import EcritureSQL
else:
    from connexion_sql import creer_moteur
    from etape3_lecture import Lecture
    from etape4_nettoyage import Nettoyage
    from etape5_ecriture import EcritureSQL


class Pipeline:
    def __init__(self, lecture: Lecture, nettoyage: Nettoyage, ecriture: EcritureSQL):
        self.lecture = lecture
        self.nettoyage = nettoyage
        self.ecriture = ecriture

    def executer(self) -> None:
        df_clients, df_commandes, df_produits = self.lecture.lire()
        df_clients, df_commandes, df_produits = self.nettoyage.nettoyer_pour_sql(
            df_clients, df_commandes, df_produits
        )
        self.ecriture.ecrire(df_clients, df_commandes, df_produits)


def main() -> None:
    engine = creer_moteur()
    pipeline = Pipeline(Lecture(), Nettoyage(), EcritureSQL(engine))
    pipeline.executer()


if __name__ == "__main__":
    main()
