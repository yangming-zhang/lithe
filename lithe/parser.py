"""Recursive-descent parser for statements, Pratt-style for expressions.

Grammar (lowest precedence first for expressions):

    program    -> statement* EOF
    statement  -> letDecl | fnDecl | ifStmt | whileStmt | forStmt
                | returnStmt | block | exprStmt

    expression -> assignment
    assignment -> logic_or ( "=" assignment )?      # right associative
    logic_or   -> logic_and ( "or" logic_and )*
    logic_and  -> equality ( "and" equality )*
    equality   -> comparison ( ( "==" | "!=" ) comparison )*
    comparison -> term ( ( "<" | "<=" | ">" | ">=" ) term )*
    term       -> factor ( ( "+" | "-" ) factor )*
    factor     -> unary ( ( "*" | "/" | "%" ) unary )*
    unary      -> ( "!" | "-" ) unary | call
    call       -> primary ( "(" args ")" | "[" expr "]" )*
    primary    -> NUMBER | STRING | "true" | "false" | "nil" | IDENT
                | "(" expression ")" | "[" elements "]" | fnExpr
"""

from . import ast
from .tokens import T
from .errors import ParseError


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # --- token helpers -----------------------------------------------------

    def _peek(self, offset=0):
        i = self.pos + offset
        return self.tokens[i] if i < len(self.tokens) else self.tokens[-1]

    def _check(self, type_):
        return self._peek().type == type_

    def _advance(self):
        tok = self.tokens[self.pos]
        if tok.type != T.EOF:
            self.pos += 1
        return tok

    def _match(self, *types):
        if self._peek().type in types:
            return self._advance()
        return None

    def _consume(self, type_, message):
        if self._check(type_):
            return self._advance()
        tok = self._peek()
        where = "end of input" if tok.type == T.EOF else repr(tok.lexeme)
        raise ParseError(f"{message} (got {where})", tok.line)

    def _at_end(self):
        return self._peek().type == T.EOF

    # --- entry point -------------------------------------------------------

    def parse(self):
        statements = []
        while not self._at_end():
            statements.append(self.statement())
        return statements

    def parse_expression_only(self):
        """For the REPL: parse a single expression that consumes all tokens."""
        expr = self.expression()
        if not self._at_end():
            tok = self._peek()
            raise ParseError(f"unexpected {tok.lexeme!r} after expression", tok.line)
        return expr

    # --- statements --------------------------------------------------------

    def statement(self):
        if self._check(T.LET):
            return self.let_decl()
        if self._check(T.FN) and self._peek(1).type == T.IDENT:
            return self.fn_decl()
        if self._check(T.IF):
            return self.if_stmt()
        if self._check(T.WHILE):
            return self.while_stmt()
        if self._check(T.FOR):
            return self.for_stmt()
        if self._check(T.RETURN):
            return self.return_stmt()
        if self._check(T.LBRACE):
            return self.block()
        return self.expr_stmt()

    def let_decl(self):
        line = self._advance().line  # let
        name = self._consume(T.IDENT, "expected variable name after 'let'").lexeme
        if self._match(T.ASSIGN):
            init = self.expression()
        else:
            init = ast.NilLit(line)
        self._consume(T.SEMICOLON, "expected ';' after let declaration")
        return ast.LetStmt(name, init, line)

    def fn_decl(self):
        line = self._advance().line  # fn
        name = self._consume(T.IDENT, "expected function name").lexeme
        params = self._params()
        body = self.block()
        return ast.FnDecl(name, params, body, line)

    def _params(self):
        self._consume(T.LPAREN, "expected '(' after function name")
        params = []
        if not self._check(T.RPAREN):
            while True:
                params.append(self._consume(T.IDENT, "expected parameter name").lexeme)
                if not self._match(T.COMMA):
                    break
        self._consume(T.RPAREN, "expected ')' after parameters")
        return params

    def if_stmt(self):
        line = self._advance().line
        self._consume(T.LPAREN, "expected '(' after 'if'")
        cond = self.expression()
        self._consume(T.RPAREN, "expected ')' after if condition")
        then_branch = self.statement()
        else_branch = None
        if self._match(T.ELSE):
            else_branch = self.statement()
        return ast.IfStmt(cond, then_branch, else_branch, line)

    def while_stmt(self):
        line = self._advance().line
        self._consume(T.LPAREN, "expected '(' after 'while'")
        cond = self.expression()
        self._consume(T.RPAREN, "expected ')' after while condition")
        body = self.statement()
        return ast.WhileStmt(cond, body, line)

    def for_stmt(self):
        line = self._advance().line
        var = self._consume(T.IDENT, "expected loop variable after 'for'").lexeme
        self._consume(T.IN, "expected 'in' after loop variable")
        iterable = self.expression()
        body = self.block()
        return ast.ForStmt(var, iterable, body, line)

    def return_stmt(self):
        line = self._advance().line
        value = None
        if not self._check(T.SEMICOLON):
            value = self.expression()
        self._consume(T.SEMICOLON, "expected ';' after return")
        return ast.ReturnStmt(value, line)

    def block(self):
        line = self._consume(T.LBRACE, "expected '{'").line
        statements = []
        while not self._check(T.RBRACE) and not self._at_end():
            statements.append(self.statement())
        self._consume(T.RBRACE, "expected '}' to close block")
        return ast.Block(statements, line)

    def expr_stmt(self):
        expr = self.expression()
        line = self._consume(T.SEMICOLON, "expected ';' after expression").line
        return ast.ExprStmt(expr, line)

    # --- expressions -------------------------------------------------------

    def expression(self):
        return self.assignment()

    def assignment(self):
        expr = self.logic_or()
        eq = self._match(T.ASSIGN)
        if eq:
            value = self.assignment()  # right associative
            if isinstance(expr, ast.Identifier):
                return ast.Assign(expr.name, value, eq.line)
            if isinstance(expr, ast.Index):
                return ast.IndexAssign(expr.target, expr.index, value, eq.line)
            raise ParseError("invalid assignment target", eq.line)
        return expr

    def logic_or(self):
        expr = self.logic_and()
        while self._match(T.OR):
            line = self.tokens[self.pos - 1].line
            right = self.logic_and()
            expr = ast.Logical("or", expr, right, line)
        return expr

    def logic_and(self):
        expr = self.equality()
        while self._match(T.AND):
            line = self.tokens[self.pos - 1].line
            right = self.equality()
            expr = ast.Logical("and", expr, right, line)
        return expr

    def equality(self):
        expr = self.comparison()
        while self._peek().type in (T.EQ, T.NEQ):
            op = self._advance()
            right = self.comparison()
            expr = ast.Binary(op.lexeme, expr, right, op.line)
        return expr

    def comparison(self):
        expr = self.term()
        while self._peek().type in (T.LT, T.LTE, T.GT, T.GTE):
            op = self._advance()
            right = self.term()
            expr = ast.Binary(op.lexeme, expr, right, op.line)
        return expr

    def term(self):
        expr = self.factor()
        while self._peek().type in (T.PLUS, T.MINUS):
            op = self._advance()
            right = self.factor()
            expr = ast.Binary(op.lexeme, expr, right, op.line)
        return expr

    def factor(self):
        expr = self.unary()
        while self._peek().type in (T.STAR, T.SLASH, T.PERCENT):
            op = self._advance()
            right = self.unary()
            expr = ast.Binary(op.lexeme, expr, right, op.line)
        return expr

    def unary(self):
        if self._peek().type in (T.BANG, T.MINUS):
            op = self._advance()
            operand = self.unary()
            return ast.Unary(op.lexeme, operand, op.line)
        return self.call()

    def call(self):
        expr = self.primary()
        while True:
            if self._check(T.LPAREN):
                expr = self._finish_call(expr)
            elif self._match(T.LBRACKET):
                line = self.tokens[self.pos - 1].line
                index = self.expression()
                self._consume(T.RBRACKET, "expected ']' after index")
                expr = ast.Index(expr, index, line)
            else:
                break
        return expr

    def _finish_call(self, callee):
        line = self._consume(T.LPAREN, "expected '('").line
        args = []
        if not self._check(T.RPAREN):
            while True:
                args.append(self.expression())
                if not self._match(T.COMMA):
                    break
        self._consume(T.RPAREN, "expected ')' after arguments")
        return ast.Call(callee, args, line)

    def primary(self):
        tok = self._peek()

        if tok.type == T.NUMBER:
            self._advance()
            return ast.NumberLit(tok.literal, tok.line)
        if tok.type == T.STRING:
            self._advance()
            return ast.StringLit(tok.literal, tok.line)
        if tok.type == T.TRUE:
            self._advance()
            return ast.BoolLit(True, tok.line)
        if tok.type == T.FALSE:
            self._advance()
            return ast.BoolLit(False, tok.line)
        if tok.type == T.NIL:
            self._advance()
            return ast.NilLit(tok.line)
        if tok.type == T.IDENT:
            self._advance()
            return ast.Identifier(tok.lexeme, tok.line)
        if tok.type == T.LPAREN:
            self._advance()
            expr = self.expression()
            self._consume(T.RPAREN, "expected ')' after expression")
            return expr
        if tok.type == T.LBRACKET:
            return self.list_literal()
        if tok.type == T.FN:
            return self.fn_expr()

        where = "end of input" if tok.type == T.EOF else repr(tok.lexeme)
        raise ParseError(f"expected an expression (got {where})", tok.line)

    def list_literal(self):
        line = self._consume(T.LBRACKET, "expected '['").line
        elements = []
        if not self._check(T.RBRACKET):
            while True:
                elements.append(self.expression())
                if not self._match(T.COMMA):
                    break
        self._consume(T.RBRACKET, "expected ']' after list elements")
        return ast.ListLit(elements, line)

    def fn_expr(self):
        line = self._consume(T.FN, "expected 'fn'").line
        params = self._params()
        body = self.block()
        return ast.FnExpr(params, body, line, name=None)


def parse(tokens):
    return Parser(tokens).parse()
