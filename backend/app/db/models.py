from sqlalchemy import Column, Integer, String, Text, DateTime, Date
from datetime import datetime
from app.db.base import Base


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True)
    session_id = Column(String, index=True)

    hcp_name = Column(String)
    interaction_type = Column(String)
    topics = Column(Text)
    sentiment = Column(String)
    follow_ups = Column(Text)
    outcomes = Column(Text)

    material_shared = Column(Text)
    samples_distributed = Column(Text)

    date = Column(Date)
    time = Column(String)

    updated_at = Column(DateTime, default=datetime.utcnow)


class InteractionAudit(Base):
    __tablename__ = "interaction_audit"

    id = Column(Integer, primary_key=True)
    session_id = Column(String)

    field_name = Column(String)
    old_value = Column(Text)
    new_value = Column(Text)

    timestamp = Column(DateTime, default=datetime.utcnow)