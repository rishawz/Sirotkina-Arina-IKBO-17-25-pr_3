"""Тесты сериализации в XML."""

import unittest
import xml.etree.ElementTree as et

from confconv.cli import convert


def root_of(text):
    """Преобразовать текст и разобрать полученный XML."""
    return et.fromstring(convert(text).encode("utf-8"))


class XmlTest(unittest.TestCase):
    """Проверяет структуру итогового XML для всех типов значений."""
    def test_declaration(self):
        header = '<?xml version="1.0" encoding="UTF-8"?>'
        self.assertTrue(convert("").startswith(header))

    def test_empty_config(self):
        root = root_of("")
        self.assertEqual(root.tag, "config")
        self.assertEqual(len(root), 0)

    def test_number(self):
        root = root_of("def a := 2.5;")
        constant = root[0]
        self.assertEqual(constant.get("name"), "a")
        self.assertEqual(constant[0].tag, "number")
        self.assertEqual(constant[0].text, "2.5")

    def test_string(self):
        root = root_of("def a := 'Привет';")
        self.assertEqual(root[0][0].tag, "string")
        self.assertEqual(root[0][0].text, "Привет")

    def test_special_characters_are_escaped(self):
        root = root_of("def a := 'a<b&c>d';")
        self.assertEqual(root[0][0].text, "a<b&c>d")

    def test_nested_arrays(self):
        root = root_of("def a := list(1., list('x', list()));")
        outer = root[0][0]
        self.assertEqual(outer.tag, "array")
        inner = outer[1]
        self.assertEqual([child.tag for child in inner], ["string", "array"])
        self.assertEqual(len(inner[1]), 0)

    def test_constants_order(self):
        root = root_of("def b := 1.; def a := 2.;")
        self.assertEqual([item.get("name") for item in root], ["b", "a"])

    def test_expression_result_is_value(self):
        root = root_of("def a := 1.; def b := ^[+ a 1.];")
        self.assertEqual(root[1][0].text, "2.0")


if __name__ == "__main__":
    unittest.main()
