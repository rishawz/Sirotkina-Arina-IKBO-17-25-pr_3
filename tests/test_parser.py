"""Тесты парсера: все конструкции языка."""

import unittest

from confconv.ast_nodes import (
    Array,
    Definition,
    Number,
    Operation,
    Ref,
    String,
)
from confconv.errors import ConfigSyntaxError
from confconv.parser import parse


def one(text):
    """Разобрать текст с одним объявлением и вернуть его значение."""
    return parse(text)[0].value


class NumberTest(unittest.TestCase):
    """Проверяет разбор чисел (с точкой, с нулями и ошибочных)."""
    def test_trailing_dot(self):
        self.assertEqual(one("def a := 3.;"), Number(3.0))

    def test_fraction(self):
        self.assertEqual(one("def a := 3.14;"), Number(3.14))

    def test_leading_zeros(self):
        self.assertEqual(one("def a := 007.50;"), Number(7.5))

    def test_integer_without_dot_is_error(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a := 3;")

    def test_sign_is_not_part_of_number(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a := -3.;")


class StringTest(unittest.TestCase):
    """Проверяет разбор строк в одинарных кавычках."""
    def test_simple(self):
        self.assertEqual(one("def a := 'hello';"), String("hello"))

    def test_empty(self):
        self.assertEqual(one("def a := '';"), String(""))

    def test_cyrillic_with_spaces(self):
        self.assertEqual(one("def a := 'Это строка';"), String("Это строка"))

    def test_comment_marker_inside_string(self):
        self.assertEqual(one("def a := 'x // y';"), String("x // y"))

    def test_unterminated(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a := 'abc;")


class ArrayTest(unittest.TestCase):
    """Проверяет разбор списков list(...), включая вложенные."""
    def test_empty(self):
        self.assertEqual(one("def a := list();"), Array(()))

    def test_numbers(self):
        expected = Array((Number(1.0), Number(2.5)))
        self.assertEqual(one("def a := list(1., 2.5);"), expected)

    def test_mixed_and_nested(self):
        text = "def a := list('s', list(1., list()), 2.);"
        inner = Array((Number(1.0), Array(())))
        expected = Array((String("s"), inner, Number(2.0)))
        self.assertEqual(one(text), expected)

    def test_expression_inside(self):
        expected = Array((Operation("+", (Ref("b"), Number(1.0))),))
        self.assertEqual(one("def a := list(^[+ b 1.]);"), expected)

    def test_spaces_and_newlines(self):
        text = "def a := list(\n 1. ,\n 2.\n);"
        self.assertEqual(one(text), Array((Number(1.0), Number(2.0))))

    def test_trailing_comma_is_error(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a := list(1.,);")

    def test_unclosed(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a := list(1., 2.;")

    def test_bare_name_is_not_a_value(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a := list(b);")


class DefinitionTest(unittest.TestCase):
    """Проверяет объявления def имя := значение; и правила имён."""
    def test_single(self):
        self.assertEqual(parse("def x := 1.;"), [Definition("x", Number(1.0))])

    def test_several(self):
        result = parse("def x := 1.; def y := 'a';")
        self.assertEqual([item.name for item in result], ["x", "y"])

    def test_empty_text(self):
        self.assertEqual(parse(""), [])

    def test_names_with_keyword_prefix(self):
        for name in ("define", "listing", "length", "lens"):
            with self.subTest(name=name):
                self.assertEqual(parse(f"def {name} := 1.;")[0].name, name)

    def test_keyword_as_name_is_error(self):
        for name in ("def", "list", "len"):
            with self.subTest(name=name):
                with self.assertRaises(ConfigSyntaxError):
                    parse(f"def {name} := 1.;")

    def test_uppercase_name_is_error(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def Abc := 1.;")

    def test_digit_in_name_is_error(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a1 := 1.;")

    def test_missing_semicolon(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a := 1.")

    def test_missing_assign(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a 1.;")

    def test_garbage_after_declaration(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def a := 1.; oops")


class CommentTest(unittest.TestCase):
    """Проверяет, что комментарии // игнорируются в любом месте."""
    def test_only_comment(self):
        self.assertEqual(parse("// nothing here"), [])

    def test_comment_before_and_after(self):
        text = "// first\ndef a := 1.; // second\n// third"
        self.assertEqual(parse(text), [Definition("a", Number(1.0))])

    def test_comment_inside_declaration(self):
        text = "def a := // value\n  1.;"
        self.assertEqual(parse(text), [Definition("a", Number(1.0))])

    def test_comment_inside_array_and_expression(self):
        text = "def a := list(1., // one\n ^[+ // sum\n b 1.]);"
        self.assertEqual(len(one(text).items), 2)

    def test_comment_with_cyrillic(self):
        self.assertEqual(parse("// Это комментарий"), [])


class ExpressionTest(unittest.TestCase):
    """Проверяет разбор выражений ^[+ ...], ^[len ...] и их ошибки."""
    def test_binary_operations(self):
        for sign in ("+", "-", "*", "/"):
            with self.subTest(sign=sign):
                expected = Operation(sign, (Ref("a"), Number(1.0)))
                self.assertEqual(one(f"def b := ^[{sign} a 1.];"), expected)

    def test_len(self):
        expected = Operation("len", (Ref("a"),))
        self.assertEqual(one("def b := ^[len a];"), expected)

    def test_nested(self):
        inner = Operation("*", (Ref("a"), Number(2.0)))
        expected = Operation("+", (inner, Number(1.0)))
        self.assertEqual(one("def b := ^[+ ^[* a 2.] 1.];"), expected)

    def test_literal_operands(self):
        expected = Operation("+", (Number(1.0), Number(2.0)))
        self.assertEqual(one("def b := ^[+ 1. 2.];"), expected)

    def test_array_and_string_operands(self):
        text = "def b := ^[len list(1.)]; def c := ^[len 'abc'];"
        first, second = parse(text)
        self.assertEqual(first.value.args, (Array((Number(1.0),)),))
        self.assertEqual(second.value.args, (String("abc"),))

    def test_expression_in_len_of_expression(self):
        self.assertEqual(one("def b := ^[len ^[len a]];").name, "len")

    def test_unknown_operation(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def b := ^[% a 1.];")

    def test_too_few_operands(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def b := ^[+ a];")

    def test_too_many_operands(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def b := ^[+ a 1. 2.];")

    def test_infix_form_is_error(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def b := ^[a + 1.];")

    def test_unclosed(self):
        with self.assertRaises(ConfigSyntaxError):
            parse("def b := ^[+ a 1.;")


class ErrorPositionTest(unittest.TestCase):
    """Проверяет, что при ошибке парсер верно указывает строку."""
    def test_line_and_column(self):
        with self.assertRaises(ConfigSyntaxError) as context:
            parse("def a := 1.;\ndef b := ?;")
        self.assertEqual(context.exception.line, 2)
        self.assertIn("строка 2", str(context.exception))


if __name__ == "__main__":
    unittest.main()
