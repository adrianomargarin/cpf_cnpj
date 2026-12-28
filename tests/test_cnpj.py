"""Tests for the CNPJ functions, numeric and alphanumeric.

The official test vectors come from these sources:

[FAQ]    Receita Federal, "Perguntas e Respostas - CNPJ Alfanumerico" (PDF, 2026-04)
         https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/cnpj/cnpj-alfanumerico.pdf
[SERPRO] Serpro, "Calculo dos digitos verificadores de CNPJ alfanumerico" (PDF)
         https://serpro.gov.br/menu/noticias/videos/calculodvcnpjalfanaumerico.pdf
[RFB]    Receita Federal reference routines, codigos-cnpj.zip: TesterCalculo.java,
         TesterValidacao.java and typescript/test.ts
         https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj
[SIM]    Receita Federal "Simulador Nacional de CNPJ" (validation rules in its
         JavaScript bundle)
         https://servicos.receitafederal.gov.br/servico/cnpj-alfa/simular
"""

import random
import re
import string
from collections.abc import Sequence

import pytest

from cpf_cnpj import (
    calculate_cnpj_check_digits,
    clean_cnpj,
    format_cnpj,
    generate_cnpj,
    validate_cnpj,
)
from cpf_cnpj.cnpj import _FIRST_WEIGHTS, _SECOND_WEIGHTS, _char_value

MASKED = re.compile(r"[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-[0-9]{2}")

# --- Official vectors -------------------------------------------------------

# [RFB] TesterCalculo.java and test.ts: base -> expected check digits.
OFFICIAL_CHECK_DIGITS = [
    ("12ABC34501DE", "35"),
    ("1345C3A50001", "06"),
    ("R55231B30007", "57"),
    ("90.021.382/0001", "22"),
    ("90.024.778/0001", "23"),
    ("90.025.108/0001", "21"),
    ("90.025.255/0001", "00"),
    ("90.024.420/0001", "09"),
    ("000000000001", "91"),
    ("12.ABC.345/01DE", "35"),
]

# [RFB] test.ts: inputs for which the check digits cannot be computed.
OFFICIAL_CHECK_DIGIT_ERRORS = [
    "",  # empty
    "'!@#$%&*-_=+^~",  # only characters that are not allowed
    "$0123456789A",  # not allowed at the start
    "012345?6789A",  # not allowed in the middle
    "0123456789A#",  # not allowed at the end
    "00000000000",  # too short
    "00000000000191",  # too long
]

# [RFB] TesterValidacao.java and test.ts: valid CNPJs.
OFFICIAL_VALID = [
    "12ABC34501DE35",
    "1345C3A5000106",
    "12.ABC.345/01DE-35",
    "90.021.382/0001-22",
    "90.024.778/000123",
    "90.025.108/0001-21",
    "90.025.255/0001-00",
    "90.024.420/0001-09",
    "90.024.781/0001-47",
    "04.740.714/0001-97",
    "44.108.058/0001-29",
    "90.024.780/0001-00",
    "90.024.779/0001-78",
    "00000000000191",
    "ABCDEFGHIJKL80",
]

# [RFB] TesterValidacao.java and test.ts: invalid CNPJs, in every mode.
OFFICIAL_INVALID = [
    "R55231B3000700",  # wrong check digits
    "90.025.108/000101",  # wrong check digits
    "90.025.255/0001",  # too short
    "90.024.420/0001A2",  # letter in a check digit
    "",  # empty
    "'!@#$%&*-_=+^~",  # only characters that are not allowed
    "$0123456789ABC",  # not allowed at the start
    "0123456?789ABC",  # not allowed in the middle
    "0123456789ABC#",  # not allowed at the end
    "0000000000019",  # too short
    "000000000001911",  # too long
    "0000000000019L",  # letter in the second check digit
    "000000000001P1",  # letter in the first check digit
    "00000000000192",  # wrong check digits
    "ABCDEFGHIJKL81",  # wrong check digits
]

# [RFB] Invalid in the reference routines, which reject lowercase letters and
# the all-zero CNPJ. Rejected by default here too; only strict=False (the 0.1.x
# behaviour) uppercases letters and accepts them.
OFFICIAL_INVALID_UNLESS_NOT_STRICT = [
    "1345c3A5000106",  # lowercase letter
    "12.ABc.345/01DE-35",  # lowercase letter
    "00000000000000",  # all zeros
    "00.000.000/0000-00",  # all zeros, masked
]


@pytest.mark.parametrize(("base", "expected"), OFFICIAL_CHECK_DIGITS)
def test_official_check_digits(base: str, expected: str) -> None:
    assert calculate_cnpj_check_digits(base) == expected


@pytest.mark.parametrize("base", OFFICIAL_CHECK_DIGIT_ERRORS)
def test_official_check_digit_errors(base: str) -> None:
    with pytest.raises(ValueError, match="CNPJ base"):
        calculate_cnpj_check_digits(base)


