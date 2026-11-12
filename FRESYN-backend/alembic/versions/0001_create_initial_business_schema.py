"""create initial business schema

Revision ID: 0001
Revises:
Create Date: 2026-11-12 13:23:47.195281
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('store',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('timezone', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_store'))
    )
    op.create_table('dataset',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('store_id', sa.BigInteger(), nullable=False),
    sa.Column('file_name', sa.Text(), nullable=False),
    sa.Column('file_sha256', sa.CHAR(length=64), nullable=False),
    sa.Column('file_storage_key', sa.Text(), nullable=True),
    sa.Column('row_count', sa.BigInteger(), nullable=False),
    sa.Column('date_min', sa.Date(), nullable=False),
    sa.Column('date_max', sa.Date(), nullable=False),
    sa.Column('uploaded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('active_run_id', sa.BigInteger(), nullable=True),
    sa.CheckConstraint('NOT is_active OR active_run_id IS NOT NULL', name=op.f('ck_dataset_active_run_required')),
    sa.CheckConstraint('date_min <= date_max', name=op.f('ck_dataset_date_range')),
    sa.CheckConstraint('row_count > 0', name=op.f('ck_dataset_row_count_positive')),
    sa.ForeignKeyConstraint(['store_id'], ['store.id'], name=op.f('fk_dataset_store_id_store'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_dataset')),
    sa.UniqueConstraint('id', 'store_id', name=op.f('uq_dataset_id_store_id'))
    )
    op.create_index('uq_dataset_active_store', 'dataset', ['store_id'], unique=True, postgresql_where=sa.text('is_active'))
    op.create_table('product',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('store_id', sa.BigInteger(), nullable=False),
    sa.Column('external_code', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['store_id'], ['store.id'], name=op.f('fk_product_store_id_store'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_product')),
    sa.UniqueConstraint('id', 'store_id', name=op.f('uq_product_id_store_id')),
    sa.UniqueConstraint('store_id', 'external_code', name=op.f('uq_product_store_id_external_code'))
    )
    op.create_table('cost_setting',
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('cost_over', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('cost_under', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("cost_over > 0 AND cost_over <> 'NaN'::numeric", name=op.f('ck_cost_setting_cost_over_positive')),
    sa.CheckConstraint("cost_under > 0 AND cost_under <> 'NaN'::numeric", name=op.f('ck_cost_setting_cost_under_positive')),
    sa.ForeignKeyConstraint(['product_id'], ['product.id'], name=op.f('fk_cost_setting_product_id_product'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('product_id', name=op.f('pk_cost_setting'))
    )
    op.create_table('dataset_product',
    sa.Column('dataset_id', sa.BigInteger(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('store_id', sa.BigInteger(), nullable=False),
    sa.Column('name', sa.Text(), nullable=True),
    sa.Column('unit', sa.Text(), nullable=False),
    sa.Column('category', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['dataset_id', 'store_id'], ['dataset.id', 'dataset.store_id'], name=op.f('fk_dataset_product_dataset_id_dataset'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['product_id', 'store_id'], ['product.id', 'product.store_id'], name=op.f('fk_dataset_product_product_id_product'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('dataset_id', 'product_id', name=op.f('pk_dataset_product'))
    )
    op.create_table('pipeline_run',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column('dataset_id', sa.BigInteger(), nullable=False),
    sa.Column('status', sa.Text(), server_default=sa.text("'queued'"), nullable=False),
    sa.Column('step', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('error_code', sa.Text(), nullable=True),
    sa.Column('code_version', sa.Text(), nullable=True),
    sa.Column('config_hash', sa.Text(), nullable=True),
    sa.Column('metadata', postgresql.JSONB(none_as_null=True, astext_type=sa.Text()), nullable=True),
    sa.Column('model_storage_key', sa.Text(), nullable=True),
    sa.CheckConstraint("status IN ('queued', 'running', 'succeeded', 'failed')", name=op.f('ck_pipeline_run_status_values')),
    sa.ForeignKeyConstraint(['dataset_id'], ['dataset.id'], name=op.f('fk_pipeline_run_dataset_id_dataset'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pipeline_run')),
    sa.UniqueConstraint('id', 'dataset_id', name=op.f('uq_pipeline_run_id_dataset_id'))
    )
    op.create_index('ix_pipeline_run_dataset_created_at', 'pipeline_run', ['dataset_id', sa.literal_column('created_at DESC')], unique=False)
    op.create_table('run_product',
    sa.Column('run_id', sa.BigInteger(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('dataset_id', sa.BigInteger(), nullable=False),
    sa.Column('result_status', sa.Text(), nullable=False),
    sa.Column('warnings', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.CheckConstraint("result_status IN ('available', 'fallback', 'unavailable')", name=op.f('ck_run_product_result_status_values')),
    sa.ForeignKeyConstraint(['dataset_id', 'product_id'], ['dataset_product.dataset_id', 'dataset_product.product_id'], name=op.f('fk_run_product_dataset_id_dataset_product'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['run_id', 'dataset_id'], ['pipeline_run.id', 'pipeline_run.dataset_id'], name=op.f('fk_run_product_run_id_pipeline_run'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('run_id', 'product_id', name=op.f('pk_run_product')),
    sa.UniqueConstraint('run_id', 'dataset_id', 'product_id', name=op.f('uq_run_product_run_id_dataset_id_product_id'))
    )
    op.create_table('sales_daily',
    sa.Column('dataset_id', sa.BigInteger(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('sales_date', sa.Date(), nullable=False),
    sa.Column('sale_qty', sa.Numeric(precision=20, scale=6), nullable=False),
    sa.Column('stockout_hours', sa.SmallInteger(), nullable=True),
    sa.CheckConstraint("sale_qty >= 0 AND sale_qty <> 'NaN'::numeric", name=op.f('ck_sales_daily_sale_qty_nonnegative')),
    sa.CheckConstraint('stockout_hours BETWEEN 0 AND 24', name=op.f('ck_sales_daily_stockout_hours_range')),
    sa.ForeignKeyConstraint(['dataset_id', 'product_id'], ['dataset_product.dataset_id', 'dataset_product.product_id'], name=op.f('fk_sales_daily_dataset_id_dataset_product'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('dataset_id', 'product_id', 'sales_date', name=op.f('pk_sales_daily'))
    )
    op.create_table('forecast_quantile',
    sa.Column('run_id', sa.BigInteger(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('target_date', sa.Date(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('method', sa.Text(), nullable=False),
    sa.Column('quantile_level', sa.Numeric(precision=7, scale=6), nullable=False),
    sa.Column('dataset_id', sa.BigInteger(), nullable=False),
    sa.Column('value', sa.Numeric(precision=20, scale=6), nullable=False),
    sa.Column('forecast_origin_date', sa.Date(), nullable=False),
    sa.CheckConstraint("kind IN ('tomorrow', 'backtest')", name=op.f('ck_forecast_quantile_kind_values')),
    sa.CheckConstraint("value >= 0 AND value <> 'NaN'::numeric", name=op.f('ck_forecast_quantile_value_nonnegative')),
    sa.CheckConstraint('forecast_origin_date < target_date', name=op.f('ck_forecast_quantile_origin_before_target')),
    sa.CheckConstraint('quantile_level > 0 AND quantile_level < 1', name=op.f('ck_forecast_quantile_quantile_level_range')),
    sa.ForeignKeyConstraint(['run_id', 'dataset_id', 'product_id'], ['run_product.run_id', 'run_product.dataset_id', 'run_product.product_id'], name=op.f('fk_forecast_quantile_run_id_run_product'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('run_id', 'product_id', 'target_date', 'kind', 'method', 'quantile_level', name=op.f('pk_forecast_quantile'))
    )
    op.create_table('recovered_demand',
    sa.Column('run_id', sa.BigInteger(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('sales_date', sa.Date(), nullable=False),
    sa.Column('dataset_id', sa.BigInteger(), nullable=False),
    sa.Column('recovered_qty', sa.Numeric(precision=20, scale=6), nullable=True),
    sa.Column('is_censored', sa.Boolean(), nullable=True),
    sa.Column('method', sa.Text(), nullable=False),
    sa.CheckConstraint("recovered_qty >= 0 AND recovered_qty <> 'NaN'::numeric", name=op.f('ck_recovered_demand_recovered_qty_nonnegative')),
    sa.ForeignKeyConstraint(['dataset_id', 'product_id', 'sales_date'], ['sales_daily.dataset_id', 'sales_daily.product_id', 'sales_daily.sales_date'], name=op.f('fk_recovered_demand_dataset_id_sales_daily'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['run_id', 'dataset_id', 'product_id'], ['run_product.run_id', 'run_product.dataset_id', 'run_product.product_id'], name=op.f('fk_recovered_demand_run_id_run_product'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('run_id', 'product_id', 'sales_date', name=op.f('pk_recovered_demand'))
    )
    op.create_table('sales_hourly',
    sa.Column('dataset_id', sa.BigInteger(), nullable=False),
    sa.Column('product_id', sa.BigInteger(), nullable=False),
    sa.Column('sales_date', sa.Date(), nullable=False),
    sa.Column('hour', sa.SmallInteger(), nullable=False),
    sa.Column('sale_qty', sa.Numeric(precision=20, scale=6), nullable=True),
    sa.Column('is_stockout', sa.Boolean(), nullable=True),
    sa.CheckConstraint("sale_qty >= 0 AND sale_qty <> 'NaN'::numeric", name=op.f('ck_sales_hourly_sale_qty_nonnegative')),
    sa.CheckConstraint('hour BETWEEN 0 AND 23', name=op.f('ck_sales_hourly_hour_range')),
    sa.ForeignKeyConstraint(['dataset_id', 'product_id', 'sales_date'], ['sales_daily.dataset_id', 'sales_daily.product_id', 'sales_daily.sales_date'], name=op.f('fk_sales_hourly_dataset_id_sales_daily'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('dataset_id', 'product_id', 'sales_date', 'hour', name=op.f('pk_sales_hourly'))
    )
    # Both tables must exist before adding the dataset -> run side of the cycle.
    op.create_foreign_key(
        'fk_dataset_active_run', 'dataset', 'pipeline_run',
        ['active_run_id', 'id'], ['id', 'dataset_id'], ondelete='RESTRICT',
    )


def downgrade() -> None:
    # Remove the cycle before dropping pipeline_run or dataset.
    op.drop_constraint('fk_dataset_active_run', 'dataset', type_='foreignkey')
    op.drop_table('sales_hourly')
    op.drop_table('recovered_demand')
    op.drop_table('forecast_quantile')
    op.drop_table('sales_daily')
    op.drop_table('run_product')
    op.drop_index('ix_pipeline_run_dataset_created_at', table_name='pipeline_run')
    op.drop_table('pipeline_run')
    op.drop_table('dataset_product')
    op.drop_table('cost_setting')
    op.drop_table('product')
    op.drop_index('uq_dataset_active_store', table_name='dataset', postgresql_where=sa.text('is_active'))
    op.drop_table('dataset')
    op.drop_table('store')
