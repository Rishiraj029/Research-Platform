from collections.abc import Iterator

from fastapi import Depends

from app.config import Settings
from app.graph.connection import Neo4jConnection


def get_settings() -> Settings:
    return Settings()


def get_connection(settings: Settings = Depends(get_settings)) -> Iterator[Neo4jConnection]:
    connection = Neo4jConnection(settings)
    try:
        yield connection
    finally:
        connection.close()
