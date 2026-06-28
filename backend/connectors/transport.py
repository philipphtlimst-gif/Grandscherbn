"""ÖBB-Verbindungssuche via pyHafas + Motorrad-Routing via OSRM."""
import httpx
from datetime import datetime
from backend.connectors.base import Connector, SyncResult
from backend.config import settings

OSRM_BASE = "https://router.project-osrm.org/route/v1/driving"


class TransportConnector(Connector):
    name = "transport"

    def __init__(self):
        self.enabled = settings.enable_transport

    async def health_check(self) -> bool:
        return self.enabled

    async def sync(self) -> SyncResult:
        return SyncResult(connector=self.name, status="ok", items_synced=0)

    async def search_oebb(self, origin: str, destination: str, dt: datetime) -> dict:
        """Suche ÖBB-Verbindungen via Hafas."""
        try:
            import pyhafas
            from pyhafas import HafasClient
            from pyhafas.profile import OebbProfile

            client = HafasClient(OebbProfile())
            locations_from = client.locations(origin)
            locations_to = client.locations(destination)
            if not locations_from or not locations_to:
                return {"error": "Ort nicht gefunden"}

            journeys = client.journeys(
                origin=locations_from[0],
                destination=locations_to[0],
                date=dt,
                max_journeys=5,
            )
            results = []
            for j in journeys:
                legs = []
                for leg in j.legs:
                    legs.append({
                        "departure": leg.departure.isoformat() if leg.departure else None,
                        "arrival": leg.arrival.isoformat() if leg.arrival else None,
                        "origin": leg.origin.name if leg.origin else "",
                        "destination": leg.destination.name if leg.destination else "",
                        "line": leg.name or "Walk",
                    })
                results.append({"legs": legs})
            return {"journeys": results}
        except ImportError:
            return {"error": "pyHafas nicht installiert. Installiere mit: pip install pyhafas"}
        except Exception as e:
            return {"error": str(e)}

    async def route_motorcycle(self, from_lon: float, from_lat: float, to_lon: float, to_lat: float) -> dict:
        """Motorrad-Route via OSRM (kostenlos, kein Key nötig)."""
        url = f"{OSRM_BASE}/{from_lon},{from_lat};{to_lon},{to_lat}?overview=false"
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.get(url)
                data = r.json()
                if data.get("code") == "Ok":
                    route = data["routes"][0]
                    return {
                        "distance_km": round(route["distance"] / 1000, 1),
                        "duration_min": round(route["duration"] / 60),
                    }
                return {"error": data.get("code", "Unbekannter Fehler")}
        except Exception as e:
            return {"error": str(e)}
