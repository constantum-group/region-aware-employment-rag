import logging

import pytest
import yaml

from ragdemo import settings
from ragdemo.files import REPO_ROOT
from ragdemo.settings import ENV_KEYS, SettingsError, api_key, load, load_config

FAKE_OPENAI_KEY = "sk-test-openai-not-a-real-key"
FAKE_ANTHROPIC_KEY = "sk-ant-test-not-a-real-key"

# The baseline parameter table of ARCHITECTURE.md §5.
BASELINE = {
    "chunk_size_tokens": 1000,
    "chunk_overlap_tokens": 100,
    "chunker": "fixed",
    "chunk_min_tokens": None,
    "region_filter": False,
    "fusion_candidates": None,
    "fusion_k": None,
    "rerank_model": None,
    "rerank_candidates": None,
    "prompt": "baseline",
    "top_k": 4,
    "embedding_model": "text-embedding-3-small",
    "answer_model": "claude-haiku-5-5",
    "answer_effort": "medium",
    "answer_thinking": None,
    "context_model": None,
    "context_use": None,
    "context_max_tokens": None,
    "answer_max_tokens": 4096,
    "embedding_batch_size": 100,
    "api_max_retries": 0,
    "api_timeout_seconds": 120,
}


@pytest.fixture
def no_env_file(tmp_path):
    """A .env path that does not exist, so that no real key file is read."""
    return tmp_path / "missing.env"


@pytest.fixture
def fake_keys(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", FAKE_OPENAI_KEY)
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_ANTHROPIC_KEY)


def write_config(directory, version, values):
    path = directory / f"{version}.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    return path


def test_baseline_values_match_parameter_table(fake_keys, no_env_file):
    """T-settings-01: load("baseline") returns the ARCHITECTURE.md §5 values."""
    loaded = load("baseline", env_file=no_env_file)
    assert loaded.config.model_dump() == BASELINE


def test_version_selects_config_file(tmp_path, fake_keys, no_env_file):
    """T-settings-02: the version name alone selects the config file."""
    write_config(tmp_path, "baseline", BASELINE)
    write_config(tmp_path, "fixed", {**BASELINE, "top_k": 6})

    baseline = load("baseline", config_dir=tmp_path, env_file=no_env_file)
    fixed = load("fixed", config_dir=tmp_path, env_file=no_env_file)

    assert baseline.config_path.name == "baseline.yaml"
    assert fixed.config_path.name == "fixed.yaml"
    assert (baseline.config.top_k, fixed.config.top_k) == (4, 6)


def test_unknown_version_fails(fake_keys, no_env_file):
    """T-settings-03: an unknown version name stops with an error that names it."""
    with pytest.raises(SettingsError, match="no config for version 'fix9'"):
        load("fix9", env_file=no_env_file)


def test_missing_key_fails(tmp_path, fake_keys, no_env_file):
    """T-settings-04: a missing config key stops with an error that names the key."""
    values = {k: v for k, v in BASELINE.items() if k != "top_k"}
    write_config(tmp_path, "baseline", values)
    with pytest.raises(SettingsError, match="top_k"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


def test_unknown_key_fails(tmp_path, fake_keys, no_env_file):
    """T-settings-05: an unknown config key stops with an error that names the key."""
    write_config(tmp_path, "baseline", {**BASELINE, "temperature": 0})
    with pytest.raises(SettingsError, match="temperature"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("top_k", 0),
        ("chunk_size_tokens", "1000"),
        ("chunk_overlap_tokens", 1000),
        ("answer_effort", "none"),
        ("answer_max_tokens", -1),
        ("embedding_batch_size", 0),
        ("api_max_retries", 2),
        ("api_timeout_seconds", 0),
    ],
)
def test_wrong_value_fails(tmp_path, fake_keys, no_env_file, key, value):
    """T-settings-06: a wrong type or range stops with an error naming the key."""
    write_config(tmp_path, "baseline", {**BASELINE, key: value})
    with pytest.raises(SettingsError, match=key):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


