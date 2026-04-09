from __future__ import annotations

import importlib
import py_compile
from pathlib import Path


DEFAULT_ENGLISH = True

LISP_UTILS_FILES = [
    "generics",
    "copy",
    "io",
    "ionew",
    "macros",
    "object_hash",
    "props",
    "new_utils",
    "spell",
    "output",
    "run-time",
    "tables",
]

PYTHON_UTILS_MODULE_MAP = {
    "copy": "utils.copying",
    "object_hash": "utils.object_hash",
    "run-time": "utils.runtime",
    "tables": "utils.tables",
    "io": "utils.io_utils",
    "new_utils": "utils.utils",
}


def my_load_files(module_names: list[str]) -> dict[str, str]:
    loaded: dict[str, str] = {}
    for name in module_names:
        module_path = PYTHON_UTILS_MODULE_MAP.get(name)
        if not module_path:
            continue
        importlib.import_module(module_path)
        loaded[name] = module_path
    return loaded


def my_compile_files(directory: str | Path, files: list[str]) -> list[Path]:
    directory_path = Path(directory)
    compiled: list[Path] = []
    for file_name in files:
        target = directory_path / file_name
        if target.suffix != ".py":
            target = target.with_suffix(".py")
        if target.exists():
            py_compile.compile(str(target), doraise=True)
            compiled.append(target)
    return compiled


def load_utils() -> dict[str, str]:
    return my_load_files(LISP_UTILS_FILES)
