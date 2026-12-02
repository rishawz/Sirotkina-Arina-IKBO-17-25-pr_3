"""Свои классы ошибок программы, чтобы понятно сообщать о проблемах."""


class ConfigError(Exception):
    """Общая ошибка программы (от неё наследуются остальные)."""


class ConfigSyntaxError(ConfigError):
    """Ошибка в записи текста: запоминает строку и столбец."""

    def __init__(self, message: str, line: int, column: int) -> None:
        """Собирает текст ошибки с номером строки и столбца."""
        text = f"синтаксическая ошибка (строка {line}, столбец {column}): "
        super().__init__(text + message)
        self.line = line
        self.column = column


class ConfigEvalError(ConfigError):
    """Ошибка при подсчёте значений (например, деление на ноль)."""
