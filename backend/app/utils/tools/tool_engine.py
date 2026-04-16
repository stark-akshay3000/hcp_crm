class ToolEngine:
    def __init__(self, tools):
        self.tools = tools

    def run(self, state: dict):
        for tool in self.tools:
            state = tool.run(state)
        return state