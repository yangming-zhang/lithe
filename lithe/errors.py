"""Error types for the Lithe interpreter.

Every error carries the source line it occurred on so the REPL and the file
runner can show a useful message instead of a Python traceback.
"""


class LitheError(Exception):
    label = "Error"

    def __init__(self, message, line):
        super().__init__(message)
        self.message = message
        self.line = line

    def __str__(self):
        if self.line is None:
            return f"{self.label}: {self.message}"
        return f"[line {self.line}] {self.label}: {self.message}"


class LexError(LitheError):
    label = "Syntax error"


class ParseError(LitheError):
    label = "Syntax error"


class RuntimeError_(LitheError):
    # trailing underscore so we don't shadow the builtin RuntimeError
    label = "Runtime error"
