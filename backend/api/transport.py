from fastapi import APIRouter, Query
from datetime import datetime
from backend.connectors.transport import TransportConnector

router = APIRouter(prefix="/api/transport", tags=["transport"])
_conn = TransportConnector()


@router.get("/search")
async def search(
    origin: str = Query(...),
    destination: str = Query(...),
    datetime_str: str = Query(None, alias="datetime"),
):
    dt = datetime.fromisoformat(datetime_str) if datetime_str else datetime.now()
    return await _conn.search_oebb(origin, destination, dt)


@router.get("/route")
async def motorcycle_route(
    from_lon: float = Query(...),
    from_lat: float = Query(...),
    to_lon: float = Query(...),
    to_lat: float = Query(...),
):
    return await _conn.route_motorcycle(from_lon, from_lat, to_lon, to_lat)
