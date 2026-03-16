"""Training service — orchestrates GAN training with DB persistence."""
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional
from uuid import uuid4

import torch
from sqlalchemy import select, desc

from src.models.base import async_session
from src.models.formulation import MaterialFormulation
from src.models.formulation_ingredient import FormulationIngredient
from src.models.ingredient import Ingredient
from src.models.training_run import TrainingRun
from src.generative.gan.model import WGAN_GP
from src.generative.gan.trainer import GANTrainer

logger = logging.getLogger(__name__)

MIN_FORMULATIONS = 50
DEFAULT_MODEL_DIR = "models/gan"


class TrainingService:
    """Orchestrates WGAN-GP training on formulation data."""

    async def load_training_data(self, domain: str | None = None) -> tuple[list[dict[str, float]], list[str]]:
        """Load formulation data from DB as training-ready format.

        Returns:
            (compositions, ingredient_names) where compositions is a list of
            {ingredient_name: percentage} dicts and ingredient_names is the
            ordered list of all ingredient names encountered.
        """
        async with async_session() as session:
            # Get all formulations, optionally filtered by domain
            form_query = select(MaterialFormulation)
            if domain:
                form_query = form_query.where(MaterialFormulation.application_domain == domain)

            form_result = await session.execute(form_query)
            formulations = form_result.scalars().all()

            if not formulations:
                return [], []

            # Collect all ingredient names
            all_ingredient_ids = set()
            formulation_data = []

            for form in formulations:
                fi_result = await session.execute(
                    select(FormulationIngredient, Ingredient)
                    .join(Ingredient, FormulationIngredient.ingredient_id == Ingredient.id)
                    .where(FormulationIngredient.formulation_id == form.id)
                )
                composition = {}
                for fi, ing in fi_result.all():
                    composition[ing.name] = float(fi.percentage)
                    all_ingredient_ids.add(ing.name)

                if composition:
                    formulation_data.append(composition)

            ingredient_names = sorted(all_ingredient_ids)
            return formulation_data, ingredient_names

    async def train(
        self,
        epochs: int = 100,
        batch_size: int = 32,
        lr: float = 1e-4,
        domain: str | None = None,
        resume: bool = False,
        output_path: str | None = None,
        progress_callback: Callable | None = None,
    ) -> dict:
        """Train WGAN-GP on formulation data.

        Args:
            epochs: Number of epochs to train.
            batch_size: Training batch size.
            lr: Learning rate.
            domain: Filter training data by domain.
            resume: Resume from latest checkpoint.
            output_path: Custom path for saving weights.
            progress_callback: Called with (epoch, total, critic_loss, gen_loss).

        Returns:
            Dict with training results and model path.
        """
        # Load data
        compositions, ingredient_names = await self.load_training_data(domain)

        if len(compositions) < MIN_FORMULATIONS:
            return {
                "error": f"Not enough training data: {len(compositions)} formulations (minimum: {MIN_FORMULATIONS})",
                "dataset_size": len(compositions),
            }

        composition_dim = len(ingredient_names)
        device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"

        # Initialize trainer
        trainer = GANTrainer(
            composition_dim=composition_dim,
            lr=lr,
            device=device,
        )

        # Resume from checkpoint if requested
        start_epoch = 0
        if resume:
            latest = await self.load_latest_model(domain)
            if latest:
                trainer.load(latest["model_path"])
                start_epoch = latest["epochs_completed"]
                logger.info(f"Resuming from epoch {start_epoch}")

        # Prepare data
        real_data = trainer.prepare_data(compositions, ingredient_names)

        # Create training run record
        os.makedirs(DEFAULT_MODEL_DIR, exist_ok=True)
        domain_str = domain or "general"
        date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_filename = f"{domain_str}_{epochs + start_epoch}ep_{date_str}.pt"
        model_path = output_path or os.path.join(DEFAULT_MODEL_DIR, model_filename)

        training_run_id = uuid4()
        async with async_session() as session:
            run = TrainingRun(
                id=training_run_id,
                model_path=model_path,
                material_domain=domain_str,
                epochs_completed=start_epoch,
                epochs_requested=epochs + start_epoch,
                batch_size=batch_size,
                learning_rate=lr,
                dataset_size=len(compositions),
                ingredient_count=composition_dim,
                ingredient_names=ingredient_names,
                status="training",
                started_at=datetime.now(timezone.utc),
            )
            session.add(run)
            await session.commit()

        # Train
        t0 = time.monotonic()
        try:
            result = trainer.train(
                real_data=real_data,
                epochs=epochs,
                batch_size=batch_size,
                progress_callback=progress_callback,
            )

            # Save model
            trainer.save(model_path)
            elapsed = time.monotonic() - t0

            # Update training run
            async with async_session() as session:
                db_result = await session.execute(
                    select(TrainingRun).where(TrainingRun.id == training_run_id)
                )
                run = db_result.scalar_one()
                run.status = "completed"
                run.epochs_completed = epochs + start_epoch
                run.critic_loss_final = result.get("final_critic_loss")
                run.generator_loss_final = result.get("final_gen_loss")
                run.completed_at = datetime.now(timezone.utc)
                await session.commit()

            return {
                "status": "completed",
                "model_path": model_path,
                "training_run_id": str(training_run_id),
                "epochs": epochs + start_epoch,
                "dataset_size": len(compositions),
                "ingredient_count": composition_dim,
                "elapsed_seconds": round(elapsed, 1),
                "critic_loss": result.get("final_critic_loss"),
                "generator_loss": result.get("final_gen_loss"),
                "device": device,
            }

        except KeyboardInterrupt:
            # Save partial checkpoint on interrupt
            trainer.save(model_path)
            async with async_session() as session:
                db_result = await session.execute(
                    select(TrainingRun).where(TrainingRun.id == training_run_id)
                )
                run = db_result.scalar_one()
                run.status = "interrupted"
                run.completed_at = datetime.now(timezone.utc)
                await session.commit()

            return {
                "status": "interrupted",
                "model_path": model_path,
                "message": "Training interrupted. Partial checkpoint saved. Resume with --resume.",
            }

        except Exception as e:
            async with async_session() as session:
                db_result = await session.execute(
                    select(TrainingRun).where(TrainingRun.id == training_run_id)
                )
                run = db_result.scalar_one()
                run.status = "failed"
                run.completed_at = datetime.now(timezone.utc)
                await session.commit()

            return {"status": "failed", "error": str(e)}

    async def load_latest_model(self, domain: str | None = None) -> dict | None:
        """Load the latest completed training run for a domain."""
        async with async_session() as session:
            query = (
                select(TrainingRun)
                .where(TrainingRun.status.in_(["completed", "interrupted"]))
                .order_by(desc(TrainingRun.completed_at))
            )
            if domain:
                query = query.where(TrainingRun.material_domain == domain)

            result = await session.execute(query)
            run = result.scalar_one_or_none()
            if not run:
                return None

            return {
                "model_path": run.model_path,
                "epochs_completed": run.epochs_completed,
                "ingredient_names": run.ingredient_names,
                "ingredient_count": run.ingredient_count,
                "material_domain": run.material_domain,
                "dataset_size": run.dataset_size,
                "training_run_id": str(run.id),
            }

    async def get_training_runs(self, domain: str | None = None) -> list[dict]:
        """List all training runs."""
        async with async_session() as session:
            query = select(TrainingRun).order_by(desc(TrainingRun.created_at))
            if domain:
                query = query.where(TrainingRun.material_domain == domain)

            result = await session.execute(query)
            runs = result.scalars().all()
            return [
                {
                    "id": str(r.id),
                    "model_path": r.model_path,
                    "domain": r.material_domain,
                    "epochs": r.epochs_completed,
                    "dataset_size": r.dataset_size,
                    "status": r.status,
                    "started_at": str(r.started_at) if r.started_at else None,
                }
                for r in runs
            ]
