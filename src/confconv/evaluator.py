"""Подсчитывает значения всех констант и выражений из разобранного файла."""

import operator
from typing import Callable, Dict, List

from confconv.ast_nodes import (
    Array,
    Definition,
    Node,
    Number,
    Operation,
    Ref,
    String,
)
from confconv.errors import ConfigEvalError

ZERO = 0.0
DIVISION = "/"
LEN_NAME = "len"
BINARY_FUNCTIONS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
}


def _evaluate_ref(node: Ref, constants: Dict[str, Node]) -> Node:
    """Берёт уже посчитанное значение константы по её имени."""
    if node.name not in constants:
        raise ConfigEvalError(f"константа '{node.name}' не объявлена")
    return constants[node.name]


def _evaluate_array(node: Array, constants: Dict[str, Node]) -> Node:
    """Проходит по элементам массива и подсчитывает каждый из них."""
    return Array(tuple(evaluate(item, constants) for item in node.items))


def _apply_binary(name: str, left: Node, right: Node) -> Node:
    """Выполняет +, -, * или / над двумя числами (проверяет типы и ноль)."""
    if not isinstance(left, Number) or not isinstance(right, Number):
        raise ConfigEvalError(f"операция '{name}' применима только к числам")
    if name == DIVISION and right.value == ZERO:
        raise ConfigEvalError("деление на ноль")
    return Number(BINARY_FUNCTIONS[name](left.value, right.value))


def _apply_len(argument: Node) -> Node:
    """Считает длину массива или количество символов в строке."""
    if isinstance(argument, Array):
        return Number(float(len(argument.items)))
    if isinstance(argument, String):
        return Number(float(len(argument.value)))
    raise ConfigEvalError("len() применима только к массиву или строке")


def _evaluate_operation(node: Operation, constants: Dict[str, Node]) -> Node:
    """Сначала вычисляет аргументы выражения, затем саму операцию."""
    args: List[Node] = [evaluate(arg, constants) for arg in node.args]
    if node.name == LEN_NAME:
        return _apply_len(args[0])
    return _apply_binary(node.name, args[0], args[1])


def _evaluate_literal(node: Node, _constants: Dict[str, Node]) -> Node:
    """Число или строку считать не нужно — возвращаем как есть."""
    return node


HANDLERS: Dict[type, Callable[[Node, Dict[str, Node]], Node]] = {
    Number: _evaluate_literal,
    String: _evaluate_literal,
    Array: _evaluate_array,
    Ref: _evaluate_ref,
    Operation: _evaluate_operation,
}


def evaluate(node: Node, constants: Dict[str, Node]) -> Node:
    """Выбирает обработчик по типу узла и возвращает готовое значение."""
    return HANDLERS[type(node)](node, constants)


def evaluate_program(definitions: List[Definition]) -> Dict[str, Node]:
    """Считает константы по порядку и запрещает повторные имена."""
    constants: Dict[str, Node] = {}
    for definition in definitions:
        if definition.name in constants:
            raise ConfigEvalError(
                f"константа '{definition.name}' уже объявлена"
            )
        constants[definition.name] = evaluate(definition.value, constants)
    return constants
