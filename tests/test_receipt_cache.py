import copy
import json

import pytest

from aes.r21 import convergence as C


def _h(ch: str) -> str:
    return ch * 64


def _spec(**over):
    spec = {
        "schema": "aes.check_spec.v1",
        "check_id": "oracle:AC-AES-388",
        "check_version": "1",
        "command": ["python", "-B", "-m", "pytest", "tests/test_current_truth.py"],
        "input_raw_digests": {"AES/src/aes/full_scope.py": _h("a")},
        "input_semantic_digests": {"AES/src/aes/full_scope.py": _h("b")},
        "oracle_digest": _h("1"),
        "test_digest": _h("2"),
        "assertion_digest": _h("3"),
        "fixture_digest": _h("4"),
        "helper_digest": _h("5"),
        "scope_digest": _h("6"),
        "policy_digest": _h("7"),
        "toolchain_digest": _h("8"),
        "runner_digest": _h("9"),
        "platform": "windows-x64",
        "python_digest": _h("c"),
        "dependency_digest": _h("d"),
        "env_flags": ["PYTHONDONTWRITEBYTECODE=1", "PYTHONUTF8=1"],
    }
    spec.update(over)
    return spec


def _receipt():
    return C.seal_receipt({
        "kind": "AES_CHECK_RECEIPT",
        "check_id": "oracle:AC-AES-388",
        "verdict": "PASS",
        "exit_code": 0,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })


def test_wp_wp_01b(tmp_path):
    base = _spec()
    base_key = C.cache_key(base)
    # volatile fields excluded from key
    vol = _spec(timestamp="2026-12-27T00:00:00Z", duration_ms=12,
                temp_path="C:/Temp/x", run_id="r1")
    assert C.cache_key(vol) == base_key
    # every closure/content/tool/policy field tamper invalidates the key
    mutations = {
        "content": _spec(
            input_raw_digests={"AES/src/aes/full_scope.py": _h("e")},
            input_semantic_digests={"AES/src/aes/full_scope.py": _h("e")},
        ),
        "oracle": _spec(oracle_digest=_h("e")),
        "test": _spec(test_digest=_h("e")),
        "assertion": _spec(assertion_digest=_h("e")),
        "fixture": _spec(fixture_digest=_h("e")),
        "helper": _spec(helper_digest=_h("e")),
        "scope": _spec(scope_digest=_h("e")),
        "toolchain": _spec(toolchain_digest=_h("e")),
        "runner": _spec(runner_digest=_h("e")),
        "platform": _spec(platform="linux-x64"),
        "python": _spec(python_digest=_h("e")),
        "dependency": _spec(dependency_digest=_h("e")),
        "env": _spec(env_flags=["PYTHONDONTWRITEBYTECODE=1"]),
        "policy": _spec(policy_digest=_h("e")),
    }
    for name, mutated in mutations.items():
        assert C.cache_key(mutated) != base_key, name
    # missing / UNKNOWN field refuses a key
    bad = _spec()
    bad["oracle_digest"] = "UNKNOWN"
    with pytest.raises(C.CheckSpecError):
        C.cache_key(bad)
    # CRLF/BOM-only variant normalizes to the same authoritative cache key;
    # a tamper that also changes semantic content still misses.
    variant = _spec(input_raw_digests={"AES/src/aes/full_scope.py": _h("f")})
    assert C.cache_key(variant) == base_key
    assert C.semantic_index_key(variant) == C.semantic_index_key(base)
    tampered = _spec(
        input_raw_digests={"AES/src/aes/full_scope.py": _h("f")},
        input_semantic_digests={"AES/src/aes/full_scope.py": _h("f")},
    )
    assert C.cache_key(tampered) != base_key
    cache = C.ReceiptCache(tmp_path / "cache")
    orig = _receipt()
    key = cache.put(vol, orig)
    assert key == base_key
    hit = cache.get(base)
    assert hit["hit"] is True and hit["cache_hit"] is True
    assert hit["status"] == "REUSED_VERIFIED_RECEIPT"
    assert hit["original_receipt_digest"] == orig["receipt_digest"]
    # LF/CRLF-only raw variant hits through normalized key; legacy index
    # helper remains only a hint and never substitutes the authoritative key.
    hit_variant = cache.get(variant)
    assert hit_variant["hit"] is True and hit_variant["cache_hit"] is True
    assert cache.get(tampered)["hit"] is False
    sem = cache.lookup_semantic(variant)
    assert sem["semantic_match"] is True
    assert sem["authoritative"] is False and sem["usable_for_cache"] is False
    # provenance metadata kept separate from payload key
    entry = json.loads((cache.dir / f"{base_key}.json").read_text(encoding="utf-8"))
    assert entry["provenance"].get("timestamp") == "2026-12-27T00:00:00Z"
    # corrupted cache reruns
    (cache.dir / f"{base_key}.json").write_text("{not json", encoding="utf-8")
    run_count = {"n": 0}

    def runner():
        run_count["n"] += 1
        return _receipt()

    out = cache.get_or_run(base, runner)
    assert out["cache_hit"] is False and run_count["n"] == 1
    # tampered entry reruns (digest invalid)
    entry_path = cache.dir / f"{base_key}.json"
    entry = json.loads(entry_path.read_text(encoding="utf-8"))
    entry["receipt"]["exit_code"] = 9
    entry_path.write_text(json.dumps(entry), encoding="utf-8")
    out2 = cache.get_or_run(base, runner)
    assert out2["cache_hit"] is False and run_count["n"] == 2
    # missing cache reruns
    cache.clear()
    out3 = cache.get_or_run(base, runner)
    assert out3["cache_hit"] is False and run_count["n"] == 3
    # false hit count stays 0; stale rejections measured
    summary = cache.summary()
    assert summary["false_hit_count"] == 0
    assert summary["stale_key_rejections"] >= 2
    # cache hit cannot substitute for final FSAR
    with pytest.raises(C.ConvergenceError) as exc:
        cache.put(_spec(check_id="fsar:r21-final"), orig)
    assert exc.value.code == "CACHE_FORBIDDEN_FOR_FSAR"
    fsar_calls = {"n": 0}

    def fsar_runner():
        fsar_calls["n"] += 1
        return C.seal_receipt({"kind": "AES_FSAR_REVIEW", "verdict": "ACCEPT",
                               "blocking": 0, "cache_hit": False,
                               "claim_ceiling": "TEST_ENV_ONLY"})

    fsar_out = cache.get_or_run(base, fsar_runner, is_fsar=True)
    assert fsar_out["cache_hit"] is False and fsar_calls["n"] == 1
    assert C.verify_fsar_not_cached(fsar_out["receipt"]) == []
    cache.put(base, orig)
    reused = cache.get(base)["receipt"]
    assert "CACHE_HIT_CANNOT_SUBSTITUTE_FSAR" in C.verify_fsar_not_cached(reused)


