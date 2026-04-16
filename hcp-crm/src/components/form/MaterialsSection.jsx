import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { sendToAI } from "../../store/interactionSlice";

export default function MaterialsSection() {
  const dispatch          = useDispatch();
  const materialShared    = useSelector((s) => s.interaction.form.materialShared);
  const samplesDistributed = useSelector((s) => s.interaction.form.samplesDistributed);

  return (
    <div className="section">
      <div className="section-title">Materials Shared / Samples Distributed</div>

      <div className="sub-box">
        <div>
          <label>Materials Shared</label>
          {materialShared ? (
            <p className="filled-value">{materialShared}</p>
          ) : (
            <p className="muted">No materials added.</p>
          )}
          <input
            value={materialShared}
            onChange={(e) =>
              dispatch(updateField({ field: "materialShared", value: e.target.value }))
            }
            placeholder="Search or type material name..."
          />
        </div>
        <button className="small-btn">🔍 Search/Add</button>
      </div>

      <div className="sub-box">
        <div>
          <label>Samples Distributed</label>
          {samplesDistributed ? (
            <p className="filled-value">{samplesDistributed}</p>
          ) : (
            <p className="muted">No samples added.</p>
          )}
          <input
            value={samplesDistributed}
            onChange={(e) =>
              dispatch(updateField({ field: "samplesDistributed", value: e.target.value }))
            }
            placeholder="Sample name / count..."
          />
        </div>
        <button className="small-btn">➕ Add Sample</button>
      </div>
    </div>
  );
}