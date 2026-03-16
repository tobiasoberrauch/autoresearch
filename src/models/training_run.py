"""TrainingRun model — tracks GAN training sessions."""
import uuid
from datetime import datetime
from typing import Optional, Any

from sqlalchemy import String, Integer, Float, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID, JSONB

from src.models.base import Base, TimestampMixin


class TrainingRun(TimestampMixin, Base):
    __tablename__ = "training_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    model_path: Mapped[str] = mapped_column(String(512), nullable=False)
    material_domain: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True
    )
    epochs_completed: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    epochs_requested: Mapped[int] = mapped_column(Integer, nullable=False)
    batch_size: Mapped[int] = mapped_column(
        Integer, nullable=False, default=32
    )
    learning_rate: Mapped[float] = mapped_column(
        Float, nullable=False, default=1e-4
    )
    critic_loss_final: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    generator_loss_final: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    dataset_size: Mapped[int] = mapped_column(Integer, nullable=False)
    ingredient_count: Mapped[int] = mapped_column(Integer, nullable=False)
    ingredient_names: Mapped[Any] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="training"
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
