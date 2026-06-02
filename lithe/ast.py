"""AST node definitions for Lithe.

Nodes are plain dataclasses. The interpreter dispatches on the class name
(``eval_<NodeName>`` / ``exec_<NodeName>``), so the names here are part of the
contract with interpreter.py.

Every node stores ``line`` for error reporting.
"""

from dataclasses import dataclass, field
from typing import Any, List, Optional


# --- expressions -----------------------------------------------------------

@dataclass
class NumberLit:
    value: float
    line: int


@dataclass
class StringLit:
    value: str
    line: int


@dataclass
class BoolLit:
    value: bool
    line: int


@dataclass
class NilLit:
    line: int


@dataclass
class ListLit:
    elements: List[Any]
    line: int


@dataclass
class Identifier:
    name: str
    line: int


@dataclass
class Assign:
    name: str
    value: Any
    line: int


@dataclass
class IndexAssign:
    target: Any        # the object being indexed
    index: Any
    value: Any
    line: int


@dataclass
class Unary:
    op: str
    operand: Any
    line: int


@dataclass
class Binary:
    op: str
    left: Any
    right: Any
    line: int


@dataclass
class Logical:
    op: str            # "and" / "or"
    left: Any
    right: Any
    line: int


@dataclass
class Call:
    callee: Any
    args: List[Any]
    line: int


@dataclass
class Index:
    target: Any
    index: Any
    line: int


@dataclass
class FnExpr:
    params: List[str]
    body: Any          # Block
    line: int
    name: Optional[str] = None


# --- statements ------------------------------------------------------------

@dataclass
class LetStmt:
    name: str
    initializer: Any
    line: int


@dataclass
class ExprStmt:
    expr: Any
    line: int


@dataclass
class Block:
    statements: List[Any]
    line: int


@dataclass
class IfStmt:
    condition: Any
    then_branch: Any
    else_branch: Optional[Any]
    line: int


@dataclass
class WhileStmt:
    condition: Any
    body: Any
    line: int


@dataclass
class ForStmt:
    var: str
    iterable: Any
    body: Any          # Block
    line: int


@dataclass
class ReturnStmt:
    value: Optional[Any]
    line: int


@dataclass
class FnDecl:
    name: str
    params: List[str]
    body: Any          # Block
    line: int
