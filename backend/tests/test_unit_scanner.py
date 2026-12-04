from backend.app.services.scanner_service import evaluate_rules, load_policies, load_yaml


def test_sec_001_public_storage():
    # Positive test: public access enabled
    config_unsafe = {"storage": {"public_access": True, "encryption_required": True, "algorithm": "AES-256"}}
    violations = evaluate_rules(config_unsafe)
    assert any(v["rule_id"] == "SEC-001" for v in violations)

    # Negative test: public access disabled
    config_safe = {"storage": {"public_access": False, "encryption_required": True, "algorithm": "AES-256"}}
    violations = evaluate_rules(config_safe)
    assert not any(v["rule_id"] == "SEC-001" for v in violations)


def test_sec_002_missing_encryption():
    # Positive: encryption missing or not AES-256
    config_unsafe = {"storage": {"public_access": False, "encryption_required": False, "algorithm": "NONE"}}
    violations = evaluate_rules(config_unsafe)
    assert any(v["rule_id"] == "SEC-002" for v in violations)

    # Weak cipher (e.g. DES/RC4) must also violate SEC-002
    config_weak = {"storage": {"public_access": False, "encryption_required": True, "algorithm": "AES-128"}}
    violations_weak = evaluate_rules(config_weak)
    assert any(v["rule_id"] == "SEC-002" for v in violations_weak)

    # Negative: AES-256 encryption enabled
    config_safe = {"storage": {"public_access": False, "encryption_required": True, "algorithm": "AES-256"}}
    violations = evaluate_rules(config_safe)
    assert not any(v["rule_id"] == "SEC-002" for v in violations)


def test_load_policies_catalog_metadata():
    policies = load_policies()
    assert len(policies) == 5
    rule_ids = {p["id"] for p in policies}
    assert rule_ids == {"SEC-001", "SEC-002", "SEC-003", "SEC-004", "SEC-005"}
