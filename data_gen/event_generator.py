import numpy as np
import pandas as pd
import torch
from torch_geometric.data import Data
from typing import Dict, Any, Tuple


class SyntheticEventGenerator:
    """
    Simulates cyber-physical telemetry streams and spatio-temporal graph topologies
    for industrial control digital twin systems.
    """

    def __init__(self, num_nodes: int = 50, feature_dim: int = 16, random_seed: int = 42):
        self.num_nodes = num_nodes
        self.feature_dim = feature_dim
        np.random.seed(random_seed)
        torch.manual_seed(random_seed)
        self.edge_index = self._generate_graph_topology()

    def _generate_graph_topology(self) -> torch.Tensor:
        """Generates a random connected graph topology representing physical sensor networks."""
        edges = []
        for i in range(self.num_nodes):
            # Connect to next node sequentially for chain connectivity
            edges.append([i, (i + 1) % self.num_nodes])
            # Random additional links
            target = np.random.randint(0, self.num_nodes)
            if target != i:
                edges.append([i, target])
        
        edge_index = torch.tensor(edges, dtype=torch.long).t().contiguous()
        return edge_index

    def generate_telemetry_batch(self, anomaly_ratio: float = 0.1) -> Tuple[Data, pd.DataFrame]:
        """
        Generates a single time-step batch of node features and corresponding tabular log frame.
        """
        # Baseline normal features
        x_features = np.random.normal(loc=0.0, scale=1.0, size=(self.num_nodes, self.feature_dim))
        labels = np.zeros(self.num_nodes, dtype=int)

        # Inject anomalies
        num_anomalies = int(self.num_nodes * anomaly_ratio)
        if num_anomalies > 0:
            anom_indices = np.random.choice(self.num_nodes, size=num_anomalies, replace=False)
            x_features[anom_indices] += np.random.uniform(3.5, 7.0, size=(num_anomalies, self.feature_dim))
            labels[anom_indices] = 1

        x_tensor = torch.tensor(x_features, dtype=torch.float)
        y_tensor = torch.tensor(labels, dtype=torch.long)

        pyg_data = Data(x=x_tensor, edge_index=self.edge_index, y=y_tensor)

        # Tabular pandas representation
        df_records = []
        for idx in range(self.num_nodes):
            record = {
                "node_id": idx,
                "is_anomaly": labels[idx],
                "cpu_load": float(x_features[idx, 0]),
                "temp_sensor": float(x_features[idx, 1]),
                "network_latency": float(x_features[idx, 2]),
                "pressure_val": float(x_features[idx, 3]),
            }
            df_records.append(record)
        
        return pyg_data, pd.DataFrame(df_records)


if __name__ == "__main__":
    generator = SyntheticEventGenerator(num_nodes=20)
    data, df = generator.generate_telemetry_batch(anomaly_ratio=0.15)
    print(f"Generated PyG Graph with {data.num_nodes} nodes and {data.num_edges} edges.")
    print("Sample Telemetry DataFrame:")
    print(df.head())
