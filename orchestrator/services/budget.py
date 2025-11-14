from datetime import datetime, timezone

class Budget:
    def __init__(self, daily_usd_cap: float):
        self.daily_usd_cap = daily_usd_cap
        self.spent_usd = 0.0
        self.day = datetime.now(timezone.utc).date()

    def _rollover(self):
        now_day = datetime.now(timezone.utc).date()
        if now_day != self.day:
            self.spent_usd = 0.0
            self.day = now_day

    def ensure_not_exceeded(self):
        self._rollover()
        if self.spent_usd >= self.daily_usd_cap:
            raise RuntimeError("Budget cap reached; stopping per‑token calls")

    def account_for_tokens(self, estimated_input: int, estimated_output: int, usd_per_million: float):
        self._rollover()
        tokens = estimated_input + estimated_output
        self.spent_usd += (tokens / 1_000_000.0) * usd_per_million

