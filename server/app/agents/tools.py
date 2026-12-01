from __future__ import annotations

import ast
import operator
import re

_ALLOWED_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_ALLOWED_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def normalize_expression(expression: str) -> str:
    return (
        expression.replace("×", "*")
        .replace("÷", "/")
        .replace("−", "-")
        .replace("＝", "=")
        .replace(" ", "")
    )


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINARY:
        return _ALLOWED_BINARY[type(node.op)](
            _eval_node(node.left), _eval_node(node.right)
        )
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
        return _ALLOWED_UNARY[type(node.op)](_eval_node(node.operand))
    raise ValueError("不支持的表达式")


def verify_arithmetic(expression: str) -> str:
    text = normalize_expression(expression).rstrip("=?").strip()
    if not re.fullmatch(r"[0-9+\-*/().]+", text):
        raise ValueError("表达式包含不支持的字符")
    tree = ast.parse(text, mode="eval")
    value = _eval_node(tree)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(round(value, 6))
