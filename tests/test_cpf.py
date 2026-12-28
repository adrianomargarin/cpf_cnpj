"""Tests for the CPF functions."""

import random
import re
from collections.abc import Sequence

import pytest

from cpf_cnpj import (
    calculate_cpf_check_digits,
    clean_cpf,
    format_cpf,
    generate_cpf,
    validate_cpf,
)

MASKED = re.compile(r"[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}")
REPEATED = [digit * 11 for digit in "0123456789"]


@pytest.mark.parametrize(
    "value",
    ["010.787.400-89", "01078740089", "857.252.625-02", "85725262502", "0107874008-9"],
)
def test_valid(value: str) -> None:
    assert validate_cpf(value)
    assert validate_cpf(value, strict=False)


@pytest.mark.parametrize(
    "value",
    [
        "010.787.400-88",  # wrong second check digit
        "010.787.400-99",  # wrong first check digit
        "010.787.400-8",  # too short
        "0107874008",
        "010787400890",  # too long
        "",
        " 01078740089",  # whitespace is not stripped
        "010 787 400 89",
        "010/787/400-89",  # "/" is not a CPF mask character
        "0107874008a",  # letter
        "\u0660\u0661078740089",  # Arabic-Indic digits
        "\uff10\uff11078740089",  # fullwidth digits
    ],
)
def test_invalid(value: str) -> None:
    assert not validate_cpf(value)
    assert not validate_cpf(value, strict=False)


@pytest.mark.parametrize("value", REPEATED)
def test_repeated_digits_rejected_by_default(value: str) -> None:
    # They pass the checksum (and passed in 0.1.x), but are never issued.
    assert validate_cpf(value) is False
    assert validate_cpf(value, strict=True) is False
    assert validate_cpf(f"{value[:3]}.{value[3:6]}.{value[6:9]}-{value[9:]}") is False
    assert validate_cpf(value, strict=False) is True


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("010.787.400-89", "01078740089"),
        ("01078740089", "01078740089"),
        (" 010.787/400-89 ", " 010787/40089 "),
        ("", ""),
    ],
)
def test_clean_cpf(value: str, expected: str) -> None:
    assert clean_cpf(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("01078740089", "010.787.400-89"),
        ("010.787.400-89", "010.787.400-89"),
        ("01078740000", "010.787.400-00"),  # check digits are not verified
    ],
)
def test_format_cpf(value: str, expected: str) -> None:
    assert format_cpf(value) == expected


@pytest.mark.parametrize("value", ["", "0107874008", "010787400890", "0107874008a"])
def test_format_cpf_rejects_bad_shape(value: str) -> None:
    with pytest.raises(ValueError, match="a CPF must have exactly 11 digits"):
        format_cpf(value)


@pytest.mark.parametrize(
    ("base", "expected"),
    [("010787400", "89"), ("010.787.400", "89"), ("857252625", "02")],
)
def test_calculate_check_digits(base: str, expected: str) -> None:
    assert calculate_cpf_check_digits(base) == expected


@pytest.mark.parametrize(
    "base", ["", "01078740", "0107874000", "01078740a", " 010787400"]
)
def test_calculate_check_digits_rejects_bad_base(base: str) -> None:
    with pytest.raises(ValueError, match="a CPF base must have exactly 9 digits"):
        calculate_cpf_check_digits(base)


def test_generate() -> None:
    for _ in range(300):
        cpf = generate_cpf()
        assert len(cpf) == 11
        assert cpf.isdigit()
        assert validate_cpf(cpf, strict=True)


def test_generate_formatted() -> None:
    cpf = generate_cpf(formatted=True)
    assert MASKED.fullmatch(cpf)
    assert validate_cpf(cpf, strict=True)


def test_generate_skips_repeated_digits(monkeypatch: pytest.MonkeyPatch) -> None:
    bases = iter(["000000000", "999999999", "010787400"])

    def choices(population: Sequence[str], *, k: int) -> list[str]:
        return list(next(bases))

    monkeypatch.setattr(random, "choices", choices)
    assert generate_cpf() == "01078740089"
