import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import axios from "axios";

// ─── Async thunk: send message to AI backend ────────────────────────────────
export const sendToAI = createAsyncThunk(
  "interaction/sendToAI",
  async ({ sessionId, message }, { rejectWithValue }) => {
    try {
      const res = await axios.post("http://localhost:8000/v1/chat/process", {
        message,
        session_id:String(2)
        
      });
      return res.data; // { fields, missingFields, aiMessage, confidence, corrected_fields? }
    } catch (err) {
      return rejectWithValue(
        err.response?.data?.detail || "AI request failed"
      );
    }
  }
);

const initialState = {
  form: {
    hcpName: "",
    interactionType: "Meeting",
    date: "",
    time: "",
    attendees: "",
    topics: "",
    sentiment: "Neutral",
    outcomes: "",
    followUps: "",
    materialShared: "",
    samplesDistributed: "",
  },
  ai: {
    sessionId: `session_${Date.now()}`,   // unique per page load
    messages: [],                          // chat history [{role, text}]
    suggestions: [],                       // AI suggested follow-ups
    confidence: 0,
    loading: false,
    error: null,
  },
};

// ─── Helper: apply fields array from API response onto form ─────────────────
// API returns: [{ field: "hcpName", value: "Dr John" }, ...]
const FIELD_MAP = {
  hcpName:            "hcpName",
  interactionType:    "interactionType",
  topics:             "topics",
  sentiment:          "sentiment",
  followUps:          "followUps",
  outcomes:           "outcomes",
  materialShared:     "materialShared",
  samplesDistributed: "samplesDistributed",
  date:               "date",
  time:               "time",
};

function applyFieldsToForm(form, fields = []) {
  const updated = { ...form };

  fields.forEach(({ field, value }) => {
    const key = FIELD_MAP[field];

    if (!key) {
      console.warn("Unknown field:", field);
      return;
    }

    if (value !== undefined && value !== null) {
      if (key === "followUps") {
        updated[key] = Array.isArray(value)
          ? value.join("\n")
          : value;
      } else {
        updated[key] = String(value);
      }
    }
  });

  return updated;
}

const interactionSlice = createSlice({
  name: "interaction",
  initialState,
  reducers: {
    // Manual form edits
    updateField: (state, action) => {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    // Reset everything (e.g. after save)
    resetForm: () => initialState,
    // New session (e.g. on page reload)
    newSession: (state) => {
      state.ai.sessionId = `session_${Date.now()}`;
      state.ai.messages  = [];
      state.ai.suggestions = [];
      state.ai.confidence  = 0;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendToAI.pending, (state, action) => {
        state.ai.loading = true;
        state.ai.error   = null;
        // Optimistically show the user's message in chat
        state.ai.messages.push({
          role: "user",
          text: action.meta.arg.message,
        });
      })
      .addCase(sendToAI.fulfilled, (state, action) => {
        state.ai.loading = false;
        const { fields, aiMessage, confidence, corrected_fields } = action.payload;

        // Update form fields from AI response
        state.form = applyFieldsToForm(state.form, fields);

        // Extract follow-up suggestions separately
        const followUpField = fields?.find((f) => f.field === "followUps");
        if (followUpField?.value) {
          state.ai.suggestions = Array.isArray(followUpField.value)
            ? followUpField.value
            : String(followUpField.value).split("\n").filter(Boolean);
        }

        state.ai.confidence = confidence ?? 0;

        // Add AI reply to chat
        state.ai.messages.push({
          role: "ai",
          text: aiMessage || "CRM updated.",
          corrected: corrected_fields || [],
        });
      })
      .addCase(sendToAI.rejected, (state, action) => {
        state.ai.loading = false;
        state.ai.error   = action.payload;
        state.ai.messages.push({
          role: "ai",
          text: `⚠️ Error: ${action.payload}`,
          isError: true,
        });
      });
  },
});

export const { updateField, resetForm, newSession } = interactionSlice.actions;
export default interactionSlice.reducer;