def test_lowercase_base_is_normalized_unlike_the_reference_routine() -> None:
    # [RFB] test.ts expects an error for "12ABc34501DE"; this library
    # uppercases letters when computing check digits (only validation rejects
    # lowercase).
    assert calculate_cnpj_check_digits("12ABc34501DE") == "35"


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("value", OFFICIAL_VALID)
def test_official_valid(value: str, strict: bool) -> None:
    assert validate_cnpj(value, strict=strict) is True


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("value", OFFICIAL_INVALID)
def test_official_invalid(value: str, strict: bool) -> None:
    assert validate_cnpj(value, strict=strict) is False


@pytest.mark.parametrize("value", OFFICIAL_INVALID_UNLESS_NOT_STRICT)
def test_official_invalid_unless_not_strict(value: str) -> None:
    assert validate_cnpj(value) is False
    assert validate_cnpj(value, strict=True) is False
    assert validate_cnpj(value, strict=False) is True


@pytest.mark.parametrize(
    "value", ["12.abc.345/01de-35", "12abc34501de35", "12.ABC.345/01De-35"]
)
def test_lowercase_rejected_by_default(value: str) -> None:
    assert validate_cnpj(value) is False
    assert validate_cnpj(value, strict=False) is True
    # Cleaning and formatting still uppercase.
    assert clean_cnpj(value) == "12ABC34501DE35"
    assert format_cnpj(value) == "12.ABC.345/01DE-35"


@pytest.mark.parametrize("digit", list(string.digits))
def test_repeated_numeric_base_rejected_by_default(digit: str) -> None:
    base = digit * 12
    cnpj = base + calculate_cnpj_check_digits(base)
    assert validate_cnpj(cnpj) is False
    assert validate_cnpj(format_cnpj(cnpj)) is False
    assert validate_cnpj(cnpj, strict=False) is True


def test_faq_q14_character_values() -> None:
    # [FAQ] question 14: each character is worth its ASCII code minus 48.
    assert [_char_value(c) for c in string.digits] == list(range(10))
    assert [_char_value(c) for c in string.ascii_uppercase] == list(range(17, 43))


def test_faq_q14_and_serpro_worked_example() -> None:
    # [FAQ] question 14 and [SERPRO] sections 1.1 and 1.2, step by step.
    values = [_char_value(c) for c in "12ABC34501DE"]
    assert values == [1, 2, 17, 18, 19, 3, 4, 5, 0, 1, 20, 21]

    products = [v * w for v, w in zip(values, _FIRST_WEIGHTS, strict=True)]
    assert products == [5, 8, 51, 36, 171, 24, 28, 30, 0, 4, 60, 42]
    assert sum(products) == 459
    assert 459 % 11 == 8  # first check digit: 11 - 8 = 3

    products = [v * w for v, w in zip([*values, 3], _SECOND_WEIGHTS, strict=True)]
    assert products == [6, 10, 68, 54, 38, 27, 32, 35, 0, 5, 80, 63, 6]
    assert sum(products) == 424
    assert 424 % 11 == 6  # second check digit: 11 - 6 = 5

    assert calculate_cnpj_check_digits("12.ABC.345/01DE") == "35"
    assert validate_cnpj("12.ABC.345/01DE-35")


@pytest.mark.parametrize(
    "value",
    [
        "12.345.678/0001-95",  # [FAQ] question 17
        "AA345678/000A-29",  # [FAQ] question 23, example 2
        "12.345.678/000A-08",  # [FAQ] question 23, example 3
    ],
)
def test_faq_examples(value: str) -> None:
    assert validate_cnpj(value, strict=True)


def test_faq_q23_example_1_has_illustrative_check_digits() -> None:
    # [FAQ] question 23 shows "AA345678/0003-29", which reuses the check
    # digits of example 2. The rule of question 14 gives 86 for this base.
    assert not validate_cnpj("AA345678/0003-29")
    assert calculate_cnpj_check_digits("AA345678/0003") == "86"
    assert validate_cnpj("AA345678/0003-86")


def test_simulator_rejects_repeated_numeric_base() -> None:
    # [SIM] rejects numeric CNPJs whose 12 base digits are all the same.
    assert calculate_cnpj_check_digits("111111111111") == "80"
    assert validate_cnpj("11.111.111/1111-80") is False
    assert validate_cnpj("11.111.111/1111-80", strict=False) is True
    # Repeated letters are not a numeric base, so they stay valid.
    letters = "AAAAAAAAAAAA" + calculate_cnpj_check_digits("AAAAAAAAAAAA")
    assert validate_cnpj(letters) is True


