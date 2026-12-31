import json

import pytest

from gatekeeper import Gate, Rule, presets
from gatekeeper.gate import Violation


def test_contains_rule():
    r = Rule("contains", "喵")
    assert r.check("你好喵") is True
    assert r.check("你好") is False


def test_min_count_rule():
    r = Rule("min_count", ["喵", 2])
    assert r.check("喵喵") is True
    assert r.check("喵") is False


def test_regex_and_length_rules():
    assert Rule("regex", r"^# ").check("# 标题") is True
    assert Rule("regex_not", r"一定").check("可能") is True
    assert Rule("min_length", 3).check("ab") is False
    assert Rule("max_length", 3).check("abcd") is False


def test_rule_validation():
    with pytest.raises(ValueError):
        Rule("bogus", "x")
    with pytest.raises(ValueError):
        Rule("min_count", ["喵", 0])
    with pytest.raises(ValueError):
        Rule("contains", "")


def test_gate_hard_blocks_soft_warns():
    gate = Gate(rules=(Rule("contains", "喵", severity="hard"),
                       Rule("min_length", 100, severity="soft")))
    res = gate.check("你好")
    assert res.passed is False and len(res.violations) == 1
    res2 = gate.check("你好喵")
    assert res2.passed is True and len(res2.warnings) == 1


def test_enforce_retries_until_pass():
    gate = presets.bunny_gate()
    outputs = iter(["你好", "你好喵", "你好喵喵，我来啦喵"])
    out = gate.enforce(lambda feedback: next(outputs), max_attempts=3)
    assert out["passed"] is True and out["attempts"] == 3
    assert out["history"][0]["passed"] is False


def test_enforce_gives_up_after_max_attempts():
    gate = presets.bunny_gate()
    out = gate.enforce(lambda feedback: "你好", max_attempts=2)
    assert out["passed"] is False and out["attempts"] == 2


def test_enforce_feedback_includes_rule_messages():
    gate = presets.bunny_gate()
    seen = []
    def gen(feedback):
        seen.append(list(feedback))
        return "你好喵喵喵" if feedback else "你好"
    out = gate.enforce(gen, max_attempts=2)
    assert out["passed"] is True
    assert any("喵" in f for f in seen[1])


def test_presets():
    assert presets.list_presets() == ["bunny", "concise", "medical_safe", "resume_polish"]
    assert presets.bunny_gate().check("你好喵喵").passed is True
    assert presets.medical_safe_gate().check("一定能治好").passed is False
    assert presets.resume_polish_gate().check("熟练掌握 Python").passed is False
    with pytest.raises(ValueError):
        presets.get_preset("nope")


def test_gate_from_dict_and_config_roundtrip(tmp_path):
    p = tmp_path / "bunny.json"
    p.write_text(json.dumps({"name": "bunny", "rules": [
        {"kind": "contains", "value": "喵"},
        {"kind": "min_count", "value": ["喵", 2]}]}, ensure_ascii=False), encoding="utf-8")
    gate = Gate.from_dict(json.loads(p.read_text(encoding="utf-8")))
    assert gate.name == "bunny"
    assert gate.check("喵喵").passed is True
    assert gate.check("喵").passed is False


def test_cli_check_exit_codes(capsys):
    from gatekeeper.cli import main
    assert main(["check", "--preset", "bunny", "--text", "你好喵喵"]) == 0
    assert main(["check", "--preset", "bunny", "--text", "你好"]) == 1


def test_cli_demo_and_presets(capsys):
    from gatekeeper.cli import main
    assert main(["demo", "--preset", "bunny"]) == 0
    assert main(["presets"]) == 0
    assert "bunny" in capsys.readouterr().out


def test_complexity_measure_and_threshold():
    from gatekeeper.complexity import measure_complexity, is_too_complex
    m = measure_complexity("你好。世界！")
    assert m["chars"] == 6 and m["sentences"] == 2
    assert is_too_complex("x" * 2100)[0] is True
    assert is_too_complex("短句。")[0] is False


def test_max_complexity_rule():
    gate = presets.concise_gate()
    assert gate.check("短句。").passed is True
    assert gate.check("x" * 600).passed is False


def test_pipeline_blocks_too_complex_input():
    from gatekeeper.pipeline import Pipeline
    pipe = Pipeline(output_gate=presets.bunny_gate(), max_chars=50)
    out = pipe.run("x" * 100, lambda prompt, feedback: "你好喵喵")
    assert out.accepted is False and out.stage == "input"


def test_pipeline_output_gate_retries():
    from gatekeeper.pipeline import Pipeline
    pipe = Pipeline(output_gate=presets.bunny_gate(), max_attempts=3)
    outputs = iter(["你好", "你好喵喵，我来啦喵"])
    out = pipe.run("在吗", lambda prompt, feedback: next(outputs))
    assert out.accepted is True and out.attempts == 2
    assert out.stage == "done"


