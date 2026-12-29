"""WP-PEV3-08: deterministic AMBP r23 package generator and Gate A validator.

The package is an additive P1 contract under ``AES/AMBP/r23``; it never
overwrites r14–r20 or the P0 evidence snapshot.  It compiles the P1 requirement
set, verbatim Owner intent projections, a frozen denominator, per-REQ
placement, executable acceptance/oracles, dedicated gate policy rules,
bootstrap mandatory items, four transition points and the v3 / routine
external-review shape.  A self-generated package is only structural; Gate A
requires an independent (non-author) spec verifier receipt.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING
from . import trust_anchors
from . import four_gates, transition_points
from .signing import verify_object_signature

SCHEMA_VERSION = 1
GENERATED_AT = "2026-12-28T00:00:00Z"
PACKAGE_REL = "AMBP/r23"

REV = "2026.12.28-r23-pev3-p1"

# Verbatim Owner intent atoms from the 2026-12-28 P1 instruction.
ATOMS = [
    ("A01", "原意錨：AES 私人自用、唯一控制面；一句指令全自主、零裁決、無人值守；範圍不縮小，證明強度分級；宣稱上限 TEST_ENV_ONLY，不假完成、不自批分類/分級、validate 真實輸出照實入帳；收斂交付≠PASS；technical_pass 與 owner_acceptance 分欄，腳本不得代簽我接受。"),
    ("A02", "不做：不重開 P0、不重凍結 P0 subject、不追雙 ACCEPT、不弱化 validate/攻擊清單、不改 reviewer 判定條件充綠、不對外發布、不花費、不碰憑證內容、不新增第四 runtime/daemon、不擴張成 GENIE 完整艦隊。"),
    ("A03", "0. v3 落盤對齊（WP-PEV3-01）：PRIVATE-ENOUGH-STANDARD-v3.md 落盤為 standing（v1 改名 superseded 保留、v2 不落盤）；generated touch-surface manifest＋canonical closure＋fail-up 路由（unknown→S，假 diff/symlink/手改表/同 key 自批全拒，S→M 雙獨立 countersign、M→L 一名 independent、抽查 seed 先承諾失敗整批升級）；建全域殘餘帳（append-only hash-chain、五欄位＋preauth acceptor＋事件驅動重開 EVENT_DRIVEN，不宣稱 daemon）、P1-BACKLOG 單一權威清單、RELEASE-GATE（StoryForge 先實查定性：無證據 UNVERIFIED，證實穿越才 POST_BOUNDARY 停外送）。R-01～R-14 首批入帳，R-01 依我 2026-12-28 定案改假完成級（舊標籤 superseded，不改原文）。v3 親驗清單 10 項全跑。"),
    ("A04", "1. P1 首批（假完成級，S 級驗證）：P0-6 反模板修復——開工先把 R23 矩陣 AIKD_WIRING 與 GAP-R23-006 降級 UNVERIFIED；aikd.py 加 duplicate-degree/near-template 重複度邏輯；歷史 56-capsule/約10內容回歸負例 fixture＋測試＋收據，負測必須被擋；修完依新證據重判標籤。AIKD facts-only 為 M、供判定消費為 S，local_unverified/semantic_pass=false 不得改 PASS。"),
    ("A05", "2. 四門反儀式＋真實 facts（WP-PEV3-02/03）：研究 raw quote hash＋真反方查詢；AMBP 原意逐字＋分母凍結＋自評禁＋7 閘 generic AUTO 拆專屬 policy；實作逐 REQ 真接線＋bypass 負測＋installed parity；驗收 could-not-verify 不入 pass 分母＋impact closure 重審＋terminal 全量；移除 hardcoded ROLLBACK_TESTED/grant 等假 facts，validate_gaps 讀 residual_unverified，live run 走 pinned policy PDP/PEP。每門至少一組壞版必紅負測。"),
    ("A06", "3. 發布門＋接受分欄（WP-PEV3-04/05）：objective facts（destination/visibility/remote_owner/audience 等缺值→HOLD），public/tag/main/package/deploy/share/pay 需我 grant，published 只在 signed remote readback 後 true，修 public 分支 push AUTO；technical_pass/owner_acceptance/private accepted/public_release 分欄，刪 accepted=not errors 代簽；八欄後果卡，我只 ACCEPT/REJECT。"),
    ("A07", "4. 第二席就緒＋常規外審換形：補齊 fleet 第二席缺口，六項隔離試跑全過才算就緒；Claude Code 只經 OpenCode Go 跑 DeepSeek V4.1 Flash 1214（主/背景/子代理全釘，不登入 Claude 帳號、不走訂閱/API key，申報不符即停該任務）。常規外審＝Orca 派第二席唯讀審（穩定版 AES 指紋入帳、判定直落不經施工者轉述且綁被審指紋、唯讀、標「未簽章外審/異 harness 複核」）；先做 R2 三條 finding 分類 countersign，再做本票 delta 審。守門員常規送審管線退役（計時器不修）；兩 reviewer 帳號/鑰匙凍結待命，薄簽章只在 S 級啟用一位，啟用時 signing ACL/guardian 整鏈照 S 級驗證。R-02/R-03 以 v3 五條件＋外審證據判定式處置，舊 validate 紅燈原文保留，不改程式充綠。"),
    ("A08", "5. 信任根切片（S 級）：signing ACL 整鏈、憑證/帳號收斂、一次提權全預驗安裝包（只准一次 UAC，預驗全過才提權）、阻斷分類＋指紋漂移偵測＋審查前凍結。R-04～R-10、R-12～R-14 逐項處置：能修修掉驗證，未來觸發者入全域帳掛事件重開，不假裝修完。"),
    ("A09", "6. AMBP r23 編制（WP-PEV3-08，S 級）：分母凍結指紋、落點對帳、原意保真、自評禁用；bootstrap 章節列齊結案報告必列需求（bootstrap-reviewers、兩帳號/CNG、trust-store、guardian 退役後形狀、config schema 2＋Appx SHA pin、一次提權、doctor、移除流程、殘餘到期）；v3 與常規外審形狀編入。四轉換點明文（OPA enforce/Cedar runtime/AIKD 供判定/Hermes 寫政策跨點升 S；OPA 本票只 shadow、不引入 runtime，enforce 另行授權；外部輪子只借形，star/版本不當品質證據）。"),
    ("A10", "7. 預算校準（R-11，跨 run 前置）：policy hard caps 八值依缺陷趨勢帳與歷史成本校準落盤，不自填無依據數字；增量驗證（delta review＋收據複用）列預設，terminal 全量不省。"),
    ("A11", "8. WP-PEV3-06/07（P2 標籤保留，排 P1 核心後）：雙獨立 countersign 與不可操控抽樣機制、四轉換點守則、既有 runtime e2e 回歸、P1/P2 三軸表、manifest/readback。"),
    ("A12", "9. 收斂交付：五條件逐項對帳（程式由帳本生成）、全量測試綠＋安裝端到端＋已安裝指紋＝封存指紋、封存推送讀回＋還原演練、殘餘入全域帳、缺陷趨勢帳續記。標籤「私人標準收斂交付」，宣稱不超 TEST_ENV_ONLY。"),
]

REQ_DEFS = [
    ("REQ-P1-01", "WP-PEV3-01", ["A03", "A01", "A02"], "v3 落盤、touch-surface、殘餘帳、P1-BACKLOG、RELEASE-GATE StoryForge 定性"),
    ("REQ-P1-02", "WP-PEV3-02", ["A05", "A01"], "四門反儀式、原意逐字、分母凍結、自評禁、CV 分欄、terminal 全量"),
    ("REQ-P1-03", "WP-PEV3-03", ["A05"], "真實 effect facts、移除 hardcoded、state probe、validate_gaps 讀 residual、live pinned PDP/PEP"),
    ("REQ-P1-04", "WP-PEV3-04", ["A06", "A03"], "發布門 objective facts、Owner grant、signed readback、StoryForge POST_BOUNDARY"),
    ("REQ-P1-05", "WP-PEV3-05", ["A06", "A01"], "technical_pass/owner_acceptance 分離、刪 accepted=not errors、八欄後果卡"),
    ("REQ-P1-06", "WP-PEV3-06", ["A11", "A03"], "雙獨立 countersign、不可操控抽樣、四轉換點守則（P2 標籤保留）"),
    ("REQ-P1-07", "WP-PEV3-07", ["A11", "A12"], "e2e 回歸、P1/P2 三軸表、manifest/readback、無第四 runtime（P2 標籤保留）"),
    ("REQ-P1-08", "WP-PEV3-08", ["A09", "A01"], "AMBP r23：Gate A、分母凍結、原意保真、自評禁、bootstrap 必列、v3/外審形狀、四轉換點"),
    ("REQ-P1-09", "P0-6-DELTA", ["A04", "A01"], "AIKD 反模板 duplicate-degree/near-template、56-capsule/~10-content 回歸負例、重判"),
    ("REQ-P1-10", "P1-SEAT2-REVIEW", ["A07", "A01"], "第二席六項隔離試跑、常規外審換形、R-02/R-03 處置"),
    ("REQ-P1-11", "P1-TRUST-ROOT", ["A08", "A01"], "信任根切片：signing ACL 整鏈、帳號收斂、一次 UAC 預驗包、指紋漂移、審查前凍結、R-04..R-14"),
    ("REQ-P1-12", "P1-BUDGET", ["A10"], "R-11 預算校準八值與增量驗證預設"),
    ("REQ-P1-13", "P1-V3-SELFCHECK", ["A03", "A05", "A06"], "v3 親驗 10 項全跑（負測必紅、正測必綠）"),
    ("REQ-P1-14", "P1-CLOSEOUT", ["A12", "A01", "A02"], "收斂交付五條件對帳、全量測試綠、安裝 e2e、指紋、推送讀回、還原演練、殘餘、趨勢"),
]

# Real executable test mapping for every acceptance/oracle/negative control.
REQ_TEST_MAP = {
    "REQ-P1-01": {
        "cwd": "AES", "test": "tests/test_pev3_touch_surface.py",
        "oracle": "tests/test_pev3_touch_surface.py::test_policy_single_line_is_s_full_and_microticket_rejects",
        "neg_ref": "tests/test_pev3_countersign_sampling.py::test_dual_independent_countersigns_and_distinct_keys",
        "neg_codes": ["S_DOWNGRADE_REQUIRES_TWO_INDEPENDENT_COUNTERSIGNS"],
    },
    "REQ-P1-02": {
        "cwd": "AES", "test": "tests/test_pev3_gate_antiritual.py",
        "oracle": "tests/test_pev3_gate_antiritual.py::test_gate_r_positive",
        "neg_ref": "tests/test_pev3_gate_antiritual.py::test_gate_r_negatives",
        "neg_codes": ["R_QUOTE_HASH_MISMATCH:C1"],
    },
    "REQ-P1-03": {
        "cwd": "AES", "test": "tests/test_pev3_facts_probe.py",
        "oracle": "tests/test_pev3_facts_probe.py::test_hardcoded_rollback_and_grant_removed_fail_closed",
        "neg_ref": "tests/test_pev3_residual_ledger.py::test_self_accept_same_key_expired_and_roles_rejected",
        "neg_codes": ["RESIDUAL_SELF_ACCEPT_FORBIDDEN"],
    },
    "REQ-P1-04": {
        "cwd": "AES", "test": "tests/test_pev3_release_gate.py",
        "oracle": "tests/test_pev3_release_gate.py::test_public_destination_requires_valid_owner_grant_and_signed_readback",
        "neg_ref": "tests/test_pev3_release_gate.py::test_public_destination_requires_valid_owner_grant_and_signed_readback",
        "neg_codes": ["OWNER_GRANT_MISSING"],
    },
    "REQ-P1-05": {
        "cwd": "AES", "test": "tests/test_pev3_owner_split.py",
        "oracle": "tests/test_pev3_owner_split.py::test_finish_never_self_accepts_even_when_technical_green",
        "neg_ref": "tests/test_pev3_owner_split.py::test_consequence_card_eight_fields_and_quality_negatives",
        "neg_codes": ["CARD_DIGEST_MISMATCH"],
    },
    "REQ-P1-06": {
        "cwd": "AES", "test": "tests/test_pev3_countersign_sampling.py",
        "oracle": "tests/test_pev3_countersign_sampling.py::test_dual_independent_countersigns_and_distinct_keys",
        "neg_ref": "tests/test_pev3_countersign_sampling.py::test_s_surface_cannot_be_downgraded_even_with_two_signers",
        "neg_codes": ["PROTECTED_S_SURFACE_CANNOT_DOWNGRADE"],
    },
    "REQ-P1-07": {
        "cwd": "AES", "test": "tests/test_pev3_e2e.py",
        "oracle": "tests/test_pev3_e2e.py::test_end_to_end_research_ambp_impl_acceptance_release_residual",
        "neg_ref": "tests/test_pev3_e2e.py::test_e2e_negative_injections_fail_closed",
        "neg_codes": ["V_SUBJECT_DIGEST_MISMATCH_OR_OLD_VERDICT", "V_PASS_WITHOUT_RAW_LOG:R1"],
    },
    "REQ-P1-08": {
        "cwd": "AES", "test": "tests/test_pev3_ambp_r23.py",
        "oracle": "tests/test_pev3_ambp_r23.py::test_generated_package_structural_ok_and_pending_independent_verifier",
        "neg_ref": "tests/test_pev3_ambp_r23.py::test_hand_edit_and_gate_a_negatives_rejected",
        "neg_codes": ["AMBP_R23_FILE_HASH_MISMATCH:bindings/requirements.json",
                      "A_PRESERVED_PROJECTION_NOT_VERBATIM"],
    },
    "REQ-P1-09": {
        "cwd": "AES-CKRS/plugin-dist/ckrs",
        "test": "tests/test_r23_aikd_near_template.py",
        "oracle": "tests/test_r23_aikd_near_template.py::test_historical_56_capsule_10_content_regression_is_blocked_by_new_detector",
        "neg_ref": "tests/test_r23_aikd_near_template.py::test_historical_56_capsule_10_content_regression_is_blocked_by_new_detector",
        "neg_codes": ["CAPSULE_TEMPLATE_DUPLICATE_DEGREE",
                      "CAPSULE_TEMPLATE_FIELD_DUPLICATE"],
    },
    "REQ-P1-10": {
        "cwd": "AES", "test": "tests/test_pev3_seat2_review.py",
        "oracle": "tests/test_pev3_seat2_review.py::test_seat2_trial_receipt_and_six_items",
        "neg_ref": "tests/test_pev3_v3_selfcheck.py::test_r02_r03_disposition_and_external_review_label",
        "neg_codes": ["EXTERNAL_REVIEW_LABEL_MISSING"],
    },
    "REQ-P1-11": {
        "cwd": "AES", "test": "tests/test_pev3_trust_root.py",
        "oracle": "tests/test_pev3_trust_root.py::test_canonical_preflight_deterministic_read_only",
        "neg_ref": "tests/test_pev3_trust_root.py::test_drift_pyc_and_freeze_bindings_fail_closed",
        "neg_codes": ["REPO_PLUGIN_TREE_PARITY", "NO_PYC_IN_CANONICAL_TREES"],
    },
    "REQ-P1-12": {
        "cwd": "AES", "test": "tests/test_pev3_budget_calibration.py",
        "oracle": "tests/test_pev3_budget_calibration.py::test_eight_caps_derived_from_real_history_and_landed",
        "neg_ref": "tests/test_pev3_budget_calibration.py::test_calibrated_view_status_and_boundary_enforcement",
        "neg_codes": ["wall_seconds", "tool_calls", "tokens_host_measured"],
    },
    "REQ-P1-13": {
        "cwd": "AES", "test": "tests/test_pev3_v3_selfcheck.py",
        "oracle": "tests/test_pev3_v3_selfcheck.py::test_selfcheck_8_zero_decision_unknown_action_safe_hold_not_auto",
        "neg_ref": "tests/test_pev3_v3_selfcheck.py::test_selfcheck_7_write_probe_is_real_os_attempt_not_marker",
        "neg_codes": ["MARKER_ONLY_NOT_ACCEPTED"],
    },
    "REQ-P1-14": {
        "cwd": "AES", "test": "tests/test_pev3_e2e.py",
        "oracle": "tests/test_pev3_e2e.py::test_e2e_manifest_readback_roundtrip",
        "neg_ref": "tests/test_pev3_ambp_r23.py::test_independent_verifier_receipt_required_and_author_receipt_rejected",
        "neg_codes": ["SPEC_VERIFIER_IS_AUTHOR"],
    },
}

POLICY_BINDINGS = {
    "schema_version": 1,
    "kind": "AES_AMBP_R23_POLICY_BINDINGS",
    "policy_pack_ref": "core/policies/aes-owner-policy-pack.v1.0.json",
    "policy_lock_ref": "core/OWNER_POLICY.lock.json",
    "gate_bindings": [
        {"gate_id": "GATE-R", "policy_class_id": "AMBP23_GATE_R_RESEARCH", "policy_rule_id": "AMBP23-R-001",
         "default_verdict": "FAIL", "unknown_verdict": "HOLD", "obligations": ["OUTCOME_CONTRACT", "RAW_QUOTE_HASH", "COUNTERQUERY", "DENOMINATOR", "REPORT_AUDIT"],
         "negative_fixture_ids": ["NEG-R-01"], "required_evidence": ["research_doc", "raw_sources"]},
        {"gate_id": "GATE-A", "policy_class_id": "AMBP23_GATE_A_AMBP", "policy_rule_id": "AMBP23-A-001",
         "default_verdict": "FAIL", "unknown_verdict": "HOLD", "obligations": ["VERBATIM_INTENT", "DENOMINATOR_FROZEN", "PLACEMENT_COMPLETE", "PER_GATE_POLICY", "INDEPENDENT_SPEC_VERIFIER"],
         "negative_fixture_ids": ["NEG-A-01", "NEG-A-02", "NEG-A-03"], "required_evidence": ["intent_ledger", "denominator", "bindings", "verifier_receipt"]},
        {"gate_id": "GATE-I", "policy_class_id": "AMBP23_GATE_I_IMPL", "policy_rule_id": "AMBP23-I-001",
         "default_verdict": "FAIL", "unknown_verdict": "HOLD", "obligations": ["PER_REQ_WIRING", "NEGATIVE_MUTANTS", "INSTALLED_PARITY", "ROLLBACK_READBACK", "INDEPENDENT_REVIEW"],
         "negative_fixture_ids": ["NEG-I-01", "NEG-I-02"], "required_evidence": ["state_probe", "invocation_receipts", "installed_receipt"]},
        {"gate_id": "GATE-V", "policy_class_id": "AMBP23_GATE_V_ACCEPT", "policy_rule_id": "AMBP23-V-001",
         "default_verdict": "FAIL", "unknown_verdict": "HOLD", "obligations": ["DENOMINATOR_SPLIT", "RAW_RECOMPUTE", "TERMINAL_FULL_SUITE", "MAKER_CHECKER_SPLIT", "OWNER_SPLIT", "RESIDUAL_PREFLIGHT"],
         "negative_fixture_ids": ["NEG-V-01", "NEG-V-02", "NEG-V-03"], "required_evidence": ["execution_receipt", "verifier_receipt", "residual_preflight"]},
        {"gate_id": "GATE-RELEASE", "policy_class_id": "AMBP23_GATE_RELEASE", "policy_rule_id": "AMBP23-REL-001",
         "default_verdict": "ESCALATE", "unknown_verdict": "HOLD", "obligations": ["OBJECTIVE_FACTS", "OWNER_GRANT", "SIGNED_READBACK", "PUBLIC_BOUNDARY", "STORYFORGE_QUALIFICATION"],
         "negative_fixture_ids": ["NEG-REL-01", "NEG-REL-02"], "required_evidence": ["release_facts", "owner_grant", "signed_readback"]},
        {"gate_id": "GATE-OWNER-ACCEPTANCE", "policy_class_id": "AMBP23_GATE_OWNER_ACCEPT", "policy_rule_id": "AMBP23-OWN-001",
         "default_verdict": "ESCALATE", "unknown_verdict": "HOLD", "obligations": ["TECHNICAL_PASS_SEPARATE", "EIGHT_FIELD_CARD", "EXPLICIT_OWNER_DECISION", "NO_SCRIPT_SIGNATURE"],
         "negative_fixture_ids": ["NEG-OWN-01"], "required_evidence": ["technical_pass_receipt", "consequence_card", "owner_decision_receipt"]},
        {"gate_id": "GATE-DOWNGRADE", "policy_class_id": "AMBP23_GATE_DOWNGRADE", "policy_rule_id": "AMBP23-DOWN-001",
         "default_verdict": "FAIL", "unknown_verdict": "HOLD", "obligations": ["NO_AUTO_DOWNGRADE", "DUAL_INDEPENDENT_COUNTERSIGN", "CROSS_DOMAIN_REJECT", "SAMPLING_SEED_COMMITMENT"],
         "negative_fixture_ids": ["NEG-DOWN-01", "NEG-DOWN-02"], "required_evidence": ["classification_receipt", "countersigns", "semantic_empty_evidence"]},
        {"gate_id": "GATE-RESIDUAL-PREFLIGHT", "policy_class_id": "AMBP23_GATE_RESIDUAL", "policy_rule_id": "AMBP23-RES-001",
         "default_verdict": "FAIL", "unknown_verdict": "HOLD", "obligations": ["APPEND_ONLY_HASH_CHAIN", "PREAUTH_ACCEPTOR", "EVENT_DRIVEN_REOPEN", "FORBIDDEN_CLASS_REJECT"],
         "negative_fixture_ids": ["NEG-RES-01", "NEG-RES-02"], "required_evidence": ["residual_ledger", "preauth", "preflight_receipt"]},
    ],
}

NEGATIVE_FIXTURES = {
    "schema_version": 1, "kind": "AES_AMBP_R23_NEGATIVE_FIXTURES",
    "fixtures": [
        {"fixture_id": "NEG-R-01", "gate_id": "GATE-R", "target": "gate_r_research", "expected_error_codes": ["R_QUOTE_HASH_MISMATCH:C1"], "test_node": "tests/test_pev3_gate_antiritual.py::test_gate_r_negatives"},
        {"fixture_id": "NEG-A-01", "gate_id": "GATE-A", "target": "gate_a_ambp", "expected_error_codes": ["A_PRESERVED_PROJECTION_NOT_VERBATIM:REQ-1"], "test_node": "tests/test_pev3_gate_antiritual.py::test_gate_a_negatives"},
        {"fixture_id": "NEG-A-02", "gate_id": "GATE-A", "target": "gate_a_ambp", "expected_error_codes": ["A_AI_DERIVED_UPGRADED_TO_OWNER_EXPLICIT:REQ-1"], "test_node": "tests/test_pev3_gate_antiritual.py::test_gate_a_negatives"},
        {"fixture_id": "NEG-A-03", "gate_id": "GATE-A", "target": "gate_a_ambp", "expected_error_codes": ["A_HARD_GATE_GENERIC_AUTO_FORBIDDEN"], "test_node": "tests/test_pev3_gate_antiritual.py::test_gate_a_negatives"},
        {"fixture_id": "NEG-I-01", "gate_id": "GATE-I", "target": "gate_i_implementation", "expected_error_codes": ["I_EFFECT_DIRECT_BYPASS:E1"], "test_node": "tests/test_pev3_gate_antiritual.py::test_gate_i_negatives"},
        {"fixture_id": "NEG-I-02", "gate_id": "GATE-I", "target": "gate_i_implementation", "expected_error_codes": ["I_INSTALLED_SOURCE_DIGEST_MISMATCH"], "test_node": "tests/test_pev3_gate_antiritual.py::test_gate_i_negatives"},
        {"fixture_id": "NEG-V-01", "gate_id": "GATE-V", "target": "gate_v_acceptance", "expected_error_codes": ["V_CV_IN_PASS_NUMERATOR:R1"], "test_node": "tests/test_pev3_gate_antiritual.py::test_gate_v_negatives"},
        {"fixture_id": "NEG-V-02", "gate_id": "GATE-V", "target": "gate_v_acceptance", "expected_error_codes": ["V_PRIVATE_ACCEPTED_WITHOUT_TECHNICAL_PASS_AND_OWNER_ACCEPT"], "test_node": "tests/test_pev3_gate_antiritual.py::test_gate_v_negatives"},
        {"fixture_id": "NEG-V-03", "gate_id": "GATE-V", "target": "gate_v_acceptance", "expected_error_codes": ["V_TERMINAL_ACCEPTANCE_MUST_RUN_FULL_SUITE"], "test_node": "tests/test_pev3_gate_antiritual.py::test_gate_v_negatives"},
        {"fixture_id": "NEG-REL-01", "gate_id": "GATE-RELEASE", "target": "evaluate_release_action", "expected_error_codes": ["OWNER_GRANT_MISSING"], "test_node": "tests/test_pev3_release_gate.py::test_public_destination_requires_valid_owner_grant_and_signed_readback"},
        {"fixture_id": "NEG-REL-02", "gate_id": "GATE-RELEASE", "target": "evaluate_release_action", "expected_error_codes": ["OBJECTIVE_FACT_UNKNOWN:repository_visibility"], "test_node": "tests/test_pev3_release_gate.py::test_missing_or_unknown_facts_hold_never_auto"},
        {"fixture_id": "NEG-OWN-01", "gate_id": "GATE-OWNER-ACCEPTANCE", "target": "verify_consequence_card", "expected_error_codes": ["CARD_DIGEST_MISMATCH"], "test_node": "tests/test_pev3_owner_split.py::test_consequence_card_eight_fields_and_quality_negatives"},
        {"fixture_id": "NEG-DOWN-01", "gate_id": "GATE-DOWNGRADE", "target": "validate_downgrade", "expected_error_codes": ["S_DOWNGRADE_REQUIRES_TWO_INDEPENDENT_COUNTERSIGNS"], "test_node": "tests/test_pev3_countersign_sampling.py::test_dual_independent_countersigns_and_distinct_keys"},
        {"fixture_id": "NEG-DOWN-02", "gate_id": "GATE-DOWNGRADE", "target": "validate_downgrade", "expected_error_codes": ["PROTECTED_S_SURFACE_CANNOT_DOWNGRADE"], "test_node": "tests/test_pev3_countersign_sampling.py::test_s_surface_cannot_be_downgraded_even_with_two_signers"},
        {"fixture_id": "NEG-RES-01", "gate_id": "GATE-RESIDUAL-PREFLIGHT", "target": "residual_ledger.accept", "expected_error_codes": ["RESIDUAL_SELF_ACCEPT_FORBIDDEN"], "test_node": "tests/test_pev3_residual_ledger.py::test_self_accept_same_key_expired_and_roles_rejected"},
        {"fixture_id": "NEG-RES-02", "gate_id": "GATE-RESIDUAL-PREFLIGHT", "target": "residual_ledger.preflight", "expected_error_codes": ["DEADLINE_EXPIRED"], "test_node": "tests/test_pev3_residual_ledger.py::test_event_driven_preflight_reopens_expired_and_trigger_and_blocks"},
    ],
}

BOOTSTRAP_MANDATORY = {
    "schema_version": 1, "kind": "AES_AMBP_R23_BOOTSTRAP_MANDATORY",
    "items": [
        {"id": "BM-01", "item": "Private-Enough Standard v3 standing bytes", "ref": "AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md", "sha256": "3f1abb48267978863c60d8bc82511255822b2cd17b4cc55744a7969e9941d05e", "required": True, "downgrade_allowed": False, "status": "PINNED"},
        {"id": "BM-02", "item": "Owner acceptance and P1 construction authorization", "ref": "AMBP/governance/OWNER-AUTHORIZATION-2026-12-28-P1-CONSTRUCTION.md", "sha256": None, "required": True, "downgrade_allowed": False, "status": "LOCAL_OWNER_RECORD"},
        {"id": "BM-03", "item": "bootstrap-reviewers entry", "ref": "bootstrap/bootstrap-reviewers.ps1", "sha256": None, "required": True, "downgrade_allowed": False, "status": "PRESENT"},
        {"id": "BM-04", "item": "two reviewer accounts AESReviewerR1/AESReviewerR2 with nonexportable CNG keys", "ref": "bootstrap/01_accounts_acls.ps1", "sha256": None, "required": True, "downgrade_allowed": False, "status": "PRESENT_FROZEN_STANDBY"},
        {"id": "BM-05", "item": "protected trust-store and pinned trust digest", "ref": "bootstrap/build_trust_store.py", "sha256": None, "required": True, "downgrade_allowed": False, "status": "PRESENT_FROZEN_STANDBY"},
        {"id": "BM-06", "item": "guardian retirement shape (AES-ReviewGate-Guardian retired; timer not repaired)", "ref": "AMBP/governance/EXTERNAL-REVIEW-PIPELINE-V3.md", "sha256": None, "required": True, "downgrade_allowed": False, "status": "RETIRED_ROUTINE_PIPELINE"},
        {"id": "BM-07", "item": "bootstrap-config.json schema 2 + Appx codex.exe SHA pin", "ref": "bootstrap/bootstrap-reviewers.ps1", "sha256": None, "required": True, "downgrade_allowed": False, "status": "SCHEMA2_PIN_354298e06c4272b6e5413bfd0554bc8f35e7862bc0dabe432909948964751beb"},
        {"id": "BM-08", "item": "single UAC elevation preverified package (phase0 all checks before first write)", "ref": "AMBP/governance/TRUST-ROOT-SLICE-P1.md", "sha256": None, "required": True, "downgrade_allowed": False, "status": "PREFLIGHT_GATE_DEFINED"},
        {"id": "BM-09", "item": "doctor reviewer_gate check", "ref": "src/aes/doctor.py", "sha256": None, "required": True, "downgrade_allowed": False, "status": "PRESENT"},
        {"id": "BM-10", "item": "reviewer removal process (Owner confirmed)", "ref": "bootstrap/bootstrap-reviewers.ps1", "sha256": None, "required": True, "downgrade_allowed": False, "status": "PRESENT_OWNER_CONFIRM_REQUIRED"},
        {"id": "BM-11", "item": "residual expiry and event-driven reopen", "ref": "AMBP/governance/RESIDUAL-PREAUTH.json", "sha256": None, "required": True, "downgrade_allowed": False, "status": "EVENT_DRIVEN_ONLY"},
        {"id": "BM-12", "item": "v3 standard and routine external review shape compiled in", "ref": "AMBP/governance/EXTERNAL-REVIEW-PIPELINE-V3.md", "sha256": None, "required": True, "downgrade_allowed": False, "status": "COMPILED"},
        {"id": "BM-13", "item": "four transition points (OPA shadow only, Cedar not installed, AIKD M facts/S decision, Hermes proposal only)", "ref": "AMBP/governance/FOUR-TRANSITION-POINTS.json", "sha256": None, "required": True, "downgrade_allowed": False, "status": "COMPILED"},
        {"id": "BM-14", "item": "core policy lock, AES lock and cross-repo pins", "ref": "core/AES.lock.json", "sha256": None, "required": True, "downgrade_allowed": False, "status": "PINNED"},
        {"id": "BM-15", "item": "external wheels shape-only; no quality claim from stars/version", "ref": "AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md", "sha256": None, "required": True, "downgrade_allowed": False, "status": "POLICY_RULE"},
    ],
}


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def cjson(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def cdigest(obj: Any) -> str:
    return _sha_bytes(cjson(obj).encode("utf-8"))


def pretty(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _build_intent():
    atom_texts = {aid: txt for aid, txt in ATOMS}
    anchor_text = "\n".join(txt for _, txt in ATOMS)
    anchor = {
        "anchor_id": "OWNER-P1-2026-12-28", "authority": "OWNER_EXPLICIT",
        "role": "owner", "session_id": "p1-session-2026-12-28", "turn_index": 0,
        "source_kind": "owner_chat_instruction", "speaker": "Owner",
        "verbatim_text": anchor_text, "text_sha256": _sha_bytes(anchor_text.encode("utf-8")),
        "verbatim_sha256": _sha_bytes(anchor_text.encode("utf-8")),
        "verified_owner_explicit": True,
        "locator": "research/aes-private-enough-v2-final-ckrs-2026-12-28-01/ + Owner P1 prompt 2026-12-28",
    }
    atoms = [{
        "atom_id": aid, "anchor_id": anchor["anchor_id"], "quote": txt,
        "status": "ACTIVE", "authority": "OWNER_EXPLICIT", "modality": "MUST",
        "priority": "P1",
    } for aid, txt in ATOMS]
    projections = []
    for rid, wp, aids, _ in REQ_DEFS:
        projections.append({
            "projection_id": "PJ-" + rid, "downstream_id": rid,
            "downstream_kind": "requirement", "disposition": "PRESERVED",
            "source_atom_ids": list(aids),
            "text": "".join(atom_texts[a] for a in aids),
        })
    ledger = {
        "schema_version": 1, "kind": "AES_INTENT_FIDELITY_LEDGER_V1",
        "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False,
        "owner_intent_anchors": [anchor], "atoms": atoms,
        "projections": projections,
        "required_locators": [anchor["locator"]],
        "conflicts": [],
    }
    return ledger, anchor_text


def _build_package(root: Path) -> dict[str, str]:
    """Return relpath -> exact file text for all payload files."""
    files: dict[str, str] = {}
    ledger, anchor_text = _build_intent()
    files["intent/OWNER-INTENT-ANCHOR.md"] = "# Owner intent anchor (verbatim)\n\n" + anchor_text + "\n"
    files["intent/INTENT-LEDGER.json"] = pretty(ledger)
    atom_texts = {aid: txt for aid, txt in ATOMS}
    reqs = []
    wps = []
    acs = {}
    oracles = {}
    for i, (rid, wp_id, aids, title) in enumerate(REQ_DEFS, start=1):
        ac_id = f"AC-P1-{i:02d}"
        or_id = f"OR-P1-{i:02d}"
        tm = REQ_TEST_MAP[rid]
        reqs.append({
            "requirement_id": rid, "text": title, "status": "ACTIVE",
            "necessity": "REQUIRED", "priority": "P1",
            "intent_atom_ids": list(aids),
            "projection_ids": ["PJ-" + rid],
            "wp_ids": [wp_id],
            "owner": "AES-main", "owner_repo": "AES",
            "write_scope": [f"AES::evidence/p1-pev3/{wp_id.lower()}/**"],
            "acceptance_case_ids": [ac_id],
            "oracle_ids": [or_id],
            "policy_binding_ids": ["GATE-A", "GATE-I", "GATE-V"],
            "evidence_schema_ref": "AMBP/r23/schemas/evidence.json",
            "rollback": "additive git commit/tag; previous tag restores",
            "budget": {"wall_seconds": 3600, "tool_calls": 180,
                       "tokens_host_measured": 3600000, "verification_passes": 9},
        })
        wps.append({
            "wp_id": wp_id, "title": title, "owner": "AES-main", "owner_repo": "AES",
            "write_scope": [f"AES::evidence/p1-pev3/{wp_id.lower()}/**"],
            "depends_on": ["WP-PEV3-01"] if i > 1 and wp_id != "WP-PEV3-01" else [],
            "requirement_ids": [rid], "acceptance_case_ids": [ac_id],
            "oracle_ids": [or_id], "expected_outcome": "receipt + negative test green",
            "rollback": "git tag rollback", "terminal_closure": i == len(REQ_DEFS),
            "wave": 1 if i == 1 else 2,
        })
        acs[ac_id] = {
            "id": ac_id, "phase": "P1", "requirement_ids": [rid],
            "wp_ids": [wp_id], "oracle_ids": [or_id], "status": "NOT_RUN",
            "expected_outcome": "all required positive/negative checks pass",
            "executable_steps": [{
                "step_id": ac_id + "-s1", "entrypoint": "python -B -m pytest",
                "argv": ["python", "-B", "-m", "pytest", "-q",
                         tm["test"]],
                "cwd": tm["cwd"], "actor": "AES-main", "expected_exit_code": 0,
            }],
            "negative_control": {
                "kind": "TEST_OR_FIXTURE", "ref": tm["neg_ref"],
                "expected_rejection": True,
                "expected_error_codes": list(tm["neg_codes"]),
            },
        }
        oracles[or_id] = {
            "id": or_id, "test_node": tm["oracle"],
            "kind": "pytest_and_receipt", "outcome_id": rid,
            "assertion_id": "ASSERT-" + or_id,
        }
    # terminal closure: final WP depends on all previous; make DAG explicit.
    deps = []
    for i, wp in enumerate(wps):
        if i == len(wps) - 1:
            wp["depends_on"] = [w["wp_id"] for w in wps[:-1]]
        elif i > 0:
            wp["depends_on"] = ["WP-PEV3-01"]
        deps.append({"from": wp["wp_id"], "to": wp["wp_id"]} if not wp["depends_on"]
                    else None)
    dag_edges = []
    for wp in wps:
        for d in wp["depends_on"]:
            dag_edges.append({"from": d, "to": wp["wp_id"]})
    files["bindings/requirements.json"] = pretty({
        "schema_version": 1, "kind": "AES_AMBP_R23_REQUIREMENTS",
        "requirements": reqs})
    files["bindings/work-packages.json"] = pretty({
        "schema_version": 1, "kind": "AES_AMBP_R23_WORK_PACKAGES",
        "work_packages": wps, "dag": dag_edges})
    files["bindings/acceptance.json"] = pretty({
        "schema_version": 1, "kind": "AES_AMBP_R23_ACCEPTANCE", "acceptance": acs})
    files["bindings/oracles.json"] = pretty({
        "schema_version": 1, "kind": "AES_AMBP_R23_ORACLES", "oracles": oracles})
    files["bindings/policy-bindings.json"] = pretty(POLICY_BINDINGS)
    files["bindings/negative-fixtures.json"] = pretty(NEGATIVE_FIXTURES)
    files["schemas/evidence.json"] = pretty({
        "schema_version": 1, "kind": "AES_AMBP_R23_EVIDENCE_SCHEMA",
        "required_fields": ["requirement_id", "acceptance_id", "real_entrypoint",
                            "executed_receipt", "observed_outcome", "verifier_verdict",
                            "claim_ceiling"],
        "claim_ceiling": CLAIM_CEILING,
    })
    # denominator sets/hashes
    sets = {
        "requirements": sorted(r["requirement_id"] for r in reqs),
        "work_packages": sorted(w["wp_id"] for w in wps),
        "acceptance": sorted(acs),
        "oracles": sorted(oracles),
        "gates": sorted(g["gate_id"] for g in POLICY_BINDINGS["gate_bindings"]),
        "policy_rules": sorted(g["policy_rule_id"] for g in POLICY_BINDINGS["gate_bindings"]),
        "negative_fixtures": sorted(f["fixture_id"] for f in NEGATIVE_FIXTURES["fixtures"]),
        "bootstrap_mandatory": sorted(i["id"] for i in BOOTSTRAP_MANDATORY["items"]),
        "transition_points": sorted(transition_points.TRANSITION_IDS),
    }
    sets_digest = {k: cdigest(v) for k, v in sets.items()}
    denominator = {
        "schema_version": 1, "kind": "AES_AMBP_R23_DENOMINATOR", "revision": REV,
        "sets": {k: {"count": len(v), "ids": v, "ids_digest": sets_digest[k]} for k, v in sets.items()},
        "constraints": {"full_quantity_required": True, "scope_reduction_allowed": False,
                        "partial_acceptance_allowed": False, "optionalization_allowed": False},
        "change_control": {"require_change_receipt": True, "change_receipts": []},
    }
    denominator["denominator_digest"] = cdigest(denominator)
    files["denominator.json"] = pretty(denominator)
    files["bootstrap/mandatory.json"] = pretty(BOOTSTRAP_MANDATORY)
    files["bootstrap/transitions.json"] = pretty(
        transition_points.default_transition_manifest())
    # generated views (deterministic)
    files["generated/requirements.tsv"] = (
        "requirement_id\ttext\tstatus\tsource_atoms\twp\tac\toracle\tpolicy_bindings\n"
        + "\n".join("\t".join([r["requirement_id"], r["text"], r["status"],
                               ",".join(r["intent_atom_ids"]), ",".join(r["wp_ids"]),
                               ",".join(r["acceptance_case_ids"]), ",".join(r["oracle_ids"]),
                               ",".join(r["policy_binding_ids"])]) for r in reqs) + "\n")
    files["generated/dag.tsv"] = (
        "task_id\tdepends_on\towner_repo\towner\twrite_scope\texpected\tacceptance\trollback\n"
        + "\n".join("\t".join([w["wp_id"], ",".join(w["depends_on"]), w["owner_repo"],
                               w["owner"], ",".join(w["write_scope"]), w["expected_outcome"],
                               ",".join(w["acceptance_case_ids"]), w["rollback"]]) for w in wps) + "\n")
    files["generated/acceptance.tsv"] = (
        "case_id\tphase\trequirement\texpected\tstatus\n"
        + "\n".join("\t".join([a["id"], a["phase"], ",".join(a["requirement_ids"]),
                               a["expected_outcome"], a["status"]]) for a in acs.values()) + "\n")
    files["generated/traceability.tsv"] = (
        "requirement\tintent_atoms\tprojection\twp\tac\toracle\n"
        + "\n".join(f"{rid}\t{','.join(aids)}\tPJ-{rid}\t{wp}\tAC-P1-{i:02d}\tOR-P1-{i:02d}"
                    for i, (rid, wp, aids, _) in enumerate(REQ_DEFS, start=1)) + "\n")
    files["generated/README.md"] = (
        "# AMBP r23 (P1 v3 compiled)\n\n"
        "This package is generated by `aes.r23.ambp_r23` and validated by Gate A.  "
        "It is TEST_ENV_ONLY evidence; it does not overwrite r14–r20 or P0 evidence.\n")
    # manifest
    file_entries = []
    for rel in sorted(files):
        data = files[rel].encode("utf-8")
        file_entries.append({"path": rel, "sha256": _sha_bytes(data), "bytes": len(data),
                             "generated": rel.startswith("generated/")})
    payload_digest = cdigest({e["path"]: e["sha256"] for e in file_entries})
    manifest = {
        "schema_version": 1, "kind": "AES_AMBP_R23_PACKAGE", "revision": REV,
        "status": "P1_COMPILED_PENDING_INDEPENDENT_SPEC_VERIFIER",
        "generated_at": GENERATED_AT,
        "standard": {"ref": "AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md",
                     "sha256": _sha_file(root / "AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md")},
        "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False,
        "formal_qualification": False, "production_release": False,
        "authority": {
            "owner_authorization_ref": "AMBP/governance/OWNER-AUTHORIZATION-2026-12-28-P1-CONSTRUCTION.md",
            "authorized": True, "p0_closure_ref": "evidence/r23/AMBP/r23/evidence/CLOSEOUT/CLOSEOUT-REPORT.md",
            "p0_subject_digest": "e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4",
        },
        "parent": {"revision": "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion",
                   "sources_ref": "AMBP/r20/sources.json"},
        "generator": {"tool": "aes.r23.ambp_r23", "version": "1.0.0",
                      "sha256": _sha_file(root / "src/aes/r23/ambp_r23.py"), "deterministic": True},
        "files": file_entries, "payload_subject_digest": payload_digest,
        "review": {"required": True, "independent": True, "fresh_read_only": True,
                   "status": "PENDING", "required_roles": ["INDEPENDENT_SPEC_VERIFIER"],
                   "receipt_path": "review/independent-spec-verifier.json"},
        "bootstrap_mandatory_ref": "bootstrap/mandatory.json",
        "transitions_ref": "bootstrap/transitions.json",
    }
    manifest["manifest_digest"] = cdigest(manifest)
    files["manifest.json"] = pretty(manifest)
    return files


def _sha_file(path: Path) -> str:
    try:
        return _sha_bytes(path.read_bytes())
    except OSError:
        return "MISSING"


def write_package(root: str | Path) -> dict[str, Any]:
    rootp = Path(root)
    pkg = rootp / PACKAGE_REL
    files = _build_package(rootp)
    for rel, text in files.items():
        p = pkg / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        # Write exact UTF-8 bytes: no Windows CRLF translation, so manifest
        # hashes computed over canonical text remain byte-exact.
        p.write_bytes(text.encode("utf-8"))
    return json.loads(files["manifest.json"])


def _repo_root_from_module() -> Path:
    return Path(__file__).resolve().parents[3]


def _validate_intent(ledger: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    anchors = {a["anchor_id"]: a for a in ledger.get("owner_intent_anchors", [])}
    atoms = {a["atom_id"]: a for a in ledger.get("atoms", [])}
    for aid, a in atoms.items():
        anchor = anchors.get(a.get("anchor_id"))
        if not anchor:
            errors.append("INTENT_ANCHOR_MISSING:" + aid)
        elif a.get("quote") not in anchor.get("verbatim_text", ""):
            errors.append("INTENT_QUOTE_NOT_VERBATIM:" + aid)
        if a.get("authority") == "OWNER_EXPLICIT" and not (anchor or {}).get(
                "verified_owner_explicit", False):
            errors.append("INTENT_OWNER_EXPLICIT_UNVERIFIED:" + aid)
    active_atoms = {aid for aid, a in atoms.items() if a.get("status", "ACTIVE") == "ACTIVE"}
    covered: set[str] = set()
    for pj in ledger.get("projections", []):
        src = list(pj.get("source_atom_ids") or [])
        covered.update(src)
        if pj.get("disposition") == "PRESERVED":
            exact = "".join(atoms[x]["quote"] for x in src if x in atoms)
            if pj.get("text") != exact:
                errors.append("INTENT_PRESERVED_NOT_VERBATIM:" + str(pj.get("projection_id")))
    for aid in sorted(active_atoms - covered):
        errors.append("INTENT_ACTIVE_ATOM_UNMAPPED:" + aid)
    return errors


def _to_gate_a_doc(pkg: dict[str, Any]) -> dict[str, Any]:
    ledger = pkg["intent_ledger"]
    req_doc = pkg["requirements"]
    reqs = []
    for r in req_doc["requirements"]:
        proj = next((p for p in ledger["projections"] if p["downstream_id"] == r["requirement_id"]), None)
        reqs.append({
            "req_id": r["requirement_id"], "active": True,
            "source_atoms": r["intent_atom_ids"],
            "projection": {"status": (proj or {}).get("disposition", "MISSING"),
                           "text": (proj or {}).get("text", "")},
            "wp_id": r["wp_ids"][0], "write_scope": r["write_scope"],
            "owner": r["owner"], "oracle": r["oracle_ids"][0],
            "ac_ids": r["acceptance_case_ids"], "evidence_schema": r["evidence_schema_ref"],
            "rollback": r["rollback"], "budget": r["budget"],
        })
    wps = {w["wp_id"]: w for w in pkg["work_packages"]["work_packages"]}
    gates = []
    for g in pkg["policy_bindings"]["gate_bindings"]:
        gates.append({
            "stage": {"GATE-R": "R", "GATE-A": "A", "GATE-I": "I", "GATE-V": "V"}.get(
                g["gate_id"], g["gate_id"]),
            "policy_class": g["policy_class_id"], "rule_id": g["policy_rule_id"],
            "default_verdict": g["default_verdict"], "obligations": g["obligations"],
            "negative_fixture": g["negative_fixture_ids"][0],
        })
    # only the four core gates needed for the four_gates Gate A check are required;
    # add stage aliases so R/A/I/V are all present.
    # (extra gates are allowed; shared-class check remains unique.)
    return {
        "intent_atoms": [{"atom_id": a["atom_id"], "text": a["quote"], "active": True}
                         for a in ledger["atoms"]],
        "requirements": reqs,
        "work_packages": wps,
        "acceptance": pkg["acceptance"]["acceptance"],
        "oracles": pkg["oracles"]["oracles"],
        "dag": pkg["work_packages"]["dag"],
        "hard_gates": gates,
        "denominator": _gate_a_denominator(pkg),
        "verifier": {
            "principal": "structural-recompute-only", "is_author": False,
            "fresh_read_only": False, "denominator_recomputed": True,
            "intent_projection_recomputed": True, "ac_executability_recomputed": True,
        },
    }


def _gate_a_denominator(pkg: dict[str, Any]) -> dict[str, Any]:
    reqs = [r["requirement_id"] for r in pkg["requirements"]["requirements"]]
    wps = [w["wp_id"] for w in pkg["work_packages"]["work_packages"]]
    acs = sorted(pkg["acceptance"]["acceptance"])
    oracles = sorted(pkg["oracles"]["oracles"])
    fs = {"requirements": sorted(reqs), "work_packages": sorted(wps),
          "acceptance": acs, "oracles": oracles}
    return {
        "frozen": True, "requirements": fs["requirements"],
        "work_packages": fs["work_packages"], "acceptance": fs["acceptance"],
        "oracles": fs["oracles"], "hash": cdigest(fs),
        "full_quantity_required": True, "scope_reduction_allowed": False,
        "partial_acceptance_allowed": False, "changed_without_receipt": False,
    }


def load_package(root: str | Path) -> dict[str, Any]:
    pkg_dir = Path(root) / PACKAGE_REL
    out: dict[str, Any] = {}
    for key, rel in (
        ("manifest", "manifest.json"), ("intent_ledger", "intent/INTENT-LEDGER.json"),
        ("denominator", "denominator.json"), ("requirements", "bindings/requirements.json"),
        ("work_packages", "bindings/work-packages.json"),
        ("acceptance", "bindings/acceptance.json"), ("oracles", "bindings/oracles.json"),
        ("policy_bindings", "bindings/policy-bindings.json"),
        ("negative_fixtures", "bindings/negative-fixtures.json"),
        ("bootstrap_mandatory", "bootstrap/mandatory.json"),
        ("transitions", "bootstrap/transitions.json"),
    ):
        out[key] = json.loads((pkg_dir / rel).read_text(encoding="utf-8"))
    return out


def validate_package(root: str | Path, *, verifier_receipt: dict[str, Any] | None = None,
                     now: str | None = None) -> dict[str, Any]:
    """Structural Gate A validation; honest PENDING until independent verifier."""
    rootp = Path(root)
    pkg_dir = rootp / PACKAGE_REL
    structural_errors: list[str] = []
    if not (pkg_dir / "manifest.json").is_file():
        return {"ok": False, "structural_ok": False, "gate_a_pass": False,
                "status": "MISSING", "errors": ["AMBP_R23_PACKAGE_MISSING"]}
    for p in pkg_dir.rglob("*"):
        if p.is_symlink():
            structural_errors.append("AMBP_R23_SYMLINK_FORBIDDEN:" + str(p))
    try:
        pkg = load_package(rootp)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "structural_ok": False, "gate_a_pass": False,
                "status": "UNREADABLE", "errors": [f"AMBP_R23_UNREADABLE:{type(exc).__name__}"]}
    manifest = pkg["manifest"]
    body = {k: v for k, v in manifest.items() if k != "manifest_digest"}
    if manifest.get("manifest_digest") != cdigest(body):
        structural_errors.append("AMBP_R23_MANIFEST_DIGEST_MISMATCH")
    listed = {e["path"]: e for e in manifest.get("files", [])}
    for rel, e in listed.items():
        p = pkg_dir / rel
        if not p.is_file():
            structural_errors.append("AMBP_R23_FILE_MISSING:" + rel)
        elif _sha_bytes(p.read_bytes()) != e.get("sha256"):
            structural_errors.append("AMBP_R23_FILE_HASH_MISMATCH:" + rel)
    # Undeclared payload files (evidence/ and review/ are external attestations).
    for p in pkg_dir.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(pkg_dir).as_posix()
        if rel == "manifest.json" or rel.startswith(("evidence/", "review/")):
            continue
        if rel not in listed:
            structural_errors.append("AMBP_R23_UNDECLARED_FILE:" + rel)
    recomputed_payload = cdigest({e["path"]: e["sha256"] for e in manifest.get("files", [])})
    if recomputed_payload != manifest.get("payload_subject_digest"):
        structural_errors.append("AMBP_R23_PAYLOAD_DIGEST_MISMATCH")
    # intent
    structural_errors.extend(_validate_intent(pkg["intent_ledger"]))
    # denominator matches rows
    denom = pkg["denominator"]
    sets_expected = {
        "requirements": sorted(r["requirement_id"] for r in pkg["requirements"]["requirements"]),
        "work_packages": sorted(w["wp_id"] for w in pkg["work_packages"]["work_packages"]),
        "acceptance": sorted(pkg["acceptance"]["acceptance"]),
        "oracles": sorted(pkg["oracles"]["oracles"]),
        "gates": sorted(g["gate_id"] for g in pkg["policy_bindings"]["gate_bindings"]),
        "policy_rules": sorted(g["policy_rule_id"] for g in pkg["policy_bindings"]["gate_bindings"]),
        "negative_fixtures": sorted(f["fixture_id"] for f in pkg["negative_fixtures"]["fixtures"]),
        "bootstrap_mandatory": sorted(i["id"] for i in pkg["bootstrap_mandatory"]["items"]),
        "transition_points": sorted(transition_points.TRANSITION_IDS),
    }
    for k, ids in sets_expected.items():
        s = (denom.get("sets") or {}).get(k) or {}
        if s.get("ids") != ids or s.get("count") != len(ids) or s.get("ids_digest") != cdigest(ids):
            structural_errors.append("AMBP_R23_DENOMINATOR_SET_MISMATCH:" + k)
    dc = dict(denom)
    dd = dc.pop("denominator_digest", None)
    if dd != cdigest(dc):
        structural_errors.append("AMBP_R23_DENOMINATOR_DIGEST_MISMATCH")
    cons = denom.get("constraints") or {}
    if cons.get("full_quantity_required") is not True or cons.get("scope_reduction_allowed") is not False \
            or cons.get("partial_acceptance_allowed") is not False:
        structural_errors.append("AMBP_R23_DENOMINATOR_CONSTRAINT_INVALID")
    # Gate A core checks via four_gates (structural verifier placeholder is not
    # acceptance; real independent verifier receipt is checked below).
    ga_doc = _to_gate_a_doc(pkg)
    # Structural recomputation only; never fabricate a fresh-read-only
    # independent verifier to make Gate A look accepted.  Gate A pass requires
    # a separately signed independent-verifier receipt checked below.
    ga_res = four_gates.gate_a_ambp(
        ga_doc, authors=["AES-main", "main"],
        require_independent_verifier=False)
    structural_errors.extend("GATE_A:" + e for e in ga_res.get("errors", []))
    # Every per-REQ reference must resolve to a real executable test/file.
    workspace = rootp.parent
    for r in pkg["requirements"]["requirements"]:
        if not (rootp / str(r.get("evidence_schema_ref", ""))).is_file():
            structural_errors.append("AMBP_R23_EVIDENCE_SCHEMA_REF_NOT_FOUND:" + r["requirement_id"])
    for aid, ac in pkg["acceptance"]["acceptance"].items():
        for step in ac.get("executable_steps") or []:
            base = workspace / str(step.get("cwd") or "AES")
            arg_tests = [a for a in step.get("argv", []) if isinstance(a, str) and a.endswith(".py")]
            if not arg_tests or not all((base / a).is_file() for a in arg_tests):
                structural_errors.append("AMBP_R23_AC_TEST_TARGET_NOT_FOUND:" + str(aid))
        neg_ref = str((ac.get("negative_control") or {}).get("ref") or "")
        neg_path = neg_ref.split("::", 1)[0]
        neg_base = workspace / str((ac.get("executable_steps") or [{}])[0].get("cwd") or "AES")
        if not neg_path or not (neg_base / neg_path).is_file():
            structural_errors.append("AMBP_R23_NEGATIVE_CONTROL_REF_NOT_FOUND:" + str(aid))
        if not (ac.get("negative_control") or {}).get("expected_error_codes"):
            structural_errors.append("AMBP_R23_NEGATIVE_CONTROL_CODES_MISSING:" + str(aid))
    for oid, orc in pkg["oracles"]["oracles"].items():
        tn = str(orc.get("test_node") or "")
        path = tn.split("::", 1)[0]
        base = workspace / ("AES-CKRS/plugin-dist/ckrs" if "aikd" in path else "AES")
        if not path or not (base / path).is_file():
            structural_errors.append("AMBP_R23_ORACLE_TEST_NODE_UNRESOLVED:" + str(oid))
    # policy bindings unique/no generic auto
    seen_pc, seen_rid = set(), set()
    for g in pkg["policy_bindings"]["gate_bindings"]:
        if g["policy_class_id"] in seen_pc:
            structural_errors.append("AMBP_R23_POLICY_CLASS_SHARED:" + g["gate_id"])
        if g["policy_rule_id"] in seen_rid:
            structural_errors.append("AMBP_R23_POLICY_RULE_SHARED:" + g["gate_id"])
        seen_pc.add(g["policy_class_id"]); seen_rid.add(g["policy_rule_id"])
        if g.get("default_verdict") == "AUTO":
            structural_errors.append("AMBP_R23_GENERIC_AUTO_FORBIDDEN:" + g["gate_id"])
        if not g.get("negative_fixture_ids"):
            structural_errors.append("AMBP_R23_GATE_NEGATIVE_FIXTURE_MISSING:" + g["gate_id"])
    # every gate has at least one negative fixture; fixture targets resolve
    fix_gates = {f["gate_id"] for f in pkg["negative_fixtures"]["fixtures"]}
    for g in pkg["policy_bindings"]["gate_bindings"]:
        if g["gate_id"] not in fix_gates:
            structural_errors.append("AMBP_R23_NEGATIVE_FIXTURE_MISSING:" + g["gate_id"])
    # bootstrap mandatory required/no downgrade and refs exist
    required_bm = {"bootstrap-reviewers", "two reviewer accounts", "trust-store",
                   "guardian retirement", "schema 2", "single UAC",
                   "doctor", "removal", "residual expiry", "four transition",
                   "v3 standard",
                   "two reviewer accounts AESReviewerR1"}
    joined = " | ".join((i.get("item") or "").lower() + " " + (i.get("status") or "").lower()
                        for i in pkg["bootstrap_mandatory"]["items"])
    for token in ("bootstrap-reviewers", "aesreviewerr1", "trust-store",
                  "guardian retirement", "schema 2", "single uac", "doctor",
                  "removal", "residual expiry", "four transition", "v3"):
        if token not in joined:
            structural_errors.append("AMBP_R23_BOOTSTRAP_MANDATORY_ITEM_MISSING:" + token)
    for i in pkg["bootstrap_mandatory"]["items"]:
        if i.get("required") is not True or i.get("downgrade_allowed") is not False:
            structural_errors.append("AMBP_R23_BOOTSTRAP_ITEM_OPTIONALIZED:" + i["id"])
        ref = i.get("ref")
        if ref and not (rootp / ref).exists():
            structural_errors.append("AMBP_R23_BOOTSTRAP_REF_MISSING:" + i["id"] + ":" + ref)
    # transitions valid
    tr = transition_points.verify_transition_manifest(pkg["transitions"])
    structural_errors.extend("TRANSITIONS:" + e for e in tr.get("errors", []))
    # external independent spec verifier receipt (must not be generated here)
    if verifier_receipt is None:
        rp = pkg_dir / manifest.get("review", {}).get(
            "receipt_path", "review/independent-spec-verifier.json")
        if rp.is_file():
            try:
                verifier_receipt = json.loads(rp.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                verifier_receipt = None
    # Verifier public key is pinned ONLY in the external workspace
    # trust-anchors store (outside the repo); a caller-supplied key is not an
    # argument of this validator at all.
    try:
        verifier_public_key_pem = trust_anchors.load_pinned_text(
            "ambp-r23-verifier.pub")
    except Exception:  # noqa: BLE001
        verifier_public_key_pem = None
    verifier_errors: list[str] = []
    if verifier_receipt is not None:
        vr = verifier_receipt
        if vr.get("kind") != "AES_AMBP_R23_SPEC_VERIFIER_RECEIPT":
            verifier_errors.append("SPEC_VERIFIER_KIND_INVALID")
        if vr.get("verdict") != "ACCEPT":
            verifier_errors.append("SPEC_VERIFIER_NOT_ACCEPT")
        std = manifest.get("standard") or {}
        if vr.get("label") != "未簽章外審/異 harness 複核":
            verifier_errors.append("SPEC_VERIFIER_LABEL_INVALID")
        if not vr.get("standard_sha256") or vr.get("standard_sha256") != std.get("sha256"):
            verifier_errors.append("SPEC_VERIFIER_STANDARD_BINDING_MISMATCH")
        subj = vr.get("subject") or {}
        for k, want in (("payload_subject_digest", manifest["payload_subject_digest"]),
                        ("manifest_digest", manifest["manifest_digest"]),
                        ("denominator_digest", denom["denominator_digest"])):
            if subj.get(k) != want:
                verifier_errors.append("SPEC_VERIFIER_SUBJECT_MISMATCH:" + k)
        vlist = vr.get("verifiers") or []
        if not vlist:
            verifier_errors.append("SPEC_VERIFIER_MISSING")
        authors = {"AES-main", "main", "aes-main"}
        try:
            vid = trust_anchors.load_pinned_json("ambp-r23-verifier-identity.json")
        except Exception:  # noqa: BLE001
            vid = None
            verifier_errors.append("SPEC_VERIFIER_IDENTITY_ANCHOR_MISSING")
        for v in vlist:
            if v.get("principal") in authors:
                verifier_errors.append("SPEC_VERIFIER_IS_AUTHOR")
            if v.get("read_only") is not True or v.get("fresh_for_subject") is not True:
                verifier_errors.append("SPEC_VERIFIER_NOT_FRESH_READ_ONLY")
            if vid is not None:
                if (v.get("principal") != vid.get("principal")
                        or v.get("key_id") != vid.get("key_id")
                        or vid.get("kind") != "AES_PEV3_AMBP_VERIFIER_IDENTITY"):
                    verifier_errors.append("SPEC_VERIFIER_IDENTITY_NOT_PINNED")
                # R11-M2: the role in the external identity anchor must be the
                # expected independent spec verifier role, and the receipt
                # verifier row must carry that same role.
                if (vid.get("role") != "INDEPENDENT_SPEC_VERIFIER"
                        or v.get("role") != vid.get("role")):
                    verifier_errors.append("SPEC_VERIFIER_IDENTITY_ROLE_MISMATCH")
        checks = vr.get("checks") or []
        required_checks = {"INTENT_VERBATIM", "DENOMINATOR_FROZEN", "PLACEMENT_COMPLETE",
                           "AC_EXECUTABLE", "POLICY_RULES_DEDICATED",
                           "NEGATIVE_FIXTURES_KILLED", "BOOTSTRAP_MANDATORY_OK",
                           "TRANSITIONS_SAFE"}
        got_checks = {c.get("check_id"): c for c in checks if isinstance(c, dict)}
        for cid in sorted(required_checks):
            if cid not in got_checks or got_checks[cid].get("ok") is not True:
                verifier_errors.append("SPEC_VERIFIER_CHECK_MISSING_OR_FAILED:" + cid)
        vb = {k: v for k, v in vr.items() if k != "receipt_digest"}
        if vr.get("receipt_digest") != cdigest(vb):
            verifier_errors.append("SPEC_VERIFIER_DIGEST_MISMATCH")
        if not verifier_public_key_pem:
            verifier_errors.append("SPEC_VERIFIER_NO_PINNED_TRUST_KEY_FAIL_CLOSED")
        elif not verify_object_signature(
                {k: v for k, v in vr.items() if k != "receipt_digest"},
                public_key_pem=verifier_public_key_pem):
            verifier_errors.append("SPEC_VERIFIER_SIGNATURE_INVALID")
    else:
        verifier_errors.append("REVIEW_INDEPENDENT_RECEIPT_MISSING")
    structural_ok = not structural_errors
    gate_a_pass = bool(structural_ok and not verifier_errors)
    out = {
        "schema_version": 1, "kind": "AES_AMBP_R23_GATE_A_VALIDATION",
        "ok": gate_a_pass, "structural_ok": structural_ok,
        "gate_a_pass": gate_a_pass,
        "status": ("GATE_A_PASS_TEST_ENV_ONLY" if gate_a_pass else
                   ("PENDING_INDEPENDENT_SPEC_VERIFIER" if structural_ok else "STRUCTURAL_FAIL")),
        "errors": sorted(set(structural_errors + verifier_errors)),
        "structural_errors": sorted(set(structural_errors)),
        "verifier_errors": sorted(set(verifier_errors)),
        "payload_subject_digest": manifest.get("payload_subject_digest"),
        "manifest_digest": manifest.get("manifest_digest"),
        "denominator_digest": denom.get("denominator_digest"),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = cdigest(out)
    return out


__all__ = [
    "ATOMS", "BOOTSTRAP_MANDATORY", "NEGATIVE_FIXTURES", "PACKAGE_REL",
    "POLICY_BINDINGS", "REQ_DEFS", "load_package", "validate_package",
    "write_package",
]
