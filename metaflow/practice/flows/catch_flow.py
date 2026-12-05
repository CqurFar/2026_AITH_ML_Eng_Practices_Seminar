from metaflow import FlowSpec, catch, step


class CatchFlow(FlowSpec):
    @step
    def start(self):
        self.inputs = [1, 0, 2]
        self.next(self.compute, foreach="inputs")

    @catch(var="compute_failed")
    @step
    def compute(self):
        self.value = 10 / self.input
        self.next(self.join)

    @step
    def join(self, inputs):
        self.results = []
        for inp in inputs:
            self.results.append(
                {
                    "input": inp.input,
                    "value": getattr(inp, "value", None),
                    "failed": bool(inp.compute_failed),
                }
            )
        self.next(self.end)

    @step
    def end(self):
        print("Catch results:", self.results)


if __name__ == "__main__":
    CatchFlow()
