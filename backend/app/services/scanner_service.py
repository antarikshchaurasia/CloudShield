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


def load_yaml(file_path: str) -> Tuple[bool, Any, str]:
    """Load and parse a YAML file safely without raising unhandled exceptions."""
    if not file_path or not os.path.exists(file_path):
        return False, None, f"File not found: {file_path}"
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            if data is None:
                return True, {}, ""
            if not isinstance(data, dict):
                return False, None, f"Invalid YAML structure in {file_path}: expected top-level mapping"
            return True, data, ""
    except Exception as exc:
        return False, None, f"YAML parse error in {file_path}: {str(exc)}"


def load_policies(policies_path: str = DEFAULT_POLICIES_PATH) -> List[Dict[str, Any]]:
    """Load declarative OWASP/CIS policy catalog metadata from policies.yaml."""
    success, data, _ = load_yaml(policies_path)
    if not success or not isinstance(data, dict):
        return []
    policies = data.get("policies", [])
    return [p for p in policies if isinstance(p, dict)] if isinstance(policies, list) else []


def evaluate_rules(config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Evaluate OWASP/CIS static policy checks against a parsed infrastructure config."""
    violations: List[Dict[str, Any]] = []
    if not isinstance(config, dict):
        config = {}

    # SEC-001: Public Storage Access
    raw_storage = config.get("storage")
    storage = raw_storage if isinstance(raw_storage, dict) else {}
    if isinstance(storage, dict) and storage.get("public_access") is True:
        violations.append({
            "rule_id": "SEC-001",
            "rule_name": "Public Storage Access Enabled",
            "severity": "high",
            "evidence": f"storage.public_access = {storage.get('public_access')} (Bucket: {storage.get('bucket_name', 'unknown')})",
            "recommendation": "Set storage.public_access to false and restrict bucket policy to authenticated roles.",
        })

    # SEC-002: Missing Storage Encryption
    if isinstance(storage, dict):
        enc_req = storage.get("encryption_required")
        algo = storage.get("algorithm") or "NONE"
        if enc_req is not True or str(algo).strip().upper() != "AES-256":
            violations.append({
                "rule_id": "SEC-002",
                "rule_name": "Missing Storage Encryption Requirement",
                "severity": "medium",
                "evidence": f"storage.encryption_required = {enc_req}, algorithm = '{algo}'",
                "recommendation": "Configure encryption_required: true and algorithm: AES-256.",
            })

    # SEC-003: Wildcard IAM Permissions
    raw_iam = config.get("iam")
    iam = raw_iam if isinstance(raw_iam, dict) else {}
    if isinstance(iam, dict):
        raw_actions = iam.get("actions", [])
        raw_resources = iam.get("resources", [])
        actions = raw_actions if isinstance(raw_actions, list) else ([raw_actions] if isinstance(raw_actions, str) else [])
        resources = raw_resources if isinstance(raw_resources, list) else ([raw_resources] if isinstance(raw_resources, str) else [])
        has_wildcard_actions = any(a == "*" or (isinstance(a, str) and ":*" in a) for a in actions)
        has_wildcard_res = any(r == "*" for r in resources)
        if has_wildcard_actions or has_wildcard_res:
            violations.append({
                "rule_id": "SEC-003",
                "rule_name": "Wildcard IAM Administrative Permissions",
                "severity": "critical",
                "evidence": f"iam.actions = {actions}, iam.resources = {resources} (Role: {iam.get('role_name', 'unknown')})",
                "recommendation": "Replace wildcard '*' with granular actions like s3:GetObject, ec2:DescribeInstances.",
            })

    # SEC-004: Unrestricted Inbound Access on Sensitive Ports
    raw_network = config.get("network")
    network = raw_network if isinstance(raw_network, dict) else {}
    if isinstance(network, dict):
        ingress = network.get("ingress_rules", [])
        sensitive_ports = {22, 3389, 5432}
        open_sensitive = []
        if isinstance(ingress, list):
            for rule in ingress:
                if isinstance(rule, dict):
                    raw_port = rule.get("port")
                    try:
                        port = int(raw_port) if raw_port is not None else None
                    except (TypeError, ValueError):
                        port = None
                    cidr = str(rule.get("cidr", "")).strip()
                    if port in sensitive_ports and cidr == "0.0.0.0/0":
                        open_sensitive.append(f"Port {port} open to 0.0.0.0/0")
        if open_sensitive:
            violations.append({
                "rule_id": "SEC-004",
                "rule_name": "Unrestricted Inbound Network Access on Sensitive Ports",
                "severity": "high",
                "evidence": f"Sensitive ports exposed: {', '.join(open_sensitive)} (SG: {network.get('security_group_name', 'unknown')})",
                "recommendation": "Restrict ingress CIDR from 0.0.0.0/0 to authorized internal VPC/subnets (e.g. 10.0.0.0/8).",
            })

    # SEC-005: Privileged Container Execution
    raw_container = config.get("container")
    container = raw_container if isinstance(raw_container, dict) else {}
    if isinstance(container, dict) and container.get("privileged") is True:
        violations.append({
            "rule_id": "SEC-005",
            "rule_name": "Privileged Execution Enabled in Container Spec",
            "severity": "high",
            "evidence": f"container.privileged = true (Service: {container.get('service_name', 'unknown')})",
            "recommendation": "Disable container.privileged (set to false) and adhere to non-root least-privilege standards.",
        })

    return violations


def run_security_scan(
    db: Session,
    target_file: str = DEFAULT_TARGET_PATH,
    actor_email: str = "system",
    actor_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Execute PyYAML scan against target_file and sync findings into SQL database."""
    success, config_data, err_msg = load_yaml(target_file)
    if not success:
        log_audit(
            db,
            actor_id=actor_id,
            actor_email=actor_email,
            action="SECURITY_SCAN_FAILED",
            target=target_file,
            result="failure",
            details=err_msg,
        )
        return {
            "scanned_file": target_file,
            "total_findings": 0,
            "new_findings": 0,
            "resolved_findings": 0,
            "error": err_msg,
            "findings": [],
        }

    violations = evaluate_rules(config_data)
    resource = db.query(Resource).filter(Resource.name == "target-cloud-config").first()
    resource_id = resource.id if resource else None

    violated_rule_ids = {v["rule_id"] for v in violations}
    existing_findings = db.query(SecurityFinding).filter(
        SecurityFinding.target_file == target_file
    ).all()
    existing_map = {f.rule_id: f for f in existing_findings}

    now = datetime.now(timezone.utc)
    new_count = 0
    resolved_count = 0

    for v in violations:
        rule_id = v["rule_id"]
        if rule_id in existing_map:
            finding = existing_map[rule_id]
            if finding.status == "resolved":
                new_count += 1
            finding.last_observed = now
            finding.severity = v["severity"]
            finding.recommendation = v["recommendation"]
            finding.evidence = v["evidence"]
            finding.status = "open"
        else:
            finding = SecurityFinding(
                rule_id=rule_id,
                rule_name=v["rule_name"],
                severity=v["severity"],
                resource_id=resource_id,
                target_file=target_file,
                evidence=v["evidence"],
                recommendation=v["recommendation"],
                status="open",
                first_detected=now,
                last_observed=now,
            )
            db.add(finding)
            new_count += 1

    for rule_id, finding in existing_map.items():
        if rule_id not in violated_rule_ids and finding.status == "open":
            finding.status = "resolved"
            finding.last_observed = now
            resolved_count += 1

    db.commit()
    all_findings = (
        db.query(SecurityFinding)
        .filter(SecurityFinding.target_file == target_file)
        .order_by(SecurityFinding.id.asc())
        .all()
    )

    log_audit(
        db,
        actor_id=actor_id,
        actor_email=actor_email,
        action="SECURITY_SCAN_COMPLETED",
        target=target_file,
        result="success",
        details=f"Scan complete. Active violations: {len(violations)}, Resolved: {resolved_count}, New: {new_count}",
    )

    return {
        "scanned_file": target_file,
        "total_findings": len(violations),
        "new_findings": new_count,
        "resolved_findings": resolved_count,
        "findings": all_findings,
    }


def reset_sample_config() -> bool:
    """Restore target_infrastructure.yaml from unsafe_backup.yaml for reproducible demos."""
    if os.path.exists(BACKUP_TARGET_PATH):
        shutil.copyfile(BACKUP_TARGET_PATH, DEFAULT_TARGET_PATH)
        return True
    return False


def compute_config_diff(
    target_path: str = DEFAULT_TARGET_PATH,
    reference_path: str = SAFE_REFERENCE_PATH,
) -> Dict[str, Any]:
    """Compute a unified diff comparing current manifest YAML against the hardened reference."""
    if not os.path.exists(target_path) or not os.path.exists(reference_path):
        return {
            "target_file": target_path,
            "reference_file": reference_path,
            "has_drift": False,
            "changed_lines": 0,
            "unified_diff": "",
            "error": "Target or reference manifest path does not exist.",
        }

    with open(target_path, "r", encoding="utf-8") as tf:
        current_lines = tf.read().splitlines()
    with open(reference_path, "r", encoding="utf-8") as rf:
        ref_lines = rf.read().splitlines()

    diff_lines = list(
        difflib.unified_diff(
            current_lines,
            ref_lines,
            fromfile=os.path.basename(target_path),
            tofile=os.path.basename(reference_path),
            lineterm="",
        )
    )
    changed = sum(
        1 for line in diff_lines if (line.startswith("+") or line.startswith("-")) and not line.startswith(("+++", "---"))
    )
    return {
        "target_file": target_path,
        "reference_file": reference_path,
        "has_drift": changed > 0,
        "changed_lines": changed,
        "unified_diff": "\n".join(diff_lines),
        "error": None,
    }
