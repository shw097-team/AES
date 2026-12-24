"""R2-P8 OIRP strict role projection and reverse closure (REQ-AES-039 / AC-61)."""

import json
from pathlib import Path

import pytest

from pa_ases import oirp
from pa_ases.cli import main as cli_main
from pa_ases.compiler import discover
from pa_ases.util import PaAsesError


def full_sources():
    return {
        "mission_id": "PA-ASES-NATIVE-CONSTRUCTION",
        "turns": [
            {"id": "T1", "role": "explicit", "speaker": "Owner",
             "text": "需要可追溯的私人文件庫", "claim": "私人文件庫",
             "requirement_ids": ["REQ-1"]},
            {"id": "T2", "role": "conflict", "speaker": "Owner",
             "origin": "owner", "conflict_id": "C1", "supersedes": ["T1"],
             "text": "改以唯讀封存為主", "claim": "唯讀封存",
             "requirement_ids": ["REQ-2"]},
        ],
        "requirements": [
            {"id": "REQ-1", "text": "文件庫", "case_ids": ["CASE-1"]},
            {"id": "REQ-2", "text": "封存", "case_ids": ["CASE-2"]},
        ],
        "acceptance_cases": [
            {"id": "CASE-1", "expected": "保存內容", "requirement_ids": ["REQ-1"]},
            {"id": "CASE-2", "expected": "可封存", "requirement_ids": ["REQ-2"]},
        ],
    }


@pytest.mark.parametrize(
    "turn,code",
    [
        ({"id": "T1", "text": "缺 role"}, "ROLE_MISSING"),
        ({"id": "T1", "role": None, "text": "role None"}, "ROLE_MISSING"),
        ({"id": "T1", "role": "", "text": "空 role"}, "ROLE_EMPTY"),
        ({"id": "T1", "role": "   ", "text": "空白 role"}, "ROLE_EMPTY"),
        ({"id": "T1", "role": "owner", "text": "非法 role"}, "ROLE_INVALID"),
    ],
)
def test_discover_never_defaults_and_rejects_bad_roles(turn, code):
    data = {"turns": [turn]}
    with pytest.raises(PaAsesError) as exc:
        discover(data)
    assert exc.value.code == code
    with pytest.raises(PaAsesError) as exc2:
        oirp.strict_role(turn)
    assert exc2.value.code == code


@pytest.mark.parametrize(
    "turn",
    [
        {"id": "T1", "role": "explicit", "speaker": "AI", "text": "AI 說"},
        {"id": "T1", "role": "explicit", "speaker": "assistant", "text": "助手說"},
        {"id": "T1", "role": "explicit", "origin": "suggestion", "text": "建議"},
        {"id": "T1", "role": "explicit", "speaker": "owner",
         "origin": "ai_suggestion", "text": "混合"},
    ],
)
def test_ai_suggestion_cannot_become_explicit(turn):
    with pytest.raises(PaAsesError) as exc:
        discover({"turns": [turn]})
    assert exc.value.code == "AI_ESCALATION_FORBIDDEN"
    with pytest.raises(PaAsesError) as exc2:
        oirp.strict_role(turn)
    assert exc2.value.code == "AI_ESCALATION_FORBIDDEN"


def test_ai_suggestion_may_stay_inferred():
    turn = {"id": "T1", "role": "inferred", "speaker": "assistant",
            "text": "僅為推論"}
    assert oirp.strict_role(turn) == "inferred"
    assert discover({"turns": [turn]})["items"][0]["role"] == "inferred"


def test_oirp_discover_admit_and_artifacts(tmp_path):
    result = oirp.oirp_discover(full_sources())
    assert result["verdict"] == "PREVIEW"
    assert result["admission_ready"] is True
    assert result["closure"]["closed"] is True
    roles = [a["role"] for a in result["atoms"]]
    assert roles == ["explicit", "conflict"]
    assert result["atoms"][1]["supersedes"] == ["T1"]
    assert result["atoms"][1]["claim"] == "唯讀封存"
    admitted = oirp.oirp_admit(full_sources())
    assert admitted["verdict"] == "ADMITTED" and admitted["ok"] is True
    paths = oirp.write_oirp(admitted, tmp_path / "oirp")
    atoms_path = tmp_path / "oirp" / "OIRP-ATOMS.jsonl"
    coverage_path = tmp_path / "oirp" / "OIRP-COVERAGE.json"
    assert paths["atoms_path"] == str(atoms_path)
    lines = atoms_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert first["role"] == "explicit" and first["claim"] == "私人文件庫"
    cov = json.loads(coverage_path.read_text(encoding="utf-8"))
    assert cov["kind"] == "OIRP_COVERAGE"
    assert set(cov["denominators"]) == {"source", "semantic", "body"}
    assert cov["denominators"]["source"] == 2
    assert cov["closure"]["closed"] is True


