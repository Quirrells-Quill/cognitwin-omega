import torch
import torch.nn as nn
from torch_geometric.nn import GCNConv
from typing import Tuple, Optional


class TemporalGConvGRUModel(nn.Module):
    """
    Spatio-temporal neural network model using PyG GCNConv spatial message passing
    and PyTorch native nn.LSTM for temporal sequence recurrence without external C++ binary extensions.
    """

    def __init__(self, in_channels: int = 16, hidden_dim: int = 32, out_channels: int = 16):
        super(TemporalGConvGRUModel, self).__init__()
        self.gcn = GCNConv(in_channels, hidden_dim)
        self.lstm = nn.LSTM(hidden_dim, out_channels, batch_first=True)
        self.classifier = nn.Linear(out_channels, 1)

    def forward(
        self, x: torch.Tensor, edge_index: torch.Tensor, hidden: Optional[Tuple[torch.Tensor, torch.Tensor]] = None
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        # Spatial graph convolution step
        spatial_emb = torch.relu(self.gcn(x, edge_index))
        
        # Temporal LSTM step (seq_len=1 for streaming telemetry)
        lstm_in = spatial_emb.unsqueeze(1)  # shape: (N_nodes, 1, hidden_dim)
        lstm_out, _ = self.lstm(lstm_in, hidden)
        h_out = lstm_out.squeeze(1)  # shape: (N_nodes, out_channels)
        
        scores = torch.sigmoid(self.classifier(h_out))
        return h_out, scores
