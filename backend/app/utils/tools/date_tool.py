from datetime import datetime, timedelta
from dateutil import parser


class DateTool:
    def run(self, state: dict):
        expr = state["data"].get("date_expression")

        if not expr:
            return state

        today = datetime.today()

        try:
            if "ago" in expr:
                num = int(expr.split()[0])
                date = today - timedelta(days=num)

            elif "tomorrow" in expr:
                date = today + timedelta(days=1)

            elif "yesterday" in expr:
                date = today - timedelta(days=1)

            else:
                date = parser.parse(expr)

            state["data"]["date"] = date.strftime("%Y-%m-%d")

        except Exception:
            pass

        return state