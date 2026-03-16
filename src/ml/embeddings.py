import numpy as np
from typing import Any

class CompositionEmbedder:
    """Generate vector embeddings from material compositions for similarity search."""

    EMBEDDING_DIM = 512

    def __init__(self, ingredient_vocab: dict[str, int] | None = None):
        self.ingredient_vocab = ingredient_vocab or {}
        self._next_idx = len(self.ingredient_vocab)

    def _get_ingredient_idx(self, name: str) -> int:
        if name not in self.ingredient_vocab:
            self.ingredient_vocab[name] = self._next_idx
            self._next_idx += 1
        return self.ingredient_vocab[name]

    def embed(self, composition: dict[str, float]) -> np.ndarray:
        """Embed a composition {ingredient_name: percentage} into a fixed-size vector."""
        vec = np.zeros(self.EMBEDDING_DIM, dtype=np.float32)
        for ingredient, percentage in composition.items():
            idx = self._get_ingredient_idx(ingredient)
            # Hash-based feature placement with percentage weighting
            positions = [
                (hash(f"{ingredient}_{i}") % self.EMBEDDING_DIM)
                for i in range(8)
            ]
            for pos in positions:
                vec[pos] += percentage / 100.0
        # L2 normalize
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm
        return vec

    def embed_batch(self, compositions: list[dict[str, float]]) -> np.ndarray:
        return np.array([self.embed(c) for c in compositions])
