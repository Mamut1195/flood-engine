"""V-02 checks that importing production namespaces performs no application I/O."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "src"
PACKAGE_ROOT = SOURCE_ROOT / "flood_engine"

IMPORT_PROBE = r"""
from __future__ import annotations

import builtins
import importlib
import os
import pathlib
import socket
import subprocess
import sys


# Pydantic's first model construction initializes dependency/stdlib modules.
# In the current supported stack that path includes zoneinfo -> sysconfig,
# whose startup behavior checks PYTHONUSERBASE.  Warm that dependency
# initialization before installing the guards.  The guards below also delegate
# calls whose immediate owner is outside flood_engine; this is provenance-based
# and does not allowlist dependency names or paths.
from pydantic import BaseModel


class _DependencyWarmupModel(BaseModel):
    marker: str


_ORIGINAL_OPEN = builtins.open
_ORIGINAL_PATH_METHODS = {
    "open": pathlib.Path.open,
    "read_bytes": pathlib.Path.read_bytes,
    "read_text": pathlib.Path.read_text,
    "write_bytes": pathlib.Path.write_bytes,
    "write_text": pathlib.Path.write_text,
    "mkdir": pathlib.Path.mkdir,
    "unlink": pathlib.Path.unlink,
    "rename": pathlib.Path.rename,
    "replace": pathlib.Path.replace,
    "iterdir": pathlib.Path.iterdir,
    "glob": pathlib.Path.glob,
    "rglob": pathlib.Path.rglob,
}
_ORIGINAL_SOCKET_METHODS = {
    "socket": socket.socket,
    "create_connection": socket.create_connection,
    "create_server": socket.create_server,
    "getaddrinfo": socket.getaddrinfo,
}
_ORIGINAL_SUBPROCESS_METHODS = {
    "Popen": subprocess.Popen,
    "run": subprocess.run,
    "call": subprocess.call,
    "check_call": subprocess.check_call,
    "check_output": subprocess.check_output,
}
_ORIGINAL_ENVIRONMENT = os.environ
_ORIGINAL_OS_METHODS = {
    "getenv": os.getenv,
    "putenv": os.putenv,
    "unsetenv": os.unsetenv,
    "system": os.system,
    "popen": os.popen,
}


def _is_flood_engine_frame(frame: object) -> bool:
    module_name = getattr(frame, "f_globals", {}).get("__name__", "")
    return module_name == "flood_engine" or module_name.startswith("flood_engine.")


def _production_is_immediate_caller() -> bool:
    # Identify the first caller outside the probe's own wrapper frames.
    frame = sys._getframe(1)
    while frame is not None and getattr(frame.f_code, "co_filename", "") == "<string>":
        frame = frame.f_back
    return _is_flood_engine_frame(frame)


def _guarded_call(
    original: object,
    operation: str,
    *args: object,
    **kwargs: object,
) -> object:
    if _production_is_immediate_caller():
        raise AssertionError(
            f"production import attempted guarded {operation} side effect"
        )
    return original(*args, **kwargs)  # type: ignore[operator]


def guarded_open(*args: object, **kwargs: object) -> object:
    return _guarded_call(
        _ORIGINAL_OPEN,
        "filesystem",
        *args,
        **kwargs,
    )


def guarded_path_method(
    method_name: str, *args: object, **kwargs: object
) -> object:
    return _guarded_call(
        _ORIGINAL_PATH_METHODS[method_name],
        "filesystem",
        *args,
        **kwargs,
    )


def guarded_socket_method(
    method_name: str, *args: object, **kwargs: object
) -> object:
    return _guarded_call(
        _ORIGINAL_SOCKET_METHODS[method_name],
        "network",
        *args,
        **kwargs,
    )


def guarded_subprocess_method(
    method_name: str, *args: object, **kwargs: object
) -> object:
    return _guarded_call(
        _ORIGINAL_SUBPROCESS_METHODS[method_name],
        "subprocess",
        *args,
        **kwargs,
    )


