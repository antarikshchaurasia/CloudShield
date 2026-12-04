import difflib
import os
import shutil
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import yaml
from sqlalchemy.orm import Session

from backend.app.models.models import Resource, SecurityFinding
from backend.app.services.audit_service import log_audit

DEFAULT_POLICIES_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../../security-rules/policies.yaml")
)
DEFAULT_TARGET_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../../security-rules/samples/target_infrastructure.yaml")
)
BACKUP_TARGET_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../../security-rules/samples/unsafe_backup.yaml")
)
SAFE_REFERENCE_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../../security-rules/samples/safe_reference.yaml")
)