def test_ac_aes_393(tmp_path):
    # ACCEPTANCE row 393: every field tamper invalidates key; CRLF/BOM variant;
    # content/tool/policy tamper; corrupted/missing cache reruns; cache hit cannot
    # substitute final FSAR.
    base = _spec()
    cache = C.ReceiptCache(tmp_path / "c")
    orig = _receipt()
    cache.put(base, orig)
    assert C.cache_key(base) == C.cache_key(copy.deepcopy(base))
    assert cache.get(base)["hit"] is True
    field_mutations = [
        ("oracle_digest", _h("0")), ("test_digest", _h("0")),
        ("assertion_digest", _h("0")), ("fixture_digest", _h("0")),
        ("helper_digest", _h("0")), ("scope_digest", _h("0")),
        ("toolchain_digest", _h("0")), ("runner_digest", _h("0")),
        ("platform", "posix"), ("python_digest", _h("0")),
        ("dependency_digest", _h("0")), ("env_flags", ["X=1"]),
        ("policy_digest", _h("0")), ("oracle_digest", _h("0")),
    ]
    for field, value in field_mutations:
        mutated = _spec(**{field: value})
        assert C.cache_key(mutated) != C.cache_key(base), field
        assert cache.get(mutated)["hit"] is False, field
    tool_mut = _spec(input_raw_digests={"aes/tool.py": _h("0")})
    assert cache.get(tool_mut)["hit"] is False
    policy_mut = _spec(policy_digest=_h("0"))
    assert cache.get(policy_mut)["hit"] is False
    # CRLF/BOM-only normalized hit; semantic tamper miss
    crlf = _spec(input_raw_digests={"AES/src/aes/full_scope.py": _h("9")})
    assert cache.get(crlf)["hit"] is True
    tampered_crlf = _spec(
        input_raw_digests={"AES/src/aes/full_scope.py": _h("9")},
        input_semantic_digests={"AES/src/aes/full_scope.py": _h("9")},
    )
    assert cache.get(tampered_crlf)["hit"] is False
    assert cache.lookup_semantic(crlf)["semantic_match"] is True
    assert cache.lookup_semantic(crlf)["usable_for_cache"] is False
    # corrupted + missing rerun
    (cache.dir / f"{C.cache_key(base)}.json").write_text("corrupt", encoding="utf-8")
    calls = []
    r = cache.get_or_run(base, lambda: (calls.append(1) or _receipt()))
    assert r["cache_hit"] is False and len(calls) == 1
    cache.clear()
    r2 = cache.get_or_run(base, lambda: (calls.append(2) or _receipt()))
    assert r2["cache_hit"] is False and len(calls) == 2
    # cache hit cannot substitute for FSAR
    cache.put(base, orig)
    hit_receipt = cache.get(base)["receipt"]
    assert hit_receipt["status"] == "REUSED_VERIFIED_RECEIPT"
    assert "CACHE_HIT_CANNOT_SUBSTITUTE_FSAR" in C.verify_fsar_not_cached(hit_receipt)
    good_fsar = C.seal_receipt({"kind": "AES_FSAR_REVIEW", "verdict": "ACCEPT",
                                "blocking": 0, "cache_hit": False})
    assert C.verify_fsar_not_cached(good_fsar) == []
    with pytest.raises(C.ConvergenceError):
        cache.put(_spec(check_id="fsar:final"), orig)
