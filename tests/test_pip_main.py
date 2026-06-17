from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest


def load_pip_main_module() -> types.ModuleType:
    module = types.ModuleType("fake_uv_pip_test_main")
    source = (
        Path(__file__).resolve().parents[1]
        / "fake_uv_pip_shim"
        / "_shadow"
        / "pip"
        / "__main__.py"
    )
    exec(source.read_text(), module.__dict__)
    return module


def run_pip_main(monkeypatch: pytest.MonkeyPatch, args: list[str]) -> list[str]:
    module = load_pip_main_module()
    exec_args = None

    def execvp(_file: str, argv: list[str]) -> None:
        nonlocal exec_args
        exec_args = argv

    monkeypatch.setattr(module.shutil, "which", lambda name: f"/bin/{name}")
    monkeypatch.setattr(module.os, "execvp", execvp)
    monkeypatch.setattr(sys, "argv", ["pip", *args])

    module.main()

    assert exec_args is not None
    return exec_args


def read_excludes_file(args: list[str]) -> str:
    excludes_index = args.index("--excludes")
    return Path(args[excludes_index + 1]).read_text()


def test_install_adds_current_python(monkeypatch: pytest.MonkeyPatch) -> None:
    assert run_pip_main(monkeypatch, ["install", "rich"]) == [
        "/bin/uv",
        "pip",
        "install",
        "--python",
        sys.executable,
        "rich",
    ]


def test_install_drops_upgrade_strategy_space_form(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert run_pip_main(
        monkeypatch,
        [
            "install",
            "-r",
            "requirements-examples.txt",
            "--extra-index-url",
            "https://download.pytorch.org/whl/test/cpu",
            "--upgrade-strategy",
            "only-if-needed",
        ],
    ) == [
        "/bin/uv",
        "pip",
        "install",
        "--python",
        sys.executable,
        "-r",
        "requirements-examples.txt",
        "--extra-index-url",
        "https://download.pytorch.org/whl/test/cpu",
        "--index-strategy",
        "unsafe-best-match",
    ]


def test_install_drops_upgrade_strategy_equals_form(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert run_pip_main(
        monkeypatch,
        ["install", "--upgrade-strategy=eager", "optimum[onnx]"],
    ) == [
        "/bin/uv",
        "pip",
        "install",
        "--python",
        sys.executable,
        "optimum[onnx]",
    ]


def test_install_keeps_explicit_index_strategy(monkeypatch: pytest.MonkeyPatch) -> None:
    assert run_pip_main(
        monkeypatch,
        [
            "install",
            "rich",
            "--extra-index-url",
            "https://download.pytorch.org/whl/test/cpu",
            "--index-strategy",
            "first-index",
        ],
    ) == [
        "/bin/uv",
        "pip",
        "install",
        "--python",
        sys.executable,
        "rich",
        "--extra-index-url",
        "https://download.pytorch.org/whl/test/cpu",
        "--index-strategy",
        "first-index",
    ]


def test_upgrade_strategy_requires_value(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(SystemExit, match="--upgrade-strategy requires an argument"):
        run_pip_main(monkeypatch, ["install", "--upgrade-strategy"])


def test_upgrade_strategy_rejects_unknown_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(
        SystemExit,
        match="unsupported --upgrade-strategy value: newest",
    ):
        run_pip_main(monkeypatch, ["install", "--upgrade-strategy", "newest"])


def test_non_install_commands_keep_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    assert run_pip_main(
        monkeypatch,
        ["list", "--format", "freeze", "--disable-pip-version-check"],
    ) == [
        "/bin/uv",
        "pip",
        "list",
        "--python",
        sys.executable,
        "--format",
        "freeze",
    ]


def test_console_script_import_path_routes_to_same_main() -> None:
    source = (
        Path(__file__).resolve().parents[1]
        / "fake_uv_pip_shim"
        / "_shadow"
        / "pip"
        / "_internal"
        / "cli"
        / "main.py"
    )
    assert "from pip.__main__ import main" in source.read_text()


def test_install_adds_excludes_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_UV_PIP_EXCLUDE", "transformers, optimum-executorch fake-uv-pip")

    args = run_pip_main(monkeypatch, ["install", "-r", "requirements.txt"])

    assert args[:7] == [
        "/bin/uv",
        "pip",
        "install",
        "--python",
        sys.executable,
        "-r",
        "requirements.txt",
    ]
    assert read_excludes_file(args) == "transformers\noptimum-executorch\nfake-uv-pip\n"


def test_install_keeps_explicit_excludes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_UV_PIP_EXCLUDE", "transformers")

    assert run_pip_main(
        monkeypatch,
        ["install", "-r", "requirements.txt", "--excludes", "existing.txt"],
    ) == [
        "/bin/uv",
        "pip",
        "install",
        "--python",
        sys.executable,
        "-r",
        "requirements.txt",
        "--excludes",
        "existing.txt",
    ]
