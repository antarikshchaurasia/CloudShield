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


def test_sec_003_wildcard_iam():
    # Positive: wildcard in actions
    config_unsafe = {"iam": {"actions": ["*"], "resources": ["arn:aws:s3:::bucket/*"]}}
    violations = evaluate_rules(config_unsafe)
    assert any(v["rule_id"] == "SEC-003" for v in violations)

    # Positive: service-level wildcard e.g. s3:*
    config_svc_wild = {"iam": {"actions": ["s3:*"], "resources": ["arn:aws:s3:::bucket/*"]}}
    assert any(v["rule_id"] == "SEC-003" for v in evaluate_rules(config_svc_wild))

    # Negative: granular actions
    config_safe = {"iam": {"actions": ["s3:GetObject", "s3:PutObject"], "resources": ["arn:aws:s3:::bucket/*"]}}
    violations = evaluate_rules(config_safe)
    assert not any(v["rule_id"] == "SEC-003" for v in violations)


def test_sec_004_unrestricted_ingress():
    # Positive: 0.0.0.0/0 on SSH port 22
    config_unsafe = {"network": {"ingress_rules": [{"port": 22, "cidr": "0.0.0.0/0"}]}}
    violations = evaluate_rules(config_unsafe)
    assert any(v["rule_id"] == "SEC-004" for v in violations)

    # Negative: restricted CIDR 10.0.0.0/8
    config_safe = {"network": {"ingress_rules": [{"port": 22, "cidr": "10.0.0.0/8"}]}}
    violations = evaluate_rules(config_safe)
    assert not any(v["rule_id"] == "SEC-004" for v in violations)


def test_sec_005_privileged_container():
    # Positive: privileged = True
    config_unsafe = {"container": {"privileged": True}}
    violations = evaluate_rules(config_unsafe)
    assert any(v["rule_id"] == "SEC-005" for v in violations)

    # Negative: privileged = False
    config_safe = {"container": {"privileged": False}}
    violations = evaluate_rules(config_safe)
    assert not any(v["rule_id"] == "SEC-005" for v in violations)


def test_load_yaml_malformed_and_missing(tmp_path):
    # Missing file fails gracefully without exception
    success, data, err = load_yaml("non_existent_file_path.yaml")
    assert not success
    assert "not found" in err.lower()

    # Malformed YAML syntax fails cleanly
    bad_file = tmp_path / "malformed.yaml"
    bad_file.write_text("storage:\n  public_access: [unclosed\n", encoding="utf-8")
    ok_bad, data_bad, err_bad = load_yaml(str(bad_file))
    assert not ok_bad
    assert "parse error" in err_bad.lower()
    assert data_bad is None


def test_edge_cases_non_dict_root_and_null_sections(tmp_path):
    # Top-level YAML list rather than mapping
    list_file = tmp_path / "list_root.yaml"
    list_file.write_text("- item1\n- item2\n", encoding="utf-8")
    ok_list, _, err_list = load_yaml(str(list_file))
    assert not ok_list
    assert "mapping" in err_list.lower()

    # Null sections and malformed types inside evaluate_rules must never crash
    weird_cfg = {
        "storage": None,
        "iam": {"actions": None, "resources": "*"},
        "network": {"ingress_rules": [{"port": "22", "cidr": "0.0.0.0/0"}, {"port": "bad", "cidr": None}]},
        "container": None,
    }
    violations = evaluate_rules(weird_cfg)
    rule_ids = {v["rule_id"] for v in violations}
    assert "SEC-002" in rule_ids
    assert "SEC-003" in rule_ids
    assert "SEC-004" in rule_ids

    # Empty dict triggers baseline missing encryption check without exception
    assert len(evaluate_rules({})) > 0


