import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { sendToAI } from "../../store/interactionSlice";
import MaterialsSection from "./MaterialsSection";
import SentimentSelector from "./SentimentSelector";

export default function InteractionForm() {
  const dispatch = useDispatch();
  const form     = useSelector((s) => s.interaction.form);
  const suggestions = useSelector((s) => s.interaction.ai.suggestions);

  const handle = (field) => (e) =>
    dispatch(updateField({ field, value: e.target.value }));

  return (
    <div className="card">
      <div className="card-header">Interaction Details</div>

      <div className="card-body">
        <label>HCP Name</label>
        <input
          value={form.hcpName}
          onChange={handle("hcpName")}
          placeholder="Search or select HCP..."
        />

        <div className="row space-between">
          <div className="half">
            <label>Date</label>
            <input
              type="date"
              value={form.date}
              onChange={handle("date")}
            />
          </div>
          <div className="half">
            <label>Time</label>
            <input
              type="time"
              value={form.time}
              onChange={handle("time")}
            />
          </div>
        </div>

        <label>Interaction Type</label>
        <select value={form.interactionType} onChange={handle("interactionType")}>
          <option>Meeting</option>
          <option>Call</option>
          <option>Email</option>
          <option>Conference</option>
        </select>

        <label>Attendees</label>
        <input
          value={form.attendees}
          onChange={handle("attendees")}
          placeholder="Enter names or search..."
        />

        <label>Topics Discussed</label>
        <textarea
          value={form.topics}
          onChange={handle("topics")}
          placeholder="Enter key discussion points..."
        />

        <button className="voice-btn">
          ✨ Summarize from Voice Note (Requires Consent)
        </button>

        <MaterialsSection />

        <label>Observed / Inferred HCP Sentiment</label>
        <SentimentSelector />

        <label>Outcomes</label>
        <textarea
          value={form.outcomes}
          onChange={handle("outcomes")}
          placeholder="Key outcomes or agreements..."
        />

        <label>Follow-up Actions</label>
        <textarea
          value={form.followUps}
          onChange={handle("followUps")}
          placeholder="Enter next steps or tasks..."
        />

        {/* AI suggestions — only shown when AI has returned them */}
        {suggestions.length > 0 && (
          <div className="suggestions">
            <p className="suggest-title">💡 AI Suggested Follow-ups:</p>
            <ul>
              {suggestions.map((s, i) => (
                <li
                  key={i}
                  className="suggestion-item"
                  onClick={() =>
                    dispatch(
                      updateField({
                        field: "followUps",
                        value: form.followUps
                          ? `${form.followUps}\n${s}`
                          : s,
                      })
                    )
                  }
                >
                  {s}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}