from app.services.llm import call_llm
import json

CRM_SCHEMA_PROMPT = """
You are an expert CRM data extractor.

Extract structured HCP interaction data from the message.

Return STRICT JSON only:

{
  "hcpName": "",
  "interactionType": "",
  "topics": "",
  "sentiment": "",
  "followUps": "",
  "outcomes": "",
  "materialShared": "",
  "samplesDistributed": "",
  "date_expression": "",
  "time_expression": "",
  "confidence": 0.0
}

STRICT RULES:
- Output MUST be valid JSON (no explanation)
- Use short, clean values (no long paragraphs)
- If doctor name present → ALWAYS extract it
- If "Dr", "Doctor", "Dr." appears → map to hcpName
- topics must be SHORT summary (max 8 words)
- sentiment must be ONE word only

SMART EXTRACTION:
- "talked with Dr John" → hcpName = "Dr John"
- "yesterday" → date_expression = "yesterday"
- "about corona virus" → topics = "Corona discussion"

FOLLOWUPS:
- Generate 1–2 SHORT actionable items (max 6 words each)

CONFIDENCE:
- Based on how many fields extracted (0.0–1.0)

Return ONLY JSON.
"""
def extract_crm_fields(message: str):
    prompt = f"""
{CRM_SCHEMA_PROMPT}

User message:
{message}
"""

    raw = call_llm(prompt)

    try:
        return json.loads(raw)
    except:
        return {
            "hcpName": "",
            "interactionType": "Meeting",
            "topics": message,
            "sentiment": "Neutral",
            "followUps": "",
            "outcomes": "",
            "confidence": 0.5
        }