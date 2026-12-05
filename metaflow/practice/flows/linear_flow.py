
from metaflow import FlowSpec, step


class LinearFlow(FlowSpec):
    @step
    def start(self):
        self.message = "hello from Metaflow"
        self.next(self.a)

    @step
    def a(self):
        self.doubled = self.message * 2
        self.next(self.end)

    @step
    def end(self):
        print(self.message, self.doubled)


if __name__ == "__main__":
    LinearFlow()
