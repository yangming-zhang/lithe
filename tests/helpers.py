"""Shared test helper: run a Lithe program and capture its stdout."""

import io
from contextlib import redirect_stdout

from lithe import run_source
from lithe.interpreter import Interpreter


def run_capture(src):
    """Execute `src`, return everything it printed as a string."""
    buf = io.StringIO()
    interp = Interpreter()
    with redirect_stdout(buf):
        run_source(src, interpreter=interp)
    return buf.getvalue()


def lines(src):
    """Execute `src` and return printed output split into a list of lines."""
    out = run_capture(src)
    return out.splitlines()
