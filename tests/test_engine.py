"""Offline tests of the patch tool; synthetic upstream context, not Chromium compilation."""
import importlib.util
from pathlib import Path
import subprocess

import pytest
from keyless_browser.browser import _options

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("engine_patches", ROOT / "scripts/apply_engine_patches.py")
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)

PRELOAD = "chrome/browser/preloading/preloading_prefs.cc"
REFERRERS = "chrome/browser/ui/prefs/prefs_tab_helper.cc"
SUGGEST = "chrome/browser/profiles/profile.cc"


@pytest.fixture
def checkout(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    version = tmp_path / "chrome/VERSION"
    version.parent.mkdir(parents=True)
    version.write_text("".join(f"{k}={v}\n" for k, v in zip(("MAJOR", "MINOR", "BUILD", "PATCH"), engine.VERSION.split("."))))
    for relative, content in ((PRELOAD, """  registry->RegisterIntegerPref(
      prefs::kNetworkPredictionOptions,
      static_cast<int>(NetworkPredictionOptions::kDefault),
      user_prefs::PrefRegistrySyncable::SYNCABLE_PREF);
"""), (REFERRERS, """  registry->RegisterBooleanPref(prefs::kSubresourceFilterHighlightAds, false);
  registry->RegisterBooleanPref(
      prefs::kEnableReferrers,
      !base::FeatureList::IsEnabled(features::kNoReferrers));
  registry->RegisterBooleanPref(prefs::kEnableEncryptedMedia, true);
"""), (SUGGEST, """// static
void Profile::RegisterProfilePrefs(user_prefs::PrefRegistrySyncable* registry) {
  registry->RegisterBooleanPref(
      prefs::kSearchSuggestEnabled,
      true,
      user_prefs::PrefRegistrySyncable::SYNCABLE_PREF);
#if BUILDFLAG(IS_ANDROID)
""")):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("// synthetic test prefix\n" * 20 + content + "// synthetic test suffix\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    return tmp_path


def test_check_then_apply(checkout):
    p = checkout / PRELOAD
    before = p.read_text()
    assert "dry run" in engine.apply(checkout, check_only=True)
    assert p.read_text() == before
    assert engine.apply(checkout) == "Patch series applied."
    assert "NetworkPredictionOptions::kDisabled" in p.read_text()
    assert "prefs::kSearchSuggestEnabled,\n      false," in (checkout / SUGGEST).read_text()
    assert engine.apply(checkout) == "Patch series already present."
    assert "kNoReferrers" in (checkout / REFERRERS).read_text()


def test_strict_mode(checkout):
    assert engine.apply(checkout, strict_referrers=True) == "Patch series applied."
    assert "kEnableReferrers, false" in (checkout / REFERRERS).read_text()
    assert engine.apply(checkout, strict_referrers=True) == "Patch series already present."
    with pytest.raises(RuntimeError, match="Strict referrer patch"):
        engine.apply(checkout)


def test_version_mismatch(checkout):
    (checkout / "chrome/VERSION").write_text("MAJOR=1\nMINOR=0\nBUILD=0\nPATCH=0\n")
    with pytest.raises(ValueError, match="Expected Chromium"):
        engine.apply(checkout)


def test_failed_series_does_not_modify_checkout(checkout):
    (checkout / REFERRERS).write_text("// unmatched context\n")
    before = (checkout / PRELOAD).read_text()
    with pytest.raises(RuntimeError, match="no changes applied"):
        engine.apply(checkout, strict_referrers=True)
    assert (checkout / PRELOAD).read_text() == before


def test_selected_executable(monkeypatch, tmp_path):
    a = tmp_path / "browser-a"
    b = tmp_path / "browser-b"
    a.touch()
    b.touch()
    monkeypatch.setenv("KEYLESS_CHROMIUM_EXECUTABLE", str(a))
    _, launch, _ = _options(None, None, True, None, True, (800, 600), None, None)
    assert launch["executable_path"] == str(a)
    _, launch, _ = _options(None, None, True, b, True, (800, 600), None, None)
    assert launch["executable_path"] == str(b)


def test_invalid_configured_executable_fails_closed(monkeypatch, tmp_path):
    monkeypatch.setenv("KEYLESS_CHROMIUM_EXECUTABLE", str(tmp_path / "missing"))
    with pytest.raises(FileNotFoundError):
        _options(None, None, True, None, True, (800, 600), None, None)

def test_missing_search_suggestion_context_fails_atomically(checkout):
    (checkout / SUGGEST).write_text("// mismatch\n")
    before = (checkout / PRELOAD).read_text()
    with pytest.raises(RuntimeError, match="no changes applied"):
        engine.apply(checkout)
    assert (checkout / PRELOAD).read_text() == before


def test_privacy_mode_launch_configuration():
    for mode in ("standard", "no-webgl", "restricted"):
        _, launch, context = _options(None, None, True, None, True, (800, 600), None, None, mode)
        assert launch["chromium_sandbox"] is True
        if mode == "standard":
            assert "args" not in launch
            assert "java_script_enabled" not in context
        else:
            assert launch["args"] == ["--disable-webgl"]
        if mode == "restricted":
            assert context["java_script_enabled"] is False
            assert context["service_workers"] == "block"
            assert context["accept_downloads"] is False


def test_bad_privacy_mode_does_not_create_profile(tmp_path):
    with pytest.raises(ValueError, match="Unknown privacy mode"):
        _options("qa", tmp_path, True, None, True, (800, 600), None, None, "invalid")
    assert not (tmp_path / "qa").exists()
