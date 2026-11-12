from dataclasses import dataclass
from time import monotonic


class ImportTimedOut(ValueError):
    pass


@dataclass(frozen=True)
class ImportBudget:
    expires_at: float

    @classmethod
    def start(cls, seconds: float):
        return cls(monotonic() + seconds)

    def remaining(self) -> float:
        remaining = self.expires_at - monotonic()
        if remaining <= 0:
            raise ImportTimedOut("Import time budget exceeded")
        return remaining
