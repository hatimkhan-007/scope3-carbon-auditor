"""Reporting period lifecycle rules. Pure functions: no database or HTTP dependencies.

    Draft -> Data Collection -> Calculated -> Pending Review -> Approved -> Locked

Forward moves go one step at a time. Two controlled moves go back to Data Collection:
reopening a calculated period to load more data, and rejecting a period in review.
Locked is terminal; changes to a locked period are made through restatements.
"""
from app.models.enums import PeriodStatus

FORWARD_ORDER: list[PeriodStatus] = [
    PeriodStatus.DRAFT,
    PeriodStatus.DATA_COLLECTION,
    PeriodStatus.CALCULATED,
    PeriodStatus.PENDING_REVIEW,
    PeriodStatus.APPROVED,
    PeriodStatus.LOCKED,
]

# Permission required to move INTO the target status.
FORWARD_PERMISSIONS: dict[PeriodStatus, str] = {
    PeriodStatus.DATA_COLLECTION: "periods:write",
    PeriodStatus.CALCULATED: "calculations:run",
    PeriodStatus.PENDING_REVIEW: "periods:submit",
    PeriodStatus.APPROVED: "periods:approve",
    PeriodStatus.LOCKED: "periods:lock",
}

BACKWARD_PERMISSIONS: dict[tuple[PeriodStatus, PeriodStatus], str] = {
    (PeriodStatus.CALCULATED, PeriodStatus.DATA_COLLECTION): "periods:write",
    (PeriodStatus.PENDING_REVIEW, PeriodStatus.DATA_COLLECTION): "approvals:decide",
}

# Only a calculation run may mark a period as calculated.
SYSTEM_ONLY_TARGETS = {PeriodStatus.CALCULATED}

EDITABLE_STRUCTURE = {PeriodStatus.DRAFT, PeriodStatus.DATA_COLLECTION}


class LifecycleError(ValueError):
    """The requested transition is not allowed. The message is safe to show to users."""


def validate_transition(current: PeriodStatus, target: PeriodStatus, *, system: bool = False) -> str:
    """Validate a transition and return the permission needed to perform it."""
    if current == PeriodStatus.LOCKED:
        raise LifecycleError("A locked period cannot change status. Use a restatement to correct it.")
    if (current, target) in BACKWARD_PERMISSIONS:
        return BACKWARD_PERMISSIONS[(current, target)]
    position = {status: index for index, status in enumerate(FORWARD_ORDER)}
    if position[target] != position[current] + 1:
        raise LifecycleError(f"Cannot move a period from {current.value} to {target.value}.")
    if target in SYSTEM_ONLY_TARGETS and not system:
        raise LifecycleError("A period becomes calculated only when a calculation run completes.")
    return FORWARD_PERMISSIONS[target]


def can_edit_structure(status: PeriodStatus) -> bool:
    """Dates, consolidation approach and entity may only change before calculation."""
    return status in EDITABLE_STRUCTURE


def next_statuses(current: PeriodStatus) -> list[PeriodStatus]:
    """Statuses reachable from `current` through the public API (excludes system-only moves)."""
    result: list[PeriodStatus] = []
    for target in PeriodStatus:
        try:
            validate_transition(current, target)
        except LifecycleError:
            continue
        result.append(target)
    return result
