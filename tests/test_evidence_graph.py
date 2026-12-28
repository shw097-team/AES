from pathlib import Path

from aes.r21 import convergence as C
from aes.r21 import evidence_graph as G
from aes.r21 import gate_router as GR
from aes.r21 import manifest_v2 as M


def _aes_root() -> Path:
    return C.workspace_root() / "AES"


def _r20_graph() -> dict:
    aes = _aes_root()
    return G.build_graph_from_artifacts(aes, artifacts_root=aes / "AMBP" / "r20")


def _r21_graph() -> dict:
    aes = _aes_root()
    art = C.r21_artifacts_root()
    return G.build_graph_from_artifacts(aes, artifacts_root=art)


def _spec(**over):
    def h(ch):
        return ch * 64
    spec = {
        "schema": "aes.check_spec.v1",
        "check_id": "oracle:AC-AES-392",
        "check_version": "1",
        "command": ["python", "-B", "-m", "pytest"],
        "input_raw_digests": {"AES/src/aes/full_scope.py": h("a")},
        "input_semantic_digests": {"AES/src/aes/full_scope.py": h("b")},
        "oracle_digest": h("1"), "test_digest": h("2"),
        "assertion_digest": h("3"), "fixture_digest": h("4"),
        "helper_digest": h("5"), "scope_digest": h("6"),
        "policy_digest": h("7"), "toolchain_digest": h("8"),
        "runner_digest": h("9"), "platform": "windows-x64",
        "python_digest": h("c"), "dependency_digest": h("d"),
        "env_flags": ["PYTHONDONTWRITEBYTECODE=1"],
    }
    spec.update(over)
    return spec


def test_wp_wp_01a(tmp_path):
    graph = _r20_graph()
    assert graph["schema"] == G.GRAPH_SCHEMA
    cases = [n for n in graph["nodes"] if n["kind"] == "CASE"]
    case_ids = {n["case_id"] for n in cases}
    r20_oracle = C.read_json(_aes_root() / "AMBP/r20/full_scope/oracle-lock.json")
    oracle_ids = {c["id"] for c in r20_oracle["cases"]}
    assert len(oracle_ids) == 87
    assert oracle_ids.issubset(case_ids)
    assert len(cases) == 315
    for node in cases:
        assert node["owner_files"] or node["status"] == "UNKNOWN"
        if node["status"] == "UNKNOWN":
            assert node["unknown_reason"]
        else:
            for rel in node["owner_files"]:
                target = (_aes_root() / rel).resolve()
                assert target.is_file(), rel
    # deterministic graph generation
    assert G.build_evidence_graph(
        _aes_root(),
        oracle_lock=C.read_json(_aes_root() / "AMBP/r20/full_scope/oracle-lock.json"),
        case_rows=G._load_tsv(_aes_root() / "AMBP/r20/acceptance/cases.tsv"),
        traceability_rows=G._load_tsv(_aes_root() / "AMBP/r20/TRACEABILITY.tsv"),
    )["graph_digest"] == graph["graph_digest"]
    # affected routing + explain with selected/excluded IDs and reasons
    target_node = next(n for n in cases if n["status"] == "MAPPED")
    changed = target_node["direct_owner_files"][0]
    decision = G.route_affected_cases(graph, [changed])
    assert decision["tier"] in ("AFFECTED", "FULL")
    if decision["tier"] == "AFFECTED":
        assert target_node["case_id"] in decision["selected_cases"]
        assert decision["excluded_cases"]
        assert all(item["reason"] for item in decision["excluded_cases"])
    text = G.explain_route(decision)
    assert "tier=" in text and "selected_cases:" in text and "excluded_cases:" in text
    for cid in decision["selected_cases"]:
        assert cid in text
    for item in decision["excluded_cases"][:3]:
        assert item["id"] in text and item["reason"] in text
    # removing any case escalates FULL
    removed = G.route_affected_cases(graph, [changed], removed_cases=[sorted(case_ids)[0]])
    assert removed["tier"] == "FULL"
    assert any(r.startswith("CASE_REMOVED:") for r in removed["forced_full_reasons"])
    via_current = G.route_affected_cases(
        graph, [changed], current_case_ids=sorted(case_ids)[1:])
    assert via_current["tier"] == "FULL"
    assert any(r.startswith("CASE_REMOVED:") for r in via_current["forced_full_reasons"])
    # changing oracle escalates FULL
    oracle_changed = G.route_affected_cases(graph, [changed], oracle_changed=True)
    assert oracle_changed["tier"] == "FULL"
    assert "ORACLE_CHANGED" in oracle_changed["forced_full_reasons"]
    # adding unmapped source escalates FULL
    unmapped = G.route_affected_cases(graph, ["src/aes/new_unmapped_module.py"])
    assert unmapped["tier"] == "FULL"
    assert any("UNMAPPED_SOURCE" in r for r in unmapped["forced_full_reasons"])
    # unknown node escalates FULL and never skips
    bad_graph = G.build_evidence_graph(
        _aes_root(),
        oracle_lock={"cases": [{"id": "AC-X", "test_node": "tests/does_not_exist.py::test_x"}]},
        case_rows=[{"case_id": "AC-X", "verification": "tests/does_not_exist.py::test_x"}],
        traceability_rows=[],
    )
    assert bad_graph["unknown_nodes"]
    route_bad = G.route_affected_cases(bad_graph, ["tests/does_not_exist.py"])
    assert route_bad["tier"] == "FULL"
    assert "UNKNOWN_GRAPH_NODES" in route_bad["forced_full_reasons"]
    # raw byte digest vs normalized semantic digest are distinct
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    raw_file = repo / "tests" / "test_crlf.py"
    raw_file.write_bytes(b"def test_crlf():\r\n    assert True\r\n")
    g2 = G.build_evidence_graph(
        repo,
        oracle_lock={"cases": [{"id": "AC-CRLF", "test_node": "tests/test_crlf.py::test_crlf"}]},
        case_rows=[{"case_id": "AC-CRLF", "verification": "tests/test_crlf.py::test_crlf"}],
        traceability_rows=[],
    )
    node = next(n for n in g2["nodes"] if n["kind"] == "CASE")
    assert node["raw_digest"] and node["semantic_digest"]
    assert node["raw_digest"] != node["semantic_digest"]
    # acceptance 392 explicit: all 87 r20 cases have owner file set or explicit UNKNOWN
    oracle_nodes = [n for n in cases if n["case_id"] in oracle_ids]
    assert len(oracle_nodes) == 87
    assert all(n["owner_files"] or n["status"] == "UNKNOWN" for n in oracle_nodes)
    assert sum(1 for n in oracle_nodes if n["status"] == "MAPPED") == 87


