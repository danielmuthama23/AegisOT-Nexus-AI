from datetime import datetime, timezone
from sqlalchemy import String, Float, Integer, DateTime, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base
def now(): return datetime.now(timezone.utc)
class Asset(Base):
    __tablename__="assets"
    id:Mapped[str]=mapped_column(String(60),primary_key=True)
    name:Mapped[str]=mapped_column(String(120))
    kind:Mapped[str]=mapped_column(String(40))
    zone:Mapped[str]=mapped_column(String(60))
    criticality:Mapped[int]=mapped_column(Integer)
    status:Mapped[str]=mapped_column(String(20),default="online")
    protocol:Mapped[str]=mapped_column(String(40))
class Telemetry(Base):
    __tablename__="telemetry"
    id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True)
    timestamp:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,index=True)
    asset_id:Mapped[str]=mapped_column(String(60),index=True)
    metric:Mapped[str]=mapped_column(String(60),index=True)
    value:Mapped[float]=mapped_column(Float)
    unit:Mapped[str]=mapped_column(String(20))
class Alert(Base):
    __tablename__="alerts"
    id:Mapped[str]=mapped_column(String(60),primary_key=True)
    timestamp:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    severity:Mapped[str]=mapped_column(String(20))
    title:Mapped[str]=mapped_column(String(180))
    description:Mapped[str]=mapped_column(Text)
    asset_id:Mapped[str]=mapped_column(String(60))
    status:Mapped[str]=mapped_column(String(20),default="open")
    evidence:Mapped[dict]=mapped_column(JSON,default=dict)
class Incident(Base):
    __tablename__="incidents"
    id:Mapped[str]=mapped_column(String(60),primary_key=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    title:Mapped[str]=mapped_column(String(180))
    severity:Mapped[str]=mapped_column(String(20))
    risk_score:Mapped[float]=mapped_column(Float)
    summary:Mapped[str]=mapped_column(Text)
    evidence:Mapped[dict]=mapped_column(JSON,default=dict)
class Document(Base):
    __tablename__="documents"
    id:Mapped[str]=mapped_column(String(60),primary_key=True)
    filename:Mapped[str]=mapped_column(String(255))
    content:Mapped[str]=mapped_column(Text)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Audit(Base):
    __tablename__="audit"
    id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True)
    timestamp:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    action:Mapped[str]=mapped_column(String(100))
    detail:Mapped[dict]=mapped_column(JSON,default=dict)
