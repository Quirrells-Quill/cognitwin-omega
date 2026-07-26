"""
Training Script for Cognitive Autoencoder.
Trains CognitiveAutoencoder on normal-only synthetic telemetry history.
"""

import torch
import torch.nn as nn
import torch.optim as optim
from data_gen.generator import generate_normal_event
from models.behavioral_engine import CognitiveAutoencoder


def train_cognitive_autoencoder(epochs: int = 10, num_samples: int = 1000):
    print("=== Training CogniTwin-Omega Cognitive Autoencoder ===")

    autoencoder = CognitiveAutoencoder(input_dim=3, bottleneck_dim=16)
    autoencoder.train()

    optimizer = optim.Adam(autoencoder.parameters(), lr=0.002)
    criterion = nn.MSELoss()

    # Generate normal training dataset
    dataset = []
    for _ in range(num_samples):
        ev = generate_normal_event()
        dwell = float(ev["dwell_time_ms"]) / 10000.0
        ui_delta = float(ev["ui_network_delta_ms"]) / 1000.0
        typing_var = float(ev["typing_cadence_variance"]) * 10.0
        dataset.append([dwell, ui_delta, typing_var])

    x_train = torch.tensor(dataset, dtype=torch.float)
    print(f"[TRAIN] Prepared dataset with {num_samples} normal cognitive telemetry samples.")

    for epoch in range(1, epochs + 1):
        optimizer.zero_grad()
        v_Cog, reconstructed = autoencoder(x_train)
        loss = criterion(reconstructed, x_train)
        loss.backward()
        optimizer.step()

        if epoch % 2 == 0 or epoch == epochs:
            print(f"Epoch {epoch}/{epochs} | Autoencoder Reconstruction Loss: {loss.item():.6f}")

    # Save trained checkpoint
    torch.save(autoencoder.state_dict(), "models/trained_autoencoder.pt")
    print("[TRAIN] Saved trained autoencoder checkpoint to 'models/trained_autoencoder.pt'")


if __name__ == "__main__":
    train_cognitive_autoencoder(epochs=10, num_samples=1000)
