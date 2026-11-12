
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger, Boolean, CHAR, CheckConstraint, Date, DateTime, ForeignKey,
    ForeignKeyConstraint, Identity, Index, Numeric, SmallInteger, Text,
    UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Store(Base):
    __tablename__ = "store"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    timezone: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Dataset(Base):
    __tablename__ = "dataset"
    __table_args__ = (
        UniqueConstraint("id", "store_id"),
        ForeignKeyConstraint(
            ["active_run_id", "id"], ["pipeline_run.id", "pipeline_run.dataset_id"],
            name="fk_dataset_active_run", use_alter=True, ondelete="RESTRICT",
        ),
        CheckConstraint("row_count > 0", name="row_count_positive"),
        CheckConstraint("date_min <= date_max", name="date_range"),
        CheckConstraint("NOT is_active OR active_run_id IS NOT NULL", name="active_run_required"),
        Index("uq_dataset_active_store", "store_id", unique=True, postgresql_where=text("is_active")),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    store_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("store.id", ondelete="RESTRICT"))
    file_name: Mapped[str] = mapped_column(Text)
    file_sha256: Mapped[str] = mapped_column(CHAR(64))
    file_storage_key: Mapped[str | None] = mapped_column(Text)
    row_count: Mapped[int] = mapped_column(BigInteger)
    date_min: Mapped[date] = mapped_column(Date)
    date_max: Mapped[date] = mapped_column(Date)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    active_run_id: Mapped[int | None] = mapped_column(BigInteger)


class Product(Base):
    __tablename__ = "product"
    __table_args__ = (
        UniqueConstraint("store_id", "external_code"),
        UniqueConstraint("id", "store_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    store_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("store.id", ondelete="RESTRICT"))
    external_code: Mapped[str] = mapped_column(Text)


class DatasetProduct(Base):
    __tablename__ = "dataset_product"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_id", "store_id"], ["dataset.id", "dataset.store_id"], ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["product_id", "store_id"], ["product.id", "product.store_id"], ondelete="RESTRICT",
        ),
    )

    dataset_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    product_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    store_id: Mapped[int] = mapped_column(BigInteger)
    name: Mapped[str | None] = mapped_column(Text)
    unit: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(Text)


class SalesDaily(Base):
    __tablename__ = "sales_daily"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_id", "product_id"], ["dataset_product.dataset_id", "dataset_product.product_id"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("sale_qty >= 0 AND sale_qty <> 'NaN'::numeric", name="sale_qty_nonnegative"),
        CheckConstraint("stockout_hours BETWEEN 0 AND 24", name="stockout_hours_range"),
    )

    dataset_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    product_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    sales_date: Mapped[date] = mapped_column(Date, primary_key=True)
    sale_qty: Mapped[Decimal] = mapped_column(Numeric(20, 6))
    stockout_hours: Mapped[int | None] = mapped_column(SmallInteger)


class SalesHourly(Base):
    __tablename__ = "sales_hourly"
    __table_args__ = (
        ForeignKeyConstraint(
            ["dataset_id", "product_id", "sales_date"],
            ["sales_daily.dataset_id", "sales_daily.product_id", "sales_daily.sales_date"],
            ondelete="RESTRICT",
        ),
        CheckConstraint("hour BETWEEN 0 AND 23", name="hour_range"),
        CheckConstraint("sale_qty >= 0 AND sale_qty <> 'NaN'::numeric", name="sale_qty_nonnegative"),
    )

    dataset_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    product_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    sales_date: Mapped[date] = mapped_column(Date, primary_key=True)
    hour: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    sale_qty: Mapped[Decimal | None] = mapped_column(Numeric(20, 6))
    is_stockout: Mapped[bool | None] = mapped_column(Boolean)


