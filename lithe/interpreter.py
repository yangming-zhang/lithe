"""Tree-walking interpreter for Lithe.

The interpreter dispatches on AST node class names: a node of type ``Binary``
is handled by ``eval_Binary``, a ``WhileStmt`` by ``exec_WhileStmt``. Keeping
that convention means adding a node type is just adding one method.
"""

import math

from . import ast
from .errors import RuntimeError_


# --- runtime values --------------------------------------------------------

class Environment:
    """A lexical scope. ``parent`` chains outward to the enclosing scope."""

    __slots__ = ("vars", "parent")

    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent

    def define(self, name, value):
        self.vars[name] = value

    def get(self, name, line):
        env = self
        while env is not None:
            if name in env.vars:
                return env.vars[name]
            env = env.parent
        raise RuntimeError_(f"undefined variable '{name}'", line)

    def assign(self, name, value, line):
        env = self
        while env is not None:
            if name in env.vars:
                env.vars[name] = value
                return
            env = env.parent
        raise RuntimeError_(f"undefined variable '{name}'", line)


class Function:
    """A user-defined function plus the environment it closed over."""

    def __init__(self, params, body, closure, name=None):
        self.params = params
        self.body = body
        self.closure = closure
        self.name = name or "anonymous"

    @property
    def arity(self):
        return len(self.params)

    def call(self, interp, args, line):
        if len(args) != self.arity:
            raise RuntimeError_(
                f"{self.name}() expects {self.arity} argument(s), got {len(args)}",
                line,
            )
        env = Environment(self.closure)
        for param, arg in zip(self.params, args):
            env.define(param, arg)
        try:
            interp.exec_block(self.body.statements, env)
        except _Return as ret:
            return ret.value
        return None

    def __repr__(self):
        return f"<fn {self.name}>"


class Builtin:
    def __init__(self, name, fn):
        self.name = name
        self.fn = fn

    def call(self, interp, args, line):
        return self.fn(interp, args, line)

    def __repr__(self):
        return f"<builtin {self.name}>"


class _Return(Exception):
    """Internal control-flow signal carrying a return value up the stack."""

    def __init__(self, value):
        self.value = value


# --- helpers ---------------------------------------------------------------

def is_truthy(value):
    """nil and false are falsy; everything else (incl. 0, "", []) is truthy."""
    return value is not None and value is not False


def stringify(value, quote_strings=False):
    if value is None:
        return "nil"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, float):
        if math.isinf(value):
            return "inf" if value > 0 else "-inf"
        if math.isnan(value):
            return "nan"
        if value == int(value):
            return str(int(value))
        return repr(value)
    if isinstance(value, str):
        return '"' + value + '"' if quote_strings else value
    if isinstance(value, list):
        return "[" + ", ".join(stringify(v, quote_strings=True) for v in value) + "]"
    return repr(value)


def type_name(value):
    if value is None:
        return "nil"
    if value is True or value is False:
        return "bool"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, (Function, Builtin)):
        return "function"
    return "unknown"


# --- interpreter -----------------------------------------------------------

