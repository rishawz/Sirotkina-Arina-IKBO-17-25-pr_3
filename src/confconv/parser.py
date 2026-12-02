"""Читает текст конфигурации и разбирает его на части через pyparsing."""

import string
from typing import List

import pyparsing as pp

from confconv.ast_nodes import (
    Array,
    Definition,
    Number,
    Operation,
    Ref,
    String,
)
from confconv.errors import ConfigSyntaxError

LOWER_LETTERS = string.ascii_lowercase
COMMENT_PATTERN = r"//[^\n]*"
NUMBER_PATTERN = r"\d+\.\d*"
STRING_PATTERN = r"'[^']*'"
NAME_PATTERN = r"[a-z]+"
BINARY_OPERATORS = ["+", "-", "*", "/"]
KEYWORD_DEF = "def"
KEYWORD_LIST = "list"
KEYWORD_LEN = "len"


def _keyword(word: str) -> pp.Keyword:
    """Задаёт ключевое слово так, чтобы оно не путалось с началом имени."""
    return pp.Keyword(word, ident_chars=LOWER_LETTERS)


def _make_number(tokens: pp.ParseResults) -> Number:
    """Превращает найденный текст числа в объект Number."""
    return Number(float(tokens[0]))


def _make_string(tokens: pp.ParseResults) -> String:
    """Убирает кавычки по краям строки и создаёт объект String."""
    return String(tokens[0][1:-1])


def _make_ref(tokens: pp.ParseResults) -> Ref:
    """Создаёт ссылку на константу по её имени."""
    return Ref(tokens[0])


def _make_array(tokens: pp.ParseResults) -> Array:
    """Собирает элементы списка list(...) в объект Array."""
    return Array(tuple(tokens))


def _make_operation(tokens: pp.ParseResults) -> Operation:
    """Собирает выражение ^[знак арг1 арг2] в объект Operation."""
    return Operation(tokens[0], tuple(tokens[1:]))


def _make_definition(tokens: pp.ParseResults) -> Definition:
    """Собирает объявление def имя := значение; в объект Definition."""
    return Definition(tokens[0], tokens[1])


def build_grammar() -> pp.ParserElement:
    """Описывает все правила языка: числа, строки, списки и выражения."""
    reserved = (
        _keyword(KEYWORD_DEF) | _keyword(KEYWORD_LIST) | _keyword(KEYWORD_LEN)
    )
    name = ~reserved + pp.Regex(NAME_PATTERN)
    number = pp.Regex(NUMBER_PATTERN).set_parse_action(_make_number)
    text = pp.Regex(STRING_PATTERN).set_parse_action(_make_string)
    ref = name.copy().add_parse_action(_make_ref)
    value = pp.Forward()
    operand = value | ref
    binary = pp.one_of(BINARY_OPERATORS) + operand + operand
    unary = _keyword(KEYWORD_LEN) + operand
    expression = (
        pp.Suppress("^[") + (binary | unary) + pp.Suppress("]")
    ).set_parse_action(_make_operation)
    items = pp.Optional(pp.DelimitedList(value))
    array = (
        pp.Suppress(_keyword(KEYWORD_LIST))
        + pp.Suppress("(")
        + items
        + pp.Suppress(")")
    ).set_parse_action(_make_array)
    value <<= expression | number | text | array
    return _finish_grammar(name, value)


def _finish_grammar(
    name: pp.ParserElement, value: pp.Forward
) -> pp.ParserElement:
    """Добавляет правило для def ...; и пропуск комментариев //."""
    definition = (
        pp.Suppress(_keyword(KEYWORD_DEF))
        + name
        + pp.Suppress(":=")
        + value
        + pp.Suppress(";")
    ).set_parse_action(_make_definition)
    program = pp.ZeroOrMore(definition) + pp.StringEnd()
    program.ignore(pp.Regex(COMMENT_PATTERN))
    return program


GRAMMAR = build_grammar()


def parse(text: str) -> List[Definition]:
    """Разбирает весь текст файла и возвращает список констант."""
    try:
        result = GRAMMAR.parse_string(text, parse_all=True)
    except pp.ParseBaseException as error:
        raise ConfigSyntaxError(
            error.msg, error.lineno, error.column
        ) from error
    return list(result)
