"""Safe expression evaluation for boolean designer conditions."""

import ast
import operator
from typing import Any


_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.And: lambda left, right: bool(left and right),
    ast.Or: lambda left, right: bool(left or right),
}


def evaluate(expression: str, variables: dict[str, Any]) -> Any:
    tree = ast.parse(expression, mode="eval")

    def visit(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in variables:
                raise KeyError(f"Unknown variable: {node.id}")
            return variables[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](visit(node.left), visit(node.right))
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            operation = _OPERATORS[type(node.ops[0])]
            return operation(visit(node.left), visit(node.comparators[0]))
        if isinstance(node, ast.BoolOp) and type(node.op) in _OPERATORS:
            if isinstance(node.op, ast.And):
                return all(bool(visit(value)) for value in node.values)
            if isinstance(node.op, ast.Or):
                return any(bool(visit(value)) for value in node.values)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return not visit(node.operand)
        raise ValueError("Expression contains unsupported syntax")

    return visit(tree)
