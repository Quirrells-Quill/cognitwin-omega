import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Tuple


class TelemetryAutoencoder(nn.Module):
    """
    Deep Autoencoder for feature reconstruction error & physical sensor anomaly scoring.
    """

    def __init__(self, input_dim: int = 16, latent_dim: int = 8):
        super(TelemetryAutoencoder, self).__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 32),
            nn.ReLU(),
            nn.Linear(32, latent_dim),
            nn.ReLU()
        )
        self.decoder = nn.Sequential(
            nn.Linear(latent_dim, 32),
            nn.ReLU(),
            nn.Linear(32, input_dim)
        )

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        latent = self.encoder(x)
        reconstructed = self.decoder(latent)
        # Reconstruction error per sample
        rec_error = torch.mean((x - reconstructed) ** 2, dim=1, keepdim=True)
        rec_score = torch.sigmoid(rec_error)
        return reconstructed, rec_score
