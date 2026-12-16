from fe_autopipe import cli, doctor
from fe_autopipe.backends import calculix
from fe_autopipe.backends.base import SolverError


def test_doctor_passes_when_everything_is_present(monkeypatch, capsys):
    monkeypatch.setattr(calculix, "find_ccx", lambda: "ccx")
    monkeypatch.setattr(calculix, "ccx_version", lambda path: "2.24")
    assert cli.main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "ccx" in out and "2.24" in out and "FAIL" not in out


def test_doctor_fails_without_ccx(monkeypatch, capsys):
    monkeypatch.setattr(calculix, "find_ccx", lambda: None)
    assert cli.main(["doctor"]) == 1
    assert "FAIL  ccx" in capsys.readouterr().out


def test_broken_ccx_is_reported(monkeypatch):
    def broken(path):
        raise SolverError("boom")

    monkeypatch.setattr(calculix, "find_ccx", lambda: "ccx")
    monkeypatch.setattr(calculix, "ccx_version", broken)
    assert doctor.check_ccx() == doctor.Check("ccx", False, "boom")


def test_missing_package_is_reported():
    assert not doctor.check_package("no-such-package", "no_such_package").ok


def test_cli_without_a_command_prints_help(capsys):
    assert cli.main([]) == 0
    assert "doctor" in capsys.readouterr().out