class PipelineRun(Base):
    __tablename__ = "pipeline_run"
    __table_args__ = (
        UniqueConstraint("id", "dataset_id"),
        CheckConstraint("status IN ('queued', 'running', 'succeeded', 'failed')", name="status_values"),
        Index("ix_pipeline_run_dataset_created_at", "dataset_id", text("created_at DESC")),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    dataset_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("dataset.id", ondelete="RESTRICT"))
    status: Mapped[str] = mapped_column(Text, server_default=text("'queued'"))
    step: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None] = mapped_column(Text)
    code_version: Mapped[str | None] = mapped_column(Text)
    config_hash: Mapped[str | None] = mapped_column(Text)
    run_metadata: Mapped[dict | None] = mapped_column("metadata", JSONB(none_as_null=True))
    model_storage_key: Mapped[str | None] = mapped_column(Text)


class RunProduct(Base):
    __tablename__ = "run_product"
    __table_args__ = (
        ForeignKeyConstraint(
            ["run_id", "dataset_id"], ["pipeline_run.id", "pipeline_run.dataset_id"], ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["dataset_id", "product_id"], ["dataset_product.dataset_id", "dataset_product.product_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("run_id", "dataset_id", "product_id"),
        CheckConstraint("result_status IN ('available', 'fallback', 'unavailable')", name="result_status_values"),
    )

    run_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    product_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    dataset_id: Mapped[int] = mapped_column(BigInteger)
    result_status: Mapped[str] = mapped_column(Text)
    warnings: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))


class RecoveredDemand(Base):
    __tablename__ = "recovered_demand"
    __table_args__ = (
        ForeignKeyConstraint(
            ["run_id", "dataset_id", "product_id"],
            ["run_product.run_id", "run_product.dataset_id", "run_product.product_id"], ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["dataset_id", "product_id", "sales_date"],
            ["sales_daily.dataset_id", "sales_daily.product_id", "sales_daily.sales_date"], ondelete="RESTRICT",
        ),
        CheckConstraint("recovered_qty >= 0 AND recovered_qty <> 'NaN'::numeric", name="recovered_qty_nonnegative"),
    )

    run_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    product_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    sales_date: Mapped[date] = mapped_column(Date, primary_key=True)
    dataset_id: Mapped[int] = mapped_column(BigInteger)
    recovered_qty: Mapped[Decimal | None] = mapped_column(Numeric(20, 6))
    is_censored: Mapped[bool | None] = mapped_column(Boolean)
    method: Mapped[str] = mapped_column(Text)


class ForecastQuantile(Base):
    __tablename__ = "forecast_quantile"
    __table_args__ = (
        ForeignKeyConstraint(
            ["run_id", "dataset_id", "product_id"],
            ["run_product.run_id", "run_product.dataset_id", "run_product.product_id"], ondelete="RESTRICT",
        ),
        CheckConstraint("kind IN ('tomorrow', 'backtest')", name="kind_values"),
        CheckConstraint("quantile_level > 0 AND quantile_level < 1", name="quantile_level_range"),
        CheckConstraint("value >= 0 AND value <> 'NaN'::numeric", name="value_nonnegative"),
        CheckConstraint("forecast_origin_date < target_date", name="origin_before_target"),
    )

    run_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    product_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    target_date: Mapped[date] = mapped_column(Date, primary_key=True)
    kind: Mapped[str] = mapped_column(Text, primary_key=True)
    method: Mapped[str] = mapped_column(Text, primary_key=True)
    quantile_level: Mapped[Decimal] = mapped_column(Numeric(7, 6), primary_key=True)
    dataset_id: Mapped[int] = mapped_column(BigInteger)
    value: Mapped[Decimal] = mapped_column(Numeric(20, 6))
    forecast_origin_date: Mapped[date] = mapped_column(Date)


class CostSetting(Base):
    __tablename__ = "cost_setting"
    __table_args__ = (
        CheckConstraint("cost_over > 0 AND cost_over <> 'NaN'::numeric", name="cost_over_positive"),
        CheckConstraint("cost_under > 0 AND cost_under <> 'NaN'::numeric", name="cost_under_positive"),
    )

    product_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("product.id", ondelete="RESTRICT"), primary_key=True,
    )
    cost_over: Mapped[Decimal] = mapped_column(Numeric(20, 4))
    cost_under: Mapped[Decimal] = mapped_column(Numeric(20, 4))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
