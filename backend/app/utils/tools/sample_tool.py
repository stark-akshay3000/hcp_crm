from app.services.llm import call_llm


class SampleTool:
    def run(self, state: dict):
        text = state["message"]

        prompt = f"""
Extract number of samples distributed:

{text}

Return format: "X samples" or empty.
"""

        result = call_llm(prompt).strip()

        if result:
            state["data"]["samplesDistributed"] = result

        return state