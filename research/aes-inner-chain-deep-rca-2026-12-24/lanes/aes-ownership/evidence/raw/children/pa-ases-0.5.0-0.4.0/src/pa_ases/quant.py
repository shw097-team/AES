"""PoC1: deterministic synthetic market/ledger core (REQ-016).

Deliberately minimal: point-in-time bars, a fixed cost model, idempotent
orders, authoritative fill dedupe, a risk PEP and a kill switch. No broker
adapter, no live credentials, no general-purpose backtester.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from .util import PaAsesError, canonical_json, read_json, write_json


def _dec(value, places=2) -> Decimal:
    return Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


@dataclass
class Bar:
    instrument: str
    ts: str
    available_at: str
    close: Decimal
    currency: str = "TWD"
    adjusted: bool = False
    source: str = "synthetic"


@dataclass
class CostModel:
    fee_rate: Decimal = Decimal("0.001")
    slippage_bps: Decimal = Decimal("2")
    currency: str = "TWD"
    places: int = 2

    def fill_cost(self, qty: Decimal, price: Decimal) -> dict:
        gross = _dec(qty * price, self.places)
        fee = _dec(gross * self.fee_rate, self.places)
        slip = _dec(gross * self.slippage_bps / Decimal(10000), self.places)
        return {"gross": str(gross), "fee": str(fee), "slippage": str(slip),
                "net": str(_dec(gross + fee + slip, self.places)), "currency": self.currency}


@dataclass
class Order:
    key: str
    instrument: str
    qty: Decimal
    side: str = "BUY"
    limit_price: Decimal | None = None
    fills: list = field(default_factory=list)
    status: str = "NEW"


class Ledger:
    def __init__(self, cash: Decimal = Decimal("1000000")):
        self.cash = Decimal(cash)
        self.positions: dict[str, Decimal] = {}
        self.orders: dict[str, Order] = {}
        self.seen_fills: set[str] = set()
        self.events: list[dict] = []

    def submit(self, order: Order) -> dict:
        if order.key in self.orders:
            return {"code": "DUPLICATE_KEY", "order": order.key}
        self.orders[order.key] = order
        self.events.append({"type": "ORDER", "key": order.key, "instrument": order.instrument,
                            "qty": str(order.qty), "side": order.side})
        return {"code": "ACCEPTED", "order": order.key}

    def apply_fill(self, key: str, fill_id: str, qty: Decimal, price: Decimal,
                   cost: CostModel) -> dict:
        if fill_id in self.seen_fills:
            return {"code": "DUPLICATE_FILL", "fill": fill_id}
        order = self.orders.get(key)
        if order is None:
            return {"code": "UNKNOWN_ORDER", "key": key}
        self.seen_fills.add(fill_id)
        money = cost.fill_cost(qty, price)
        signed = qty if order.side == "BUY" else -qty
        self.positions[order.instrument] = self.positions.get(order.instrument, Decimal(0)) + signed
        total = Decimal(money["net"])
        self.cash = self.cash - total if order.side == "BUY" else self.cash + total
        order.fills.append({"fill_id": fill_id, "qty": str(qty), "price": str(price), **money})
        order.status = "FILLED"
        self.events.append({"type": "FILL", "key": key, "fill_id": fill_id, "qty": str(qty)})
        return {"code": "APPLIED", "fill": fill_id, **money}

    def digest(self) -> str:
        return hashlib.sha256(canonical_json(self.snapshot()).encode()).hexdigest()

    def snapshot(self) -> dict:
        return {
            "cash": str(self.cash),
            "positions": {k: str(v) for k, v in sorted(self.positions.items())},
            "orders": {k: {"status": o.status, "fills": o.fills} for k, o in sorted(self.orders.items())},
            "events": self.events,
        }


class RiskPEP:
    """Independent policy enforcement point; denies before any ledger effect."""

    def __init__(self, max_qty: Decimal, max_notional: Decimal, live_authorized: bool = False):
        self.max_qty = max_qty
        self.max_notional = max_notional
        self.live_authorized = live_authorized
        self.killed = False

    def check(self, order: Order, price: Decimal | None, has_live_key: bool = False) -> dict:
        if self.killed:
            return {"code": "KILLED", "message_zh": "已停止新單"}
        if has_live_key and not self.live_authorized:
            return {"code": "NO_LIVE_AUTH", "message_zh": "沒有實盤授權"}
        if order.qty <= 0:
            return {"code": "INVALID_QTY", "message_zh": "數量不合法"}
        if order.qty > self.max_qty:
            return {"code": "LIMIT_QTY", "message_zh": "超過數量限額"}
        if price is not None and order.qty * price > self.max_notional:
            return {"code": "LIMIT_NOTIONAL", "message_zh": "超過名目限額"}
        return {"code": "ALLOW"}


def point_in_time(bars: list[Bar], decision_at: str) -> list[Bar]:
    """Only bars already available at decision time; no clock assumptions."""
    return [b for b in bars if b.available_at <= decision_at]


def universe_asof(records: list[dict], as_of: str) -> dict:
    """Point-in-time instrument universe with explicit coverage gaps."""
    included, delisted_out, not_listed, missing = [], [], [], []
    for rec in records:
        inst = rec.get("instrument")
        listed = rec.get("listed_at") or ""
        delisted = rec.get("delisted_at")
        if listed and listed > as_of:
            not_listed.append(inst)
            continue
        if delisted and delisted <= as_of:
            delisted_out.append(inst)
            continue
        included.append(inst)
        if not rec.get("data_complete", True):
            missing.append(inst)
    return {"as_of": as_of, "included": included, "excluded_delisted": delisted_out,
            "excluded_not_listed": not_listed, "missing_data": missing,
            "coverage_complete": bool(included) and not missing,
            "note": "缺資料逐項列出，不假裝完整"}


class PaperSession:
    """Synthetic paper session: records mode and refuses live orders."""

    def __init__(self):
        self.mode = "paper"
        self.log: list[dict] = []

    def submit(self, key: str, instrument: str, qty: str, price: str) -> dict:
        self.log.append({"event": "SUBMIT", "key": key, "instrument": instrument,
                         "qty": qty, "price": price, "mode": self.mode})
        return {"code": "PAPER_ACCEPTED", "mode": self.mode}

    def live_order(self, *_args, **_kwargs) -> dict:
        self.log.append({"event": "LIVE_REFUSED", "mode": self.mode})
        return {"code": "NO_LIVE_AUTH", "mode": self.mode}

    def snapshot(self) -> dict:
        return {"mode": self.mode, "events": len(self.log), "log": list(self.log),
                "claims_paper_pass": False,
                "note": "synthetic paper only; no market data claim"}


def check_sample_windows(train, valid, holdout) -> dict:
    t0, t1 = train
    v0, v1 = valid
    h0, h1 = holdout
    ok = t1 < v0 and v1 < h0
    return {"ok": ok, "train": list(train), "valid": list(valid), "holdout": list(holdout),
            "disjoint": ok, "note": "holdout is sealed; cross-tuning is refused"}


def replay(bars: list[Bar], orders: list[dict], seed: int, version: str) -> dict:
    """Deterministic replay: same data/seed/version => same digest."""
    ledger = Ledger()
    for spec in orders:
        order = Order(key=spec["key"], instrument=spec["instrument"], qty=Decimal(spec["qty"]),
                      side=spec.get("side", "BUY"))
        ledger.submit(order)
        ledger.apply_fill(order.key, spec["fill_id"], Decimal(spec["qty"]),
                          Decimal(spec["price"]), CostModel())
    payload = {"seed": seed, "version": version,
               "bars": [[b.instrument, b.ts, b.available_at, str(b.close)] for b in bars],
               "ledger": ledger.snapshot()}
    return {"digest": hashlib.sha256(canonical_json(payload).encode()).hexdigest(),
            "ledger": ledger.snapshot()}


class QuantState:
    """Small durable state for restart/replay tests (no live effects)."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.data = read_json(self.path) if self.path.is_file() else {"kill": False, "orders": {}, "fills": []}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_json(self.path, self.data)

    def submit(self, key: str, payload: dict) -> dict:
        if self.data["kill"]:
            return {"code": "KILLED", "message_zh": "已停止新單"}
        prev = self.data["orders"].get(key)
        if prev:
            if prev.get("payload") != payload:
                raise PaAsesError("IDEMPOTENCY_CONFLICT", "同 key 不同內容")
            return {"code": "DUPLICATE", "key": key, "status": prev.get("status")}
        self.data["orders"][key] = {"payload": payload, "status": "INTENDED"}
        self.save()
        return {"code": "ACCEPTED", "key": key}

    def instruct_fill(self, key: str, fill_id: str, qty: str) -> dict:
        if key not in self.data["orders"]:
            return {"code": "UNKNOWN_ORDER"}
        self.data["orders"][key]["status"] = "UNKNOWN"
        self.save()
        return {"code": "PENDING"}

    def confirm(self, key: str, fill_id: str, qty: str) -> dict:
        if key not in self.data["orders"]:
            return {"code": "UNKNOWN_ORDER", "key": key}
        if any(f["fill_id"] == fill_id for f in self.data["fills"]):
            return {"code": "DUPLICATE_FILL"}
        self.data["fills"].append({"fill_id": fill_id, "key": key, "qty": qty})
        self.data["orders"][key]["status"] = "OBSERVED"
        self.save()
        return {"code": "APPLIED", "fill_id": fill_id}

    def kill(self):
        self.data["kill"] = True
        self.save()


def redact(text: str, markers: list[str]) -> str:
    for marker in markers:
        text = text.replace(marker, "***")
    return text


class SummaryView:
    """Read-only projection of the quant ledger for other domains."""

    def __init__(self, ledger: Ledger):
        self._summary = {
            "cash": str(ledger.cash),
            "positions": {k: str(v) for k, v in ledger.positions.items()},
            "fill_count": len(ledger.seen_fills),
        }

    def get(self, key: str, default=None):
        return self._summary.get(key, default)

    def as_dict(self) -> dict:
        return dict(self._summary)

    def write_ledger(self, *args, **kwargs):
        raise PaAsesError("DENIED_READONLY", "語意域不可寫入量化帳本")
