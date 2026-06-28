from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class SyncResult:
    connector: str
    status: str = "ok"        # ok | error | skipped | disabled
    items_synced: int = 0
    error: str = ""
    ran_at: datetime = field(default_factory=datetime.utcnow)


class Connector(ABC):
    name: str = "base"
    enabled: bool = False

    @abstractmethod
    async def sync(self) -> SyncResult: ...

    @abstractmethod
    async def health_check(self) -> bool: ...

    def disabled_result(self) -> SyncResult:
        return SyncResult(connector=self.name, status="disabled")
