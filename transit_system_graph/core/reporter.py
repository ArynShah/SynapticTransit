"""Local deterministic daily telemetry reporter (no external API dependencies)."""


class DailyReporter:
    """Aggregates per-day network telemetry into concise operational briefings."""

    def __init__(self):
        self.daily_stats = {
            "total_satisfaction": 0.0,
            "total_cost": 0.0,
            "peak_congestion": 0.0,
            "samples": 0,
        }
        self.last_report = "Waiting for end of Day 1 to generate the first daily telemetry summary."
        self.report_history = []
        self.is_loading = False

    def reset(self):
        self.daily_stats = {
            "total_satisfaction": 0.0,
            "total_cost": 0.0,
            "peak_congestion": 0.0,
            "samples": 0,
        }
        self.last_report = "Waiting for end of Day 1 to generate the first daily telemetry summary."
        self.report_history.clear()
        self.is_loading = False

    def log_step(self, sat: float, cost: float, congestion: float):
        self.daily_stats["total_satisfaction"] += sat
        self.daily_stats["total_cost"] += cost
        self.daily_stats["peak_congestion"] = max(self.daily_stats["peak_congestion"], congestion)
        self.daily_stats["samples"] += 1

    def generate_report(self, day_num: int, ai_balance: float, system_name: str, agent_name: str):
        if self.daily_stats["samples"] == 0:
            return
        avg_sat = self.daily_stats["total_satisfaction"] / self.daily_stats["samples"]
        avg_cost = self.daily_stats["total_cost"] / self.daily_stats["samples"]
        peak = self.daily_stats["peak_congestion"]
        self.daily_stats = {
            "total_satisfaction": 0.0,
            "total_cost": 0.0,
            "peak_congestion": 0.0,
            "samples": 0,
        }

        focus = (
            "cost efficiency"
            if ai_balance < 0.4
            else ("rider satisfaction" if ai_balance > 0.6 else "balanced cost/service trade-off")
        )
        if peak > 1.1:
            cong_note = (
                f"Peak corridor load hit {peak:.2f}x capacity, flagging rush-hour bottlenecks "
                "that benefit from increased peak headways."
            )
        elif peak > 0.8:
            cong_note = (
                f"Peak corridor load reached {peak:.2f}x capacity — elevated demand with stable throughput."
            )
        else:
            cong_note = (
                f"Peak corridor load remained at {peak:.2f}x capacity, leaving headroom to trim off-peak fleet cost."
            )

        self.last_report = (
            f"Day {day_num} Telemetry ({system_name} · {agent_name}): "
            f"Averaged {avg_sat:.1f}% satisfaction at ${int(avg_cost):,}/hr under a {focus} objective. "
            f"{cong_note}"
        )
        self.report_history.append((day_num, self.last_report))
