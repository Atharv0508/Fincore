import enum

from sqlalchemy import Enum


class UserRole(enum.StrEnum):
    OWNER = "owner"
    ACCOUNTANT = "accountant"
    VIEWER = "viewer"


class Environment(enum.StrEnum):
    SANDBOX = "sandbox"
    LIVE = "live"


class ConnectionStatus(enum.StrEnum):
    ACTIVE = "active"
    ERROR = "error"
    DISCONNECTED = "disconnected"


class EventSource(enum.StrEnum):
    WEBHOOK = "webhook"
    SYNC = "sync"


class ReconStatus(enum.StrEnum):
    UNPAID = "unpaid"
    PARTIAL = "partial"
    PAID = "paid"
    EXCEPTION = "exception"


class MatchType(enum.StrEnum):
    EXACT = "exact"
    FUZZY = "fuzzy"
    AI_SUGGESTED = "ai_suggested"
    MANUAL = "manual"


class MatchStatus(enum.StrEnum):
    SUGGESTED = "suggested"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


class ActorType(enum.StrEnum):
    USER = "user"
    SYSTEM = "system"
    AI = "ai"


def enum_col(e: type[enum.StrEnum]) -> Enum:
    """Store enums as VARCHAR (not native PG enums) so migrations stay simple."""
    return Enum(e, native_enum=False, length=32, values_callable=lambda x: [m.value for m in x])
