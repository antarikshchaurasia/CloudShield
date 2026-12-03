import os
import time
from typing import Any, Dict, Tuple
import httpx
import yaml

DEFAULT_TARGET_CONFIG = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../security-rules/samples/target_infrastructure.yaml")
)
