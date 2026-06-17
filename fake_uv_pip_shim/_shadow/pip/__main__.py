from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile


ENV_COMMANDS = {
    "check",
    "freeze",
    "install",
    "list",
    "show",
    "sync",
    "tree",
    "uninstall",
}

PIP_NOOPS = {
    "--disable-pip-version-check",
    "--no-python-version-warning",
}

PIP_INSTALL_VALUE_OPTIONS = {
    "--upgrade-strategy",
}

PIP_INSTALL_IGNORED_OPTION_VALUES = {
    "--upgrade-strategy": {"only-if-needed", "eager"},
}


def _has_option(args: list[str], option: str) -> bool:
    return any(arg == option or arg.startswith(f"{option}=") for arg in args)


def _env_excludes() -> list[str]:
    value = os.environ.get("FAKE_UV_PIP_EXCLUDE", "")
    packages = []
    for item in value.replace(",", " ").replace(";", " ").split():
        package = item.strip()
        if package and not package.startswith("#"):
            packages.append(package)
    return packages


def _write_excludes_file(packages: list[str]) -> str:
    fd, path = tempfile.mkstemp(prefix="fake-uv-pip-excludes-", suffix=".txt")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write("\n".join(packages))
        handle.write("\n")
    return path


def _uv_version() -> str:
    uv = shutil.which("uv")
    if uv is None:
        return "fake-uv-pip: uv executable not found"
    result = subprocess.run([uv, "--version"], text=True, stdout=subprocess.PIPE)
    return result.stdout.strip()


def _translate_pip_args(command: str, args: list[str]) -> list[str]:
    if command != "install":
        return args

    translated = []
    index = 0
    use_pip_index_semantics = _has_option(args, "--extra-index-url") and not _has_option(
        args, "--index-strategy"
    )

    while index < len(args):
        arg = args[index]

        option, has_equals, value = arg.partition("=")
        if option in PIP_INSTALL_VALUE_OPTIONS:
            if not has_equals:
                index += 1
                if index >= len(args):
                    raise SystemExit(f"fake-uv-pip: {option} requires an argument")
                value = args[index]
            if value not in PIP_INSTALL_IGNORED_OPTION_VALUES[option]:
                raise SystemExit(f"fake-uv-pip: unsupported {option} value: {value}")
            index += 1
            continue

        translated.append(arg)
        index += 1

    if use_pip_index_semantics:
        translated.extend(["--index-strategy", "unsafe-best-match"])

    excluded_packages = _env_excludes()
    if excluded_packages and not _has_option(translated, "--excludes"):
        translated.extend(["--excludes", _write_excludes_file(excluded_packages)])

    return translated


def main() -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("fake-uv-pip: uv executable not found on PATH")

    args = [arg for arg in sys.argv[1:] if arg not in PIP_NOOPS]
    if args in ([], ["--help"], ["-h"]):
        os.execvp(uv, [uv, "pip", "--help"])
    if args in (["--version"], ["-V"]):
        print(f"pip routed by fake-uv-pip to {_uv_version()}")
        return

    command_index = next(
        (index for index, arg in enumerate(args) if not arg.startswith("-")),
        None,
    )
    if command_index is None:
        os.execvp(uv, [uv, "pip", *args])

    command = args[command_index]
    uv_args = [uv, "pip", *args[: command_index + 1]]
    if command in ENV_COMMANDS:
        uv_args.extend(["--python", sys.executable])
    uv_args.extend(_translate_pip_args(command, args[command_index + 1 :]))
    os.execvp(uv, uv_args)


if __name__ == "__main__":
    main()
