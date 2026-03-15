"""Training loop for WGAN-GP material composition generator."""
import logging
import time
from pathlib import Path
from typing import Optional

import torch
import torch.optim as optim
import numpy as np

from src.generative.gan.model import WGAN_GP

logger = logging.getLogger(__name__)


class GANTrainer:
    """Train WGAN-GP on existing formulation data."""

    def __init__(self, latent_dim: int = 64, composition_dim: int = 20,
                 hidden_dim: int = 128, lr: float = 1e-4,
                 critic_iterations: int = 5, device: str = "cpu"):
        self.device = device
        self.critic_iterations = critic_iterations

        self.model = WGAN_GP(latent_dim, composition_dim, hidden_dim).to(device)
        self.opt_gen = optim.Adam(self.model.generator.parameters(), lr=lr, betas=(0.0, 0.9))
        self.opt_critic = optim.Adam(self.model.critic.parameters(), lr=lr, betas=(0.0, 0.9))

    def prepare_data(self, compositions: list[dict[str, float]],
                     ingredient_names: list[str]) -> torch.Tensor:
        """Convert composition dicts to tensor."""
        data = []
        for comp in compositions:
            row = [comp.get(name, 0.0) for name in ingredient_names]
            data.append(row)
        return torch.tensor(data, dtype=torch.float32, device=self.device)

    def train(self, real_data: torch.Tensor, epochs: int = 100,
              batch_size: int = 32,
              progress_callback=None) -> dict:
        """Train the WGAN-GP model.

        Args:
            progress_callback: Optional callable(epoch, epochs_total, critic_loss, gen_loss)
                               called after each epoch.
        """
        start = time.monotonic()
        n_samples = real_data.size(0)
        losses = {"critic": [], "generator": []}

        for epoch in range(epochs):
            # Shuffle data
            perm = torch.randperm(n_samples, device=self.device)

            for i in range(0, n_samples, batch_size):
                batch = real_data[perm[i:i + batch_size]]
                if batch.size(0) < 2:
                    continue

                # Train critic
                for _ in range(self.critic_iterations):
                    fake = self.model.generate(batch.size(0), self.device)
                    critic_real = self.model.critic(batch).mean()
                    critic_fake = self.model.critic(fake.detach()).mean()
                    gp = self.model.gradient_penalty(batch, fake.detach(), self.device)
                    critic_loss = critic_fake - critic_real + gp

                    self.opt_critic.zero_grad()
                    critic_loss.backward()
                    self.opt_critic.step()

                # Train generator
                fake = self.model.generate(batch.size(0), self.device)
                gen_loss = -self.model.critic(fake).mean()

                self.opt_gen.zero_grad()
                gen_loss.backward()
                self.opt_gen.step()

                losses["critic"].append(critic_loss.item())
                losses["generator"].append(gen_loss.item())

            c_loss = losses["critic"][-1] if losses["critic"] else 0
            g_loss = losses["generator"][-1] if losses["generator"] else 0

            if progress_callback:
                progress_callback(epoch + 1, epochs, c_loss, g_loss)

            if (epoch + 1) % 20 == 0:
                logger.info(f"Epoch {epoch+1}/{epochs} | Critic: {c_loss:.4f} | Gen: {g_loss:.4f}")

        elapsed = time.monotonic() - start
        return {
            "epochs": epochs,
            "training_time_s": round(elapsed, 2),
            "final_critic_loss": losses["critic"][-1] if losses["critic"] else 0,
            "final_gen_loss": losses["generator"][-1] if losses["generator"] else 0,
        }

    def save(self, path: str) -> None:
        """Save model weights."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        torch.save(self.model.state_dict(), path)
        logger.info(f"Model saved to {path}")

    def load(self, path: str) -> None:
        """Load model weights."""
        self.model.load_state_dict(torch.load(path, map_location=self.device, weights_only=True))
        logger.info(f"Model loaded from {path}")
