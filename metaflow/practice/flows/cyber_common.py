from __future__ import annotations

import json
import os
import random
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    f1_score,
    fbeta_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset


def set_seed(seed: int) -> None:
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def get_device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )


def prepare_data(
    raw_path: str | Path,
    processed_dir: str | Path,
    seed: int = 42,
    train_size: float = 0.6,
    val_size: float = 0.2,
) -> dict[str, Any]:
    raw_path = Path(raw_path)
    processed_dir = Path(processed_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(raw_path)
    df = raw.drop_duplicates().reset_index(drop=True)
    features = [column for column in df.columns if column != "Class"]
    x = df[features]
    y = df["Class"].astype(int)
    test_size = 1.0 - train_size
    x_train, x_rest, y_train, y_rest = train_test_split(
        x, y, test_size=test_size, random_state=seed, stratify=y
    )
    val_ratio = val_size / test_size
    x_val, x_test, y_val, y_test = train_test_split(
        x_rest, y_rest, test_size=1.0 - val_ratio, random_state=seed, stratify=y_rest
    )
    scaler = StandardScaler()
    x_train_scaled = pd.DataFrame(scaler.fit_transform(x_train), columns=features)
    x_val_scaled = pd.DataFrame(scaler.transform(x_val), columns=features)
    x_test_scaled = pd.DataFrame(scaler.transform(x_test), columns=features)
    paths = {
        "train": processed_dir / "train.parquet",
        "val": processed_dir / "val.parquet",
        "test": processed_dir / "test.parquet",
    }
    pd.concat([x_train_scaled, y_train.reset_index(drop=True).rename("Class")], axis=1).to_parquet(
        paths["train"], index=False
    )
    pd.concat([x_val_scaled, y_val.reset_index(drop=True).rename("Class")], axis=1).to_parquet(
        paths["val"], index=False
    )
    pd.concat([x_test_scaled, y_test.reset_index(drop=True).rename("Class")], axis=1).to_parquet(
        paths["test"], index=False
    )
    return {
        "raw_rows": int(len(raw)),
        "unique_rows": int(len(df)),
        "duplicate_rows": int(raw.duplicated().sum()),
        "n_train": int(len(x_train)),
        "n_val": int(len(x_val)),
        "n_test": int(len(x_test)),
        "features": features,
        "class_balance": {str(k): int(v) for k, v in y.value_counts().sort_index().items()},
        "train_path": str(paths["train"]),
        "val_path": str(paths["val"]),
        "test_path": str(paths["test"]),
    }


def load_split(path: str | Path) -> tuple[torch.Tensor, torch.Tensor]:
    df = pd.read_parquet(path)
    features = [column for column in df.columns if column != "Class"]
    x = torch.tensor(df[features].to_numpy(), dtype=torch.float32)
    y = torch.tensor(df["Class"].to_numpy(), dtype=torch.float32).unsqueeze(1)
    return x, y


def build_model(
    input_size: int,
    hidden_sizes: list[int],
    use_batch_norm: bool = False,
    dropout: float = 0.0,
    activation: str = "relu",
) -> nn.Module:
    layers: list[nn.Module] = []
    in_dim = input_size
    for hidden in hidden_sizes:
        layers.append(nn.Linear(in_dim, hidden))
        if use_batch_norm:
            layers.append(nn.BatchNorm1d(hidden))
        layers.append(nn.LeakyReLU(0.01) if activation == "leaky_relu" else nn.ReLU())
        if dropout > 0:
            layers.append(nn.Dropout(dropout))
        in_dim = hidden
    layers.append(nn.Linear(in_dim, 1))
    return nn.Sequential(*layers)


def compute_metrics(
    y_true: np.ndarray, probabilities: np.ndarray, threshold: float
) -> dict[str, float]:
    predictions = (probabilities >= threshold).astype(int)
    return {
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y_true, predictions)),
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "fbeta2": float(fbeta_score(y_true, predictions, beta=2.0, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
        "pr_auc": float(average_precision_score(y_true, probabilities)),
    }


def select_threshold(
    y_true: np.ndarray, probabilities: np.ndarray
) -> tuple[float, dict[str, float]]:
    best_threshold = 0.5
    best_metrics = compute_metrics(y_true, probabilities, best_threshold)
    for threshold in np.arange(0.05, 0.96, 0.01):
        metrics = compute_metrics(y_true, probabilities, float(threshold))
        if (metrics["fbeta2"], metrics["recall"], -abs(threshold - 0.5)) > (
            best_metrics["fbeta2"],
            best_metrics["recall"],
            -abs(best_threshold - 0.5),
        ):
            best_threshold = float(threshold)
            best_metrics = metrics
    return best_threshold, best_metrics


@torch.no_grad()
def evaluate_loader(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
    criterion: nn.Module | None = None,
) -> tuple[np.ndarray, float | None]:
    model.eval()
    chunks: list[np.ndarray] = []
    total_loss = 0.0
    for x, y in loader:
        x = x.to(device)
        y = y.to(device)
        logits = model(x)
        if criterion is not None:
            total_loss += float(criterion(logits, y).item()) * len(x)
        chunks.append(torch.sigmoid(logits).cpu().numpy().ravel())
    probabilities = np.concatenate(chunks)
    loss = total_loss / len(loader.dataset) if criterion is not None else None
    return probabilities, loss


def train_mlp(
    train_path: str | Path,
    val_path: str | Path,
    model_path: str | Path,
    hidden_sizes: list[int],
    use_batch_norm: bool = False,
    dropout: float = 0.0,
    activation: str = "relu",
    lr: float = 1e-3,
    weight_decay: float = 1e-4,
    epochs: int = 120,
    batch_size: int = 128,
    seed: int = 42,
    patience: int = 15,
    weighted_loss: bool = False,
) -> dict[str, Any]:
    set_seed(seed)
    device = get_device()
    x_train, y_train = load_split(train_path)
    x_val, y_val = load_split(val_path)
    generator = torch.Generator().manual_seed(seed)
    train_loader = DataLoader(
        TensorDataset(x_train, y_train), batch_size=batch_size, shuffle=True, generator=generator
    )
    val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=batch_size, shuffle=False)
    model = build_model(x_train.shape[1], hidden_sizes, use_batch_norm, dropout, activation).to(
        device
    )
    pos_weight = None
    if weighted_loss:
        positives = float(y_train.sum().item())
        negatives = float(len(y_train) - positives)
        pos_weight = torch.tensor([negatives / max(positives, 1.0)], device=device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    history: list[dict[str, float]] = []
    best_state: dict[str, torch.Tensor] | None = None
    best_fbeta = -1.0
    best_epoch = 0
    stale = 0
    for epoch in range(1, epochs + 1):
        model.train()
        train_loss = 0.0
        for x_batch, y_batch in train_loader:
            x_batch = x_batch.to(device)
            y_batch = y_batch.to(device)
            optimizer.zero_grad()
            logits = model(x_batch)
            loss = criterion(logits, y_batch)
            loss.backward()
            optimizer.step()
            train_loss += loss.item() * len(x_batch)
        train_loss /= len(train_loader.dataset)
        val_probabilities, val_loss = evaluate_loader(model, val_loader, device, criterion)
        val_metrics = compute_metrics(y_val.numpy().ravel().astype(int), val_probabilities, 0.5)
        log_row = {
            "epoch": epoch,
            "train_loss": float(train_loss),
            "val_loss": float(val_loss) if val_loss is not None else 0.0,
            "val_fbeta2": val_metrics["fbeta2"],
            "val_recall": val_metrics["recall"],
            "val_roc_auc": val_metrics["roc_auc"],
        }
        history.append(log_row)
        scheduler.step()
        if val_metrics["fbeta2"] > best_fbeta + 1e-4:
            best_fbeta = val_metrics["fbeta2"]
            best_epoch = epoch
            stale = 0
            best_state = {
                key: value.detach().cpu().clone() for key, value in model.state_dict().items()
            }
        else:
            stale += 1
            if stale >= patience:
                break
    model.load_state_dict(best_state or model.state_dict())
    model.eval()
    val_probabilities, _ = evaluate_loader(model, val_loader, device)
    threshold, val_metrics = select_threshold(y_val.numpy().ravel().astype(int), val_probabilities)
    model_path = Path(model_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), model_path)
    return {
        "model_path": str(model_path),
        "threshold": float(threshold),
        "metrics": val_metrics,
        "history": history,
        "best_epoch": best_epoch,
        "stopped_epoch": len(history),
        "model_params": {
            "input_size": int(x_train.shape[1]),
            "hidden_sizes": hidden_sizes,
            "use_batch_norm": use_batch_norm,
            "dropout": dropout,
            "activation": activation,
            "lr": lr,
            "weight_decay": weight_decay,
            "batch_size": batch_size,
            "weighted_loss": weighted_loss,
        },
    }


