"""Create initial schema

Revision ID: 0001
Revises: none
Create Date: 2026-11-28 22:30:50.535170
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('permissions',
    sa.Column('code', sa.String(length=100), nullable=False),
    sa.Column('module', sa.String(length=60), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_permissions')),
    sa.UniqueConstraint('code', name=op.f('uq_permissions_code'))
    )
    op.create_index(op.f('ix_permissions_module'), 'permissions', ['module'], unique=False)
    op.create_table('tenants',
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('slug', sa.String(length=100), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tenants'))
    )
    op.create_index(op.f('ix_tenants_slug'), 'tenants', ['slug'], unique=True)
    op.create_table('data_sources',
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('source_type', sa.Enum('erp', 'procurement', 'invoice', 'supplier_master', 'material_master', 'logistics', 'business_travel', 'hr', 'other', name='data_source_type', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('connection_type', sa.Enum('file_upload', 'registered_api', name='connection_type', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('config', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_data_sources_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_data_sources')),
    sa.UniqueConstraint('tenant_id', 'name', name='uq_data_sources_tenant_name')
    )
    op.create_index(op.f('ix_data_sources_tenant_id'), 'data_sources', ['tenant_id'], unique=False)
    op.create_table('materials',
    sa.Column('code', sa.String(length=80), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('material_group', sa.String(length=120), nullable=True),
    sa.Column('default_unit', sa.String(length=20), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_materials_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_materials')),
    sa.UniqueConstraint('tenant_id', 'code', name='uq_materials_tenant_code')
    )
    op.create_index(op.f('ix_materials_tenant_id'), 'materials', ['tenant_id'], unique=False)
    op.create_table('reporting_entities',
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('legal_name', sa.String(length=255), nullable=True),
    sa.Column('country_code', sa.String(length=2), nullable=True),
    sa.Column('parent_entity_id', sa.UUID(), nullable=True),
    sa.Column('consolidation_approach', sa.Enum('operational_control', 'financial_control', 'equity_share', name='consolidation_approach', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['parent_entity_id'], ['reporting_entities.id'], name=op.f('fk_reporting_entities_parent_entity_id_reporting_entities'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_reporting_entities_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reporting_entities')),
    sa.UniqueConstraint('tenant_id', 'name', name='uq_reporting_entities_tenant_name')
    )
    op.create_index(op.f('ix_reporting_entities_tenant_id'), 'reporting_entities', ['tenant_id'], unique=False)
    op.create_table('roles',
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('is_system', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_roles_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_roles')),
    sa.UniqueConstraint('tenant_id', 'name', name='uq_roles_tenant_name')
    )
    op.create_index(op.f('ix_roles_tenant_id'), 'roles', ['tenant_id'], unique=False)
    op.create_table('suppliers',
    sa.Column('code', sa.String(length=80), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('country_code', sa.String(length=2), nullable=True),
    sa.Column('industry', sa.String(length=120), nullable=True),
    sa.Column('contact_name', sa.String(length=150), nullable=True),
    sa.Column('contact_email', sa.String(length=255), nullable=True),
    sa.Column('submission_status', sa.Enum('not_requested', 'requested', 'submitted', 'overdue', name='supplier_submission_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_suppliers_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_suppliers')),
    sa.UniqueConstraint('tenant_id', 'code', name='uq_suppliers_tenant_code')
    )
    op.create_index(op.f('ix_suppliers_name'), 'suppliers', ['name'], unique=False)
    op.create_index(op.f('ix_suppliers_tenant_id'), 'suppliers', ['tenant_id'], unique=False)
    op.create_table('role_permissions',
    sa.Column('role_id', sa.UUID(), nullable=False),
    sa.Column('permission_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['permission_id'], ['permissions.id'], name=op.f('fk_role_permissions_permission_id_permissions'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['role_id'], ['roles.id'], name=op.f('fk_role_permissions_role_id_roles'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('role_id', 'permission_id', name=op.f('pk_role_permissions'))
    )
    op.create_table('users',
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('full_name', sa.String(length=150), nullable=False),
    sa.Column('hashed_password', sa.String(length=255), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('supplier_id', sa.UUID(), nullable=True),
    sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id'], name=op.f('fk_users_supplier_id_suppliers'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_users_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users'))
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_supplier_id'), 'users', ['supplier_id'], unique=False)
    op.create_index(op.f('ix_users_tenant_id'), 'users', ['tenant_id'], unique=False)
    op.create_table('emission_factors',
    sa.Column('tenant_id', sa.UUID(), nullable=True),
    sa.Column('factor_code', sa.String(length=120), nullable=False),
    sa.Column('version', sa.String(length=40), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('factor_type', sa.Enum('supplier_specific', 'product_specific', 'material_specific', 'activity_specific', 'industry_average_geo', 'industry_average_global', 'spend_proxy', name='factor_type', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('scope3_category', sa.Integer(), nullable=True),
    sa.Column('activity_unit', sa.String(length=40), nullable=False),
    sa.Column('co2e_per_unit', sa.Numeric(precision=24, scale=10), nullable=False),
    sa.Column('factor_unit', sa.String(length=60), nullable=False),
    sa.Column('co2_per_unit', sa.Numeric(precision=24, scale=10), nullable=True),
    sa.Column('ch4_per_unit', sa.Numeric(precision=24, scale=10), nullable=True),
    sa.Column('n2o_per_unit', sa.Numeric(precision=24, scale=10), nullable=True),
    sa.Column('geography', sa.String(length=10), nullable=True),
    sa.Column('valid_from', sa.Date(), nullable=False),
    sa.Column('valid_to', sa.Date(), nullable=True),
    sa.Column('publisher', sa.String(length=255), nullable=True),
    sa.Column('dataset_name', sa.String(length=255), nullable=True),
    sa.Column('publication_date', sa.Date(), nullable=True),
    sa.Column('source_reference', sa.Text(), nullable=True),
    sa.Column('data_quality_tier', sa.Enum('A', 'B', 'C', 'D', 'E', name='factor_data_quality_tier', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('uncertainty_pct', sa.Numeric(precision=7, scale=2), nullable=True),
    sa.Column('supplier_id', sa.UUID(), nullable=True),
    sa.Column('material_id', sa.UUID(), nullable=True),
    sa.Column('approval_status', sa.Enum('draft', 'pending_approval', 'approved', 'rejected', 'superseded', name='factor_approval_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('approved_by', sa.UUID(), nullable=True),
    sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('supersedes_id', sa.UUID(), nullable=True),
    sa.Column('is_illustrative', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('valid_to IS NULL OR valid_to >= valid_from', name=op.f('ck_emission_factors_valid_range')),
    sa.ForeignKeyConstraint(['approved_by'], ['users.id'], name=op.f('fk_emission_factors_approved_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['material_id'], ['materials.id'], name=op.f('fk_emission_factors_material_id_materials'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['supersedes_id'], ['emission_factors.id'], name=op.f('fk_emission_factors_supersedes_id_emission_factors'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id'], name=op.f('fk_emission_factors_supplier_id_suppliers'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_emission_factors_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_emission_factors'))
    )
    op.create_index(op.f('ix_emission_factors_approval_status'), 'emission_factors', ['approval_status'], unique=False)
    op.create_index('ix_emission_factors_lookup', 'emission_factors', ['factor_type', 'scope3_category', 'activity_unit'], unique=False)
    op.create_index(op.f('ix_emission_factors_material_id'), 'emission_factors', ['material_id'], unique=False)
    op.create_index(op.f('ix_emission_factors_supplier_id'), 'emission_factors', ['supplier_id'], unique=False)
    op.create_index(op.f('ix_emission_factors_tenant_id'), 'emission_factors', ['tenant_id'], unique=False)
    op.create_index('uq_emission_factors_global_code_version', 'emission_factors', ['factor_code', 'version'], unique=True, postgresql_where=sa.text('tenant_id IS NULL'))
    op.create_index('uq_emission_factors_tenant_code_version', 'emission_factors', ['tenant_id', 'factor_code', 'version'], unique=True, postgresql_where=sa.text('tenant_id IS NOT NULL'))
    op.create_table('notifications',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('message', sa.Text(), nullable=True),
    sa.Column('severity', sa.Enum('low', 'medium', 'high', 'critical', name='notification_severity', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('entity_type', sa.String(length=60), nullable=True),
    sa.Column('entity_id', sa.UUID(), nullable=True),
    sa.Column('is_read', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_notifications_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_notifications_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_notifications'))
    )
    op.create_index(op.f('ix_notifications_is_read'), 'notifications', ['is_read'], unique=False)
    op.create_index(op.f('ix_notifications_tenant_id'), 'notifications', ['tenant_id'], unique=False)
    op.create_index(op.f('ix_notifications_user_id'), 'notifications', ['user_id'], unique=False)
    op.create_table('reporting_periods',
    sa.Column('entity_id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('fiscal_year', sa.Integer(), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=False),
    sa.Column('end_date', sa.Date(), nullable=False),
    sa.Column('consolidation_approach', sa.Enum('operational_control', 'financial_control', 'equity_share', name='period_consolidation_approach', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('status', sa.Enum('draft', 'data_collection', 'calculated', 'pending_review', 'approved', 'locked', name='period_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('calculation_status', sa.Enum('not_started', 'in_progress', 'completed', 'completed_with_errors', 'failed', name='period_calculation_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('approval_status', sa.Enum('not_requested', 'pending', 'approved', 'rejected', name='period_approval_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('locked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('locked_by', sa.UUID(), nullable=True),
    sa.Column('engine_version', sa.String(length=40), nullable=True),
    sa.Column('factor_versions', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('inventory_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('excluded_categories', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('end_date > start_date', name=op.f('ck_reporting_periods_end_after_start')),
    sa.ForeignKeyConstraint(['entity_id'], ['reporting_entities.id'], name=op.f('fk_reporting_periods_entity_id_reporting_entities'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['locked_by'], ['users.id'], name=op.f('fk_reporting_periods_locked_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_reporting_periods_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reporting_periods')),
    sa.UniqueConstraint('tenant_id', 'entity_id', 'fiscal_year', name='uq_reporting_periods_entity_year')
    )
    op.create_index(op.f('ix_reporting_periods_entity_id'), 'reporting_periods', ['entity_id'], unique=False)
    op.create_index(op.f('ix_reporting_periods_status'), 'reporting_periods', ['status'], unique=False)
    op.create_index(op.f('ix_reporting_periods_tenant_id'), 'reporting_periods', ['tenant_id'], unique=False)
    op.create_table('user_roles',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('role_id', sa.UUID(), nullable=False),
    sa.Column('assigned_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('assigned_by', sa.UUID(), nullable=True),
    sa.ForeignKeyConstraint(['assigned_by'], ['users.id'], name=op.f('fk_user_roles_assigned_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['role_id'], ['roles.id'], name=op.f('fk_user_roles_role_id_roles'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_user_roles_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'role_id', name=op.f('pk_user_roles'))
    )
    op.create_table('approvals',
    sa.Column('reporting_period_id', sa.UUID(), nullable=True),
    sa.Column('approval_type', sa.Enum('calculation', 'reporting_period', 'emission_factor', 'restatement', name='approval_type', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('entity_type', sa.String(length=60), nullable=False),
    sa.Column('entity_id', sa.UUID(), nullable=False),
    sa.Column('status', sa.Enum('pending', 'approved', 'rejected', name='approval_review_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('requested_by', sa.UUID(), nullable=True),
    sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('reviewed_by', sa.UUID(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('comments', sa.Text(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("status = 'pending' OR (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)", name=op.f('ck_approvals_decision_has_reviewer')),
    sa.ForeignKeyConstraint(['reporting_period_id'], ['reporting_periods.id'], name=op.f('fk_approvals_reporting_period_id_reporting_periods'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['requested_by'], ['users.id'], name=op.f('fk_approvals_requested_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['reviewed_by'], ['users.id'], name=op.f('fk_approvals_reviewed_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_approvals_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_approvals'))
    )
    op.create_index(op.f('ix_approvals_entity_id'), 'approvals', ['entity_id'], unique=False)
    op.create_index(op.f('ix_approvals_reporting_period_id'), 'approvals', ['reporting_period_id'], unique=False)
    op.create_index(op.f('ix_approvals_status'), 'approvals', ['status'], unique=False)
    op.create_index(op.f('ix_approvals_tenant_id'), 'approvals', ['tenant_id'], unique=False)
    op.create_table('audit_events',
    sa.Column('sequence', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('occurred_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('user_email', sa.String(length=255), nullable=True),
    sa.Column('user_role', sa.String(length=80), nullable=True),
    sa.Column('action', sa.String(length=80), nullable=False),
    sa.Column('entity_type', sa.String(length=60), nullable=False),
    sa.Column('entity_id', sa.String(length=64), nullable=True),
    sa.Column('reporting_period_id', sa.UUID(), nullable=True),
    sa.Column('record_identifier', sa.String(length=255), nullable=True),
    sa.Column('previous_value', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('new_value', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('calculation_version', sa.Integer(), nullable=True),
    sa.Column('emission_factor_id', sa.UUID(), nullable=True),
    sa.Column('emission_factor_version', sa.String(length=40), nullable=True),
    sa.Column('engine_version', sa.String(length=40), nullable=True),
    sa.Column('ip_address', postgresql.INET(), nullable=True),
    sa.Column('previous_hash', sa.String(length=64), nullable=True),
    sa.Column('record_hash', sa.String(length=64), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['emission_factor_id'], ['emission_factors.id'], name=op.f('fk_audit_events_emission_factor_id_emission_factors'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reporting_period_id'], ['reporting_periods.id'], name=op.f('fk_audit_events_reporting_period_id_reporting_periods'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_audit_events_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_audit_events_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_events')),
    sa.UniqueConstraint('sequence', name=op.f('uq_audit_events_sequence'))
    )
    op.create_index(op.f('ix_audit_events_action'), 'audit_events', ['action'], unique=False)
    op.create_index(op.f('ix_audit_events_occurred_at'), 'audit_events', ['occurred_at'], unique=False)
    op.create_index(op.f('ix_audit_events_reporting_period_id'), 'audit_events', ['reporting_period_id'], unique=False)
    op.create_index(op.f('ix_audit_events_tenant_id'), 'audit_events', ['tenant_id'], unique=False)
    op.create_index(op.f('ix_audit_events_user_id'), 'audit_events', ['user_id'], unique=False)
    op.create_table('disclosures',
    sa.Column('reporting_period_id', sa.UUID(), nullable=False),
    sa.Column('framework', sa.Enum('general', 'csrd', 'sb253', name='disclosure_framework', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('report_type', sa.String(length=80), nullable=False),
    sa.Column('export_format', sa.Enum('csv', 'xlsx', 'pdf', 'json', name='export_format', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('storage_key', sa.String(length=500), nullable=True),
    sa.Column('checksum_sha256', sa.String(length=64), nullable=True),
    sa.Column('size_bytes', sa.BigInteger(), nullable=True),
    sa.Column('content_summary', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('is_legally_validated', sa.Boolean(), nullable=False),
    sa.Column('disclaimer', sa.Text(), nullable=True),
    sa.Column('generated_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['generated_by'], ['users.id'], name=op.f('fk_disclosures_generated_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['reporting_period_id'], ['reporting_periods.id'], name=op.f('fk_disclosures_reporting_period_id_reporting_periods'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_disclosures_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_disclosures'))
    )
    op.create_index(op.f('ix_disclosures_reporting_period_id'), 'disclosures', ['reporting_period_id'], unique=False)
    op.create_index(op.f('ix_disclosures_tenant_id'), 'disclosures', ['tenant_id'], unique=False)
    op.create_table('ingestion_jobs',
    sa.Column('data_source_id', sa.UUID(), nullable=False),
    sa.Column('reporting_period_id', sa.UUID(), nullable=True),
    sa.Column('uploaded_by', sa.UUID(), nullable=True),
    sa.Column('original_filename', sa.String(length=255), nullable=False),
    sa.Column('file_type', sa.String(length=10), nullable=False),
    sa.Column('storage_key', sa.String(length=500), nullable=False),
    sa.Column('file_size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('checksum_sha256', sa.String(length=64), nullable=False),
    sa.Column('status', sa.Enum('uploaded', 'preview_ready', 'mapped', 'processing', 'completed', 'completed_with_errors', 'failed', name='ingestion_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('default_category', sa.Integer(), nullable=True),
    sa.Column('total_records', sa.Integer(), nullable=False),
    sa.Column('valid_records', sa.Integer(), nullable=False),
    sa.Column('rejected_records', sa.Integer(), nullable=False),
    sa.Column('duplicate_records', sa.Integer(), nullable=False),
    sa.Column('report', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['data_source_id'], ['data_sources.id'], name=op.f('fk_ingestion_jobs_data_source_id_data_sources'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reporting_period_id'], ['reporting_periods.id'], name=op.f('fk_ingestion_jobs_reporting_period_id_reporting_periods'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_ingestion_jobs_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], name=op.f('fk_ingestion_jobs_uploaded_by_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ingestion_jobs'))
    )
    op.create_index(op.f('ix_ingestion_jobs_data_source_id'), 'ingestion_jobs', ['data_source_id'], unique=False)
    op.create_index(op.f('ix_ingestion_jobs_reporting_period_id'), 'ingestion_jobs', ['reporting_period_id'], unique=False)
    op.create_index(op.f('ix_ingestion_jobs_status'), 'ingestion_jobs', ['status'], unique=False)
    op.create_index(op.f('ix_ingestion_jobs_tenant_id'), 'ingestion_jobs', ['tenant_id'], unique=False)
    op.create_table('restatements',
    sa.Column('reporting_period_id', sa.UUID(), nullable=False),
    sa.Column('restatement_number', sa.Integer(), nullable=False),
    sa.Column('status', sa.Enum('draft', 'pending_approval', 'approved', 'published', name='restatement_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('previous_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('new_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('delta_tco2e', sa.Numeric(precision=24, scale=8), nullable=True),
    sa.Column('requested_by', sa.UUID(), nullable=True),
    sa.Column('approved_by', sa.UUID(), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['approved_by'], ['users.id'], name=op.f('fk_restatements_approved_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['reporting_period_id'], ['reporting_periods.id'], name=op.f('fk_restatements_reporting_period_id_reporting_periods'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['requested_by'], ['users.id'], name=op.f('fk_restatements_requested_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_restatements_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_restatements')),
    sa.UniqueConstraint('reporting_period_id', 'restatement_number', name='uq_restatements_period_number')
    )
    op.create_index(op.f('ix_restatements_reporting_period_id'), 'restatements', ['reporting_period_id'], unique=False)
    op.create_index(op.f('ix_restatements_status'), 'restatements', ['status'], unique=False)
    op.create_index(op.f('ix_restatements_tenant_id'), 'restatements', ['tenant_id'], unique=False)
    op.create_table('supplier_evidence',
    sa.Column('supplier_id', sa.UUID(), nullable=False),
    sa.Column('reporting_period_id', sa.UUID(), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=False),
    sa.Column('document_type', sa.String(length=60), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('original_filename', sa.String(length=255), nullable=False),
    sa.Column('content_type', sa.String(length=120), nullable=True),
    sa.Column('storage_key', sa.String(length=500), nullable=False),
    sa.Column('size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('checksum_sha256', sa.String(length=64), nullable=False),
    sa.Column('uploaded_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['reporting_period_id'], ['reporting_periods.id'], name=op.f('fk_supplier_evidence_reporting_period_id_reporting_periods'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id'], name=op.f('fk_supplier_evidence_supplier_id_suppliers'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_supplier_evidence_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], name=op.f('fk_supplier_evidence_uploaded_by_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_supplier_evidence'))
    )
    op.create_index(op.f('ix_supplier_evidence_reporting_period_id'), 'supplier_evidence', ['reporting_period_id'], unique=False)
    op.create_index(op.f('ix_supplier_evidence_supplier_id'), 'supplier_evidence', ['supplier_id'], unique=False)
    op.create_index(op.f('ix_supplier_evidence_tenant_id'), 'supplier_evidence', ['tenant_id'], unique=False)
    op.create_table('activity_records',
    sa.Column('reporting_period_id', sa.UUID(), nullable=False),
    sa.Column('ingestion_job_id', sa.UUID(), nullable=True),
    sa.Column('data_source_id', sa.UUID(), nullable=True),
    sa.Column('supplier_id', sa.UUID(), nullable=True),
    sa.Column('material_id', sa.UUID(), nullable=True),
    sa.Column('source_system', sa.String(length=80), nullable=True),
    sa.Column('source_record_id', sa.String(length=120), nullable=False),
    sa.Column('dedupe_key', sa.String(length=128), nullable=False),
    sa.Column('scope3_category', sa.Integer(), nullable=False),
    sa.Column('activity_date', sa.Date(), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('quantity', sa.Numeric(precision=24, scale=6), nullable=True),
    sa.Column('activity_unit', sa.String(length=40), nullable=True),
    sa.Column('spend_amount', sa.Numeric(precision=20, scale=4), nullable=True),
    sa.Column('currency', sa.String(length=3), nullable=True),
    sa.Column('distance_km', sa.Numeric(precision=20, scale=4), nullable=True),
    sa.Column('geography', sa.String(length=10), nullable=True),
    sa.Column('calculation_method', sa.Enum('activity_based', 'spend_based', 'distance_based', 'supplier_specific', 'hybrid', name='activity_calculation_method', native_enum=False, create_constraint=True, length=40), nullable=True),
    sa.Column('emission_factor_id', sa.UUID(), nullable=True),
    sa.Column('emissions_tco2e', sa.Numeric(precision=24, scale=8), nullable=True),
    sa.Column('data_quality_tier', sa.Enum('A', 'B', 'C', 'D', 'E', name='activity_data_quality_tier', native_enum=False, create_constraint=True, length=40), nullable=True),
    sa.Column('status', sa.Enum('pending', 'validated', 'calculated', 'exception', 'pending_review', 'approved', 'rejected', name='activity_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('source_values', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('scope3_category BETWEEN 1 AND 15', name=op.f('ck_activity_records_category_range')),
    sa.ForeignKeyConstraint(['data_source_id'], ['data_sources.id'], name=op.f('fk_activity_records_data_source_id_data_sources'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['emission_factor_id'], ['emission_factors.id'], name=op.f('fk_activity_records_emission_factor_id_emission_factors'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['ingestion_job_id'], ['ingestion_jobs.id'], name=op.f('fk_activity_records_ingestion_job_id_ingestion_jobs'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['material_id'], ['materials.id'], name=op.f('fk_activity_records_material_id_materials'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reporting_period_id'], ['reporting_periods.id'], name=op.f('fk_activity_records_reporting_period_id_reporting_periods'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id'], name=op.f('fk_activity_records_supplier_id_suppliers'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_activity_records_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_activity_records')),
    sa.UniqueConstraint('tenant_id', 'dedupe_key', name='uq_activity_records_tenant_dedupe')
    )
    op.create_index(op.f('ix_activity_records_activity_date'), 'activity_records', ['activity_date'], unique=False)
    op.create_index(op.f('ix_activity_records_emission_factor_id'), 'activity_records', ['emission_factor_id'], unique=False)
    op.create_index(op.f('ix_activity_records_ingestion_job_id'), 'activity_records', ['ingestion_job_id'], unique=False)
    op.create_index(op.f('ix_activity_records_material_id'), 'activity_records', ['material_id'], unique=False)
    op.create_index(op.f('ix_activity_records_reporting_period_id'), 'activity_records', ['reporting_period_id'], unique=False)
    op.create_index(op.f('ix_activity_records_scope3_category'), 'activity_records', ['scope3_category'], unique=False)
    op.create_index(op.f('ix_activity_records_status'), 'activity_records', ['status'], unique=False)
    op.create_index(op.f('ix_activity_records_supplier_id'), 'activity_records', ['supplier_id'], unique=False)
    op.create_index(op.f('ix_activity_records_tenant_id'), 'activity_records', ['tenant_id'], unique=False)
    op.create_table('field_mappings',
    sa.Column('data_source_id', sa.UUID(), nullable=False),
    sa.Column('ingestion_job_id', sa.UUID(), nullable=True),
    sa.Column('source_field', sa.String(length=120), nullable=False),
    sa.Column('canonical_field', sa.String(length=80), nullable=False),
    sa.Column('transformation', sa.String(length=80), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['data_source_id'], ['data_sources.id'], name=op.f('fk_field_mappings_data_source_id_data_sources'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['ingestion_job_id'], ['ingestion_jobs.id'], name=op.f('fk_field_mappings_ingestion_job_id_ingestion_jobs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_field_mappings_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_field_mappings'))
    )
    op.create_index(op.f('ix_field_mappings_data_source_id'), 'field_mappings', ['data_source_id'], unique=False)
    op.create_index(op.f('ix_field_mappings_ingestion_job_id'), 'field_mappings', ['ingestion_job_id'], unique=False)
    op.create_index(op.f('ix_field_mappings_tenant_id'), 'field_mappings', ['tenant_id'], unique=False)
    op.create_index('uq_field_mappings_job_field', 'field_mappings', ['ingestion_job_id', 'source_field'], unique=True, postgresql_where=sa.text('ingestion_job_id IS NOT NULL'))
    op.create_index('uq_field_mappings_source_template', 'field_mappings', ['data_source_id', 'source_field'], unique=True, postgresql_where=sa.text('ingestion_job_id IS NULL'))
    op.create_table('calculations',
    sa.Column('reporting_period_id', sa.UUID(), nullable=False),
    sa.Column('activity_record_id', sa.UUID(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('is_current', sa.Boolean(), nullable=False),
    sa.Column('method', sa.Enum('activity_based', 'spend_based', 'distance_based', 'supplier_specific', 'hybrid', name='calculation_method', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('input_quantity', sa.Numeric(precision=24, scale=6), nullable=True),
    sa.Column('input_unit', sa.String(length=40), nullable=True),
    sa.Column('conversion_applied', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('emission_factor_id', sa.UUID(), nullable=True),
    sa.Column('factor_version', sa.String(length=40), nullable=True),
    sa.Column('factor_source', sa.Text(), nullable=True),
    sa.Column('selection_rationale', sa.Text(), nullable=True),
    sa.Column('emissions_kgco2e', sa.Numeric(precision=28, scale=6), nullable=True),
    sa.Column('emissions_tco2e', sa.Numeric(precision=24, scale=8), nullable=True),
    sa.Column('data_quality_tier', sa.Enum('A', 'B', 'C', 'D', 'E', name='calculation_data_quality_tier', native_enum=False, create_constraint=True, length=40), nullable=True),
    sa.Column('status', sa.Enum('calculated', 'failed', 'pending_review', 'approved', 'rejected', 'superseded', name='calculation_result_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('engine_version', sa.String(length=40), nullable=False),
    sa.Column('calculated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('calculated_by', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['activity_record_id'], ['activity_records.id'], name=op.f('fk_calculations_activity_record_id_activity_records'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['calculated_by'], ['users.id'], name=op.f('fk_calculations_calculated_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['emission_factor_id'], ['emission_factors.id'], name=op.f('fk_calculations_emission_factor_id_emission_factors'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reporting_period_id'], ['reporting_periods.id'], name=op.f('fk_calculations_reporting_period_id_reporting_periods'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_calculations_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_calculations')),
    sa.UniqueConstraint('activity_record_id', 'version', name='uq_calculations_record_version')
    )
    op.create_index(op.f('ix_calculations_activity_record_id'), 'calculations', ['activity_record_id'], unique=False)
    op.create_index(op.f('ix_calculations_emission_factor_id'), 'calculations', ['emission_factor_id'], unique=False)
    op.create_index(op.f('ix_calculations_reporting_period_id'), 'calculations', ['reporting_period_id'], unique=False)
    op.create_index(op.f('ix_calculations_status'), 'calculations', ['status'], unique=False)
    op.create_index(op.f('ix_calculations_tenant_id'), 'calculations', ['tenant_id'], unique=False)
    op.create_index('uq_calculations_one_current', 'calculations', ['activity_record_id'], unique=True, postgresql_where=sa.text('is_current'))
    op.create_table('exceptions',
    sa.Column('reporting_period_id', sa.UUID(), nullable=True),
    sa.Column('ingestion_job_id', sa.UUID(), nullable=True),
    sa.Column('activity_record_id', sa.UUID(), nullable=True),
    sa.Column('exception_type', sa.Enum('missing_emission_factor', 'invalid_unit', 'missing_supplier_mapping', 'duplicate_transaction', 'invalid_currency', 'missing_activity_quantity', 'invalid_reporting_date', 'missing_required_fields', 'unusual_emissions_value', 'invalid_category_mapping', name='exception_type', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('severity', sa.Enum('low', 'medium', 'high', 'critical', name='exception_severity', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('status', sa.Enum('open', 'in_review', 'resolved', 'dismissed', 'reprocessed', name='exception_status', native_enum=False, create_constraint=True, length=40), nullable=False),
    sa.Column('is_material', sa.Boolean(), nullable=False),
    sa.Column('record_reference', sa.String(length=255), nullable=True),
    sa.Column('source_row_number', sa.Integer(), nullable=True),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('source_values', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('assigned_to', sa.UUID(), nullable=True),
    sa.Column('resolution_notes', sa.Text(), nullable=True),
    sa.Column('resolved_by', sa.UUID(), nullable=True),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['activity_record_id'], ['activity_records.id'], name=op.f('fk_exceptions_activity_record_id_activity_records'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['assigned_to'], ['users.id'], name=op.f('fk_exceptions_assigned_to_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['ingestion_job_id'], ['ingestion_jobs.id'], name=op.f('fk_exceptions_ingestion_job_id_ingestion_jobs'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['reporting_period_id'], ['reporting_periods.id'], name=op.f('fk_exceptions_reporting_period_id_reporting_periods'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['resolved_by'], ['users.id'], name=op.f('fk_exceptions_resolved_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_exceptions_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_exceptions'))
    )
    op.create_index(op.f('ix_exceptions_activity_record_id'), 'exceptions', ['activity_record_id'], unique=False)
    op.create_index(op.f('ix_exceptions_assigned_to'), 'exceptions', ['assigned_to'], unique=False)
    op.create_index(op.f('ix_exceptions_exception_type'), 'exceptions', ['exception_type'], unique=False)
    op.create_index(op.f('ix_exceptions_ingestion_job_id'), 'exceptions', ['ingestion_job_id'], unique=False)
    op.create_index(op.f('ix_exceptions_reporting_period_id'), 'exceptions', ['reporting_period_id'], unique=False)
    op.create_index(op.f('ix_exceptions_status'), 'exceptions', ['status'], unique=False)
    op.create_index(op.f('ix_exceptions_tenant_id'), 'exceptions', ['tenant_id'], unique=False)
    op.create_table('calculation_lineage',
    sa.Column('calculation_id', sa.UUID(), nullable=False),
    sa.Column('step_order', sa.Integer(), nullable=False),
    sa.Column('step_type', sa.String(length=60), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('input_values', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('output_values', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('tenant_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['calculation_id'], ['calculations.id'], name=op.f('fk_calculation_lineage_calculation_id_calculations'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], name=op.f('fk_calculation_lineage_tenant_id_tenants'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_calculation_lineage')),
    sa.UniqueConstraint('calculation_id', 'step_order', name='uq_lineage_calculation_step')
    )
    op.create_index(op.f('ix_calculation_lineage_calculation_id'), 'calculation_lineage', ['calculation_id'], unique=False)
    op.create_index(op.f('ix_calculation_lineage_tenant_id'), 'calculation_lineage', ['tenant_id'], unique=False)

    # Database control: audit events are append-only. Application permissions are the first
    # line of defence; this trigger makes UPDATE and DELETE fail even for direct SQL access
    # by the application role.
    op.execute(
        """
        CREATE FUNCTION audit_events_reject_change() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'audit_events is append-only: % is not permitted', TG_OP
                USING ERRCODE = 'integrity_constraint_violation';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER audit_events_no_update_delete
        BEFORE UPDATE OR DELETE ON audit_events
        FOR EACH ROW EXECUTE FUNCTION audit_events_reject_change();
        """
    )
    op.execute(
        """
        CREATE TRIGGER audit_events_no_truncate
        BEFORE TRUNCATE ON audit_events
        FOR EACH STATEMENT EXECUTE FUNCTION audit_events_reject_change();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS audit_events_no_truncate ON audit_events")
    op.execute("DROP TRIGGER IF EXISTS audit_events_no_update_delete ON audit_events")
    op.execute("DROP FUNCTION IF EXISTS audit_events_reject_change()")

    op.drop_index(op.f('ix_calculation_lineage_tenant_id'), table_name='calculation_lineage')
    op.drop_index(op.f('ix_calculation_lineage_calculation_id'), table_name='calculation_lineage')
    op.drop_table('calculation_lineage')
    op.drop_index(op.f('ix_exceptions_tenant_id'), table_name='exceptions')
    op.drop_index(op.f('ix_exceptions_status'), table_name='exceptions')
    op.drop_index(op.f('ix_exceptions_reporting_period_id'), table_name='exceptions')
    op.drop_index(op.f('ix_exceptions_ingestion_job_id'), table_name='exceptions')
    op.drop_index(op.f('ix_exceptions_exception_type'), table_name='exceptions')
    op.drop_index(op.f('ix_exceptions_assigned_to'), table_name='exceptions')
    op.drop_index(op.f('ix_exceptions_activity_record_id'), table_name='exceptions')
    op.drop_table('exceptions')
    op.drop_index('uq_calculations_one_current', table_name='calculations', postgresql_where=sa.text('is_current'))
    op.drop_index(op.f('ix_calculations_tenant_id'), table_name='calculations')
    op.drop_index(op.f('ix_calculations_status'), table_name='calculations')
    op.drop_index(op.f('ix_calculations_reporting_period_id'), table_name='calculations')
    op.drop_index(op.f('ix_calculations_emission_factor_id'), table_name='calculations')
    op.drop_index(op.f('ix_calculations_activity_record_id'), table_name='calculations')
    op.drop_table('calculations')
    op.drop_index('uq_field_mappings_source_template', table_name='field_mappings', postgresql_where=sa.text('ingestion_job_id IS NULL'))
    op.drop_index('uq_field_mappings_job_field', table_name='field_mappings', postgresql_where=sa.text('ingestion_job_id IS NOT NULL'))
    op.drop_index(op.f('ix_field_mappings_tenant_id'), table_name='field_mappings')
    op.drop_index(op.f('ix_field_mappings_ingestion_job_id'), table_name='field_mappings')
    op.drop_index(op.f('ix_field_mappings_data_source_id'), table_name='field_mappings')
    op.drop_table('field_mappings')
    op.drop_index(op.f('ix_activity_records_tenant_id'), table_name='activity_records')
    op.drop_index(op.f('ix_activity_records_supplier_id'), table_name='activity_records')
    op.drop_index(op.f('ix_activity_records_status'), table_name='activity_records')
    op.drop_index(op.f('ix_activity_records_scope3_category'), table_name='activity_records')
    op.drop_index(op.f('ix_activity_records_reporting_period_id'), table_name='activity_records')
    op.drop_index(op.f('ix_activity_records_material_id'), table_name='activity_records')
    op.drop_index(op.f('ix_activity_records_ingestion_job_id'), table_name='activity_records')
    op.drop_index(op.f('ix_activity_records_emission_factor_id'), table_name='activity_records')
    op.drop_index(op.f('ix_activity_records_activity_date'), table_name='activity_records')
    op.drop_table('activity_records')
    op.drop_index(op.f('ix_supplier_evidence_tenant_id'), table_name='supplier_evidence')
    op.drop_index(op.f('ix_supplier_evidence_supplier_id'), table_name='supplier_evidence')
    op.drop_index(op.f('ix_supplier_evidence_reporting_period_id'), table_name='supplier_evidence')
    op.drop_table('supplier_evidence')
    op.drop_index(op.f('ix_restatements_tenant_id'), table_name='restatements')
    op.drop_index(op.f('ix_restatements_status'), table_name='restatements')
    op.drop_index(op.f('ix_restatements_reporting_period_id'), table_name='restatements')
    op.drop_table('restatements')
    op.drop_index(op.f('ix_ingestion_jobs_tenant_id'), table_name='ingestion_jobs')
    op.drop_index(op.f('ix_ingestion_jobs_status'), table_name='ingestion_jobs')
    op.drop_index(op.f('ix_ingestion_jobs_reporting_period_id'), table_name='ingestion_jobs')
    op.drop_index(op.f('ix_ingestion_jobs_data_source_id'), table_name='ingestion_jobs')
    op.drop_table('ingestion_jobs')
    op.drop_index(op.f('ix_disclosures_tenant_id'), table_name='disclosures')
    op.drop_index(op.f('ix_disclosures_reporting_period_id'), table_name='disclosures')
    op.drop_table('disclosures')
    op.drop_index(op.f('ix_audit_events_user_id'), table_name='audit_events')
    op.drop_index(op.f('ix_audit_events_tenant_id'), table_name='audit_events')
    op.drop_index(op.f('ix_audit_events_reporting_period_id'), table_name='audit_events')
    op.drop_index(op.f('ix_audit_events_occurred_at'), table_name='audit_events')
    op.drop_index(op.f('ix_audit_events_action'), table_name='audit_events')
    op.drop_table('audit_events')
    op.drop_index(op.f('ix_approvals_tenant_id'), table_name='approvals')
    op.drop_index(op.f('ix_approvals_status'), table_name='approvals')
    op.drop_index(op.f('ix_approvals_reporting_period_id'), table_name='approvals')
    op.drop_index(op.f('ix_approvals_entity_id'), table_name='approvals')
    op.drop_table('approvals')
    op.drop_table('user_roles')
    op.drop_index(op.f('ix_reporting_periods_tenant_id'), table_name='reporting_periods')
    op.drop_index(op.f('ix_reporting_periods_status'), table_name='reporting_periods')
    op.drop_index(op.f('ix_reporting_periods_entity_id'), table_name='reporting_periods')
    op.drop_table('reporting_periods')
    op.drop_index(op.f('ix_notifications_user_id'), table_name='notifications')
    op.drop_index(op.f('ix_notifications_tenant_id'), table_name='notifications')
    op.drop_index(op.f('ix_notifications_is_read'), table_name='notifications')
    op.drop_table('notifications')
    op.drop_index('uq_emission_factors_tenant_code_version', table_name='emission_factors', postgresql_where=sa.text('tenant_id IS NOT NULL'))
    op.drop_index('uq_emission_factors_global_code_version', table_name='emission_factors', postgresql_where=sa.text('tenant_id IS NULL'))
    op.drop_index(op.f('ix_emission_factors_tenant_id'), table_name='emission_factors')
    op.drop_index(op.f('ix_emission_factors_supplier_id'), table_name='emission_factors')
    op.drop_index(op.f('ix_emission_factors_material_id'), table_name='emission_factors')
    op.drop_index('ix_emission_factors_lookup', table_name='emission_factors')
    op.drop_index(op.f('ix_emission_factors_approval_status'), table_name='emission_factors')
    op.drop_table('emission_factors')
    op.drop_index(op.f('ix_users_tenant_id'), table_name='users')
    op.drop_index(op.f('ix_users_supplier_id'), table_name='users')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')
    op.drop_table('role_permissions')
    op.drop_index(op.f('ix_suppliers_tenant_id'), table_name='suppliers')
    op.drop_index(op.f('ix_suppliers_name'), table_name='suppliers')
    op.drop_table('suppliers')
    op.drop_index(op.f('ix_roles_tenant_id'), table_name='roles')
    op.drop_table('roles')
    op.drop_index(op.f('ix_reporting_entities_tenant_id'), table_name='reporting_entities')
    op.drop_table('reporting_entities')
    op.drop_index(op.f('ix_materials_tenant_id'), table_name='materials')
    op.drop_table('materials')
    op.drop_index(op.f('ix_data_sources_tenant_id'), table_name='data_sources')
    op.drop_table('data_sources')
    op.drop_index(op.f('ix_tenants_slug'), table_name='tenants')
    op.drop_table('tenants')
    op.drop_index(op.f('ix_permissions_module'), table_name='permissions')
    op.drop_table('permissions')
