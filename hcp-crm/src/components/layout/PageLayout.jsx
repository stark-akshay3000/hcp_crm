import React from "react";
import InteractionForm from "../form/InteractionForm";
import AIAssistant from "../ai/AIAssistant";

export default function PageLayout() {
  return (
    <div className="container">
      <h2 className="title">Log HCP Interaction</h2>

      <div className="grid">
        <InteractionForm />
        <AIAssistant />
      </div>
    </div>
  );
}