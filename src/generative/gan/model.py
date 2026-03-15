"""Wasserstein GAN with Gradient Penalty for material composition generation."""
import torch
import torch.nn as nn
import logging

logger = logging.getLogger(__name__)


class Generator(nn.Module):
    """Generator network: maps latent noise → composition vector."""

    def __init__(self, latent_dim: int = 64, output_dim: int = 20, hidden_dim: int = 128):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(latent_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.LeakyReLU(0.2),
            nn.Linear(hidden_dim, hidden_dim * 2),
            nn.LayerNorm(hidden_dim * 2),
            nn.LeakyReLU(0.2),
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.LeakyReLU(0.2),
            nn.Linear(hidden_dim, output_dim),
            nn.Softmax(dim=-1),  # Output sums to 1 (composition percentages)
        )

    def forward(self, z: torch.Tensor) -> torch.Tensor:
        return self.net(z) * 100  # Scale to percentages (0-100)


class Critic(nn.Module):
    """Critic (discriminator) network: scores composition realism."""

    def __init__(self, input_dim: int = 20, hidden_dim: int = 128):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim * 2),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.LeakyReLU(0.2),
            nn.Linear(hidden_dim, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class WGAN_GP(nn.Module):
    """Wasserstein GAN with Gradient Penalty for stable training."""

    def __init__(self, latent_dim: int = 64, composition_dim: int = 20, hidden_dim: int = 128):
        super().__init__()
        self.latent_dim = latent_dim
        self.generator = Generator(latent_dim, composition_dim, hidden_dim)
        self.critic = Critic(composition_dim, hidden_dim)

    def generate(self, batch_size: int, device: str = "cpu") -> torch.Tensor:
        """Generate batch of candidate compositions."""
        z = torch.randn(batch_size, self.latent_dim, device=device)
        return self.generator(z)

    def gradient_penalty(self, real: torch.Tensor, fake: torch.Tensor,
                         device: str = "cpu", lambda_gp: float = 10.0) -> torch.Tensor:
        """Compute gradient penalty for WGAN-GP."""
        batch_size = real.size(0)
        alpha = torch.rand(batch_size, 1, device=device)
        interpolated = (alpha * real + (1 - alpha) * fake).requires_grad_(True)

        critic_score = self.critic(interpolated)

        gradients = torch.autograd.grad(
            outputs=critic_score,
            inputs=interpolated,
            grad_outputs=torch.ones_like(critic_score),
            create_graph=True,
            retain_graph=True,
        )[0]

        gradient_norm = gradients.view(batch_size, -1).norm(2, dim=1)
        penalty = lambda_gp * ((gradient_norm - 1) ** 2).mean()
        return penalty
