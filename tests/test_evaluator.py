"""Тесты вычисления констант."""

import unittest

from confconv.ast_nodes import Array, Number, String
from confconv.errors import ConfigEvalError
from confconv.evaluator import evaluate_program
from confconv.parser import parse


def run(text):
    """Разобрать и вычислить текст, вернуть словарь констант."""
    return evaluate_program(parse(text))


class ArithmeticTest(unittest.TestCase):
    """Проверяет +, -, *, /, вложенные формулы и ошибки вычисления."""
    def test_operations(self):
        cases = {"+": 7.0, "-": 3.0, "*": 10.0, "/": 2.5}
        for sign, expected in cases.items():
            with self.subTest(sign=sign):
                text = f"def a := 5.; def b := 2.; def c := ^[{sign} a b];"
                self.assertEqual(run(text)["c"], Number(expected))

    def test_literals_only(self):
        self.assertEqual(run("def a := ^[+ 1. 2.];")["a"], Number(3.0))

    def test_nested(self):
        text = "def a := 2.; def b := ^[+ ^[* a 3.] ^[- 10. a]];"
        self.assertEqual(run(text)["b"], Number(14.0))

    def test_chain_of_constants(self):
        text = "def a := 1.; def b := ^[+ a 1.]; def c := ^[+ b 1.];"
        self.assertEqual(run(text)["c"], Number(3.0))

    def test_division_by_zero(self):
        with self.assertRaises(ConfigEvalError):
            run("def a := ^[/ 1. 0.];")

    def test_not_numbers(self):
        with self.assertRaises(ConfigEvalError):
            run("def a := ^[+ 'x' 1.];")

    def test_array_is_not_number(self):
        with self.assertRaises(ConfigEvalError):
            run("def a := ^[* list() 2.];")


class LenTest(unittest.TestCase):
    """Проверяет работу функции len для списков, строк и чисел."""
    def test_array(self):
        text = "def a := list(1., 2., 3.); def n := ^[len a];"
        self.assertEqual(run(text)["n"], Number(3.0))

    def test_empty_array(self):
        self.assertEqual(run("def n := ^[len list()];")["n"], Number(0.0))

    def test_nested_array_counts_top_level(self):
        text = "def n := ^[len list(list(1., 2.), 3.)];"
        self.assertEqual(run(text)["n"], Number(2.0))

    def test_string(self):
        self.assertEqual(run("def n := ^[len 'abcd'];")["n"], Number(4.0))

    def test_number_is_error(self):
        with self.assertRaises(ConfigEvalError):
            run("def a := 1.; def n := ^[len a];")

    def test_len_inside_expression(self):
        text = "def a := list(1.); def n := ^[+ ^[len a] 10.];"
        self.assertEqual(run(text)["n"], Number(11.0))


class ConstantsTest(unittest.TestCase):
    """Проверяет порядок констант, повторы и необъявленные имена."""
    def test_order_is_kept(self):
        text = "def b := 1.; def a := 2.; def c := 3.;"
        self.assertEqual(list(run(text)), ["b", "a", "c"])

    def test_array_items_are_evaluated(self):
        text = "def a := 1.; def b := list(^[+ a 1.], 'x');"
        expected = Array((Number(2.0), String("x")))
        self.assertEqual(run(text)["b"], expected)

    def test_array_value_is_reused(self):
        text = "def a := list(1.); def b := ^[len a];"
        self.assertEqual(run(text)["a"], Array((Number(1.0),)))

    def test_undefined_constant(self):
        with self.assertRaises(ConfigEvalError):
            run("def a := ^[+ missing 1.];")

    def test_use_before_declaration(self):
        with self.assertRaises(ConfigEvalError):
            run("def a := ^[+ b 1.]; def b := 1.;")

    def test_redefinition(self):
        with self.assertRaises(ConfigEvalError):
            run("def a := 1.; def a := 2.;")

    def test_self_reference(self):
        with self.assertRaises(ConfigEvalError):
            run("def a := ^[+ a 1.];")


if __name__ == "__main__":
    unittest.main()
