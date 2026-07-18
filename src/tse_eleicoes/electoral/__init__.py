"""API pública para acesso e operação das famílias eleitorais."""

from .dataset import ELECTORAL_FAMILIES, ElectoralDataset

__all__ = ["ELECTORAL_FAMILIES", "ElectoralDataset"]
