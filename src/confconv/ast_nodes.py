"""Кирпичики (классы данных), на которые парсер разбирает входной текст."""

from dataclasses import dataclass
from typing import Tuple, Union


@dataclass(frozen=True)
class Number:
    """Обычное число, например 3.14."""

    value: float


@dataclass(frozen=True)
class String:
    """Текст в кавычках, хранится уже без кавычек."""

    value: str


@dataclass(frozen=True)
class Array:
    """Список значений из конструкции list(...)."""

    items: Tuple["Node", ...]


@dataclass(frozen=True)
class Ref:
    """Имя другой константы, когда на неё ссылаются внутри выражения."""

    name: str


@dataclass(frozen=True)
class Operation:
    """Выражение для подсчёта, например ^[+ a 1.] или ^[len s]."""

    name: str
    args: Tuple["Node", ...]


@dataclass(frozen=True)
class Definition:
    """Одна строка с объявлением константы: def имя := значение;"""

    name: str
    value: "Node"


Node = Union[Number, String, Array, Ref, Operation]
