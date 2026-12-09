from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


def creer_moteur() -> Engine:
    return create_engine(
        "postgresql+psycopg2://adrien:E9EJ9psQs47m2e@127.0.0.1:5433/testdb"
    )
