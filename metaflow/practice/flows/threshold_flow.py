import numpy as np
from metaflow import Flow, FlowSpec, step
from sklearn.metrics import fbeta_score


class ThresholdTuningFlow(FlowSpec):
    @step
    def start(self):
        run = Flow("CyberFlow").latest_successful_run
        self.val_scores = np.load(run.data.val_scores_path)
        self.val_labels = np.load(run.data.val_labels_path)
        self.thresholds = [0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80]
        self.cursor = 0
        self.best_threshold = self.thresholds[0]
        self.best_fbeta2 = 0.0
        self.iterations = 0
        self.more = self.cursor < len(self.thresholds)
        self.next({True: self.tune, False: self.finish}, condition="more")

    @step
    def tune(self):
        threshold = self.thresholds[self.cursor]
        predictions = (self.val_scores >= threshold).astype(int)
        score = float(fbeta_score(self.val_labels, predictions, beta=2.0, zero_division=0))
        if score > self.best_fbeta2:
            self.best_fbeta2 = score
            self.best_threshold = threshold
        self.iterations += 1
        self.cursor += 1
        self.more = self.cursor < len(self.thresholds)
        self.next({True: self.tune, False: self.finish}, condition="more")

    @step
    def finish(self):
        print(
            "Recursion finished:",
            self.iterations,
            "iterations, best threshold =",
            self.best_threshold,
            "F-beta2 =",
            round(self.best_fbeta2, 4),
        )
        self.next(self.end)

    @step
    def end(self):
        print("Final threshold:", self.best_threshold)


if __name__ == "__main__":
    ThresholdTuningFlow()
