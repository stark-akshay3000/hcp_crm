import React, { useState, useRef, useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { sendToAI } from "../../store/interactionSlice";

export default function AIAssistant() {
  const dispatch   = useDispatch();
  const [input, setInput] = useState("");
  const bottomRef  = useRef(null);

  const { messages, suggestions, confidence, loading, error, sessionId } =
    useSelector((s) => s.interaction.ai);

  // Auto-scroll chat to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = () => {
    const trimmed = input.trim();
    if (!trimmed || loading) return;
    dispatch(sendToAI({ sessionId, message: trimmed }));
    setInput("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="ai-card">
      <div className="card-header">
        🤖 AI Assistant
        {confidence > 0 && (
          <span className="confidence-badge">
            {Math.round(confidence * 100)}% confident
          </span>
        )}
      </div>

      <div className="card-body">
        {/* ── Chat history ── */}
        <div className="ai-chat-history">
          {messages.length === 0 ? (
            <p className="muted">
              Describe the interaction (e.g. "Met Dr. Smith, discussed Product X
              efficacy, positive sentiment, shared brochure") and the form will
              fill automatically.
            </p>
          ) : (
            messages.map((msg, i) => (
              <div
                key={i}
                className={`chat-bubble ${msg.role === "user" ? "bubble-user" : "bubble-ai"}${msg.isError ? " bubble-error" : ""}`}
              >
                <span className="bubble-label">
                  {msg.role === "user" ? "You" : "AI"}
                </span>
                <p>{msg.text}</p>

                {/* Show which fields were corrected */}
                {msg.corrected?.length > 0 && (
                  <ul className="corrected-list">
                    {msg.corrected.map((c, j) => (
                      <li key={j}>
                        <strong>{c.field}</strong> → {c.new_value}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))
          )}
          {loading && (
            <div className="chat-bubble bubble-ai loading-bubble">
              <span className="dot-flashing" />
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* ── AI Suggestions ── */}
        {suggestions.length > 0 && (
          <div className="suggestions">
            <p className="suggest-title">💡 AI Suggested Follow-ups:</p>
            <ul>
              {suggestions.map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ul>
          </div>
        )}

        {/* ── Input ── */}
        {error && <p className="input-error">{error}</p>}
        <div className="chat-input">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Describe interaction or correct a field…"
            disabled={loading}
          />
          <button onClick={handleSend} disabled={loading || !input.trim()}>
            {loading ? "…" : "Log"}
          </button>
        </div>
      </div>
    </div>
  );
}