import os
import time
from typing import Any, Dict, Tuple
import httpx
import yaml

DEFAULT_TARGET_CONFIG = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../security-rules/samples/target_infrastructure.yaml")
)


def action_restart_test_app(test_app_url: str = "http://localhost:8001") -> Dict[str, Any]:
    """Scenario A: Application recovery via controlled endpoint call and health verification polling."""
    before_status = "unknown"
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(f"{test_app_url}/health")
            before_status = f"HTTP {resp.status_code}: {resp.text}"
    except Exception as exc:
        before_status = f"Connection failed: {str(exc)}"

    try:
        with httpx.Client(timeout=5.0) as client:
            client.post(f"{test_app_url}/simulate/recover")
    except Exception as exc:
        return {
            "success": False,
            "verification_passed": False,
            "before_evidence": before_status,
            "after_evidence": f"Failed to call recovery endpoint: {str(exc)}",
            "error": str(exc),
        }

    verified = False
    after_evidence = "Verification timed out"
    start_time = time.time()
    while time.time() - start_time < 5.0:
        try:
            with httpx.Client(timeout=2.0) as client:
                poll = client.get(f"{test_app_url}/health")
                if poll.status_code == 200:
                    verified = True
                    after_evidence = f"HTTP 200 OK: {poll.json()}"
                    break
        except Exception:
            pass
        time.sleep(0.5)

    return {
        "success": verified,
        "verification_passed": verified,
        "before_evidence": before_status,
        "after_evidence": after_evidence,
        "error": None if verified else "Health check failed post-recovery",
    }