class Interpreter:
    def __init__(self):
        self.globals = Environment()
        self.env = self.globals
        install_builtins(self.globals)

    def interpret(self, statements):
        for stmt in statements:
            self.execute(stmt)

    # dispatch ---------------------------------------------------------------

    def execute(self, stmt):
        method = getattr(self, "exec_" + type(stmt).__name__, None)
        if method is None:
            raise RuntimeError_(f"cannot execute {type(stmt).__name__}", getattr(stmt, "line", None))
        return method(stmt)

    def evaluate(self, expr):
        method = getattr(self, "eval_" + type(expr).__name__, None)
        if method is None:
            raise RuntimeError_(f"cannot evaluate {type(expr).__name__}", getattr(expr, "line", None))
        return method(expr)

    def exec_block(self, statements, env):
        previous = self.env
        self.env = env
        try:
            for stmt in statements:
                self.execute(stmt)
        finally:
            self.env = previous

    # statements -------------------------------------------------------------

    def exec_LetStmt(self, stmt):
        value = self.evaluate(stmt.initializer)
        self.env.define(stmt.name, value)

    def exec_ExprStmt(self, stmt):
        self.evaluate(stmt.expr)

    def exec_Block(self, stmt):
        self.exec_block(stmt.statements, Environment(self.env))

    def exec_IfStmt(self, stmt):
        if is_truthy(self.evaluate(stmt.condition)):
            self.execute(stmt.then_branch)
        elif stmt.else_branch is not None:
            self.execute(stmt.else_branch)

    def exec_WhileStmt(self, stmt):
        while is_truthy(self.evaluate(stmt.condition)):
            self.execute(stmt.body)

    def exec_ForStmt(self, stmt):
        iterable = self.evaluate(stmt.iterable)
        if isinstance(iterable, str):
            items = list(iterable)
        elif isinstance(iterable, list):
            items = iterable
        else:
            raise RuntimeError_(
                f"cannot iterate over {type_name(iterable)}", stmt.line
            )
        for item in items:
            env = Environment(self.env)
            env.define(stmt.var, item)
            self.exec_block(stmt.body.statements, env)

    def exec_ReturnStmt(self, stmt):
        value = self.evaluate(stmt.value) if stmt.value is not None else None
        raise _Return(value)

    def exec_FnDecl(self, stmt):
        fn = Function(stmt.params, stmt.body, self.env, name=stmt.name)
        self.env.define(stmt.name, fn)

    # expressions ------------------------------------------------------------

    def eval_NumberLit(self, expr):
        return expr.value

    def eval_StringLit(self, expr):
        return expr.value

    def eval_BoolLit(self, expr):
        return expr.value

    def eval_NilLit(self, expr):
        return None

    def eval_ListLit(self, expr):
        return [self.evaluate(e) for e in expr.elements]

    def eval_Identifier(self, expr):
        return self.env.get(expr.name, expr.line)

    def eval_Assign(self, expr):
        value = self.evaluate(expr.value)
        self.env.assign(expr.name, value, expr.line)
        return value

    def eval_IndexAssign(self, expr):
        target = self.evaluate(expr.target)
        index = self.evaluate(expr.index)
        value = self.evaluate(expr.value)
        if not isinstance(target, list):
            raise RuntimeError_(
                f"cannot index-assign into {type_name(target)}", expr.line
            )
        i = self._as_index(index, len(target), expr.line)
        target[i] = value
        return value

    def eval_Unary(self, expr):
        operand = self.evaluate(expr.operand)
        if expr.op == "-":
            self._check_number(operand, "unary '-'", expr.line)
            return -operand
        if expr.op == "!":
            return not is_truthy(operand)
        raise RuntimeError_(f"unknown unary operator '{expr.op}'", expr.line)

    def eval_Binary(self, expr):
        left = self.evaluate(expr.left)
        right = self.evaluate(expr.right)
        op = expr.op

        if op == "==":
            return self._equals(left, right)
        if op == "!=":
            return not self._equals(left, right)

        if op == "+":
            if isinstance(left, float) and isinstance(right, float):
                return left + right
            if isinstance(left, str) and isinstance(right, str):
                return left + right
            if isinstance(left, list) and isinstance(right, list):
                return left + right
            raise RuntimeError_(
                "operands to '+' must be two numbers, two strings, or two lists "
                f"(got {type_name(left)} and {type_name(right)})",
                expr.line,
            )

        if op in ("<", "<=", ">", ">="):
            return self._compare(op, left, right, expr.line)

        # remaining arithmetic requires numbers
        self._check_number(left, f"left operand of '{op}'", expr.line)
        self._check_number(right, f"right operand of '{op}'", expr.line)
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if op == "/":
            if right == 0:
                raise RuntimeError_("division by zero", expr.line)
            return left / right
        if op == "%":
            if right == 0:
                raise RuntimeError_("modulo by zero", expr.line)
            return math.fmod(left, right)
        raise RuntimeError_(f"unknown operator '{op}'", expr.line)

    def eval_Logical(self, expr):
        left = self.evaluate(expr.left)
        if expr.op == "or":
            return left if is_truthy(left) else self.evaluate(expr.right)
        # and
        return self.evaluate(expr.right) if is_truthy(left) else left

    def eval_Index(self, expr):
        target = self.evaluate(expr.target)
        index = self.evaluate(expr.index)
        if isinstance(target, (list, str)):
            i = self._as_index(index, len(target), expr.line)
            return target[i]
        raise RuntimeError_(f"cannot index into {type_name(target)}", expr.line)

    def eval_Call(self, expr):
        callee = self.evaluate(expr.callee)
        args = [self.evaluate(a) for a in expr.args]
        if isinstance(callee, (Function, Builtin)):
            return callee.call(self, args, expr.line)
        raise RuntimeError_(f"{type_name(callee)} is not callable", expr.line)

    def eval_FnExpr(self, expr):
        return Function(expr.params, expr.body, self.env, name=expr.name)

    # internal helpers -------------------------------------------------------

    def _check_number(self, value, what, line):
        if not isinstance(value, float):
            raise RuntimeError_(f"{what} must be a number (got {type_name(value)})", line)

    def _equals(self, a, b):
        # avoid Python's True == 1.0 surprise across types
        if type_name(a) != type_name(b):
            return False
        return a == b

    def _compare(self, op, left, right, line):
        if isinstance(left, float) and isinstance(right, float):
            pass
        elif isinstance(left, str) and isinstance(right, str):
            pass
        else:
            raise RuntimeError_(
                f"cannot compare {type_name(left)} and {type_name(right)} with '{op}'",
                line,
            )
        if op == "<":
            return left < right
        if op == "<=":
            return left <= right
        if op == ">":
            return left > right
        return left >= right

    def _as_index(self, index, length, line):
        if not isinstance(index, float) or index != int(index):
            raise RuntimeError_("index must be an integer", line)
        i = int(index)
        if i < 0:
            i += length
        if i < 0 or i >= length:
            raise RuntimeError_(f"index {int(index)} out of range (length {length})", line)
        return i