def test_ac_aes_334(tmp_path):
    # r21 cases.tsv contains the 315 existing + 126 new ACs.
    graph = _r21_graph()
    art = C.r21_artifacts_root()
    import csv
    with (art / "acceptance" / "cases.tsv").open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert len(rows) == 441
    by_case = {n["case_id"]: n for n in graph["nodes"] if n["kind"] == "CASE"}
    for row in rows:
        cid = row["case_id"]
        node = by_case.get(cid)
        assert node is not None, cid
        assert node["owner_files"] or node["status"] == "UNKNOWN", cid
        if node["status"] == "UNKNOWN":
            assert node["unknown_reason"]
            assert node["owner_files"] == []
        else:
            for rel in node["owner_files"]:
                assert (_aes_root() / rel).resolve().is_file(), (cid, rel)
    # unknown nodes escalate FULL, never skipped
    assert G.route_affected_cases(graph, ["src/unmapped_new.py"])["tier"] == "FULL"
    injected = dict(graph)
    injected["unknown_nodes"] = list(graph.get("unknown_nodes") or []) + ["case:AC-UNKNOWN"]
    assert G.route_affected_cases(injected, sorted(
        next(n for n in graph["nodes"] if n["kind"] == "CASE" and n["owner_files"])["owner_files"]
    ))["tier"] == "FULL"
    # r21 oracle 126 new ACs all map or explicit UNKNOWN
    oracle = C.read_json(art / "full_scope" / "oracle-lock.json")
    assert len(oracle["cases"]) == 126
    for c in oracle["cases"]:
        node = by_case[c["id"]]
        assert node["owner_files"] or node["status"] == "UNKNOWN"