def test_pipeline_output_gate_gives_up():
    from gatekeeper.pipeline import Pipeline
    pipe = Pipeline(output_gate=presets.bunny_gate(), max_attempts=2)
    out = pipe.run("在吗", lambda prompt, feedback: "你好")
    assert out.accepted is False and out.stage == "output"


def test_rule_version_scope_backend_validation():
    r = Rule("contains", "喵", version=2, scope="both", backend="rule")
    assert r.version == 2 and r.scope == "both"
    with pytest.raises(ValueError):
        Rule("contains", "喵", scope="weird")
    with pytest.raises(ValueError):
        Rule("contains", "喵", backend="telepathy")


def test_gate_from_dict_versioned():
    gate = Gate.from_dict({"name": "v", "rules": [{"kind": "contains", "value": "喵", "version": 3, "scope": "both", "backend": "rule"}]})
    assert gate.rules[0].version == 3 and gate.rules[0].scope == "both"
    assert gate.check("喵").passed is True


def test_plugin_registry_and_verdict():
    from gatekeeper import plugins
    assert "ends_with" in plugins.registered_kinds()
    verdict = plugins.get_checker("ends_with")("你好喵", {"suffix": "喵"})
    assert verdict.passed is True and verdict.rule_id == "ends_with"
    assert verdict.to_dict()["passed"] is True
    def custom(text, params):
        from gatekeeper.plugins import Verdict
        return Verdict(passed=params.get("needle", "") in text, rule_id="custom")
    plugins.register_rule("custom_test", custom)
    assert plugins.get_checker("custom_test")("abc", {"needle": "b"}).passed is True
    plugins.clear_registry()
    assert plugins.get_checker("custom_test") is None


def test_audit_log_records_and_summary(tmp_path):
    from gatekeeper.audit import AuditLog
    log = AuditLog(tmp_path / "audit.jsonl")
    log.record("bunny", passed=True, text="你好喵喵", attempts=1, rule_ids=["must_meow"])
    log.record("bunny", passed=False, text="你好", attempts=2, rule_ids=["must_meow"])
    events = log.read_all()
    assert len(events) == 2 and events[0]["input_hash"] != events[1]["input_hash"]
    assert log.summary()["pass_rate"] == 0.5
    assert log.summary()["by_gate"]["bunny"]["n"] == 2


def test_model_rule_requires_dict_prompt():
    with pytest.raises(ValueError):
        Rule("model", "just a string", backend="model")
    r = Rule("model", {"prompt": "语气是否傲慢？"}, backend="model")
    assert r.backend == "model"


def test_gate_routes_model_backend_fail_closed_without_judge():
    gate = Gate(rules=(Rule("contains", "喵"), Rule("model", {"prompt": "语气？"}, backend="model", name="tone")))
    assert gate.check("你好喵").passed is False
    assert gate.check("你好").passed is False


def test_gate_routes_model_backend_with_fake_judge():
    from gatekeeper.plugins import Verdict
    gate = Gate(rules=(Rule("model", {"prompt": "语气？"}, backend="model", name="tone"),))
    assert gate.check("礼貌文本", judge=lambda t, p: Verdict(passed=True, rule_id="tone")).passed is True
    assert gate.check("傲慢文本", judge=lambda t, p: Verdict(passed=False, rule_id="tone")).passed is False


def test_model_backend_judge_exception_fail_closed():
    from gatekeeper.model_backend import evaluate_model_rule
    rule = Rule("model", {"prompt": "x"}, backend="model")
    def boom(text, params):
        raise RuntimeError("ollama down")
    assert evaluate_model_rule("text", rule, judge=boom).passed is False
    assert evaluate_model_rule("text", rule, judge=None).passed is False


def test_interchange_gate_result_roundtrip():
    from gatekeeper import interchange
    gate = Gate(rules=(Rule("contains", "喵"),))
    ok = interchange.from_gate_result(gate.check("喵"), gate_name="bunny")
    assert ok[0].passed is True and ok[0].verdict == "PASS"
    bad = interchange.from_gate_result(gate.check("你好"), gate_name="bunny")
    assert bad[0].passed is False and bad[0].verdict == "REJECT"
    assert interchange.VerdictEnvelope.from_dict(bad[0].to_dict()).verdict == "REJECT"


def test_interchange_medverify_verdict_and_combine():
    from gatekeeper import interchange
    env = interchange.from_medverify_verdict({"verdict": "SUPPORTED", "claim": "剂量 5mg", "evidence_chunk_ids": ["c1"]})
    assert env.passed is True and env.source == "medverify"
    env2 = interchange.from_medverify_verdict({"verdict": "CONTRADICTED", "claim": "剂量 50mg"})
    assert env2.passed is False
    assert interchange.combine([env, env2]) is False
    assert interchange.combine([env]) is True


