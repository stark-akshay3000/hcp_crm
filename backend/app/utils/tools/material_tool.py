from app.services.llm import call_llm


class MaterialTool:
    def run(self, state: dict):
        text = state["message"]

        prompt = f"""
Extract any material shared (PDF, brochure, presentation, etc.):

{text}

Return short phrase or empty.
"""

        result = call_llm(prompt).strip()

        if result:
            state["data"]["materialShared"] = result

        return state