def test_ac_aes_335(tmp_path):
    base = _spec()
    key = C.cache_key(base)
    for field, value in [
        ("policy_digest", "0" * 64), ("oracle_digest", "0" * 64),
        ("fixture_digest", "0" * 64), ("helper_digest", "0" * 64),
        ("scope_digest", "0" * 64), ("toolchain_digest", "0" * 64),
        ("runner_digest", "0" * 64), ("platform", "linux-x64"),
        ("python_digest", "0" * 64), ("dependency_digest", "0" * 64),
        ("env_flags", ["X=1"]),
    ]:
        assert C.cache_key(_spec(**{field: value})) != key, field
    # LF/CRLF-only raw variant shares the normalized authoritative cache key
    crlf = _spec(input_raw_digests={"AES/src/aes/full_scope.py": "f" * 64})
    assert C.cache_key(crlf) == key
    assert C.semantic_index_key(crlf) == C.semantic_index_key(base)
    cache = C.ReceiptCache(tmp_path / "cache")
    cache.put(base, C.seal_receipt({"kind": "AES_CHECK_RECEIPT", "verdict": "PASS"}))
    assert cache.get(crlf)["hit"] is True
    sem = cache.lookup_semantic(crlf)
    assert sem["semantic_match"] is True
    assert sem["authoritative"] is False and sem["usable_for_cache"] is False
    # file-level raw vs semantic digest distinct for CRLF variant
    f = tmp_path / "crlf.txt"
    f.write_bytes(b"\xef\xbb\xbfa\r\nb\r\n")
    d = C.raw_semantic_digests(f)
    assert d["raw_sha256"] != d["semantic_sha256"]
    assert d["semantic_sha256"] == C.sha256_bytes(b"a\nb\n")


def test_ac_aes_336(tmp_path):
    # incremental manifest == full rebuild; full verify scans 100% leaves
    root = tmp_path / "tree"
    (root / "d").mkdir(parents=True)
    (root / "a.txt").write_text("a\n", encoding="utf-8")
    (root / "d" / "b.txt").write_text("b\n", encoding="utf-8")
    base = M.build_manifest_v2(root)
    (root / "d" / "b.txt").write_text("b changed\n", encoding="utf-8")
    delta, stats = M.update_manifest_v2(base, root, changed_paths=["d/b.txt"])
    fresh = M.build_manifest_v2(root)
    assert delta["root_digest"] == fresh["root_digest"]
    v = M.full_release_verify(fresh, root)
    assert v["ok"] is True and v["release_authority"] is True
    assert v["leaves_scanned"] == len(fresh["leaves"])
    # shadow gate always runs FULL; cache hit cannot suppress full or fresh FSAR
    decision = GR.route_change({
        "changed_files": ["README.md"],
        "graph": {"graph_digest": "g" * 64, "nodes": []},
        "mode": "shadow",
        "cache_hit": True,
    })
    assert decision["tier"] == "FULL"
    assert decision["shadow_mode"] is True and decision["shadow_full_executed"] is True
    assert decision["fresh_fsar_required"] is True
    assert decision["cache_hit_ignored_for_shadow"] is True
    cache = C.ReceiptCache(tmp_path / "cache")
    spec = _spec()
    calls = []
    for _ in range(2):
        out = cache.get_or_run(
            spec, lambda: (calls.append(1) or C.seal_receipt(
                {"kind": "AES_FSAR_REVIEW", "verdict": "ACCEPT", "blocking": 0})),
            is_fsar=True)
        assert out["cache_hit"] is False
    assert len(calls) == 2
    # G1 outcome metrics: >=50% wall/zero-change reduction; FSAR capture no decrease
    base_rec = {"re_seal_wall_seconds": 1000.0, "zero_change_reseal_count": 10,
                "fsar_blocking_capture_rate": 0.80}
    post_rec = {"re_seal_wall_seconds": 400.0, "zero_change_reseal_count": 4,
                "fsar_blocking_capture_rate": 0.85}
    ev = C.evaluate_g1_outcome_metrics(base_rec, post_rec)
    assert ev["ok"] is True
    assert ev["metrics"]["M-RESEAL-WALL-DELTA-PCT"]["value"] == 60.0
    assert ev["metrics"]["M-RESEAL-WALL-DELTA-PCT"]["status"] == "PASS"
    assert ev["metrics"]["M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT"]["value"] == 60.0
    assert ev["metrics"]["M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"]["status"] == "PASS"
    # unmeasured => null + FAIL_HOLD
    missing = C.evaluate_g1_outcome_metrics({"re_seal_wall_seconds": None}, post_rec)
    assert missing["ok"] is False
    assert missing["metrics"]["M-RESEAL-WALL-DELTA-PCT"]["value"] is None
    assert missing["metrics"]["M-RESEAL-WALL-DELTA-PCT"]["status"] == "NOT_MEASURED_FAIL_HOLD"
    assert missing["status"] == "FAIL_HOLD"
    # failing threshold => FAIL_HOLD
    failing = C.evaluate_g1_outcome_metrics(base_rec, {
        "re_seal_wall_seconds": 800.0, "zero_change_reseal_count": 9,
        "fsar_blocking_capture_rate": 0.79})
    assert failing["ok"] is False and failing["status"] == "FAIL_HOLD"
    assert all(m["status"] == "FAIL_HOLD" for m in failing["metrics"].values())
