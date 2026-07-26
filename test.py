import torch
import torch_geometric
import torch_scatter

import torch_sparse
import torch_geometric_temporal
import hdbscan
import shap

print(shap.__version__)

print("HDBSCAN OK")
print("Temporal OK")

print("torch_sparse imported successfully")
x = torch.tensor([1,2,3])
print(x)
print(torch_geometric.__version__)
print(torch.__version__)
print(torch.cuda.is_available())