@pytest.mark.parametrize(
    "changes",
    [
        {"chunker": "sections"},
        {"chunk_min_tokens": 50},
        {"chunker": "words"},
        {"chunker": "sections", "chunk_min_tokens": 0},
    ],
)
def test_chunker_values_fail(tmp_path, fake_keys, no_env_file, changes):
    """T-fix1-01: card RAG 7.1, chunker "sections" needs chunk_min_tokens > 0, and chunker "fixed" needs chunk_min_tokens null."""
    write_config(tmp_path, "baseline", {**BASELINE, **changes})
    with pytest.raises(SettingsError, match="chunk"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


FIX_KEYS = (
    "chunker",
    "chunk_min_tokens",
    "region_filter",
    "fusion_candidates",
    "fusion_k",
    "rerank_model",
    "rerank_candidates",
    "prompt",
)


# D-new-fixedv2-08: a key that only the configs from fix9 on write out.
FIX9_KEYS = ("answer_thinking",)
# D-new-fixedv2-10: the keys that only the configs from fix10 on write out.
FIX10_KEYS = ("context_model", "context_use", "context_max_tokens")


def written_keys(name: str) -> set[str]:
    """The keys that a fix config writes out: each key, except the keys of the
    fixes after it (T-fix1-12)."""
    names = set(BASELINE)
    if name.startswith(("fix10", "fixed-v2")):
        return names
    if name.startswith("fix9"):
        return names - set(FIX10_KEYS)
    return names - set(FIX9_KEYS) - set(FIX10_KEYS)


def test_fix_keys_default_off(tmp_path, fake_keys, no_env_file):
    """T-fix1-12: D-new-fixes-05: the baseline config has none of the 8 fix keys (its bytes stay those of the committed runs) and loads them as "off"; each fix config and the frozen fixed config (D-new-fixedv1-07) write out every key of the config, except `answer_thinking`, which only the configs from fix9 on write out (D-new-fixedv2-08), and the 3 `context_` keys, which only the configs from fix10 on write out (D-new-fixedv2-10)."""
    text = (REPO_ROOT / "config" / "baseline.yaml").read_text(encoding="utf-8")
    assert not any(line.startswith(FIX_KEYS) for line in text.splitlines())
    config = load("baseline", env_file=no_env_file).config
    assert (config.chunker, config.region_filter, config.prompt) == (
        "fixed",
        False,
        "baseline",
    )
    assert config.chunk_min_tokens is None and config.fusion_k is None
    assert config.rerank_model is None
    assert config.answer_thinking is None
    assert config.context_model is None and config.context_use is None
    paths = sorted((REPO_ROOT / "config").glob("fix*.yaml"))
    assert REPO_ROOT / "config" / "fixed.yaml" in paths
    for path in paths:
        written = set(yaml.safe_load(path.read_text(encoding="utf-8")))
        assert written == written_keys(path.name), path.name


def test_fixed_is_fix5_top8():
    """T-fixedv1-02: D-new-fixedv1-07: config/fixed.yaml has the values of config/fix7.yaml (frozen at fixed-v1, D-new-fixedv1-12) (the selected version; plan C can change it before the tag fixed-v1, D-new-fixedv1-09)."""
    fixed = load_config("fixed")
    assert fixed == load_config("fix7")
    assert (fixed.prompt, fixed.top_k, fixed.rerank_model) == ("grounded-v3", 8, None)


def test_fix1_config(fake_keys, no_env_file):
    """T-fix1-02: card RAG 7.1, fix1 changes only the chunk values of the baseline (ARCHITECTURE.md §5.5)."""
    changed = {
        key: value
        for key, value in load("fix1", env_file=no_env_file).config.model_dump().items()
        if BASELINE[key] != value
    }
    assert changed == {
        "chunk_size_tokens": 500,
        "chunk_overlap_tokens": 0,
        "chunker": "sections",
        "chunk_min_tokens": 50,
    }


def test_fix2_config(fake_keys, no_env_file):
    """T-fix2-07: card RAG 7.2 and D-new-fixes-01: fix2 = fix1 + region_filter true."""
    fix1 = load("fix1", env_file=no_env_file).config.model_dump()
    fix2 = load("fix2", env_file=no_env_file).config.model_dump()
    assert {key: value for key, value in fix2.items() if fix1[key] != value} == {
        "region_filter": True
    }


def test_region_filter_needs_sections(tmp_path, fake_keys, no_env_file):
    """T-fix2-08: §5.5: region_filter true with the chunker "fixed" stops with an error that names the key."""
    write_config(tmp_path, "baseline", {**BASELINE, "region_filter": True})
    with pytest.raises(SettingsError, match="region_filter"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


def test_fix3a_config(fake_keys, no_env_file):
    """T-fix3a-07: card RAG 7.3 and D-new-fixes-01: fix3a = fix2 + the top 20 of each search and fusion k 60."""
    fix2 = load("fix2", env_file=no_env_file).config.model_dump()
    fix3a = load("fix3a", env_file=no_env_file).config.model_dump()
    assert {key: value for key, value in fix3a.items() if fix2[key] != value} == {
        "fusion_candidates": 20,
        "fusion_k": 60,
    }


@pytest.mark.parametrize(
    "changes",
    [
        {"fusion_candidates": 20},
        {"fusion_k": 60},
        {"fusion_candidates": 3, "fusion_k": 60},
        {"fusion_candidates": 20, "fusion_k": 0},
    ],
)
def test_fusion_values_fail(tmp_path, fake_keys, no_env_file, changes):
    """T-fix3a-08: §5.5: fusion_candidates and fusion_k are both numbers or both null; the candidates are at least top_k; k is above 0."""
    write_config(tmp_path, "baseline", {**BASELINE, **changes})
    with pytest.raises(SettingsError, match="fusion"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


def test_fix3b_configs(fake_keys, no_env_file):
    """T-fix3b-07: card RAG 7.4 and D-new-fixes-01: fix3b = fix3a + rerank of the top 20 with claude-haiku-5-5; fix3b-top6 = fix3b + top_k 6."""
    fix3a = load("fix3a", env_file=no_env_file).config.model_dump()
    fix3b = load("fix3b", env_file=no_env_file).config.model_dump()
    top6 = load("fix3b-top6", env_file=no_env_file).config.model_dump()
    assert {key: value for key, value in fix3b.items() if fix3a[key] != value} == {
        "rerank_model": "claude-haiku-5-5",
        "rerank_candidates": 20,
    }
    assert {key: value for key, value in top6.items() if fix3b[key] != value} == {
        "top_k": 6
    }


@pytest.mark.parametrize(
    "changes",
    [
        {"rerank_model": "claude-haiku-5-5"},
        {"rerank_candidates": 20},
        {"rerank_model": "claude-haiku-5-5", "rerank_candidates": 3},
        {"rerank_model": "", "rerank_candidates": 20},
    ],
)
def test_rerank_values_fail(tmp_path, fake_keys, no_env_file, changes):
    """T-fix3b-08: §5.5: rerank_model and rerank_candidates are both set or both null; the candidates are at least top_k; the model name is not empty."""
    write_config(tmp_path, "baseline", {**BASELINE, **changes})
    with pytest.raises(SettingsError, match="rerank"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


def test_fix4_config(tmp_path, fake_keys, no_env_file):
    """T-fix4-07: card RAG 7.5 and D-new-fixes-01: fix4 = fix3b + prompt "grounded"; a prompt name that is not "baseline", "grounded" or "grounded-v2" stops with an error that names the key."""
    fix3b = load("fix3b", env_file=no_env_file).config.model_dump()
    fix4 = load("fix4", env_file=no_env_file).config.model_dump()
    assert {key: value for key, value in fix4.items() if fix3b[key] != value} == {
        "prompt": "grounded"
    }
    write_config(tmp_path, "baseline", {**BASELINE, "prompt": "fixed"})
    with pytest.raises(SettingsError, match="prompt"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


def test_fix5_config(fake_keys, no_env_file):
    """T-fix5-01: card RAG 7.6, D-new-libraries-03, D-new-final-02 and D-new-fixedv1-01: fix5 = fix3a + prompt "grounded-v2" (no reranker); fix5-top8 = fix5 + top_k 8."""
    fix3a = load("fix3a", env_file=no_env_file).config.model_dump()
    fix5 = load("fix5", env_file=no_env_file).config.model_dump()
    top8 = load("fix5-top8", env_file=no_env_file).config.model_dump()
    assert {key: value for key, value in fix5.items() if fix3a[key] != value} == {
        "prompt": "grounded-v2"
    }
    assert {key: value for key, value in top8.items() if fix5[key] != value} == {
        "top_k": 8
    }


@pytest.mark.parametrize("missing", ENV_KEYS)
def test_missing_api_key_fails(monkeypatch, fake_keys, no_env_file, missing):
    """T-settings-07: an unset API key stops with an error naming the variable."""
    monkeypatch.delenv(missing)
    with pytest.raises(SettingsError, match=missing):
        load("baseline", env_file=no_env_file)


@pytest.mark.parametrize("text", ["top_k: [4, 6\n", "- top_k\n- 4\n"])
def test_unreadable_config_fails(tmp_path, fake_keys, no_env_file, text):
    """T-settings-10: bad YAML or a non-mapping stops with an error naming the file."""
    (tmp_path / "baseline.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(SettingsError, match=r"settings: baseline\.yaml"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


def test_shell_key_wins_over_env_file(tmp_path, fake_keys):
    """T-settings-11: an API key set in the shell wins over the same key in .env."""
    env_file = tmp_path / ".env"
    env_file.write_text("OPENAI_API_KEY=sk-from-env-file\n", encoding="utf-8")
    loaded = load("baseline", env_file=env_file)
    assert loaded.openai_api_key == FAKE_OPENAI_KEY


def test_log_has_parameters_and_no_keys(caplog, fake_keys, no_env_file):
    """T-settings-08: the startup log lists each parameter and never an API key."""
    caplog.set_level(logging.INFO, logger=settings.__name__)
    loaded = load("baseline", env_file=no_env_file)

    for name, value in BASELINE.items():
        assert f"{name}={value}" in caplog.text
    for secret in (FAKE_OPENAI_KEY, FAKE_ANTHROPIC_KEY):
        assert secret not in caplog.text
        assert secret not in repr(loaded)


def test_env_example_lists_every_key_without_values():
    """T-settings-09: .env.example lists each variable the loader reads, empty."""
    lines = (REPO_ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    entries = [line for line in lines if line.strip() and not line.startswith("#")]
    pairs = dict(entry.split("=", 1) for entry in entries)
    assert set(pairs) == set(ENV_KEYS)
    assert all(value == "" for value in pairs.values())


def test_config_loads_without_api_keys(caplog, monkeypatch):
    """T-settings-12: load_config("baseline") needs no API key and logs each parameter."""
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    caplog.set_level(logging.INFO, logger=settings.__name__)
    config = load_config("baseline")

    assert config.model_dump() == BASELINE
    for name, value in BASELINE.items():
        assert f"{name}={value}" in caplog.text


def test_judge_keys_are_not_version_parameters(tmp_path, fake_keys, no_env_file):
    """T-settings-13: D-new-metrics-02: the judge settings are in config/eval.yaml,
    not in a version config: judge_model in config/<version>.yaml is an unknown key."""
    write_config(tmp_path, "baseline", {**BASELINE, "judge_model": "gpt-6-luna"})
    with pytest.raises(SettingsError, match="judge_model"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


def test_api_key_reads_one_key(monkeypatch, fake_keys, no_env_file):
    """T-settings-14: ARCHITECTURE.md §2.1: api_key(name) gives one key from the
    environment; a missing key stops with an error that names the key."""
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert api_key("OPENAI_API_KEY", env_file=no_env_file) == FAKE_OPENAI_KEY
    with pytest.raises(SettingsError, match="not set: ANTHROPIC_API_KEY"):
        api_key("ANTHROPIC_API_KEY", env_file=no_env_file)


def test_fix6_is_fix5_top8_with_low_effort():
    """T-fix6-01: card RAG 7.7, D-new-fixedv1-09: fix6 differs from fix5-top8 only in answer_effort "low"."""
    top8 = load_config("fix5-top8").model_dump()
    fix6 = load_config("fix6").model_dump()
    assert {key: value for key, value in fix6.items() if top8[key] != value} == {
        "answer_effort": "low"
    }


def test_fix7_is_fix5_top8_with_grounded_v3():
    """T-fix7-01: card RAG 7.9, D-new-fixedv1-12: fix7 differs from fix5-top8 only in prompt "grounded-v3"."""
    top8 = load_config("fix5-top8").model_dump()
    fix7 = load_config("fix7").model_dump()
    assert {key: value for key, value in fix7.items() if top8[key] != value} == {
        "prompt": "grounded-v3"
    }


def test_fix9_configs():
    """T-fix9-01: card RAG 12.5, D-new-fixedv2-01, D-new-fixedv2-07 and D-new-fixedv2-08: fix9a differs from fixed only in prompt "grounded-v4" and answer_thinking "disabled"; fix9b differs from fixed only in prompt "grounded-v4", answer_model "claude-sonnet-5-5" and answer_thinking "between_tools"; both keep answer_effort "medium"."""
    fixed = load_config("fixed").model_dump()
    fix9a = load_config("fix9a").model_dump()
    fix9b = load_config("fix9b").model_dump()
    assert {key: value for key, value in fix9a.items() if fixed[key] != value} == {
        "prompt": "grounded-v4",
        "answer_thinking": "disabled",
    }
    assert {key: value for key, value in fix9b.items() if fixed[key] != value} == {
        "prompt": "grounded-v4",
        "answer_model": "claude-sonnet-5-5",
        "answer_thinking": "between_tools",
    }
    assert fix9a["answer_effort"] == fix9b["answer_effort"] == "medium"


@pytest.mark.parametrize(
    ("changes", "accepted"),
    [
        ({"answer_thinking": "disabled"}, True),
        ({"answer_thinking": "between_tools", "answer_effort": "high"}, True),
        ({"answer_thinking": "disabled", "answer_effort": "xhigh"}, False),
        ({"answer_thinking": "between_tools", "answer_effort": "max"}, False),
        ({"answer_thinking": "adaptive"}, False),
        ({"answer_thinking": "none"}, False),
        ({"answer_thinking": False}, False),
    ],
)
def test_answer_thinking_values(tmp_path, fake_keys, no_env_file, changes, accepted):
    """T-fix9-02: ARCHITECTURE.md §5 and §2.38, the provider rule [verified, platform.claude.com thinking page, 2026-12-07]: answer_thinking is null, "disabled" or "between_tools"; a value that is not null needs answer_effort "high" or lower; each other value stops with an error that names answer_thinking."""
    write_config(tmp_path, "baseline", {**BASELINE, **changes})
    if accepted:
        config = load("baseline", config_dir=tmp_path, env_file=no_env_file).config
        assert config.answer_thinking == changes["answer_thinking"]
        return
    with pytest.raises(SettingsError, match="answer_thinking"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


def test_fix10_config():
    """T-fix10-01: card RAG 12.8, D-new-fixedv2-09 and D-new-fixedv2-10: fix10 differs from fix9b only in the 3 context keys: context_model "claude-haiku-5-5", context_use "keyword" (selected by the sweep) and context_max_tokens 300."""
    fix9b = load_config("fix9b").model_dump()
    fix10 = load_config("fix10").model_dump()
    changed = {key: value for key, value in fix10.items() if fix9b[key] != value}
    assert set(changed) == {"context_model", "context_use", "context_max_tokens"}
    assert changed["context_model"] == "claude-haiku-5-5"
    assert changed["context_use"] == "keyword"  # the sweep, eval/ablation.md §2.12
    assert changed["context_max_tokens"] == 300


FIX10_ON = {"context_model": "claude-haiku-5-5", "context_max_tokens": 300}
HYBRID = {
    "chunker": "sections",
    "chunk_min_tokens": 50,
    "fusion_candidates": 20,
    "fusion_k": 60,
}


@pytest.mark.parametrize(
    ("changes", "accepted"),
    [
        ({**FIX10_ON, "context_use": "vector"}, True),
        ({**FIX10_ON, **HYBRID, "context_use": "keyword"}, True),
        ({**FIX10_ON, **HYBRID, "context_use": "both"}, True),
        ({**FIX10_ON, "context_use": "keyword"}, False),
        ({**FIX10_ON, "context_use": "both"}, False),
        ({**FIX10_ON, **HYBRID, "context_use": "title"}, False),
        ({"context_model": "claude-haiku-5-5"}, False),
        ({"context_use": "vector", "context_max_tokens": 300}, False),
        ({**FIX10_ON, "context_use": "vector", "context_max_tokens": 0}, False),
    ],
)
def test_context_values(tmp_path, fake_keys, no_env_file, changes, accepted):
    """T-fix10-02: ARCHITECTURE.md §5 and §2.40: context_model, context_use and context_max_tokens are all null or all set; context_use is "vector", "keyword" or "both"; "keyword" and "both" need the keyword search (fusion_k); context_max_tokens > 0; each other value stops with an error that names a context key."""
    write_config(tmp_path, "baseline", {**BASELINE, **changes})
    if accepted:
        config = load("baseline", config_dir=tmp_path, env_file=no_env_file).config
        assert config.context_use == changes["context_use"]
        return
    with pytest.raises(SettingsError, match="context_"):
        load("baseline", config_dir=tmp_path, env_file=no_env_file)


def test_fixed_v2_config():
    """T-fix10-12: card RAG 12.8, D-new-fixedv2-11: the frozen fixed-v2 config has the values of fix10."""
    assert load_config("fixed-v2") == load_config("fix10")
