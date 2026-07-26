import numpy as np
import torch
from typing import Dict, Any, Tuple

try:
    import hdbscan
    HAS_HDBSCAN = True
except ImportError:
    HAS_HDBSCAN = False
    from sklearn.cluster import DBSCAN


class COIClusteringEngine:
    """
    Community of Interest (COI) clustering engine for identifying node clusters
    and computing cluster deviation anomaly scores.
    """

    def __init__(self, min_cluster_size: int = 3, min_samples: int = 2):
        self.min_cluster_size = min_cluster_size
        self.min_samples = min_samples

    def fit_predict(self, embeddings: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Fits HDBSCAN (or DBSCAN fallback) on node embeddings and returns cluster IDs & anomaly outlier scores.
        """
        if HAS_HDBSCAN:
            clusterer = hdbscan.HDBSCAN(
                min_cluster_size=self.min_cluster_size,
                min_samples=self.min_samples,
                gen_min_span_tree=True
            )
            labels = clusterer.fit_predict(embeddings)
            outlier_scores = clusterer.outlier_scores_
            # Replace NaNs if present
            outlier_scores = np.nan_to_num(outlier_scores, nan=0.0)
        else:
            dbscan = DBSCAN(eps=1.5, min_samples=self.min_samples)
            labels = dbscan.fit_predict(embeddings)
            # Simple outlier distance metric fallback for DBSCAN
            outlier_scores = (labels == -1).astype(float)

        return labels, outlier_scores
