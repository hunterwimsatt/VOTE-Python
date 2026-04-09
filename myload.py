from __future__ import annotations

import importlib
import importlib.util
import py_compile
from pathlib import Path
from types import ModuleType


def recompile_if_source_is_newer(source_file: str | Path, object_file: str | Path) -> bool:
    source_path = Path(source_file)
    object_path = Path(object_file)
    if not source_path.exists() or not object_path.exists():
        return False
    if source_path.stat().st_mtime <= object_path.stat().st_mtime:
        return False
    py_compile.compile(str(source_path), cfile=str(object_path), doraise=False)
    return True


def my_compile_file(directory: str | Path, filename: str) -> Path:
    directory_path = Path(directory)
    source_path = directory_path / filename
    if source_path.suffix != ".py":
        source_path = source_path.with_suffix(".py")
    py_compile.compile(str(source_path), doraise=True)
    return source_path


def my_load(directory: str | Path, filename: str) -> ModuleType:
    directory_path = Path(directory)
    candidate = directory_path / filename

    if candidate.suffix == ".py":
        source_path = candidate
    else:
        source_path = candidate.with_suffix(".py")

    if source_path.exists():
        module_name = source_path.stem
        spec = importlib.util.spec_from_file_location(module_name, source_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load module from {source_path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    module_name = filename.replace("-", "_")
    return importlib.import_module(module_name)
