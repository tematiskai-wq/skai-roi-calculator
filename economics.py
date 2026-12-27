"""Incremental economics of video analytics. Amounts use the caller's currency."""

from dataclasses import dataclass
from math import inf


@dataclass(frozen=True)
class VideoCase:
    vehicles: int
    annual_exposure: float  # driver-attributable direct damage left after scoring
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

    def payback(self, reduction):
        monthly_net = self.annual_exposure * reduction / 12 - self.monthly
        return self.initial / monthly_net if monthly_net > 0 else inf


def scenarios(base, spread):
    return (
        ("Консервативный", max(0, base - spread)),
        ("Базовый", base),
        ("Оптимистичный", min(1, base + spread)),
    )


def group_cases(fleet, fault, scoring, initial, monthly, months, reduction):
    """Compare every active group at identical unit prices, holding scoring fixed."""
    groups = []
    for name, params in fleet.items():
        qty = params["qty"]
        if not qty:
            continue
        distance = qty * params["mileage"]
        accidents = params["accidents_year"]
        damage = accidents * params["accident_cost"]
        residual = 1 - scoring["acc_eff"] if name in scoring.get("groups", ()) else 1
        case = VideoCase(qty, damage * fault * residual, qty * initial, qty * monthly, months)
        groups.append((name, case, distance, accidents, damage))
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
    hours = accidents * 8 + annual_fines * 0.5
    capacity = positions * 168 * 12
    hourly = salary / 168 * (min(1, capacity / hours) if hours else 1)
    return hourly, max(0, salary * positions - hourly * hours / 12)
