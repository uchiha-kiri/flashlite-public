"""Beijing-time potion shopping, five minutes after each shop refresh."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import unicodedata

BEIJING = timezone(timedelta(hours=8), "北京时间")
MERCHANTS = {
    "black_market": ("黑市商人", (8, 11, 14, 17, 20, 23)),
    "traveling": ("行脚商人", (12, 18)),
}
PRODUCTS = ("体力药水", "体力药水(小)", "体力药水(大)")
PURCHASE_IMPLEMENTED = True
PURCHASE_DELAY = timedelta(minutes=5)

def merchant_task(merchant):
    return {"black_market":"black_market", "traveling":"traveling_market"}[merchant]


def now_beijing():
    return datetime.now(BEIJING)

def as_beijing(value):
    if value.tzinfo is None:
        raise ValueError("Schedule requires an explicit timezone")
    return value.astimezone(BEIJING)

def is_target_product(name):
    normalized = "".join(unicodedata.normalize("NFKC", str(name)).split())
    return normalized in PRODUCTS

def default_market_config():
    return {"enabled": False}

@dataclass(frozen=True)
class Slot:
    at: datetime
    merchant: str

    @property
    def key(self):
        # Keep the refresh identity so old :00 completion records still dedupe
        # after upgrading to :05 execution.
        return f"{self.refresh_at:%Y-%m-%d}/{self.merchant}/{self.refresh_at:%H:%M}"

    @property
    def refresh_at(self):
        return self.at - PURCHASE_DELAY

    @property
    def label(self):
        return f"{self.at:%H:%M} · {MERCHANTS[self.merchant][0]}"

def day_slots(value):
    day = as_beijing(value).replace(hour=0, minute=0, second=0, microsecond=0)
    return sorted([Slot(day.replace(hour=hour)+PURCHASE_DELAY, merchant)
                   for merchant, (_, hours) in MERCHANTS.items() for hour in hours], key=lambda slot:slot.at)

def next_slot(value):
    now = as_beijing(value)
    return next(slot for slot in day_slots(now)+day_slots(now+timedelta(days=1)) if slot.at > now)

class MarketPlan:
    """Once per refresh; no replay of missed/offline slots."""
    def __init__(self, now, handled=()):
        self.cursor = as_beijing(now)
        self.handled = {key for key in handled if isinstance(key, str)}

    def poll(self, now, enabled):
        now = as_beijing(now)
        before, self.cursor = self.cursor, now
        cutoff = (now-timedelta(days=2)).strftime("%Y-%m-%d")
        self.handled = {key for key in self.handled if key[:10] >= cutoff}
        # Starting late, sleeping, disabled periods or a clock jump do not queue
        # up historical shop purchases. A short GUI timer delay is tolerated.
        if not enabled or not timedelta(0) < now-before <= timedelta(seconds=120):
            return []
        due = [slot for slot in day_slots(now) if before < slot.at <= now and slot.key not in self.handled]
        self.handled.update(slot.key for slot in due)
        return due

def planned_record(slot, observed):
    return {"slot":slot.key, "scheduled_at":slot.at.isoformat(),
            "refresh_at":slot.refresh_at.isoformat(),
            "observed_at":as_beijing(observed).isoformat(), "merchant":MERCHANTS[slot.merchant][0],
            "status":"pending", "message":"已到执行时点，尚未购买",
            "purchased":False}
