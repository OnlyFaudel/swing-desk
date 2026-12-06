"""The Galápagos lab's broker: the second Alpaca PAPER account only (Faudel, Dec 2 2026: "Islands use paper keys only,
can never touch a real-money account, and can never change the main book's rules or code").

- Keys: ALPACA_LAB_KEY / ALPACA_LAB_SECRET, never the main account's. Every call goes to Alpaca's paper address; there is
  no setting that points it anywhere else.
- Before any order it checks the last key test (keycheck.lab_ok): a key that the live endpoint accepted, a live-style key,
  the main account's key or keys that open the main account are refused there, and the lab places nothing.
- Market orders by notional (buys) and by quantity (sells), DAY orders, a unique client id per order. Islands never fetch
  prices here (Alpaca's free data limit counts per login): they use the bot's own data.
- A sell never goes past what the account holds (sell_held; the morning run keeps its own count): on a paper account a
  sell with nothing behind it would open a short. Share counts are cut to 9 decimals, never rounded up (Dec 6 2026).
"""
import math
import os
import uuid

PAPER_URL = "https://paper-api.alpaca.markets"


class LabRefused(Exception):
    pass


def keys():
    k, s = (os.environ.get("ALPACA_LAB_KEY") or "").strip(), (os.environ.get("ALPACA_LAB_SECRET") or "").strip()
    return (k, s) if k and s else (None, None)


class LabBroker:
    name = "lab-paper"

    def __init__(self, st):
        import keycheck
        k, s = keys()
        if not k:
            raise LabRefused("the lab's keys aren't set (ALPACA_LAB_KEY, ALPACA_LAB_SECRET)")
        if k == (os.environ.get("ALPACA_KEY") or "").strip():
            raise LabRefused("the lab key is the main account's key")
        if k.upper().startswith("AK"):
            raise LabRefused("a live-style key (paper keys start with PK)")
        if not keycheck.lab_ok(st):
            raise LabRefused("the lab's last key test didn't pass (or found a live key)")
        from alpaca.trading.client import TradingClient
        self.c = TradingClient(k, s, paper=True)  # paper=True: Alpaca's paper address, always

    def account(self):
        a = self.c.get_account()
        return {"cash": float(a.cash), "equity": float(a.equity), "status": str(a.status), "blocked": bool(a.trading_blocked)}

    def positions(self):
        return {p.symbol: float(p.qty) for p in self.c.get_all_positions()}

    def values(self):
        """{symbol: what the account's shares are worth}, for the evening's check of the books against the account."""
        return {p.symbol: abs(float(p.market_value or 0)) for p in self.c.get_all_positions()}

    def _submit(self, req):
        o = self.c.submit_order(req)
        return {"id": str(o.id), "symbol": o.symbol, "side": o.side.value, "status": o.status.value,
                "client_id": o.client_order_id}

    def market_buy(self, t, notional, island):
        from alpaca.trading.requests import MarketOrderRequest
        from alpaca.trading.enums import OrderSide, TimeInForce
        return self._submit(MarketOrderRequest(symbol=t, notional=round(float(notional), 2), side=OrderSide.BUY,
                                               time_in_force=TimeInForce.DAY, client_order_id=cid(island)))

    def market_sell(self, t, qty, island):
        from alpaca.trading.requests import MarketOrderRequest
        from alpaca.trading.enums import OrderSide, TimeInForce
        return self._submit(MarketOrderRequest(symbol=t, qty=shares(qty), side=OrderSide.SELL,
                                               time_in_force=TimeInForce.DAY, client_order_id=cid(island)))

    def sell_held(self, t, qty, island):
        """A market sell of at most what the account holds; refused when it holds none."""
        q = min(float(qty), float(self.positions().get(t, 0.0)))
        if shares(q) <= 0:
            raise LabRefused(f"the lab account holds no {t}: nothing sold")
        return self.market_sell(t, q, island)

    def fills(self, after):
        """Filled orders since `after` (aware datetime): [{id, client_id, symbol, side, qty, price, at}]."""
        from alpaca.trading.requests import GetOrdersRequest
        from alpaca.trading.enums import QueryOrderStatus
        out = []
        for o in self.c.get_orders(GetOrdersRequest(status=QueryOrderStatus.CLOSED, after=after, limit=500)):
            if o.filled_at and float(o.filled_qty or 0) > 0:
                out.append({"id": str(o.id), "client_id": o.client_order_id, "symbol": o.symbol, "side": o.side.value,
                            "qty": float(o.filled_qty), "price": float(o.filled_avg_price),
                            "at": o.filled_at.astimezone().strftime("%Y-%m-%d %H:%M")})
        return out


def shares(qty):
    """A share count Alpaca accepts: 9 decimals, cut and never rounded up (a count rounded up past the holding is refused)."""
    return math.floor(float(qty) * 1e9 + 1e-6) / 1e9


def cid(island):
    """gp-<island>-<random>: the island is in every order's id, so a fill always maps back to its book."""
    return f"gp-{str(island)[:30]}-{uuid.uuid4().hex[:8]}"


def island_of(client_id):
    c = str(client_id or "")
    if not c.startswith("gp-"):
        return None
    return c[3:].rsplit("-", 1)[0]
