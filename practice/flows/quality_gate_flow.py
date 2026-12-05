from metaflow import Config, Flow, FlowSpec, step


class QualityGateFlow(FlowSpec):
    config = Config("config", default="config.json")

    @step
    def start(self):
        run = Flow("CyberFlow").latest_successful_run
        self.source_run_id = run.id
        self.best_model = run.data.best_model
        self.test_metrics = run.data.test_metrics
        self.decision = "pass" if self.test_metrics["recall"] >= 0.5 else "fail"
        self.next({"pass": self.approve, "fail": self.review}, condition="decision")

    @step
    def approve(self):
        self.decision_result = "approved_for_release"
        self.next(self.end)

    @step
    def review(self):
        self.decision_result = "needs_review"
        self.next(self.end)

    @step
    def end(self):
        print(
            "Quality gate:",
            self.decision_result,
            "on",
            self.best_model,
            self.test_metrics["recall"],
        )


if __name__ == "__main__":
    QualityGateFlow()
