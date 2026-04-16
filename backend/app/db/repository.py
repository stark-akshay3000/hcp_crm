from app.db.models import Interaction, InteractionAudit
from sqlalchemy.orm import Session


class InteractionRepository:

    def get_by_session(self, db: Session, session_id: str):
        return db.query(Interaction).filter(
            Interaction.session_id == session_id
        ).first()


    def upsert(self, db, session_id, data):
        record = self.get_by_session(db, session_id)

        # ✅ IMPORTANT: remove invalid / duplicate keys
        clean_data = data.copy()
        clean_data.pop("session_id", None)   # avoid duplicate
        clean_data.pop("message", None)      # not in DB model (your error)

        if not record:
            record = Interaction(session_id=session_id)
            db.add(record)

        for k, v in clean_data.items():
            if hasattr(record, k):
                setattr(record, k, v)

        db.commit()
        db.refresh(record)
        return record


    def log_changes(self, db: Session, session_id: str, changes: dict):
        for field, change in changes.items():
            audit = InteractionAudit(
                session_id=session_id,
                field_name=field,
                old_value=str(change["old"]),
                new_value=str(change["new"])
            )
            db.add(audit)

        db.commit()