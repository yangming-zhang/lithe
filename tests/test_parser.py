import unittest

from lithe import ast
from lithe.lexer import tokenize
from lithe.parser import Parser
from lithe.errors import ParseError


def parse(src):
    return Parser(tokenize(src)).parse()


def parse_expr(src):
    # `src` is an expression with no trailing semicolon
    return Parser(tokenize(src)).parse_expression_only()


class ParserTest(unittest.TestCase):
    def test_precedence_mul_over_add(self):
        # 1 + 2 * 3  ==>  (1 + (2 * 3))
        expr = parse_expr("1 + 2 * 3")
        self.assertIsInstance(expr, ast.Binary)
        self.assertEqual(expr.op, "+")
        self.assertIsInstance(expr.right, ast.Binary)
        self.assertEqual(expr.right.op, "*")

    def test_unary_binds_tighter_than_binary(self):
        expr = parse_expr("-1 + 2")
        self.assertEqual(expr.op, "+")
        self.assertIsInstance(expr.left, ast.Unary)

    def test_assignment_is_right_associative(self):
        expr = parse_expr("a = b = 3")
        self.assertIsInstance(expr, ast.Assign)
        self.assertEqual(expr.name, "a")
        self.assertIsInstance(expr.value, ast.Assign)
        self.assertEqual(expr.value.name, "b")

    def test_invalid_assignment_target(self):
        with self.assertRaises(ParseError):
            parse_expr("1 + 2 = 3")

    def test_call_and_index_chain(self):
        expr = parse_expr("f(1)(2)[3]")
        self.assertIsInstance(expr, ast.Index)
        self.assertIsInstance(expr.target, ast.Call)

    def test_let_declaration(self):
        stmts = parse("let x = 5;")
        self.assertIsInstance(stmts[0], ast.LetStmt)
        self.assertEqual(stmts[0].name, "x")

    def test_fn_declaration(self):
        stmts = parse("fn add(a, b) { return a + b; }")
        self.assertIsInstance(stmts[0], ast.FnDecl)
        self.assertEqual(stmts[0].params, ["a", "b"])

    def test_anonymous_fn_expression(self):
        expr = parse_expr("fn(x) { return x; }")
        self.assertIsInstance(expr, ast.FnExpr)

    def test_if_else(self):
        stmts = parse("if (x) { print(1); } else { print(2); }")
        self.assertIsInstance(stmts[0], ast.IfStmt)
        self.assertIsNotNone(stmts[0].else_branch)

    def test_missing_semicolon_errors(self):
        with self.assertRaises(ParseError):
            parse("let x = 5")

    def test_unclosed_block_errors(self):
        with self.assertRaises(ParseError):
            parse("if (x) { print(1);")


if __name__ == "__main__":
    unittest.main()
