import pytest

from app.engines.period_lifecycle import (
    LifecycleError, can_edit_structure, next_statuses, validate_transition,
)
from app.models.enums import PeriodStatus as P


def test_forward_path_requires_expected_permissions() -> None:
    assert validate_transition(P.DRAFT, P.DATA_COLLECTION) == "periods:write"
    assert validate_transition(P.DATA_COLLECTION, P.CALCULATED, system=True) == "calculations:run"
    assert validate_transition(P.CALCULATED, P.PENDING_REVIEW) == "periods:submit"
    assert validate_transition(P.PENDING_REVIEW, P.APPROVED) == "periods:approve"
    assert validate_transition(P.APPROVED, P.LOCKED) == "periods:lock"


@pytest.mark.parametrize("current,target", [
    (P.DRAFT, P.CALCULATED), (P.DRAFT, P.LOCKED), (P.DATA_COLLECTION, P.APPROVED),
    (P.CALCULATED, P.APPROVED), (P.PENDING_REVIEW, P.LOCKED), (P.DRAFT, P.DRAFT),
    (P.APPROVED, P.DRAFT), (P.APPROVED, P.PENDING_REVIEW),
])
def test_skipping_or_reversing_is_rejected(current: P, target: P) -> None:
    with pytest.raises(LifecycleError):
        validate_transition(current, target)


def test_calculated_is_system_only() -> None:
    with pytest.raises(LifecycleError, match="calculation run"):
        validate_transition(P.DATA_COLLECTION, P.CALCULATED)


def test_locked_is_terminal() -> None:
    for target in P:
        with pytest.raises(LifecycleError, match="locked"):
            validate_transition(P.LOCKED, target, system=True)


def test_controlled_backward_moves() -> None:
    assert validate_transition(P.CALCULATED, P.DATA_COLLECTION) == "periods:write"
    assert validate_transition(P.PENDING_REVIEW, P.DATA_COLLECTION) == "approvals:decide"


def test_structure_can_only_change_before_calculation() -> None:
    assert can_edit_structure(P.DRAFT) and can_edit_structure(P.DATA_COLLECTION)
    assert not any(can_edit_structure(s) for s in (P.CALCULATED, P.PENDING_REVIEW, P.APPROVED, P.LOCKED))


def test_next_statuses_exclude_system_only_moves() -> None:
    assert next_statuses(P.DRAFT) == [P.DATA_COLLECTION]
    assert next_statuses(P.DATA_COLLECTION) == []
    assert set(next_statuses(P.PENDING_REVIEW)) == {P.DATA_COLLECTION, P.APPROVED}
    assert next_statuses(P.LOCKED) == []
