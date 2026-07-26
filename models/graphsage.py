import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import SAGEConv
from typing import Tuple


class GraphSAGEModel(nn.Module):
    """
    GraphSAGE architecture for spatial structure aggregation and node anomaly detection.
    """

    def __init__(self, in_channels: int = 16, hidden_channels: int = 32, out_channels: int = 16):
        super(GraphSAGEModel, self).__init__()
        self.conv1 = SAGEConv(in_channels, hidden_channels, aggr="mean")
        self.conv2 = SAGEConv(hidden_channels, out_channels, aggr="mean")
        self.classifier = nn.Linear(out_channels, 1)

    def forward(self, x: torch.Tensor, edge_index: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        h = self.conv1(x, edge_index)
        h = F.relu(h)
        h = F.dropout(h, p=0.2, training=self.training)
        h_out = self.conv2(h, edge_index)
        scores = torch.sigmoid(self.classifier(h_out))
        return h_out, scores
