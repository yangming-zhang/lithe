"""Hand-written lexer for Lithe.

Turns source text into a flat list of tokens. Tracks line numbers, skips
``//`` line comments and ``/* */`` block comments, and understands string
escapes.
"""

from .tokens import Token, T, KEYWORDS
from .errors import LexError


_TWO_CHAR = {
    "==": T.EQ,
    "!=": T.NEQ,
    "<=": T.LTE,
    ">=": T.GTE,
}

_ONE_CHAR = {
    "(": T.LPAREN,
    ")": T.RPAREN,
    "{": T.LBRACE,
    "}": T.RBRACE,
    "[": T.LBRACKET,
    "]": T.RBRACKET,
    ",": T.COMMA,
    ";": T.SEMICOLON,
    "+": T.PLUS,
    "-": T.MINUS,
    "*": T.STAR,
    "/": T.SLASH,
    "%": T.PERCENT,
    "!": T.BANG,
    "=": T.ASSIGN,
    "<": T.LT,
    ">": T.GT,
}

_ESCAPES = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    '"': '"',
    "\\": "\\",
    "0": "\0",
}


class Lexer:
    def __init__(self, source):
        self.src = source
        self.pos = 0
        self.line = 1
        self.tokens = []

    def _peek(self, offset=0):
        i = self.pos + offset
        return self.src[i] if i < len(self.src) else ""

    def _advance(self):
        ch = self.src[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
        return ch

    def _add(self, type_, lexeme, literal=None):
        self.tokens.append(Token(type_, lexeme, literal, self.line))

    def tokenize(self):
        while self.pos < len(self.src):
            self._scan_token()
        self.tokens.append(Token(T.EOF, "", None, self.line))
        return self.tokens

    def _scan_token(self):
        ch = self._peek()

        # whitespace
        if ch in " \t\r\n":
            self._advance()
            return

        # comments
        if ch == "/" and self._peek(1) == "/":
            while self._peek() and self._peek() != "\n":
                self._advance()
            return
        if ch == "/" and self._peek(1) == "*":
            self._block_comment()
            return

        if ch == '"':
            self._string()
            return

        if ch.isdigit():
            self._number()
            return

        if ch.isalpha() or ch == "_":
            self._identifier()
            return

        # two-char operators before one-char
        pair = ch + self._peek(1)
        if pair in _TWO_CHAR:
            self._advance()
            self._advance()
            self._add(_TWO_CHAR[pair], pair)
            return

        if ch in _ONE_CHAR:
            self._advance()
            self._add(_ONE_CHAR[ch], ch)
            return

        raise LexError(f"unexpected character {ch!r}", self.line)

    def _block_comment(self):
        start_line = self.line
        self._advance()  # /
        self._advance()  # *
        depth = 1
        while depth > 0:
            if not self._peek():
                raise LexError("unterminated block comment", start_line)
            if self._peek() == "/" and self._peek(1) == "*":
                self._advance(); self._advance(); depth += 1
            elif self._peek() == "*" and self._peek(1) == "/":
                self._advance(); self._advance(); depth -= 1
            else:
                self._advance()

    def _string(self):
        start_line = self.line
        self._advance()  # opening quote
        out = []
        while self._peek() != '"':
            if not self._peek():
                raise LexError("unterminated string", start_line)
            ch = self._advance()
            if ch == "\\":
                esc = self._advance()
                if esc not in _ESCAPES:
                    raise LexError(f"invalid escape '\\{esc}'", self.line)
                out.append(_ESCAPES[esc])
            else:
                out.append(ch)
        self._advance()  # closing quote
        self._add(T.STRING, '"..."', "".join(out))

    def _number(self):
        start = self.pos
        while self._peek().isdigit():
            self._advance()
        if self._peek() == "." and self._peek(1).isdigit():
            self._advance()
            while self._peek().isdigit():
                self._advance()
        lexeme = self.src[start:self.pos]
        self._add(T.NUMBER, lexeme, float(lexeme))

    def _identifier(self):
        start = self.pos
        while self._peek().isalnum() or self._peek() == "_":
            self._advance()
        lexeme = self.src[start:self.pos]
        self._add(KEYWORDS.get(lexeme, T.IDENT), lexeme)


def tokenize(source):
    return Lexer(source).tokenize()
