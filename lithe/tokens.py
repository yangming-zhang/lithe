"""Token definitions for the Lithe lexer."""

from dataclasses import dataclass
from typing import Any


class T:
    """Token type tags. Plain strings keep tracebacks and dumps readable."""

    # literals
    NUMBER = "NUMBER"
    STRING = "STRING"
    IDENT = "IDENT"

    # single-character punctuation
    LPAREN = "("
    RPAREN = ")"
    LBRACE = "{"
    RBRACE = "}"
    LBRACKET = "["
    RBRACKET = "]"
    COMMA = ","
    SEMICOLON = ";"

    # operators
    PLUS = "+"
    MINUS = "-"
    STAR = "*"
    SLASH = "/"
    PERCENT = "%"
    BANG = "!"
    ASSIGN = "="
    EQ = "=="
    NEQ = "!="
    LT = "<"
    LTE = "<="
    GT = ">"
    GTE = ">="

    # keywords
    LET = "let"
    FN = "fn"
    IF = "if"
    ELSE = "else"
    WHILE = "while"
    FOR = "for"
    IN = "in"
    RETURN = "return"
    AND = "and"
    OR = "or"
    TRUE = "true"
    FALSE = "false"
    NIL = "nil"

    EOF = "EOF"


KEYWORDS = {
    "let": T.LET,
    "fn": T.FN,
    "if": T.IF,
    "else": T.ELSE,
    "while": T.WHILE,
    "for": T.FOR,
    "in": T.IN,
    "return": T.RETURN,
    "and": T.AND,
    "or": T.OR,
    "true": T.TRUE,
    "false": T.FALSE,
    "nil": T.NIL,
}


@dataclass
class Token:
    type: str
    lexeme: str
    literal: Any
    line: int

    def __repr__(self):
        if self.literal is not None:
            return f"Token({self.type}, {self.lexeme!r}, {self.literal!r}, line={self.line})"
        return f"Token({self.type}, {self.lexeme!r}, line={self.line})"
