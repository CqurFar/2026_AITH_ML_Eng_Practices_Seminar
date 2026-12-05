from pathlib import Path

from metaflow import Config, FlowSpec, Parameter, current, step

from cyber_common import save_history_plot, save_json, train_mlp


class SearchFlow(FlowSpec):
    config = Config("config", default="config.json")
    epochs = Parameter("epochs", default=120, type=int)
    seed = Parameter("seed", default=42, type=int)

    @step
    def start(self):
        train_path = Path(self.config.processed_dir) / "train.parquet"
        val_path = Path(self.config.processed_dir) / "val.parquet"
        if not train_path.exists() or not val_path.exists():
            raise FileNotFoundError("Run CyberFlow first: processed parquet files are missing")
        self.train_path = str(train_path)
        self.val_path = str(val_path)
        self.candidates = [
            {
                "name": "small_relu",
                "hidden_sizes": [32, 16],
                "use_batch_norm": False,
                "dropout": 0.0,
                "activation": "relu",
                "weighted_loss": False,
            },
            {
                "name": "medium_bn",
                "hidden_sizes": [64, 32],
                "use_batch_norm": True,
                "dropout": 0.1,
                "activation": "leaky_relu",
                "weighted_loss": False,
            },
            {
                "name": "wide_bn_weighted",
                "hidden_sizes": [128, 64],
                "use_batch_norm": True,
                "dropout": 0.15,
                "activation": "leaky_relu",
                "weighted_loss": True,
            },
        ]
        self.next(self.train_candidate, foreach="candidates")

    @step
    def train_candidate(self):
        candidate = self.input
        result = train_mlp(
            self.train_path,
            self.val_path,
            Path(self.config.artifacts_dir) / "search" / current.run_id / f"{candidate['name']}.pt",
            hidden_sizes=candidate["hidden_sizes"],
            use_batch_norm=candidate["use_batch_norm"],
            dropout=candidate["dropout"],
            activation=candidate["activation"],
            epochs=self.epochs,
            seed=self.seed,
            weighted_loss=candidate["weighted_loss"],
        )
        self.candidate = candidate
        self.model_name = candidate["name"]
        self.metrics = result["metrics"]
        self.model_path = result["model_path"]
        self.model_params = result["model_params"]
        self.history = result["history"]
        save_history_plot(
            self.history,
            Path(self.config.artifacts_dir)
            / "search"
            / current.run_id
            / f"{candidate['name']}_history.png",
        )
        print(f"{candidate['name']} validation:", self.metrics)
        self.next(self.join)

    @step
    def join(self, inputs):
        self.results = {inp.model_name: inp.metrics for inp in inputs}
        self.best_candidate = max(self.results, key=lambda name: self.results[name]["fbeta2"])
        self.best_metrics = self.results[self.best_candidate]
        self.merge_artifacts(
            inputs,
            exclude=["candidate", "model_name", "metrics", "model_path", "model_params", "history"],
        )
        print("Best candidate:", self.best_candidate, self.best_metrics)
        self.next(self.end)

    @step
    def end(self):
        payload = {
            "best_candidate": self.best_candidate,
            "best_metrics": self.best_metrics,
            "results": self.results,
        }
        save_json(
            Path(self.config.artifacts_dir) / "search" / current.run_id / "summary.json", payload
        )
        print("Search done:", self.best_candidate)


if __name__ == "__main__":
    SearchFlow()
