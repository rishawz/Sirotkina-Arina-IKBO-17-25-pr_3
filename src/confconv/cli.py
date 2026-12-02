"""Работа с командной строкой: чтение входного файла и запись XML."""

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from confconv.errors import ConfigError
from confconv.evaluator import evaluate_program
from confconv.parser import parse
from confconv.xml_writer import to_xml

EXIT_OK = 0
EXIT_ERROR = 1


def build_arg_parser() -> argparse.ArgumentParser:
    """Настраивает обязательные ключи запуска: -i/--input и -o/--output."""
    arg_parser = argparse.ArgumentParser(
        prog="confconv",
        description="Преобразует учебный конфигурационный язык в XML.",
    )
    arg_parser.add_argument(
        "-i", "--input", required=True, help="путь к входному файлу"
    )
    arg_parser.add_argument(
        "-o", "--output", required=True, help="путь к выходному XML-файлу"
    )
    return arg_parser


def convert(text: str) -> str:
    """Полный цикл: разобрать текст, посчитать константы и собрать XML."""
    return to_xml(evaluate_program(parse(text)))


def main(argv: Optional[List[str]] = None) -> int:
    """Читает входной файл, запускает перевод и пишет результат в XML."""
    args = build_arg_parser().parse_args(argv)
    try:
        text = Path(args.input).read_text(encoding="utf-8-sig")
        xml_text = convert(text)
        Path(args.output).write_text(xml_text, encoding="utf-8")
    except (ConfigError, OSError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_OK