def load_model(
    model_path: str | Path, model_params: dict[str, Any], device: torch.device
) -> nn.Module:
    model = build_model(
        input_size=model_params["input_size"],
        hidden_sizes=model_params["hidden_sizes"],
        use_batch_norm=model_params["use_batch_norm"],
        dropout=model_params["dropout"],
        activation=model_params["activation"],
    ).to(device)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.eval()
    return model


@torch.no_grad()
def evaluate_test(
    test_path: str | Path,
    model_path: str | Path,
    model_params: dict[str, Any],
    threshold: float,
    report_path: str | Path | None = None,
) -> dict[str, Any]:
    device = get_device()
    model = load_model(model_path, model_params, device)
    x_test, y_test = load_split(test_path)
    loader = DataLoader(TensorDataset(x_test, y_test), batch_size=256, shuffle=False)
    probabilities, _ = evaluate_loader(model, loader, device)
    y_true = y_test.numpy().ravel().astype(int)
    metrics = compute_metrics(y_true, probabilities, threshold)
    predictions = (probabilities >= threshold).astype(int)
    report = classification_report(y_true, predictions, digits=4, zero_division=0)
    if report_path is not None:
        Path(report_path).parent.mkdir(parents=True, exist_ok=True)
        Path(report_path).write_text(report, encoding="utf-8")
    return {"metrics": metrics, "report": report, "y_true": y_true, "probabilities": probabilities}


def save_history_plot(history: list[dict[str, float]], path: str | Path) -> None:
    epochs = [row["epoch"] for row in history]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].plot(epochs, [row["train_loss"] for row in history], label="train")
    ax[0].plot(epochs, [row["val_loss"] for row in history], label="val")
    ax[0].set_xlabel("epoch")
    ax[0].set_ylabel("loss")
    ax[0].legend()
    ax[1].plot(epochs, [row["val_fbeta2"] for row in history], color="tab:green")
    ax[1].set_xlabel("epoch")
    ax[1].set_ylabel("val F-beta2")
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)
