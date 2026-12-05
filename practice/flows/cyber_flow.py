from pathlib import Path

import numpy as np
import pandas as pd
import torch
from metaflow import Config, FlowSpec, Parameter, card, current, retry, step, timeout
from torch.utils.data import DataLoader, TensorDataset

from cyber_common import (
    evaluate_loader,
    evaluate_test,
    load_model,
    load_split,
    prepare_data,
    save_history_plot,
    save_json,
    train_mlp,
)


VARIANTS = {
    "baseline": {"hidden_sizes": [64, 32], "use_batch_norm": False, "dropout": 0.0, "activation": "relu", "weighted_loss": False},
    "bn_dropout": {"hidden_sizes": [128, 64, 32], "use_batch_norm": True, "dropout": 0.1, "activation": "leaky_relu", "weighted_loss": False},
    "weighted": {"hidden_sizes": [128, 64, 32, 16], "use_batch_norm": True, "dropout": 0.15, "activation": "leaky_relu", "weighted_loss": True},
}


class CyberFlow(FlowSpec):
    config = Config("config", default="config.json")
    epochs = Parameter("epochs", default=120, type=int)
    lr = Parameter("lr", default=1e-3, type=float)
    batch_size = Parameter("batch_size", default=128, type=int)
    seed = Parameter("seed", default=42, type=int)

    def _train_variant(self, name):
        result = train_mlp(
            self.train_path,
            self.val_path,
            Path(self.config.artifacts_dir) / current.run_id / f"{name}.pt",
            lr=self.lr,
            epochs=self.epochs,
            batch_size=self.batch_size,
            seed=self.seed,
            **VARIANTS[name],
        )
        save_history_plot(
            result["history"],
            Path(self.config.artifacts_dir) / current.run_id / f"{name}_history.png",
        )
        self.experiment = {"name": name, **result}
        print(f"{name} validation:", result["metrics"])

    @card
    @step
    def start(self):
        raw = pd.read_csv(self.config.raw_path)
        self.raw_summary = {
            "rows": int(len(raw)),
            "columns": int(raw.shape[1]),
            "duplicates": int(raw.duplicated().sum()),
            "missing": int(raw.isna().sum().sum()),
            "class_balance": {
                str(k): int(v) for k, v in raw["Class"].value_counts().sort_index().items()
            },
        }
        print("Raw data:", self.raw_summary)
        self.next(self.prepare)

    @step
    def prepare(self):
        prepared = prepare_data(self.config.raw_path, self.config.processed_dir, seed=self.seed)
        self.prepared = prepared
        self.train_path = prepared["train_path"]
        self.val_path = prepared["val_path"]
        self.test_path = prepared["test_path"]
        self.feature_names = prepared["features"]
        self.split_sizes = {
            "train": prepared["n_train"],
            "val": prepared["n_val"],
            "test": prepared["n_test"],
        }
        print("Prepared splits:", self.split_sizes, "class balance:", prepared["class_balance"])
        self.next(self.train_baseline, self.train_bn_dropout, self.train_weighted)

    @retry(times=2)
    @timeout(seconds=config.timeout_seconds)
    @step
    def train_baseline(self):
        self._train_variant("baseline")
        self.next(self.join)

    @retry(times=2)
    @timeout(seconds=config.timeout_seconds)
    @step
    def train_bn_dropout(self):
        self._train_variant("bn_dropout")
        self.next(self.join)

    @retry(times=2)
    @timeout(seconds=config.timeout_seconds)
    @step
    def train_weighted(self):
        self._train_variant("weighted")
        self.next(self.join)

    @card
    @step
    def join(self, inputs):
        self.experiments = {inp.experiment["name"]: inp.experiment for inp in inputs}
        self.results = {name: exp["metrics"] for name, exp in self.experiments.items()}
        self.best_model = max(self.results, key=lambda name: self.results[name]["fbeta2"])
        self.best_metrics = self.results[self.best_model]
        self.merge_artifacts(inputs, exclude=["experiment"])
        print("Best model:", self.best_model, self.best_metrics)
        self.next(self.evaluate)

    @card
    @step
    def evaluate(self):
        best = self.experiments[self.best_model]
        threshold = best["metrics"]["threshold"]
        report_path = Path(self.config.artifacts_dir) / current.run_id / "classification_report.txt"
        result = evaluate_test(
            self.test_path,
            best["model_path"],
            best["model_params"],
            threshold,
            report_path=report_path,
        )
        self.test_metrics = result["metrics"]
        self.test_report = result["report"]
        self.report_path = str(report_path)
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model = load_model(best["model_path"], best["model_params"], device)
        x_val, y_val = load_split(self.val_path)
        val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=256, shuffle=False)
        val_probabilities, _ = evaluate_loader(model, val_loader, device)
        run_dir = Path(self.config.artifacts_dir) / current.run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        np.save(run_dir / "val_scores.npy", val_probabilities)
        np.save(run_dir / "val_labels.npy", y_val.numpy().ravel().astype(int))
        self.val_scores_path = str(run_dir / "val_scores.npy")
        self.val_labels_path = str(run_dir / "val_labels.npy")
        save_json(run_dir / "test_metrics.json", self.test_metrics)
        print(self.test_report)
        self.next(self.publish)

    @step
    def publish(self):
        import json

        approval_path = Path(self.config.approval_file)
        if not approval_path.exists():
            raise RuntimeError(
                f"Approval file is missing: {approval_path}. Create it and run resume."
            )
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
        if not approval.get("approved", False):
            raise RuntimeError("Approval file must contain approved=true")
        self.approval = approval
        self.published = True
        self.next(self.end)

    @step
    def end(self):
        self.summary = {
            "best_model": self.best_model,
            "validation": self.best_metrics,
            "test": self.test_metrics,
            "models": list(self.results),
        }
        save_json(Path(self.config.artifacts_dir) / current.run_id / "summary.json", self.summary)
        print(
            "Done:",
            self.summary["best_model"],
            "test F-beta2 =",
            round(self.test_metrics["fbeta2"], 4),
        )


if __name__ == "__main__":
    CyberFlow()
