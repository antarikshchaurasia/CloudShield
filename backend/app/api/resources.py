from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_admin
from backend.app.models.models import Resource, User
from backend.app.schemas.schemas import (
    MetricCreate,
    MetricResponse,
    ResourceCreate,
    ResourceResponse,
)
from backend.app.services.audit_service import log_audit
from backend.app.services.db_metrics_service import get_resource_metrics, record_metrics_batch

router = APIRouter(prefix="/api/resources", tags=["Monitored Resources"])


@router.get("", response_model=List[ResourceResponse])
def list_resources(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Resource)
    if status:
        query = query.filter(Resource.status == status)
    return query.order_by(Resource.id.asc()).offset(skip).limit(limit).all()


@router.get("/{resource_id}", response_model=ResourceResponse)
def get_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    return resource


@router.post("", response_model=ResourceResponse)
def create_resource(
    payload: ResourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    existing = db.query(Resource).filter(Resource.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Resource name already exists")

    resource = Resource(
        name=payload.name,
        resource_type=payload.resource_type,
        endpoint_or_path=payload.endpoint_or_path,
        status=payload.status,
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)
    return resource


@router.delete("/{resource_id}")
def delete_resource(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    res_name = resource.name
    db.delete(resource)
    db.commit()
    log_audit(
        db,
        actor_id=current_user.id,
        actor_email=current_user.email,
        action="RESOURCE_DELETED",
        target=res_name,
        result="success",
        details=f"Cascade-removed resource #{resource_id}",
    )
    return {"status": "deleted", "resource_id": resource_id}


@router.post("/metrics", response_model=List[MetricResponse])
def ingest_resource_metrics(
    entries: List[MetricCreate],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    for item in entries:
        exists = db.query(Resource.id).filter(Resource.id == item.resource_id).first()
        if not exists:
            raise HTTPException(status_code=404, detail=f"Resource {item.resource_id} not found")
    return record_metrics_batch(db, entries)


@router.get("/{resource_id}/metrics", response_model=List[MetricResponse])
def list_resource_metrics(
    resource_id: int,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resource = db.query(Resource.id).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    return get_resource_metrics(db, resource_id=resource_id, limit=limit)
