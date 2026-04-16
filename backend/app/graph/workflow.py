from langgraph.graph import StateGraph, END

from app.services.extractor import extract_crm_fields
from app.services.llm import call_llm
from app.db.repository import InteractionRepository

from app.utils.tools.date_tool import DateTool
from app.utils.tools.time_tool import TimeTool
from app.utils.tools.material_tool import MaterialTool
from app.utils.tools.sample_tool import SampleTool
from app.utils.tools.tool_engine import ToolEngine

import json
import re
from datetime import datetime, timedelta
from sqlalchemy.inspection import inspect


# ═══════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════

def _make_json_safe(value):
    """Recursively convert non-JSON-serializable types to strings."""
    import datetime as dt
    if isinstance(value, (dt.date, dt.datetime, dt.time)):
        return value.isoformat()
    if isinstance(value, (list, tuple)):
        return [_make_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {k: _make_json_safe(v) for k, v in value.items()}
    # Decimal, UUID, etc.
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        return str(value)


def sqlalchemy_to_dict(obj) -> dict:
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return {k: _make_json_safe(v) for k, v in obj.items()}
    try:
        mapper = inspect(obj.__class__)
        return {
            col.name: _make_json_safe(getattr(obj, col.name))
            for col in mapper.columns
        }
    except Exception:
        return {}


def safe_json_parse(text: str, fallback: dict) -> dict:
    try:
        clean = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()
        return json.loads(clean)
    except Exception:
        return fallback


def resolve_relative_date(message: str) -> str | None:
    msg_lower = message.lower()
    today = datetime.today()

    if "yesterday" in msg_lower:
        return (today - timedelta(days=1)).strftime("%Y-%m-%d")
    if "today" in msg_lower:
        return today.strftime("%Y-%m-%d")
    if "tomorrow" in msg_lower:
        return (today + timedelta(days=1)).strftime("%Y-%m-%d")

    patterns = [
        r"\b(\d{1,2})[\/\-](\d{1,2})[\/\-](\d{2,4})\b",
        r"\b(\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*(?:\s+\d{2,4})?)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            return match.group(0)
    return None


# ═══════════════════════════════════════════════
# TOOL ENGINE
# ═══════════════════════════════════════════════

tool_engine = ToolEngine([DateTool(), TimeTool(), MaterialTool(), SampleTool()])

def tool_node(state: dict) -> dict:
    try:
        tool_data = tool_engine.run(state)
        state["data"].update(tool_data)
    except Exception as e:
        state["tool_error"] = str(e)
    return state


# ═══════════════════════════════════════════════
# NODE 1 — INTENT DETECTION
# Runs FIRST. Classifies intent:
#   "new_entry"  → full extraction pipeline
#   "correction" → targeted field-update pipeline
# Also loads the DB record ONCE so downstream
# nodes can reuse it without a second DB hit.
# ═══════════════════════════════════════════════

def detect_intent_node(state: dict) -> dict:
    message    = state["message"]
    db         = state["db"]
    session_id = state["session_id"]

    # Load existing record once — cached in state
    repo      = InteractionRepository()
    db_record = repo.get_by_session(db, session_id)
    existing  = sqlalchemy_to_dict(db_record) if db_record else {}
    state["db_record"] = db_record

    # Only expose meaningful fields to the LLM
    existing_summary = {
        k: v for k, v in existing.items()
        if v and k in (
            "hcp_name", "interaction_type", "topics", "sentiment",
            "date", "time", "outcomes", "material_shared",
            "samples_distributed", "follow_ups"
        )
    }

    today_str = datetime.today().strftime("%Y-%m-%d (%A)")

    prompt = f"""
You are a CRM assistant for pharmaceutical sales reps.
Today is {today_str}.

Current CRM record for this session:
{json.dumps(existing_summary, indent=2) if existing_summary else "No data stored yet."}

New message from the sales rep:
"{message}"

Decide the intent. Return ONLY valid JSON — no markdown, no explanation.

If the message corrects / updates a previously stored field:
{{
  "intent": "correction",
  "corrections": [
    {{"field": "<snake_case_field_name>", "value": "<corrected_value>"}},
    ...
  ],
  "ai_message": "Got it — I've updated <field> to <value>."
}}

Supported field names:
  hcp_name | interaction_type | topics | sentiment |
  date | time | outcomes | material_shared | samples_distributed | follow_ups

If the message is a NEW interaction report:
{{
  "intent": "new_entry"
}}

Rules:
- Correction signals: "actually", "not X but Y", "I meant", "change", "update",
  "it was", "correct it to", "wrong", "mistake", "replace", etc.
- A single message can correct MULTIPLE fields at once.
- Normalise values: names → Title Case, dates → YYYY-MM-DD, times → HH:MM (24h).
- When uncertain, prefer "new_entry".
"""

    fallback = {"intent": "new_entry"}
    try:
        result = call_llm(prompt)
        parsed = safe_json_parse(result, fallback)
    except Exception:
        parsed = fallback

    state["intent"]                = parsed.get("intent", "new_entry")
    state["corrections"]           = parsed.get("corrections", [])
    state["correction_ai_message"] = parsed.get("ai_message", "")
    state["data"]                  = state.get("data", {})

    return state


# ═══════════════════════════════════════════════
# ROUTER
# ═══════════════════════════════════════════════

def route_by_intent(state: dict) -> str:
    return state.get("intent", "new_entry")   # "correction" or "new_entry"


# ═══════════════════════════════════════════════
# CORRECTION BRANCH
# ═══════════════════════════════════════════════

def apply_correction_node(state: dict) -> dict:
    db          = state["db"]
    session_id  = state["session_id"]
    corrections: list = state.get("corrections", [])

    if not corrections:
        state["response"] = {
            "fields": [], "missingFields": [],
            "aiMessage": "I couldn't identify what to correct. Could you rephrase?",
            "confidence": 0.0, "corrected_fields": []
        }
        return state

    repo    = InteractionRepository()
    current = sqlalchemy_to_dict(state.get("db_record"))

    corrected_summary = []
    for item in corrections:
        field = item.get("field", "").strip()
        value = item.get("value")
        if field and value is not None:
            current[field] = value
            corrected_summary.append({"field": field, "new_value": value})

    # Persist the patched record
    repo.upsert(db, session_id, current)

    # Build response showing full updated state
    response_fields = {
        "hcpName":            current.get("hcp_name"),
        "interactionType":    current.get("interaction_type"),
        "topics":             current.get("topics"),
        "sentiment":          current.get("sentiment"),
        "followUps":          current.get("follow_ups"),
        "outcomes":           current.get("outcomes"),
        "materialShared":     current.get("material_shared"),
        "samplesDistributed": current.get("samples_distributed"),
        "date":               current.get("date"),
        "time":               current.get("time"),
    }

    ai_msg = state.get("correction_ai_message") or (
        "Updated: " + ", ".join(f"{c['field']} → {c['new_value']}" for c in corrected_summary)
    )

    state["response"] = {
        "fields":           [{"field": k, "value": v} for k, v in response_fields.items() if v],
        "missingFields":    [k for k, v in response_fields.items() if not v],
        "aiMessage":        ai_msg,
        "confidence":       current.get("confidence", 0.0),
        "corrected_fields": corrected_summary,   # what actually changed
    }
    return state


# ═══════════════════════════════════════════════
# NEW-ENTRY BRANCH
# ═══════════════════════════════════════════════

def extract_entities(state: dict) -> dict:
    extracted    = extract_crm_fields(state["message"])
    state["data"] = extracted
    return state


def smart_enrichment_node(state: dict) -> dict:
    """One LLM call → sentiment, topics, outcomes, follow_ups, materials."""
    message   = state["message"]
    today_str = datetime.today().strftime("%Y-%m-%d (%A)")

    prompt = f"""
You are a CRM assistant for pharmaceutical sales reps.
Today's date is {today_str}.

Analyse the message and return ONLY valid JSON — no markdown, no explanation.

Message: "{message}"

{{
  "sentiment": "Positive | Neutral | Negative",
  "topics": "concise subject summary (max 10 words)",
  "outcomes": "conclusions or decisions stated (empty string if none)",
  "follow_ups": ["action 1 (max 7 words)", "action 2 (max 7 words)"],
  "material_shared": "name/type of material shared (empty string if none)",
  "samples_distributed": "sample name/count (empty string if none)"
}}

Rules:
- sentiment: judge on medical/clinical content, NOT reporting tone
  * Negative  → disease risk, mortality, adverse events, deadly conditions
  * Positive  → good reception, successful outcome, interest shown
  * Neutral   → routine discussion
- topics: e.g. "COVID-19 disease severity and research"
- outcomes: HCP opinions, decisions, key findings
- material_shared: papers, brochures, studies mentioned
"""

    fallback = {
        "sentiment": "Neutral", "topics": "", "outcomes": "",
        "follow_ups": [], "material_shared": "", "samples_distributed": ""
    }
    try:
        result     = call_llm(prompt)
        enrichment = safe_json_parse(result, fallback)
    except Exception:
        enrichment = fallback

    data = state.get("data", {})

    if enrichment.get("sentiment"):
        data["sentiment"] = enrichment["sentiment"]
    if enrichment.get("topics") and not data.get("topics"):
        data["topics"] = enrichment["topics"]
    if enrichment.get("outcomes") and not data.get("outcomes"):
        data["outcomes"] = enrichment["outcomes"]
    if enrichment.get("follow_ups"):
        data["follow_ups"] = enrichment["follow_ups"][:2]
    if not data.get("material_shared") and enrichment.get("material_shared"):
        data["material_shared"] = enrichment["material_shared"]
    if not data.get("samples_distributed") and enrichment.get("samples_distributed"):
        data["samples_distributed"] = enrichment["samples_distributed"]

    state["data"] = data
    return state


def load_memory_node(state: dict) -> dict:
    """Reuse db_record already loaded in detect_intent_node."""
    if "db_record" not in state:
        repo = InteractionRepository()
        state["db_record"] = repo.get_by_session(state["db"], state["session_id"])
    return state


def merge_node(state: dict) -> dict:
    extracted = state.get("data", {})
    db_data   = sqlalchemy_to_dict(state.get("db_record"))

    # Fill gaps from DB — never overwrite freshly extracted values
    for k, v in db_data.items():
        if v and not extracted.get(k):
            extracted[k] = v

    state["data"] = extracted
    return state


def normalize_fields(state: dict) -> dict:
    data = state["data"]

    for old, new in {"interactionType": "interaction_type",
                     "followUps": "follow_ups",
                     "hcpName": "hcp_name"}.items():
        if old in data:
            data[new] = data.pop(old)

    for field in ("interaction_type", "sentiment"):
        if data.get(field) and isinstance(data[field], str):
            data[field] = data[field].strip().capitalize()

    if data.get("hcp_name"):
        data["hcp_name"] = data["hcp_name"].strip().title()

    state["data"] = data
    return state


def resolve_date_node(state: dict) -> dict:
    data = state["data"]
    if not data.get("date"):
        resolved = resolve_relative_date(state["message"])
        if resolved:
            data["date"] = resolved
    state["data"] = data
    return state


def infer_missing_fields(state: dict) -> dict:
    data = state["data"]
    if not data.get("interaction_type"):
        data["interaction_type"] = "Meeting"
    if not data.get("sentiment"):
        data["sentiment"] = "Neutral"
    if not data.get("topics"):
        msg = state["message"]
        data["topics"] = (msg[:80] + "...") if len(msg) > 80 else msg
    state["data"] = data
    return state


IMPORTANT_FIELDS = [
    "hcp_name", "interaction_type", "topics",
    "sentiment", "follow_ups", "date", "time"
]

def confidence_scorer(state: dict) -> dict:
    data = state["data"]
    filled = sum(1 for k in IMPORTANT_FIELDS if data.get(k))
    data["confidence"] = round(filled / len(IMPORTANT_FIELDS), 2)
    return state


def persist_node(state: dict) -> dict:
    repo = InteractionRepository()
    repo.upsert(state["db"], state["session_id"], state.get("data", {}))
    return state


def response_formatter(state: dict) -> dict:
    data = state["data"]

    response_fields = {
        "hcpName":            data.get("hcp_name"),
        "interactionType":    data.get("interaction_type"),
        "topics":             data.get("topics"),
        "sentiment":          data.get("sentiment"),
        "followUps":          data.get("follow_ups"),
        "outcomes":           data.get("outcomes"),
        "materialShared":     data.get("material_shared"),
        "samplesDistributed": data.get("samples_distributed"),
        "date":               data.get("date"),
        "time":               data.get("time"),
    }

    state["response"] = {
        "fields":        [{"field": k, "value": v} for k, v in response_fields.items() if v],
        "missingFields": [k for k, v in response_fields.items() if not v],
        "aiMessage":     "CRM updated successfully",
        "confidence":    data.get("confidence", 0.0)
    }
    return state


# ═══════════════════════════════════════════════
# BUILD GRAPH
# ═══════════════════════════════════════════════

def build_graph():
    graph = StateGraph(dict)

    # Shared entry node
    graph.add_node("detect_intent",    detect_intent_node)

    # Correction branch
    graph.add_node("apply_correction", apply_correction_node)

    # New-entry branch
    graph.add_node("extract",          extract_entities)
    graph.add_node("tool",             tool_node)
    graph.add_node("enrich",           smart_enrichment_node)
    graph.add_node("load_memory",      load_memory_node)
    graph.add_node("merge",            merge_node)
    graph.add_node("normalize",        normalize_fields)
    graph.add_node("resolve_date",     resolve_date_node)
    graph.add_node("infer",            infer_missing_fields)
    graph.add_node("confidence",       confidence_scorer)
    graph.add_node("persist",          persist_node)
    graph.add_node("format",           response_formatter)

    # Entry
    graph.set_entry_point("detect_intent")

    # Branch
    graph.add_conditional_edges(
        "detect_intent",
        route_by_intent,
        {
            "correction": "apply_correction",
            "new_entry":  "extract",
        }
    )

    # Correction branch → done
    graph.add_edge("apply_correction", END)

    # New-entry pipeline
    graph.add_edge("extract",      "tool")
    graph.add_edge("tool",         "enrich")
    graph.add_edge("enrich",       "load_memory")
    graph.add_edge("load_memory",  "merge")
    graph.add_edge("merge",        "normalize")
    graph.add_edge("normalize",    "resolve_date")
    graph.add_edge("resolve_date", "infer")
    graph.add_edge("infer",        "confidence")
    graph.add_edge("confidence",   "persist")
    graph.add_edge("persist",      "format")
    graph.set_finish_point("format")

    return graph.compile()