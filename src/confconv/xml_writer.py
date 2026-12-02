"""Превращает посчитанные константы в готовый XML-текст."""

import xml.etree.ElementTree as et
from typing import Callable, Dict

from confconv.ast_nodes import Array, Node, Number, String

XML_DECLARATION = '<?xml version="1.0" encoding="UTF-8"?>\n'


def _number_element(node: Number) -> et.Element:
    """Создаёт тег <number> с числом внутри."""
    element = et.Element("number")
    element.text = str(node.value)
    return element


def _string_element(node: String) -> et.Element:
    """Создаёт тег <string> с текстом внутри."""
    element = et.Element("string")
    element.text = node.value
    return element


def _array_element(node: Array) -> et.Element:
    """Создаёт тег <array> и кладёт внутрь все его элементы."""
    element = et.Element("array")
    for item in node.items:
        element.append(build_element(item))
    return element


BUILDERS: Dict[type, Callable[[Node], et.Element]] = {
    Number: _number_element,
    String: _string_element,
    Array: _array_element,
}


def build_element(node: Node) -> et.Element:
    """Превращает одно значение (число, строку или массив) в XML-тег."""
    return BUILDERS[type(node)](node)


def to_xml(constants: Dict[str, Node]) -> str:
    """Собирает итоговый XML-документ с отступами для всех констант."""
    root = et.Element("config")
    for name, value in constants.items():
        constant = et.SubElement(root, "constant", name=name)
        constant.append(build_element(value))
    et.indent(root)
    return XML_DECLARATION + et.tostring(root, encoding="unicode") + "\n"
