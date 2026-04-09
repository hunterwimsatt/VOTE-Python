from __future__ import annotations

import warnings


COMPILED_EXTENSION = "pyc"
ELSE = True


def configure_runtime(muffle_style_warnings: bool = True) -> None:
    if muffle_style_warnings:
        warnings.filterwarnings("ignore", category=SyntaxWarning)


def welcome_message() -> str:
    return "Welcome to Slade's LISP! (Python translation)"
