"""CPF (Cadastro de Pessoas Físicas) helpers.

A CPF has 11 digits, 9 base digits followed by 2 check digits, and is usually
written as ``XXX.XXX.XXX-XX``.
"""

import random
import re
import string

from cpf_cnpj._mod11 import check_digit

__all__ = [
    "calculate_cpf_check_digits",
    "clean_cpf",
    "format_cpf",
    "generate_cpf",
    "validate_cpf",
]

_MASK = str.maketrans("", "", ".-")
_BASE_RE = re.compile(r"[0-9]{9}")
_CPF_RE = re.compile(r"[0-9]{11}")


def clean_cpf(value: str) -> str:
    """Remove the ``.`` and ``-`` mask characters from a CPF.

    Nothing else is changed: whitespace and other characters are kept, so they
    still make :func:`validate_cpf` return ``False``.

    >>> clean_cpf("010.787.400-89")
    '01078740089'
    """
    return value.translate(_MASK)


def _digit(digits: str) -> int:
    weights = range(len(digits) + 1, 1, -1)
    return check_digit(
        sum(int(digit) * weight for digit, weight in zip(digits, weights, strict=True))
    )


def _is_repeated(digits: str) -> bool:
    return len(set(digits)) == 1


def calculate_cpf_check_digits(base: str) -> str:
    """Return the 2 check digits for the first 9 digits of a CPF.

    The mask characters are removed first, so ``"010.787.400"`` is accepted.

    >>> calculate_cpf_check_digits("010787400")
    '89'

    :raises ValueError: if ``base`` is not exactly 9 digits after cleaning.
    """
    digits = clean_cpf(base)
    if not _BASE_RE.fullmatch(digits):
        raise ValueError(f"a CPF base must have exactly 9 digits, got {base!r}")
    first = _digit(digits)
    second = _digit(f"{digits}{first}")
    return f"{first}{second}"


def validate_cpf(value: str, *, strict: bool = False) -> bool:
    """Return ``True`` if ``value`` is a valid CPF, with or without mask.

    By default only the check digits are verified, exactly like 0.1.x did.
    With ``strict=True`` CPFs made of a single repeated digit
    (``000.000.000-00``, ``111.111.111-11``, ...) are rejected too: they pass
    the checksum but are never issued.

    >>> validate_cpf("010.787.400-89")
    True
    >>> validate_cpf("111.111.111-11")
    True
    >>> validate_cpf("111.111.111-11", strict=True)
    False
    """
    cpf = clean_cpf(value)
    if not _CPF_RE.fullmatch(cpf):
        return False
    if strict and _is_repeated(cpf):
        return False
    return cpf[9:] == calculate_cpf_check_digits(cpf[:9])


def format_cpf(value: str) -> str:
    """Return the CPF masked as ``XXX.XXX.XXX-XX``.

    The check digits are not verified; use :func:`validate_cpf` for that.

    >>> format_cpf("01078740089")
    '010.787.400-89'

    :raises ValueError: if ``value`` is not 11 digits after cleaning.
    """
    cpf = clean_cpf(value)
    if not _CPF_RE.fullmatch(cpf):
        raise ValueError(f"a CPF must have exactly 11 digits, got {value!r}")
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def generate_cpf(*, formatted: bool = False) -> str:
    """Return a random valid CPF, meant for tests and fixtures.

    It never returns a repeated-digit CPF, so the result also passes
    ``validate_cpf(..., strict=True)``. Uses :mod:`random`, which is not
    cryptographically secure.
    """
    while True:
        base = "".join(random.choices(string.digits, k=9))
        if not _is_repeated(base):
            break
    cpf = f"{base}{calculate_cpf_check_digits(base)}"
    return format_cpf(cpf) if formatted else cpf
