from app.services.llm import call_llm
import json

def detect_correction(message: str):
    prompt = f"""
Detect if user is correcting previous information.

Return JSON only:

{
  "is_update": true/false,
  "fields": [
    {
      "field": "",
      "value": ""
    }
  ]
}

Message:
{message}
"""

    try:
        return json.loads(call_llm(prompt))
    except:
        return {"is_update": False, "fields": []}