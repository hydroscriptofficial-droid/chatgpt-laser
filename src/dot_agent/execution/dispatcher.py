class ToolDispatcher:
    def __init__(self):
        self.tools = {}

    def register(self, name, handler):
        if name in self.tools:
            raise ValueError(f"Tool already registered: {name}")
        self.tools[name] = handler

    def execute(self, name, **kwargs):
        if name not in self.tools:
            raise NotImplementedError(
                f"Tool '{name}' is not implemented or registered."
            )
        return self.tools[name](**kwargs)
