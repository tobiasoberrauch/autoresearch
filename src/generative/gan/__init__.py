try:
    from .model import WGAN_GP
except ImportError:
    WGAN_GP = None

try:
    from .trainer import GANTrainer
except ImportError:
    GANTrainer = None

try:
    from .generator import CandidateGenerator
except ImportError:
    CandidateGenerator = None

__all__ = ["WGAN_GP", "GANTrainer", "CandidateGenerator"]