def test_gate_from_file_and_reload(tmp_path):
    import json
    from gatekeeper.gate import Gate
    p = tmp_path / "g.json"
    p.write_text(json.dumps({"name": "g1", "rules": [{"kind": "contains", "value": "喵"}]}), encoding="utf-8")
    gate = Gate.from_file(p)
    assert gate.check("喵").passed is True
    p.write_text(json.dumps({"name": "g2", "rules": [{"kind": "contains", "value": "喵喵"}]}), encoding="utf-8")
    reloaded = gate.reload()
    assert reloaded.name == "g2" and reloaded.check("喵").passed is False
    assert gate.check("喵").passed is True


def test_cli_check_with_audit_and_audit_command(tmp_path, capsys):
    from gatekeeper.cli import main
    log = str(tmp_path / "audit.jsonl")
    assert main(["check", "--preset", "bunny", "--text", "你好喵喵", "--audit", log]) == 0
    assert main(["check", "--preset", "bunny", "--text", "你好", "--audit", log]) == 1
    assert main(["audit", log]) == 0
    assert '"pass_rate": 0.5' in capsys.readouterr().out


def test_cli_check_with_medverify_json(tmp_path):
    import json
    from gatekeeper.cli import main
    mv = tmp_path / "mv.json"
    mv.write_text(json.dumps([{"verdict": "SUPPORTED", "claim": "剂量 5mg"}]), encoding="utf-8")
    assert main(["check", "--preset", "bunny", "--text", "你好喵喵", "--medverify", str(mv)]) == 0
    mv.write_text(json.dumps([{"verdict": "CONTRADICTED", "claim": "剂量 50mg"}]), encoding="utf-8")
    assert main(["check", "--preset", "bunny", "--text", "你好喵喵", "--medverify", str(mv)]) == 1


def test_audit_filter_and_export_csv(tmp_path):
    from gatekeeper.audit import AuditLog
    log = AuditLog(tmp_path / "a.jsonl")
    log.record("bunny", True, "喵喵", rule_ids=["must_meow"])
    log.record("concise", False, "长文本", rule_ids=["not_too_long"])
    assert len(log.filter(gate="bunny")) == 1
    assert log.summary(gate="concise")["pass_rate"] == 0.0
    out = log.export_csv(tmp_path / "export.csv", gate="bunny")
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("ts,gate,passed")
    assert "bunny" in lines[1] and "concise" not in "".join(lines)


def test_audit_cli_csv_and_gate_filter(tmp_path, capsys):
    from gatekeeper.cli import main
    log = str(tmp_path / "a.jsonl")
    assert main(["check", "--preset", "bunny", "--text", "你好喵喵", "--audit", log]) == 0
    assert main(["audit", log, "--csv", str(tmp_path / "e.csv")]) == 0
    assert (tmp_path / "e.csv").exists()
    assert main(["audit", log, "--gate", "bunny"]) == 0
    assert '"pass_rate": 1.0' in capsys.readouterr().out


def test_gate_watcher_reloads_on_change(tmp_path):
    import json, time
    from gatekeeper.watch import GateWatcher
    p = tmp_path / "g.json"
    p.write_text(json.dumps({"name": "g1", "rules": [{"kind": "contains", "value": "喵"}]}), encoding="utf-8")
    watcher = GateWatcher(p)
    assert watcher.poll() is None
    time.sleep(0.01)
    p.write_text(json.dumps({"name": "g2", "rules": [{"kind": "contains", "value": "喵喵"}]}), encoding="utf-8")
    new_gate = watcher.poll()
    assert new_gate is not None and new_gate.name == "g2"
    assert watcher.reload_count == 1
    assert watcher.poll() is None


def test_gate_compose_unions_rules():
    from gatekeeper.gate import Gate
    composed = Gate.compose([presets.bunny_gate(), presets.concise_gate()], name="combo")
    assert composed.name == "combo"
    assert len(composed.rules) == 6
    assert composed.check("你好喵喵").passed is True
    assert composed.check("你好").passed is False
    with pytest.raises(ValueError):
        Gate.compose([])


def test_gate_from_dict_extends_preset():
    from gatekeeper.gate import Gate
    gate = Gate.from_dict({"name": "mine", "extends": ["bunny"], "rules": [{"kind": "min_length", "value": 5}]})
    assert len(gate.rules) == 4
    assert gate.check("你好喵喵").passed is False  # 4 个字 < 5
    assert gate.check("你好喵喵喵").passed is True


def test_linked_pipeline_example(tmp_path, capsys):
    import subprocess, sys
    here = tmp_path / "run"
    here.mkdir()
    repo_root = __import__("pathlib").Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable, str(repo_root / "examples" / "linked_pipeline.py")],
                            capture_output=True, text=True, encoding="utf-8", cwd=str(repo_root))
    assert result.returncode == 0
    assert "CONTRADICTED" in result.stdout
    assert "False" in result.stdout