# --- builtins --------------------------------------------------------------

def install_builtins(env):
    import time

    def _print(interp, args, line):
        print(" ".join(stringify(a) for a in args))
        return None

    def _len(interp, args, line):
        _arity("len", args, 1, line)
        v = args[0]
        if isinstance(v, (list, str)):
            return float(len(v))
        raise RuntimeError_(f"len() needs a string or list, got {type_name(v)}", line)

    def _str(interp, args, line):
        _arity("str", args, 1, line)
        return stringify(args[0])

    def _num(interp, args, line):
        _arity("num", args, 1, line)
        v = args[0]
        if isinstance(v, float):
            return v
        if isinstance(v, str):
            try:
                return float(v)
            except ValueError:
                raise RuntimeError_(f"cannot convert {v!r} to a number", line)
        raise RuntimeError_(f"cannot convert {type_name(v)} to a number", line)

    def _type(interp, args, line):
        _arity("type", args, 1, line)
        return type_name(args[0])

    def _clock(interp, args, line):
        return time.time()

    def _range(interp, args, line):
        if len(args) == 1:
            start, stop, step = 0.0, args[0], 1.0
        elif len(args) == 2:
            start, stop, step = args[0], args[1], 1.0
        elif len(args) == 3:
            start, stop, step = args
        else:
            raise RuntimeError_("range() takes 1 to 3 arguments", line)
        for name_, val in (("start", start), ("stop", stop), ("step", step)):
            if not isinstance(val, float):
                raise RuntimeError_(f"range() {name_} must be a number", line)
        if step == 0:
            raise RuntimeError_("range() step cannot be zero", line)
        out = []
        x = start
        if step > 0:
            while x < stop:
                out.append(x)
                x += step
        else:
            while x > stop:
                out.append(x)
                x += step
        return out

    def _push(interp, args, line):
        _arity("push", args, 2, line)
        lst = args[0]
        if not isinstance(lst, list):
            raise RuntimeError_(f"push() needs a list, got {type_name(lst)}", line)
        lst.append(args[1])
        return lst

    def _pop(interp, args, line):
        _arity("pop", args, 1, line)
        lst = args[0]
        if not isinstance(lst, list):
            raise RuntimeError_(f"pop() needs a list, got {type_name(lst)}", line)
        if not lst:
            raise RuntimeError_("pop() from empty list", line)
        return lst.pop()

    def _abs(interp, args, line):
        _arity("abs", args, 1, line)
        if not isinstance(args[0], float):
            raise RuntimeError_("abs() needs a number", line)
        return abs(args[0])

    def _input(interp, args, line):
        prompt = ""
        if args:
            prompt = stringify(args[0])
        try:
            return input(prompt)
        except EOFError:
            return ""

    builtins = {
        "print": _print,
        "len": _len,
        "str": _str,
        "num": _num,
        "type": _type,
        "clock": _clock,
        "range": _range,
        "push": _push,
        "pop": _pop,
        "abs": _abs,
        "input": _input,
    }
    for name, fn in builtins.items():
        env.define(name, Builtin(name, fn))


def _arity(name, args, expected, line):
    if len(args) != expected:
        raise RuntimeError_(
            f"{name}() expects {expected} argument(s), got {len(args)}", line
        )
