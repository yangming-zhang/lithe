"""Lithe: a small scripting language implemented in pure Python.

Public helpers:
    run_source(src)  -> execute a program string
    run_file(path)   -> execute a .li file
"""

from .lexer import tokenize
from .parser import Parser
from .interpreter import Interpreter
from .errors import LitheError

__version__ = "0.1.0"

__all__ = ["tokenize", "Parser", "Interpreter", "LitheError", "run_source", "run_file", "__version__"]


def run_source(src, interpreter=None):
    """Tokenize, parse and execute a program string.

    Raises LitheError on any lex/parse/runtime problem.
    """
    interp = interpreter or Interpreter()
    tokens = tokenize(src)
    statements = Parser(tokens).parse()
    interp.interpret(statements)
    return interp


def run_file(path):
    with open(path, encoding="utf-8") as f:
        return run_source(f.read())
