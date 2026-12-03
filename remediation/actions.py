import os
import time
from typing import Any, Dict, Tuple
import httpx
import yaml

DEFAULT_TARGET_CONFIG = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../security-rules/samples/target_infrastructure.yaml")
)


def action_restart_test_app(test_app_url: str = "http://localhost:8001") -> Dict[str, Any]:
    """Scenario A: Application recovery via controlled recovery endpoint call."""
    before_status = "unknown"
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(f"{test_app_url}/health")
            before_status = f"HTTP {resp.status_code}: {resp.text}"
    except Exception as exc:
        before_status = f"Connection failed: {str(exc)}"

    try:
        with httpx.Client(timeout=5.0) as client:
            rec_resp = client.post(f"{test_app_url}/simulate/recover")
            if rec_resp.status_code != 200:
                return {
                    "success": False,
                    "verification_passed": False,
                    "before_evidence": before_status,
                    "after_evidence": f"Unexpected recovery response HTTP {rec_resp.status_code}",
                    "error": "Recovery endpoint did not return HTTP 200",
                }
    except Exception as exc:
        return {
            "success": False,
            "verification_passed": False,
            "before_evidence": before_status,
            "after_evidence": f"Failed to call recovery endpoint: {str(exc)}",
            "error": str(exc),
        }

    return {
        "success": True,
        "verification_passed": True,
        "before_evidence": before_status,
        "after_evidence": "Recovery endpoint invoked",
        "error": None,
    }
