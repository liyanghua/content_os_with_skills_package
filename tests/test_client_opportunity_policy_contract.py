from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills/strategy/client-opportunity-policy/SKILL.md"
TEMPLATE_PATH = ROOT / "skills/strategy/client-opportunity-policy/templates/client_opportunity_policy.json"
BUILDER_PATH = ROOT / "skills/strategy/client-opportunity-policy/scripts/build_client_opportunity_policy.py"
VALIDATOR_PATH = ROOT / "skills/strategy/client-opportunity-policy/scripts/validate_client_opportunity_policy.py"
RESOLVER_PATH = ROOT / "skills/strategy/parameter-pack-management/scripts/build_resolved_parameter_pack.py"
RULE_DICT_PATH = ROOT / "skills/onboarding/templates/policy_rule_dictionary.template.json"
PYTHON = sys.executable


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_script(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(PYTHON), "-B", str(script), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def industry_pack() -> dict:
    return {
        "packId": "industry_default_v1",
        "packType": "industryDefault",
        "dimensionWeights": {"demandStrength": 0.18, "trendStrength": 0.12},
        "factWeights": {"explicitPain": 1.0},
        "thresholds": {},
        "gateRules": ["noDemandEvidence", "promiseProofGap", "noEnterpriseFit"],
        "visualExpressionPolicy": {
            "contentSide": {"script": {"languageRegister": "register_neutral_zh_cn"}}
        },
    }


def make_tenant(tmp_path: Path, tenant_id: str, tenant_name: str, link_method_name: str) -> Path:
    tenant_root = tmp_path / "tenants" / tenant_id
    raw_root = tenant_root / "raw_docs"
    raw_root.mkdir(parents=True, exist_ok=True)
    (raw_root / "strategy.md").write_text(
        "\n".join(
            [
                "# Tenant Strategy",
                "- 现有款可以围绕明确痛点升级卖点。",
                "- 新品方向必须先做小样验证。",
                f"- {link_method_name}：同款产品 + 不同主图；真实货号必须分开。",
                "- 视觉表达只能证明视觉承诺，不能直接证明真实需求。",
            ]
        ),
        encoding="utf-8",
    )
    write_json(
        tenant_root / "tenant_manifest.json",
        {
            "tenantId": tenant_id,
            "tenantName": tenant_name,
            "version": "0.1.0",
            "rawDocs": [{"alias": "strategy", "path": "raw_docs/strategy.md"}],
            "policyRuleBindings": [
                {
                    "ruleId": "rule_modify",
                    "ruleType": "productDecision",
                    "recommendedActionType": "modify_existing_product",
                    "trigger": "有存量商品时先做改品验证。",
                    "extractFrom": ["strategy"],
                    "matchKeywords": ["现有款", "痛点"],
                },
                {
                    "ruleId": "rule_link",
                    "ruleType": "linkFission",
                    "recommendedActionType": "link_fission_test",
                    "trigger": link_method_name,
                    "extractFrom": ["strategy"],
                    "matchKeywords": [link_method_name, "主图", "真实货号"],
                },
                {
                    "ruleId": "rule_content",
                    "ruleType": "contentValidation",
                    "recommendedActionType": "content_validation",
                    "trigger": "内容先验证购买理由。",
                    "extractFrom": ["strategy"],
                    "matchKeywords": ["视觉表达", "真实需求"],
                },
            ],
            "visualTaxonomyBindings": [
                {"label": "场景证明", "extractFrom": "strategy", "matchKeyword": "视觉表达"}
            ],
            "guardrailsExtra": ["不得把竞品打法写成自有事实。"],
            "requiredConclusions": ["增长赛道"],
            "inferenceTasks": ["改品验证"],
        },
    )
    return tenant_root / "tenant_manifest.json"


def test_client_opportunity_policy_skill_contract_uses_tenant_manifest() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")
    for required in (
        "Tenant Manifest Contract",
        "--tenant-manifest",
        "tenant_manifest.json",
        "Resolver Handoff",
        "build_client_opportunity_policy.py",
        "validate_client_opportunity_policy.py",
    ):
        assert required in text
    template = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    for required in ("policyId", "sourceDocs", "policyRules", "clientGuardrails", "linkSplitMethod", "qualityEval"):
        assert required in template


def test_builder_uses_manifest_api_and_keeps_tenant_values_config_driven(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_client_opportunity_policy")
    artifact_root = tmp_path / "task"
    tenant_manifest = make_tenant(tmp_path, "tenant_alpha", "Alpha Co", "多链接验证")

    policy = builder.build_client_opportunity_policy(
        tenant_manifest_path=tenant_manifest,
        artifact_root=artifact_root,
        rule_dict_path=RULE_DICT_PATH,
    )

    assert policy["policyId"] == "tenant_alpha_client_opportunity_policy_v1"
    assert policy["enterpriseId"] == "tenant_alpha"
    assert policy["enterpriseName"] == "Alpha Co"
    assert policy["tenantManifestRef"].endswith("tenants/tenant_alpha/tenant_manifest.json")
    assert policy["ruleDictionaryRef"].endswith("skills/onboarding/templates/policy_rule_dictionary.template.json")
    assert {rule["ruleType"] for rule in policy["policyRules"]} == {
        "productDecision",
        "linkFission",
        "contentValidation",
    }
    assert policy["linkSplitMethod"]["methodName"] == "多链接验证"
    assert any("视觉" in item for item in policy["clientGuardrails"])
    assert policy["qualityEval"]["overallPass"] is True

    result = run_script(VALIDATOR_PATH, "--artifact-root", str(artifact_root), "--rule-dict", str(RULE_DICT_PATH))
    assert result.returncode == 0, result.stdout + result.stderr


def test_cli_generates_policy_from_tenant_manifest(tmp_path: Path) -> None:
    artifact_root = tmp_path / "task"
    tenant_manifest = make_tenant(tmp_path, "tenant_beta", "Beta Co", "分层链接测试")

    result = run_script(
        BUILDER_PATH,
        "--tenant-manifest",
        str(tenant_manifest),
        "--artifact-root",
        str(artifact_root),
        "--rule-dict",
        str(RULE_DICT_PATH),
    )

    assert result.returncode == 0, result.stdout + result.stderr
    policy = json.loads((artifact_root / "strategy/client_opportunity_policy.json").read_text(encoding="utf-8"))
    assert policy["enterpriseId"] == "tenant_beta"
    assert policy["linkSplitMethod"]["methodName"] == "分层链接测试"


def test_resolver_discovers_generated_client_policy_without_script_changes(tmp_path: Path) -> None:
    builder = load_module(BUILDER_PATH, "build_client_opportunity_policy")
    artifact_root = tmp_path / "task"
    tenant_manifest = make_tenant(tmp_path, "tenant_gamma", "Gamma Co", "渠道链接拆分")
    builder.build_client_opportunity_policy(
        tenant_manifest_path=tenant_manifest,
        artifact_root=artifact_root,
        rule_dict_path=RULE_DICT_PATH,
    )
    industry_path = tmp_path / "industry_default_parameter_pack.json"
    write_json(industry_path, industry_pack())

    result = run_script(
        RESOLVER_PATH,
        "--industry-pack",
        str(industry_path),
        "--output-dir",
        str(artifact_root / "strategy"),
        "--task-id",
        "task_1",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    resolved = json.loads((artifact_root / "strategy/resolved_parameter_pack.json").read_text(encoding="utf-8"))
    assert resolved["clientOpportunityPolicyRef"].endswith("strategy/client_opportunity_policy.json")
    assert resolved["clientOpportunityPolicy"]["enterpriseId"] == "tenant_gamma"
    assert resolved["clientOverlayStatus"]["policyAvailable"] is True
    assert resolved["fallbackFlags"]["clientPolicyMissing"] is False
