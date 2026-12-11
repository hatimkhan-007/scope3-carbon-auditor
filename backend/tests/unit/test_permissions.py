from app.core.permissions import DEFAULT_ROLE_PERMISSIONS, PERMISSIONS
from app.models.enums import SystemRole as R

WRITE_SUFFIXES = (":write", ":manage", ":approve", ":lock", ":decide", ":resolve", ":run", ":upload", ":submit", ":create")


def test_all_seven_documented_roles_are_defined() -> None:
    assert {r.value for r in DEFAULT_ROLE_PERMISSIONS} == {
        "viewer", "analyst", "supplier", "sustainability_lead", "auditor", "administrator", "system_service",
    }


def test_every_role_permission_exists_in_catalog() -> None:
    for perms in DEFAULT_ROLE_PERMISSIONS.values():
        assert perms <= set(PERMISSIONS)


def test_administrator_holds_every_permission() -> None:
    assert DEFAULT_ROLE_PERMISSIONS[R.ADMINISTRATOR] == set(PERMISSIONS)


def test_viewer_and_auditor_cannot_change_data() -> None:
    for role in (R.VIEWER, R.AUDITOR):
        assert not [p for p in DEFAULT_ROLE_PERMISSIONS[role] if p.endswith(WRITE_SUFFIXES) and p != "reports:export"]


def test_only_lead_and_admin_can_approve_and_lock_periods() -> None:
    holders = {r for r, perms in DEFAULT_ROLE_PERMISSIONS.items() if "periods:approve" in perms}
    assert holders == {R.SUSTAINABILITY_LEAD, R.ADMINISTRATOR}
    assert {r for r, p in DEFAULT_ROLE_PERMISSIONS.items() if "periods:lock" in p} == holders


def test_analyst_can_submit_but_not_approve() -> None:
    analyst = DEFAULT_ROLE_PERMISSIONS[R.ANALYST]
    assert "periods:submit" in analyst and "periods:approve" not in analyst and "approvals:decide" not in analyst


def test_only_auditor_lead_and_admin_can_read_audit_trail() -> None:
    assert {r for r, p in DEFAULT_ROLE_PERMISSIONS.items() if "audit:read" in p} == {R.AUDITOR, R.ADMINISTRATOR}


def test_supplier_is_restricted_to_own_data_permissions() -> None:
    assert DEFAULT_ROLE_PERMISSIONS[R.SUPPLIER] == {"suppliers:read", "evidence:read", "evidence:upload", "activity:read"}


def test_user_and_role_management_is_administrator_only() -> None:
    for code in ("users:manage", "roles:manage", "settings:manage"):
        assert {r for r, p in DEFAULT_ROLE_PERMISSIONS.items() if code in p} == {R.ADMINISTRATOR}