def guarded_getenv(key: str, default: object = None) -> object:
    if _production_is_immediate_caller():
        raise AssertionError(
            f"production import read environment variable {key!r}"
        )
    return _ORIGINAL_ENVIRONMENT.get(key, default)


def guarded_os_method(
    method_name: str, *args: object, **kwargs: object
) -> object:
    return _guarded_call(
        _ORIGINAL_OS_METHODS[method_name],
        "environment/process",
        *args,
        **kwargs,
    )


class ForbiddenEnvironment(dict[str, str]):
    def __getitem__(self, key: str) -> str:
        self._reject_if_production(key)
        return super().__getitem__(key)

    def get(self, key: str, default: object = None) -> object:
        self._reject_if_production(key)
        return super().get(key, default)

    def _reject_if_production(self, key: object = "<environment>") -> None:
        if _production_is_immediate_caller():
            raise AssertionError(f"production import read environment variable {key!r}")

    def __contains__(self, key: object) -> bool:
        self._reject_if_production(key)
        return super().__contains__(key)

    def __iter__(self):
        self._reject_if_production()
        return super().__iter__()

    def keys(self):
        self._reject_if_production()
        return super().keys()

    def items(self):
        self._reject_if_production()
        return super().items()

    def values(self):
        self._reject_if_production()
        return super().values()

    def copy(self):
        self._reject_if_production()
        return super().copy()

    def __setitem__(self, key: str, value: str) -> None:
        self._reject_if_production(key)
        super().__setitem__(key, value)

    def __delitem__(self, key: str) -> None:
        self._reject_if_production(key)
        super().__delitem__(key)

    def pop(self, key: str, default: object = None) -> object:
        self._reject_if_production(key)
        return super().pop(key, default)

    def popitem(self):
        self._reject_if_production()
        return super().popitem()

    def clear(self) -> None:
        self._reject_if_production()
        super().clear()

    def update(self, *args: object, **kwargs: str) -> None:
        self._reject_if_production()
        super().update(*args, **kwargs)

    def setdefault(self, key: str, default: str | None = None) -> str | None:
        self._reject_if_production(key)
        return super().setdefault(key, default)


builtins.open = guarded_open
pathlib.Path.open = lambda *args, **kwargs: guarded_path_method(
    "open", *args, **kwargs
)
pathlib.Path.read_bytes = lambda *args, **kwargs: guarded_path_method(
    "read_bytes", *args, **kwargs
)
pathlib.Path.read_text = lambda *args, **kwargs: guarded_path_method(
    "read_text", *args, **kwargs
)
pathlib.Path.write_bytes = lambda *args, **kwargs: guarded_path_method(
    "write_bytes", *args, **kwargs
)
pathlib.Path.write_text = lambda *args, **kwargs: guarded_path_method(
    "write_text", *args, **kwargs
)
pathlib.Path.mkdir = lambda *args, **kwargs: guarded_path_method(
    "mkdir", *args, **kwargs
)
pathlib.Path.unlink = lambda *args, **kwargs: guarded_path_method(
    "unlink", *args, **kwargs
)
pathlib.Path.rename = lambda *args, **kwargs: guarded_path_method(
    "rename", *args, **kwargs
)
pathlib.Path.replace = lambda *args, **kwargs: guarded_path_method(
    "replace", *args, **kwargs
)
pathlib.Path.iterdir = lambda *args, **kwargs: guarded_path_method(
    "iterdir", *args, **kwargs
)
pathlib.Path.glob = lambda *args, **kwargs: guarded_path_method(
    "glob", *args, **kwargs
)
pathlib.Path.rglob = lambda *args, **kwargs: guarded_path_method(
    "rglob", *args, **kwargs
)
socket.socket = lambda *args, **kwargs: guarded_socket_method(
    "socket", *args, **kwargs
)
socket.create_connection = lambda *args, **kwargs: guarded_socket_method(
    "create_connection", *args, **kwargs
)
socket.create_server = lambda *args, **kwargs: guarded_socket_method(
    "create_server", *args, **kwargs
)
socket.getaddrinfo = lambda *args, **kwargs: guarded_socket_method(
    "getaddrinfo", *args, **kwargs
)
subprocess.Popen = lambda *args, **kwargs: guarded_subprocess_method(
    "Popen", *args, **kwargs
)
subprocess.run = lambda *args, **kwargs: guarded_subprocess_method(
    "run", *args, **kwargs
)
subprocess.call = lambda *args, **kwargs: guarded_subprocess_method(
    "call", *args, **kwargs
)
subprocess.check_call = lambda *args, **kwargs: guarded_subprocess_method(
    "check_call", *args, **kwargs
)
subprocess.check_output = lambda *args, **kwargs: guarded_subprocess_method(
    "check_output", *args, **kwargs
)
os.getenv = guarded_getenv
os.putenv = lambda *args, **kwargs: guarded_os_method("putenv", *args, **kwargs)
os.unsetenv = lambda *args, **kwargs: guarded_os_method(
    "unsetenv", *args, **kwargs
)
os.system = lambda *args, **kwargs: guarded_os_method("system", *args, **kwargs)
os.popen = lambda *args, **kwargs: guarded_os_method("popen", *args, **kwargs)
os.environ = ForbiddenEnvironment(_ORIGINAL_ENVIRONMENT)

