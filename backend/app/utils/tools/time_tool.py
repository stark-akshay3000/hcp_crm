from dateutil import parser


class TimeTool:
    def run(self, state: dict):
        expr = state["data"].get("time_expression")

        if not expr:
            return state

        try:
            time = parser.parse(expr)
            state["data"]["time"] = time.strftime("%H:%M")
        except Exception:
            pass

        return state