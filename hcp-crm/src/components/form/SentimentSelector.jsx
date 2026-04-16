import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { sendToAI } from "../../store/interactionSlice";
import { updateField } from "../../store/interactionSlice";
const OPTIONS = ["Positive", "Neutral", "Negative"];

export default function SentimentSelector() {
  const dispatch  = useDispatch();
  const sentiment = useSelector((s) => s.interaction.form.sentiment);

  return (
    <div className="radio-group">
      {OPTIONS.map((opt) => (
        <label key={opt} className={sentiment === opt ? "radio-active" : ""}>
          <input
            type="radio"
            name="sentiment"
            value={opt}
            checked={sentiment === opt}
            onChange={() => dispatch(updateField({ field: "sentiment", value: opt }))}
          />
          {opt}
        </label>
      ))}
    </div>
  );
}