for module_name in __import__("sys").argv[1:]:
    importlib.import_module(module_name)

print(f"imported={len(__import__('sys').argv[1:])}")
"""


def _production_module_names() -> list[str]:
    module_names = []
    for source_file in PACKAGE_ROOT.rglob("*.py"):
        relative = source_file.relative_to(SOURCE_ROOT).with_suffix("")
        module_names.append(".".join(relative.parts).removesuffix(".__init__"))
    return sorted(module_names, key=lambda name: (name.count("."), name))


def test_all_production_namespaces_import_without_runtime_io() -> None:
    result = _run_import_probe(SOURCE_ROOT, _production_module_names())

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("imported=")


def _run_import_probe(
    source_root: Path, module_names: list[str]
) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(source_root)

    return subprocess.run(
        [sys.executable, "-c", IMPORT_PROBE, *module_names],
        cwd=PROJECT_ROOT,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize(
    ("side_effect_name", "malicious_source"),
    [
        (
            "filesystem",
            "from pathlib import Path\n"
            "Path('flood-engine-malicious-input').read_text()\n",
        ),
        (
            "network",
            "import socket\nsocket.create_connection(('127.0.0.1', 9))\n",
        ),
        (
            "subprocess",
            "import subprocess\nsubprocess.run(['flood-engine-malicious-command'])\n",
        ),
        (
            "environment",
            "import os\nos.environ.get('FLOOD_ENGINE_MALICIOUS_IMPORT')\n",
        ),
    ],
    ids=["filesystem", "network", "subprocess", "environment"],
)
def test_probe_rejects_guarded_side_effect_from_simulated_flood_engine(
    tmp_path: Path,
    side_effect_name: str,
    malicious_source: str,
) -> None:
    # Keep the strict guards effective for production-originated calls.
    package_root = tmp_path / "flood_engine"
    package_root.mkdir()
    (package_root / "__init__.py").write_text("", encoding="utf-8")
    (package_root / "malicious.py").write_text(malicious_source, encoding="utf-8")

    result = _run_import_probe(tmp_path, ["flood_engine.malicious"])

    assert result.returncode != 0, (
        f"the {side_effect_name} guard did not reject simulated production I/O:\n"
        f"{result.stdout}{result.stderr}"
    )
    assert "production import " in result.stderr
    assert side_effect_name in result.stderr


def test_import_linter_executable_is_available_for_architecture_harness() -> None:
    assert shutil.which("lint-imports") is not None
