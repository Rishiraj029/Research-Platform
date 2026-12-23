from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.dependencies import get_connection
from app.graph.connection import Neo4jConnection

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    api: str
    neo4j: str


@router.get("/health", response_model=HealthResponse)
def health(connection: Neo4jConnection = Depends(get_connection)) -> HealthResponse:
    neo4j_status = "ok" if connection.is_reachable() else "unreachable"
    status = "ok" if neo4j_status == "ok" else "degraded"
    return HealthResponse(status=status, api="ok", neo4j=neo4j_status)