def test_preview_is_not_admission_when_closure_is_incomplete():
    data = full_sources()
    del data["acceptance_cases"]
    preview = oirp.oirp_discover(data)
    assert preview["verdict"] == "PREVIEW"
    assert preview["admission_ready"] is False
    assert preview["closure"]["closed"] is False
    checked = oirp.oirp_check(data)
    assert checked["verdict"] == "HOLD" and checked["ok"] is False
    with pytest.raises(PaAsesError) as exc:
        oirp.oirp_admit(data)
    assert exc.value.code == "OIRP_ADMISSION_DENIED"


@pytest.mark.parametrize(
    "mutate,problem_prefix",
    [
        (lambda d: d["sources"].pop(), "ATOM_SOURCE_UNKNOWN"),
        (lambda d: d["atoms"].pop(), "SOURCE_WITHOUT_ATOM"),
        (lambda d: d["bodies"].pop(), "ATOM_BODY_UNKNOWN"),
        (lambda d: d["requirements"].pop(), "BODY_REQUIREMENT_UNKNOWN"),
        (lambda d: d["cases"].pop(), "REQUIREMENT_CASE_UNKNOWN"),
    ],
)
def test_reverse_closure_rejects_every_missing_node(mutate, problem_prefix):
    doc = oirp.build_oirp(full_sources())
    mutate(doc)
    result = oirp.check_closure(doc)
    assert result["ok"] is False and result["closed"] is False
    assert any(p.startswith(problem_prefix) for p in result["problems"]), result


def test_admission_rejects_missing_body_or_requirement_from_sources():
    no_bodies = full_sources()
    no_bodies["bodies"] = []
    checked = oirp.oirp_check(no_bodies)
    assert checked["ok"] is False
    assert any(p.startswith("ATOM_BODY_UNKNOWN") for p in checked["problems"])

    no_req = full_sources()
    del no_req["requirements"][0]
    checked2 = oirp.oirp_check(no_req)
    assert checked2["ok"] is False
    assert any(p.startswith("BODY_REQUIREMENT_UNKNOWN")
               or p.startswith("CASE_REQUIREMENT_UNKNOWN")
               for p in checked2["problems"])


def test_oirp_missing_role_turn_rejected_in_admission_path():
    data = full_sources()
    data["turns"].append({"id": "T9", "text": "沒有 role"})
    with pytest.raises(PaAsesError) as exc:
        oirp.oirp_check(data)
    assert exc.value.code == "ROLE_MISSING"


def test_oirp_cli_discover_and_check(tmp_path, capsys):
    sources = tmp_path / "sources.json"
    sources.write_text(json.dumps(full_sources(), ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "out"
    assert cli_main(["oirp-discover", "--sources", str(sources),
                     "--out", str(out)]) == 0
    capsys.readouterr()
    assert (out / "OIRP-ATOMS.jsonl").is_file()
    assert (out / "OIRP-COVERAGE.json").is_file()
    out2 = tmp_path / "out2"
    assert cli_main(["oirp-check", "--sources", str(sources),
                     "--out", str(out2)]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["verdict"] == "ADMITTED"
    assert (out2 / "OIRP-ATOMS.jsonl").is_file()


def test_oirp_cli_rejects_missing_role_and_incomplete_closure(tmp_path, capsys):
    bad_role = tmp_path / "bad-role.json"
    bad_role.write_text(json.dumps({"turns": [{"id": "T1", "text": "x"}]}),
                        encoding="utf-8")
    assert cli_main(["oirp-discover", "--sources", str(bad_role)]) == 2
    incomplete = tmp_path / "incomplete.json"
    data = full_sources()
    del data["acceptance_cases"]
    incomplete.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert cli_main(["oirp-check", "--sources", str(incomplete)]) == 1
    doc = json.loads(capsys.readouterr().out)
    assert doc["ok"] is False and doc["verdict"] == "HOLD"