# --- Numeric CNPJs ------------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    ["65.025.861/0001-70", "65025861000170", "97.373.439/0001-00", "97373439000100"],
)
def test_numeric_valid(value: str) -> None:
    assert validate_cnpj(value)
    assert validate_cnpj(value, strict=False)


@pytest.mark.parametrize(
    "value",
    [
        "61.882.613/0001-95",  # wrong check digits
        "61882613000195",
        "61.882.613/0001-9",  # too short
        "6188261300019",
        "650258610001700",  # too long
        " 65025861000170",  # whitespace is not stripped
        "65025861000170\n",
        "65 025 861 0001 70",
        "65_025_861_0001_70",  # not a mask character
    ],
)
def test_numeric_invalid(value: str) -> None:
    assert not validate_cnpj(value)
    assert not validate_cnpj(value, strict=False)


def test_any_wrong_check_digit_is_rejected() -> None:
    for wrong in "0123456789":
        if wrong != "5":
            assert not validate_cnpj(f"12ABC34501DE3{wrong}")
        if wrong != "3":
            assert not validate_cnpj(f"12ABC34501DE{wrong}5")


@pytest.mark.parametrize(
    "value",
    [
        "\u0661\u0662ABC34501DE35",  # Arabic-Indic digits
        "\uff11\uff12ABC34501DE35",  # fullwidth digits
        "12ABC34501DE\uff13\uff15",  # fullwidth check digits
        "ABCDEFGH\u0131JKL80",  # dotless i, whose str.upper() is "I"
        "12\u00c1BC34501DE35",  # accented letter
    ],
)
def test_non_ascii_lookalikes_are_rejected(value: str) -> None:
    assert not validate_cnpj(value)
    with pytest.raises(ValueError, match="CNPJ"):
        format_cnpj(value)


# --- clean / format -----------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("12.ABC.345/01DE-35", "12ABC34501DE35"),
        ("12.abc.345/01de-35", "12ABC34501DE35"),
        ("65.025.861/0001-70", "65025861000170"),
        ("65025861000170", "65025861000170"),
        (" 12.ABC/ 35 ", " 12ABC 35 "),
        ("\u0131", "\u0131"),
        ("", ""),
    ],
)
def test_clean_cnpj(value: str, expected: str) -> None:
    assert clean_cnpj(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("12ABC34501DE35", "12.ABC.345/01DE-35"),
        ("12abc34501de35", "12.ABC.345/01DE-35"),
        ("12.ABC.345/01DE-35", "12.ABC.345/01DE-35"),
        ("65025861000170", "65.025.861/0001-70"),
        ("12ABC34501DE00", "12.ABC.345/01DE-00"),  # check digits are not verified
    ],
)
def test_format_cnpj(value: str, expected: str) -> None:
    assert format_cnpj(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "1234",
        "12ABC34501DE3",
        "12ABC34501DE355",
        "12ABC34501DE3A",
        " 12ABC34501DE35",
    ],
)
def test_format_cnpj_rejects_bad_shape(value: str) -> None:
    with pytest.raises(ValueError, match="a CNPJ must have"):
        format_cnpj(value)


def test_char_value_rejects_invalid_characters() -> None:
    for char in ["a", " ", "#", "", "AB", "\u0661"]:
        with pytest.raises(ValueError, match="invalid CNPJ character"):
            _char_value(char)


# --- generate -----------------------------------------------------------------


def test_generate_numeric() -> None:
    for _ in range(300):
        cnpj = generate_cnpj()
        assert len(cnpj) == 14
        assert cnpj.isdigit()
        assert validate_cnpj(cnpj, strict=True)


def test_generate_alphanumeric() -> None:
    for _ in range(300):
        cnpj = generate_cnpj(alphanumeric=True)
        assert len(cnpj) == 14
        assert any(c in string.ascii_uppercase for c in cnpj[:12])
        assert cnpj[12:].isdigit()
        assert validate_cnpj(cnpj, strict=True)


@pytest.mark.parametrize("alphanumeric", [False, True])
def test_generate_formatted(alphanumeric: bool) -> None:
    cnpj = generate_cnpj(alphanumeric=alphanumeric, formatted=True)
    assert MASKED.fullmatch(cnpj)
    assert validate_cnpj(cnpj, strict=True)


def _fake_choices(monkeypatch: pytest.MonkeyPatch, bases: Sequence[str]) -> None:
    remaining = iter(bases)

    def choices(population: Sequence[str], *, k: int) -> list[str]:
        return list(next(remaining))

    monkeypatch.setattr(random, "choices", choices)


def test_generate_numeric_skips_repeated_digits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fake_choices(monkeypatch, ["000000000000", "777777777777", "123456780001"])
    assert generate_cnpj() == "12345678000195"


def test_generate_alphanumeric_always_has_a_letter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fake_choices(monkeypatch, ["123456780001", "12ABC34501DE"])
    assert generate_cnpj(alphanumeric=True) == "12ABC34501DE35"
