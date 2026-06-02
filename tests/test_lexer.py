import unittest

from lithe.lexer import tokenize
from lithe.tokens import T
from lithe.errors import LexError


def types(src):
    return [t.type for t in tokenize(src)]


class LexerTest(unittest.TestCase):
    def test_numbers_and_operators(self):
        self.assertEqual(
            types("1 + 2.5 * 3"),
            [T.NUMBER, T.PLUS, T.NUMBER, T.STAR, T.NUMBER, T.EOF],
        )

    def test_number_literal_value(self):
        toks = tokenize("42.5")
        self.assertEqual(toks[0].literal, 42.5)

    def test_two_char_operators(self):
        self.assertEqual(
            types("a == b != c <= d >= e"),
            [T.IDENT, T.EQ, T.IDENT, T.NEQ, T.IDENT, T.LTE,
             T.IDENT, T.GTE, T.IDENT, T.EOF],
        )

    def test_keywords_vs_identifiers(self):
        toks = tokenize("let x fn while forge")
        self.assertEqual(toks[0].type, T.LET)
        self.assertEqual(toks[1].type, T.IDENT)
        self.assertEqual(toks[2].type, T.FN)
        self.assertEqual(toks[3].type, T.WHILE)
        # "forge" starts with "for" but must not be tokenized as the keyword
        self.assertEqual(toks[4].type, T.IDENT)

    def test_string_with_escapes(self):
        toks = tokenize(r'"line\nbreak\ttab"')
        self.assertEqual(toks[0].literal, "line\nbreak\ttab")

    def test_line_tracking(self):
        toks = tokenize("a\n\nb")
        self.assertEqual(toks[0].line, 1)
        self.assertEqual(toks[1].line, 3)

    def test_line_comment_skipped(self):
        self.assertEqual(types("1 // ignored\n+ 2"),
                         [T.NUMBER, T.PLUS, T.NUMBER, T.EOF])

    def test_block_comment_skipped(self):
        self.assertEqual(types("1 /* a\nb */ + 2"),
                         [T.NUMBER, T.PLUS, T.NUMBER, T.EOF])

    def test_nested_block_comment(self):
        self.assertEqual(types("/* a /* b */ c */ 1"),
                         [T.NUMBER, T.EOF])

    def test_unterminated_string_errors(self):
        with self.assertRaises(LexError):
            tokenize('"no closing quote')

    def test_unexpected_char_errors(self):
        with self.assertRaises(LexError):
            tokenize("a @ b")


if __name__ == "__main__":
    unittest.main()
