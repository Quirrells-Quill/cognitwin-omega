import datetime
from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, JSON, Boolean, BigInteger, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base


# 24-feature schema ORM models matching schema.sql
class EventRecord(Base):
    __tablename__ = "events"

    event_id = Column(Integer, primary_key=True, index=True)
    event_timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    source_node_id = Column(String(128), nullable=False, index=True)
    target_node_id = Column(String(128), nullable=False, index=True)
    hr_role_cluster = Column(String(64))
    device_fingerprint = Column(String(256))
    network_latency_ms = Column(Float)
    geo_distance_km = Column(Float)
    bytes_transferred = Column(BigInteger)
    dwell_time_ms = Column(Float)
    ui_network_delta_ms = Column(Float)
    typing_cadence_variance = Column(Float)
    active_jira_ticket = Column(Boolean, default=False)
    days_to_quarter_end = Column(Integer)
    attack_type = Column(String(64), default="NORMAL")
    auth_method = Column(String(64), default="password")
    auth_success = Column(Boolean, default=True)
    entity_type = Column(String(64), default="user")


class AlertRecord(Base):
    __tablename__ = "alerts"

    alert_id = Column(Integer, primary_key=True, index=True)
    event_id = Column(BigInteger, nullable=True)
    y_hat = Column(Float, nullable=False)
    s1 = Column(Float, nullable=True)
    s2 = Column(Float, nullable=True)
    gate_decision = Column(String(64), nullable=False)
    shap_json = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    overridden = Column(Boolean, default=False)
    override_note = Column(String(512), nullable=True)


class ACMCellRecord(Base):
    __tablename__ = "acm_cells"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    subject_id = Column(String(128), nullable=False)
    object_id = Column(String(128), nullable=False)
    mu_freq = Column(Float, default=0.0)
    sigma_freq = Column(Float, default=1.0)
    mu_time = Column(Float, default=0.0)
    sigma_time = Column(Float, default=1.0)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint('subject_id', 'object_id', name='uq_acm_subject_object'),
    )


class TwinBaselineRecord(Base):
    __tablename__ = "twin_baselines"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    subject_id = Column(String(128), nullable=False, index=True)
    feature_vector = Column(JSON, nullable=False)
    window_start = Column(DateTime, default=datetime.datetime.utcnow)
    window_end = Column(DateTime, default=datetime.datetime.utcnow)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


# Legacy telemetry ORM models for backwards compatibility
class TelemetryEvent(Base):
    __tablename__ = "telemetry_events"

    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(Integer, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    cpu_load = Column(Float)
    temp_sensor = Column(Float)
    network_latency = Column(Float)
    pressure_val = Column(Float)
    is_anomaly = Column(Integer, default=0)

    anomalies = relationship("AnomalyRecord", back_populates="telemetry_event")


class AnomalyRecord(Base):
    __tablename__ = "anomaly_records"

    id = Column(Integer, primary_key=True, index=True)
    telemetry_event_id = Column(Integer, ForeignKey("telemetry_events.id"))
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    fusion_score = Column(Float)
    alert_level = Column(String)
    vector_breakdown = Column(JSON)  # Stores 6-vector breakdown

    overridden = Column(Boolean, default=False)
    override_note = Column(String, nullable=True)

    telemetry_event = relationship("TelemetryEvent", back_populates="anomalies")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    action = Column(String)
    details = Column(String)