# fake-uv-pip

A local package that shadows `python -m pip` and routes it to `uv pip`.

## How it works

A `.pth` hook placed in the target environment's site-packages puts a bundled
shadow `pip` module first on `sys.path`. When anything runs `python -m pip`, the
shadow module translates the arguments and `exec`s `uv pip` instead. The real
`pip` package files are never overwritten.

## Install

Install it into an environment that has standard build tooling:

```bash
uv pip install -e . --python /path/to/venv/bin/python --no-build-isolation
```

For editable installs, activate the shim with a `.pth` file in the target
environment's site-packages directory:

```bash
python - <<'PY'
from pathlib import Path
import site

Path(site.getsitepackages()[0], "fake_uv_pip.pth").write_text(
    "import fake_uv_pip_shim; fake_uv_pip_shim.install()\n"
)
PY
```

## Usage

```bash
python -m pip install rich
```

executes:

```bash
uv pip install --python /path/to/python rich
```

### Index strategy

When `pip install` uses `--extra-index-url`, the shim adds uv's
`--index-strategy unsafe-best-match` unless an index strategy was already
provided. This matches pip's behavior of considering all configured indexes.

### Excluding locally managed packages

To protect editable checkouts or other locally managed packages from requirement
files, set `FAKE_UV_PIP_EXCLUDE` to a comma- or space-separated package list:

```bash
export FAKE_UV_PIP_EXCLUDE="transformers optimum-executorch fake-uv-pip"
```

For `pip install`, the shim converts that list into uv's `--excludes` file. An
explicit `--excludes` argument still wins.

## Development

Run the tests with:

```bash
uv run --with pytest python -m pytest
```

## License

[MIT](LICENSE)