def test_sample_manifests_and_config_diff():
    from backend.app.services.scanner_service import (
        DEFAULT_TARGET_PATH,
        SAFE_REFERENCE_PATH,
        BACKUP_TARGET_PATH,
        compute_config_diff,
    )

    ok_safe, safe_cfg, err_safe = load_yaml(SAFE_REFERENCE_PATH)
    assert ok_safe and err_safe == ""
    assert evaluate_rules(safe_cfg) == []

    ok_unsafe, unsafe_cfg, err_unsafe = load_yaml(BACKUP_TARGET_PATH)
    assert ok_unsafe and err_unsafe == ""
    unsafe_ids = {v["rule_id"] for v in evaluate_rules(unsafe_cfg)}
    assert unsafe_ids == {"SEC-001", "SEC-002", "SEC-003", "SEC-004", "SEC-005"}

    diff_res = compute_config_diff(target_path=BACKUP_TARGET_PATH, reference_path=SAFE_REFERENCE_PATH)
    assert diff_res["has_drift"] is True
    assert diff_res["changed_lines"] > 0
    assert "unified_diff" in diff_res


def test_run_security_scan_db_upsert_and_resolution(db_session, tmp_path):
    from backend.app.services.scanner_service import run_security_scan

    manifest = tmp_path / "infra_lifecycle.yaml"
    manifest.write_text(
        "storage:\n  bucket_name: demo\n  public_access: true\n  encryption_required: false\n",
        encoding="utf-8",
    )

    first = run_security_scan(db_session, target_file=str(manifest), actor_email="sec@test.local")
    assert first["total_findings"] == 2
    assert first["new_findings"] == 2
    assert first["resolved_findings"] == 0

    # Harden file and re-scan -> existing open findings must auto-resolve
    manifest.write_text(
        "storage:\n  bucket_name: demo\n  public_access: false\n  encryption_required: true\n  algorithm: AES-256\n",
        encoding="utf-8",
    )
    second = run_security_scan(db_session, target_file=str(manifest), actor_email="sec@test.local")
    assert second["total_findings"] == 0
    assert second["resolved_findings"] == 2


def test_scanner_api_endpoints_and_malformed_file_safety(client, operator_headers, tmp_path):
    res_policies = client.get("/api/findings/policies", headers=operator_headers)
    assert res_policies.status_code == 200
    assert len(res_policies.json()) == 5

    res_diff = client.get("/api/findings/diff", headers=operator_headers)
    assert res_diff.status_code == 200
    assert "has_drift" in res_diff.json()

    broken = tmp_path / "broken.yaml"
    broken.write_text("iam: [invalid", encoding="utf-8")
    res_scan_bad = client.post(
        "/api/findings/scan",
        json={"target_file": str(broken)},
        headers=operator_headers,
    )
    assert res_scan_bad.status_code == 200
    body = res_scan_bad.json()
    assert body["total_findings"] == 0
    assert body["error"] is not None


def test_end_to_end_patch_and_post_remediation_scan(client, admin_headers, operator_headers, tmp_path):
    from unittest.mock import patch
    from remediation.actions import action_fix_sec_001

    manifest = tmp_path / "e2e_infra.yaml"
    manifest.write_text(
        "storage:\n  bucket_name: prod\n  public_access: true\n  encryption_required: true\n  algorithm: AES-256\n",
        encoding="utf-8",
    )

    scan_before = client.post("/api/findings/scan", json={"target_file": str(manifest)}, headers=operator_headers)
    assert scan_before.status_code == 200
    assert scan_before.json()["total_findings"] == 1
    finding_id = scan_before.json()["findings"][0]["id"]

    job = client.post(
        f"/api/findings/{finding_id}/remediation-requests",
        json={"action_type": "FIX_SEC_001"},
        headers=operator_headers,
    ).json()

    with patch.dict("remediation.actions.ACTION_REGISTRY", {"FIX_SEC_001": lambda: action_fix_sec_001(str(manifest))}):
        with patch("backend.app.services.scanner_service.DEFAULT_TARGET_PATH", str(manifest)):
            exec_res = client.post(f"/api/remediation/{job['id']}/execute", headers=admin_headers)
            assert exec_res.status_code == 200
            assert exec_res.json()["status"] == "succeeded"

    scan_after = client.post("/api/findings/scan", json={"target_file": str(manifest)}, headers=operator_headers)
    assert scan_after.status_code == 200
    assert scan_after.json()["total_findings"] == 0
