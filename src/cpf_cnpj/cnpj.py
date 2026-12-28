"""CNPJ (Cadastro Nacional da Pessoa Jurídica) helpers.

A CNPJ has 14 characters and is written as ``XX.XXX.XXX/XXXX-DD``: an
8-character root, a 4-character branch number and 2 check digits.

Since July 2026 Receita Federal also issues *alphanumeric* CNPJs. The first 12
characters may be digits ``0-9`` or uppercase letters ``A-Z``; the 2 check
digits are still numeric. Both formats coexist and share one modulo 11
algorithm in which every character is worth its ASCII code minus 48: digits
keep their face value (``"7"`` is 7) and letters go from ``"A"`` = 17 to
``"Z"`` = 42, so the check digits of purely numeric CNPJs are the same as
before.

Sources:

* Receita Federal FAQ, question 14:
  https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/cnpj/cnpj-alfanumerico.pdf
* Receita Federal reference routines (Java, Python, TypeScript):
  https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj
"""

import random
import re
import string

from cpf_cnpj._mod11 import check_digit

__all__ = [
    "calculate_cnpj_check_digits",
    "clean_cnpj",
    "format_cnpj",
    "generate_cnpj",
    "validate_cnpj",
]

_ALPHABET = string.digits + string.ascii_uppercase
_MASK = str.maketrans("", "", "./-")
# Uppercases ASCII letters only, so no other Unicode character can turn into
# a valid CNPJ character (str.upper() maps the dotless "\u0131" to "I").
_NORMALIZE = str.maketrans(string.ascii_lowercase, string.ascii_uppercase, "./-")
_BASE_RE = re.compile(r"[0-9A-Z]{12}")
_CNPJ_RE = re.compile(r"[0-9A-Z]{12}[0-9]{2}")
_FIRST_WEIGHTS = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_SECOND_WEIGHTS = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def _char_value(char: str) -> int:
    """Value of one CNPJ character in the weighted sum: ASCII code minus 48."""
    if len(char) != 1 or char not in _ALPHABET:
        raise ValueError(f"invalid CNPJ character: {char!r}")
    return ord(char) - 48


def _weighted_digit(chars: str, weights: tuple[int, ...]) -> int:
    # strict=False keeps the 0.1.x behaviour of the legacy helpers, which
    # accepted inputs shorter than the weights.
    return check_digit(
        sum(
            _char_value(char) * weight
            for char, weight in zip(chars, weights, strict=False)
        )
    )


def _is_repeated_digits(base: str) -> bool:
    return base.isdigit() and len(set(base)) == 1


def clean_cnpj(value: str) -> str:
    """Remove the ``.``, ``/`` and ``-`` mask characters and uppercase letters.

    Nothing else is changed: whitespace and other characters are kept, so they
    still make :func:`validate_cnpj` return ``False``.

    >>> clean_cnpj("12.abc.345/01de-35")
    '12ABC34501DE35'
    """
    return value.translate(_NORMALIZE)


def calculate_cnpj_check_digits(base: str) -> str:
    """Return the 2 check digits for the first 12 characters of a CNPJ.

    Works for numeric and alphanumeric CNPJs. The input is cleaned first, so
    ``"12.ABC.345/01DE"`` is accepted.

    >>> calculate_cnpj_check_digits("12.ABC.345/01DE")
    '35'
    >>> calculate_cnpj_check_digits("650258610001")
    '70'

    :raises ValueError: if ``base`` is not exactly 12 characters in ``0-9`` or
        ``A-Z`` after cleaning.
    """
    chars = clean_cnpj(base)
    if not _BASE_RE.fullmatch(chars):
        raise ValueError(
            f"a CNPJ base must have exactly 12 characters (0-9, A-Z), got {base!r}"
        )
    first = _weighted_digit(chars, _FIRST_WEIGHTS)
    second = _weighted_digit(f"{chars}{first}", _SECOND_WEIGHTS)
    return f"{first}{second}"


def validate_cnpj(value: str, *, strict: bool = True) -> bool:
    """Return ``True`` if ``value`` is a valid numeric or alphanumeric CNPJ.

    The mask is optional. By default (``strict=True``) the official Receita
    Federal rules apply: letters must be uppercase, and numeric CNPJs whose
    first 12 digits are all the same (such as ``00.000.000/0000-00``) are
    rejected, like the official CNPJ simulator does.

    ``strict=False`` reproduces 0.1.x: lowercase letters are uppercased first
    and only the check digits are verified, so every numeric CNPJ gets the
    same result as in 0.1.x.

    >>> validate_cnpj("12.ABC.345/01DE-35")
    True
    >>> validate_cnpj("12.abc.345/01de-35")
    False
    >>> validate_cnpj("12.abc.345/01de-35", strict=False)
    True
    >>> validate_cnpj("00.000.000/0000-00")
    False
    >>> validate_cnpj("00.000.000/0000-00", strict=False)
    True
    """
    cnpj = value.translate(_MASK) if strict else clean_cnpj(value)
    if not _CNPJ_RE.fullmatch(cnpj):
        return False
    base = cnpj[:12]
    if strict and _is_repeated_digits(base):
        return False
    return cnpj[12:] == calculate_cnpj_check_digits(base)


def format_cnpj(value: str) -> str:
    """Return the CNPJ masked as ``XX.XXX.XXX/XXXX-DD`` (letters uppercased).

    The check digits are not verified; use :func:`validate_cnpj` for that.

    >>> format_cnpj("12abc34501de35")
    '12.ABC.345/01DE-35'

    :raises ValueError: if ``value`` is not 12 characters in ``0-9`` or
        ``A-Z`` followed by 2 digits, after cleaning.
    """
    cnpj = clean_cnpj(value)
    if not _CNPJ_RE.fullmatch(cnpj):
        raise ValueError(
            "a CNPJ must have 12 characters (0-9, A-Z) followed by 2 digits, "
            f"got {value!r}"
        )
    return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"


def generate_cnpj(*, alphanumeric: bool = False, formatted: bool = False) -> str:
    """Return a random valid CNPJ, meant for tests and fixtures.

    With ``alphanumeric=True`` the first 12 characters are drawn from ``0-9``
    and ``A-Z`` and at least one of them is a letter. The result always passes
    :func:`validate_cnpj`. Uses :mod:`random`, which is not cryptographically
    secure.
    """
    alphabet = _ALPHABET if alphanumeric else string.digits
    while True:
        base = "".join(random.choices(alphabet, k=12))
        if alphanumeric and base.isdigit():
            continue  # make sure the result really is alphanumeric
        if not _is_repeated_digits(base):
            break
    cnpj = f"{base}{calculate_cnpj_check_digits(base)}"
    return format_cnpj(cnpj) if formatted else cnpj
