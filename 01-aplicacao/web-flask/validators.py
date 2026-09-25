import re
from datetime import date, time
from decimal import Decimal, InvalidOperation


def clean_text(value, label, required=True, max_length=255):
    value = str(value or '').strip()
    if required and not value:
        raise ValueError(f'{label} é obrigatório.')
    if len(value) > max_length:
        raise ValueError(f'{label} deve ter no máximo {max_length} caracteres.')
    return value


def only_digits(value):
    return re.sub(r'\D', '', str(value or ''))


def valid_cpf(value):
    digits = only_digits(value)
    if len(digits) != 11 or digits == digits[0] * 11:
        return False
    for size in (9, 10):
        total = sum(int(digits[index]) * (size + 1 - index) for index in range(size))
        check = (total * 10) % 11
        check = 0 if check == 10 else check
        if check != int(digits[size]):
            return False
    return True


def valid_cnpj(value):
    digits = only_digits(value)
    if len(digits) != 14 or digits == digits[0] * 14:
        return False
    weights = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    first = sum(int(digits[index]) * weights[index] for index in range(12))
    first_check = 11 - (first % 11)
    first_check = 0 if first_check >= 10 else first_check
    if first_check != int(digits[12]):
        return False
    weights = [6] + weights
    second = sum(int(digits[index]) * weights[index] for index in range(13))
    second_check = 11 - (second % 11)
    second_check = 0 if second_check >= 10 else second_check
    return second_check == int(digits[13])


def valid_email(value):
    return bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', str(value or '').strip()))


def parse_date(value, label):
    try:
        return date.fromisoformat(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError(f'{label} inválida.') from exc


def parse_time(value, label):
    try:
        return time.fromisoformat(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError(f'{label} inválida.') from exc


def parse_int(value, label, minimum=None, maximum=None):
    try:
        parsed = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError(f'{label} deve ser um número inteiro.') from exc
    if minimum is not None and parsed < minimum:
        raise ValueError(f'{label} deve ser no mínimo {minimum}.')
    if maximum is not None and parsed > maximum:
        raise ValueError(f'{label} deve ser no máximo {maximum}.')
    return parsed


def parse_decimal(value, label, minimum=None, maximum=None):
    try:
        parsed = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f'{label} deve ser um número.') from exc
    if not parsed.is_finite():
        raise ValueError(f'{label} deve ser um número.')
    if minimum is not None and parsed < Decimal(str(minimum)):
        raise ValueError(f'{label} deve ser no mínimo {minimum}.')
    if maximum is not None and parsed > Decimal(str(maximum)):
        raise ValueError(f'{label} deve ser no máximo {maximum}.')
    return parsed


def validate_password(value):
    value = str(value or '')
    if len(value) < 8:
        raise ValueError('A senha deve ter pelo menos 8 caracteres.')
    if len(value) > 128:
        raise ValueError('A senha deve ter no máximo 128 caracteres.')
    return value
