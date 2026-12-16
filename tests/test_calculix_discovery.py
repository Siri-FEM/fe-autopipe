import subprocess

import pytest

from fe_autopipe.backends import calculix
from fe_autopipe.backends.base import SolverError


def fake_run(stdout, returncode):
    def run(args, **kwargs):
        return subprocess.CompletedProcess(args, returncode, stdout=stdout, stderr="")

    return run


def test_env_var_wins(monkeypatch, tmp_path):
    exe = tmp_path / "ccx.exe"
    exe.touch()
    monkeypatch.setenv(calculix.CCX_ENV_VAR, str(exe))
    assert calculix.find_ccx() == str(exe)


def test_wrong_env_var_does_not_fall_back_to_path(monkeypatch, tmp_path):
    monkeypatch.setenv(calculix.CCX_ENV_VAR, str(tmp_path / "missing.exe"))
    monkeypatch.setattr(calculix.shutil, "which", lambda name: "/usr/bin/ccx")
    assert calculix.find_ccx() is None


def test_path_is_used_without_env_var(monkeypatch):
    monkeypatch.delenv(calculix.CCX_ENV_VAR, raising=False)
    monkeypatch.setattr(calculix.shutil, "which", lambda name: "/usr/bin/ccx")
    assert calculix.find_ccx() == "/usr/bin/ccx"


def test_version_is_parsed_despite_exit_code_201(monkeypatch):
    monkeypatch.setattr(calculix.subprocess, "run", fake_run("This is Version 2.24\n", 201))
    assert calculix.ccx_version("ccx") == "2.24"


def test_missing_version_raises(monkeypatch):
    monkeypatch.setattr(calculix.subprocess, "run", fake_run("segmentation fault", 139))
    with pytest.raises(SolverError, match="no version"):
        calculix.ccx_version("ccx")


def test_unrunnable_executable_raises(tmp_path):
    with pytest.raises(SolverError, match="could not run"):
        calculix.ccx_version(str(tmp_path / "missing"))


@pytest.mark.solver
def test_real_ccx_reports_a_version(ccx_path):
    assert calculix.ccx_version(ccx_path)[0].isdigit()
