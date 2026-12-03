from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, ConfigDict


# Auth Schemas
class UserLogin(BaseModel):
    email: str
    password: str


class UserCreate(BaseModel):
    email: str
    password: str
    role: str = "operator"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: str
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class TokenData(BaseModel):
    email: Optional[str] = None


# Resource Schemas
class ResourceBase(BaseModel):
    name: str
    resource_type: str
    endpoint_or_path: Optional[str] = None
    status: str = "healthy"


class ResourceCreate(ResourceBase):
    pass


class ResourceResponse(ResourceBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    last_seen: datetime


# Metric Schemas
class MetricCreate(BaseModel):
    resource_id: int
    metric_name: str
    value: float


class MetricResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    resource_id: int
    metric_name: str
    value: float
    timestamp: datetime


class TelemetrySnapshot(BaseModel):
    timestamp: datetime
    cpu_usage: float
    memory_usage: float
    latency_ms: float
    error_rate: float
    app_health: float


# Security Finding Schemas
class SecurityFindingCreate(BaseModel):
    rule_id: str
    rule_name: str
    severity: str = "high"
    resource_id: Optional[int] = None
    target_file: str
    evidence: str
    recommendation: str


class SecurityFindingStatusUpdate(BaseModel):
    status: str


class SecurityFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    rule_id: str
    rule_name: str
    severity: str
    resource_id: Optional[int] = None
    target_file: str
    evidence: str
    recommendation: str
    status: str
    first_detected: datetime
    last_observed: datetime


# Incident Schemas
class IncidentCreate(BaseModel):
    fingerprint: str
    resource_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    severity: str = "high"
    evidence: Optional[str] = None
    recommended_action: Optional[str] = None


class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fingerprint: str
    resource_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    severity: str
    status: str
    evidence: Optional[str] = None
    recommended_action: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None


class IncidentAcknowledge(BaseModel):
    status: str = "acknowledged"
    notes: Optional[str] = None
