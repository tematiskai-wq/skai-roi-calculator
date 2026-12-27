"""Incremental economics of video analytics. Amounts use the caller's currency."""

import json
from dataclasses import dataclass
from math import ceil, inf
from pathlib import Path


MODEL = json.loads((Path(__file__).parent / "web" / "model.json").read_text(encoding="utf-8"))
PRESETS = {group["name"]: group for group in MODEL["groups"]}
DEFAULT_FLEET = {name: group["qty"] for name, group in PRESETS.items()}


def video_tariff(exchange_rate=1.0):
    """Fixed RUB amounts per vehicle. Keep out of user settings and exports."""
    return MODEL["videoKit"] * exchange_rate, MODEL["videoMonthly"] * exchange_rate


def expected_accidents(preset, vehicles):
    """Scale the expected count, keeping fractional events until presentation."""
    return preset["per100"] * vehicles / 100


def resize_fleet(quantities, count):
    """Allocate whole vehicles by largest remainder, always using the last manual mix."""
    weight = sum(quantities.values())
    if not weight:
        quantities, weight = DEFAULT_FLEET, sum(DEFAULT_FLEET.values())
    parts = {k: divmod(n * count, weight) for k, n in quantities.items()}
    left = count - sum(n for n, _ in parts.values())
    extra = sorted(parts, key=lambda k: -parts[k][1])[:left]
    return {k: n + (k in extra) for k, (n, _) in parts.items()}


def fleet_estimate(quantities):
    """Annual direct damage, expected accident count and distance for the entered mix."""
    damage, accidents, distance = 0, 0, 0
    for key, qty in quantities.items():
        group = PRESETS[key]
        events = expected_accidents(group, qty)
        damage += events * group["accident_cost"]
        accidents += events
        distance += group["mileage"] * qty
    return damage, accidents, distance


def indirect_per_incident(days, driver, daily_loss, hourly, exchange=1):
    amount = days * (driver / MODEL["workingDays"] + daily_loss) + MODEL["reviewHours"] * hourly
    return round(amount / exchange) * exchange


@dataclass(frozen=True)
class VideoCase:
    vehicles: int
    annual_exposure: float  # driver-attributable losses including selected risks
    initial: float
    monthly: float
    months: int

    @property
    def cost(self):
        return self.initial + self.months * self.monthly

    @property
    def annual_target(self):
        return 12 * self.cost / self.months

    @property
    def threshold(self):
        if not self.cost:
            return 0.0
        return self.annual_target / self.annual_exposure if self.annual_exposure else inf

    def net(self, reduction):
        return self.annual_exposure * reduction * self.months / 12 - self.cost

    def required_unit_damage(self, share_pct, reduction_pct):
        """Break-even annual damage per vehicle before attribution, rounded up."""
        if not (self.vehicles and share_pct and reduction_pct):
            return None
        return ceil(self.cost * 12 * 10_000 / (self.vehicles * self.months * share_pct * reduction_pct))

    def payback(self, reduction):
        monthly_net = self.annual_exposure * reduction / 12 - self.monthly
        return self.initial / monthly_net if monthly_net > 0 else inf


def scenarios(base, spread):
    return (
        ("Консервативный", max(0, base - spread)),
        ("Базовый", base),
        ("Оптимистичный", min(1, base + spread)),
    )


def group_cases(fleet, fault, scoring, initial, monthly, months, reduction,
                *, indirect=0, severe_per_km=0):
    """Compare every active group at identical unit prices, holding scoring fixed."""
    groups = []
    for name, params in fleet.items():
        qty = params["qty"]
        if not qty:
            continue
        distance = qty * params["mileage"]
        accidents = params["accidents_year"]
        damage = accidents * (params["accident_cost"] + indirect)
        residual = 1 - scoring["acc_eff"] if name in scoring.get("groups", ()) else 1
        severe = distance * severe_per_km
        case = VideoCase(qty, (damage * residual + severe) * fault, qty * initial, qty * monthly, months)
        groups.append((name, case, distance, accidents, damage + severe))
    return sorted(groups, key=lambda group: group[1].net(reduction) / group[1].vehicles, reverse=True)


def rollout(groups, reduction, delay):
    """First group now, others after delay. No costs or savings before connection."""
    initial = cost = benefit = 0
    for index, (_, case, *_) in enumerate(groups):
        active = case.months - (delay if index else 0)
        if active > 0:
            initial += case.initial if not index or not delay else 0
            cost += case.initial + case.monthly * active
            benefit += case.annual_exposure * reduction * active / 12
    return initial, cost, benefit - cost


def normalized(distance, accidents, damage):
    if distance <= 0:
        return None
    return accidents * 1_000_000 / distance, damage * 1_000_000 / distance


def dispatcher_budget(salary, positions, accidents, annual_fines):
    # Allocate administration first. Only the unused payroll can be saved again
    # through a staffing change. Scale task costs down if hours exceed capacity.
    hours = accidents * MODEL["reviewHours"] + annual_fines * 0.5
    capacity = positions * MODEL["workingHours"] * 12
    hourly = salary / MODEL["workingHours"] * (min(1, capacity / hours) if hours else 1)
    return hourly, max(0, salary * positions - hourly * hours / 12)
