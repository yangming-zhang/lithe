"""Command-line entry point: ``lithe [script.li]``.

No argument starts a REPL. The REPL echoes the value of bare expressions so
you can use it as a calculator (``1 + 2`` prints ``3``) while still accepting
full statements (``let x = 5;``).
"""

import sys

from . import __version__
from .lexer import tokenize
from .parser import Parser
from .interpreter import Interpreter, stringify
from .errors import LitheError


def run_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            source = f.read()
    except OSError as e:
        print(f"lithe: cannot open {path}: {e}", file=sys.stderr)
        return 66

    interp = Interpreter()
    try:
        statements = Parser(tokenize(source)).parse()
        interp.interpret(statements)
    except LitheError as e:
        print(e, file=sys.stderr)
        return 65
    return 0


def repl():
    print(f"Lithe {__version__}  --  type Ctrl-D (Ctrl-Z on Windows) then Enter to exit")
    interp = Interpreter()
    while True:
        try:
            line = input("lithe> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not line.strip():
            continue

        try:
            tokens = tokenize(line)
            # Try to treat the line as a single expression so we can echo it.
            expr = _try_expression(tokens)
            if expr is not None:
                value = interp.evaluate(expr)
                if value is not None:
                    print(stringify(value, quote_strings=True))
            else:
                statements = Parser(tokens).parse()
                interp.interpret(statements)
        except LitheError as e:
            print(e, file=sys.stderr)


def _try_expression(tokens):
    """Return an expression node if the tokens are exactly one expression."""
    parser = Parser(tokens)
    try:
        return parser.parse_expression_only()
    except LitheError:
        return None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)

    if argv and argv[0] in ("--version", "-v"):
        print(f"lithe {__version__}")
        return 0
    if argv and argv[0] in ("--help", "-h"):
        print("usage: lithe [script.li]\n\n"
              "  with no argument, starts an interactive REPL")
        return 0

    if not argv:
        repl()
        return 0

    return run_file(argv[0])


if __name__ == "__main__":
    sys.exit(main())
