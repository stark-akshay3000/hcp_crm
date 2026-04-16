class MemoryTool:
    """
    Handles corrections like:
    - "it was Dr Sam not Dr Raman"
    - "time was 2AM not 2PM"
    """

    def run(self, state: dict):
        memory = state.get("memory_update")

        if memory and memory.get("is_update"):
            field = memory["field"]
            value = memory["value"]

            state["data"][field] = value

        return state