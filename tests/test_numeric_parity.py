"""Differential tests against the untouched 0.1.4 code.

``tests/cpf_cnpj_0_1_4.py`` is the module exactly as released on PyPI in
0.1.4. These tests feed thousands of numeric inputs (valid, invalid, masked,
of every length) to both implementations. With ``strict=False`` the results
must be identical; with the strict default the only difference allowed is the
documented one: repeated-digit CPFs and numeric CNPJ bases are rejected.
"""

import importlib.util
import random
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from cpf_cnpj import (
    Cnpj,
    Cpf,
    calculate_cnpj_check_digits,
    calculate_cpf_check_digits,
    validate_cnpj,
    validate_cpf,
)

DIGITS = "0123456789"
CNPJ_MASK = str.maketrans("", "", "./-")
CPF_MASK = str.maketrans("", "", ".-")


def _load_0_1_4() -> ModuleType:
    path = Path(__file__).with_name("cpf_cnpj_0_1_4.py")
    spec = importlib.util.spec_from_file_location("cpf_cnpj_0_1_4", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


OLD: Any = _load_0_1_4()


def _mutate_one(rng: random.Random, value: str, positions: range) -> str:
    pos = rng.choice(positions)
    new = str((int(value[pos]) + rng.randrange(1, 10)) % 10)
    return value[:pos] + new + value[pos + 1 :]


def _sprinkle_mask(rng: random.Random, value: str, mask: str) -> str:
    chars = list(value)
    for _ in range(rng.randrange(1, 5)):
        chars.insert(rng.randrange(len(chars) + 1), rng.choice(mask))
    return "".join(chars)


def _cnpj_inputs() -> tuple[list[str], list[str]]:
    rng = random.Random(20260701)
    plain: set[str] = {d * n for d in DIGITS for n in (1, 12, 13, 14, 15)}
    plain |= {"", "65025861000170", "61882613000195", "97373439000100"}
    for d in DIGITS:
        plain.add(d * 12 + calculate_cnpj_check_digits(d * 12))
    for _ in range(600):
        base = "".join(rng.choices(DIGITS, k=12))
        valid = base + calculate_cnpj_check_digits(base)
        plain.add(valid)
        plain.add(_mutate_one(rng, valid, range(14)))
        plain.add("".join(rng.choices(DIGITS, k=14)))
        plain.add("".join(rng.choices(DIGITS, k=rng.randrange(0, 18))))
    masked: set[str] = set()
    for value in sorted(plain):
        if len(value) == 14:
            masked.add(
                f"{value[:2]}.{value[2:5]}.{value[5:8]}/{value[8:12]}-{value[12:]}"
            )
        if value:
            masked.add(_sprinkle_mask(rng, value, "./-"))
    return sorted(plain), sorted(masked)


def _cpf_inputs() -> tuple[list[str], list[str]]:
    rng = random.Random(19700101)
    plain: set[str] = {d * n for d in DIGITS for n in (1, 9, 10, 11, 12)}
    plain |= {"", "01078740089", "85725262502", "0107874008"}
    for _ in range(600):
        base = "".join(rng.choices(DIGITS, k=9))
        valid = base + calculate_cpf_check_digits(base)
        plain.add(valid)
        plain.add(_mutate_one(rng, valid, range(11)))
        plain.add("".join(rng.choices(DIGITS, k=11)))
        plain.add("".join(rng.choices(DIGITS, k=rng.randrange(0, 15))))
    masked: set[str] = set()
    for value in sorted(plain):
        if len(value) == 11:
            masked.add(f"{value[:3]}.{value[3:6]}.{value[6:9]}-{value[9:]}")
        if value:
            masked.add(_sprinkle_mask(rng, value, ".-"))
    return sorted(plain), sorted(masked)


CNPJ_PLAIN, CNPJ_MASKED = _cnpj_inputs()
CPF_PLAIN, CPF_MASKED = _cpf_inputs()


def test_inputs_cover_both_outcomes() -> None:
    assert sum(OLD.Cnpj(v).validate() for v in CNPJ_PLAIN) > 500
    assert sum(not OLD.Cnpj(v).validate() for v in CNPJ_PLAIN) > 500
    assert sum(OLD.Cpf(v).validate() for v in CPF_PLAIN) > 500
    assert sum(not OLD.Cpf(v).validate() for v in CPF_PLAIN) > 500


def test_cnpj_validate_not_strict_matches_0_1_4() -> None:
    mismatches = []
    for value in CNPJ_PLAIN + CNPJ_MASKED:
        old, new = OLD.Cnpj(value), Cnpj(value)
        expected = old.validate()
        if new.validate(strict=False) != expected:
            mismatches.append(value)
        if validate_cnpj(value, strict=False) != expected:
            mismatches.append(value)
        if new.cnpj != old.cnpj:  # validate() stores the cleaned value
            mismatches.append(value)
    assert mismatches == []


def test_cnpj_validate_strict_differs_only_on_repeated_digits() -> None:
    mismatches = []
    rejected = set()
    for value in CNPJ_PLAIN + CNPJ_MASKED:
        old_result = OLD.Cnpj(value).validate()
        repeated = len(set(value.translate(CNPJ_MASK)[:12])) == 1
        expected = old_result and not repeated
        if old_result and repeated:
            rejected.add(value.translate(CNPJ_MASK))
        if Cnpj(value).validate() != expected or validate_cnpj(value) != expected:
            mismatches.append(value)
    assert mismatches == []
    # All ten repeated-digit bases with valid check digits are in the inputs.
    assert len(rejected) == 10


def test_cnpj_helpers_match_0_1_4() -> None:
    mismatches = []
    for value in CNPJ_PLAIN:
        old, new = OLD.Cnpj(value), Cnpj(value)
        pairs = [
            (old.cleaning(), new.cleaning()),
            (old.format(), new.format()),
            (old.calculating_first_digit(), new.calculating_first_digit()),
            (old.calculating_second_digit(), new.calculating_second_digit()),
        ]
        if any(a != b for a, b in pairs):
            mismatches.append(value)
    for value in CNPJ_MASKED:
        if OLD.Cnpj(value).cleaning() != Cnpj(value).cleaning():
            mismatches.append(value)
    assert mismatches == []


def test_cpf_validate_strict_differs_only_on_repeated_digits() -> None:
    mismatches = []
    rejected = set()
    for value in CPF_PLAIN + CPF_MASKED:
        old_result = OLD.Cpf(value).validate()
        repeated = len(set(value.translate(CPF_MASK))) == 1
        expected = old_result and not repeated
        if old_result and repeated:
            rejected.add(value.translate(CPF_MASK))
        if Cpf(value).validate() != expected or validate_cpf(value) != expected:
            mismatches.append(value)
    assert mismatches == []
    assert len(rejected) == 10


def test_cpf_not_strict_matches_0_1_4() -> None:
    mismatches = []
    for value in CPF_PLAIN + CPF_MASKED:
        old, new = OLD.Cpf(value), Cpf(value)
        expected = old.validate()
        if new.validate(strict=False) != expected:
            mismatches.append(value)
        if validate_cpf(value, strict=False) != expected:
            mismatches.append(value)
        if new.validate_size() != old.validate_size():
            mismatches.append(value)
        if new.cleaning() != old.cleaning():
            mismatches.append(value)
    for value in CPF_PLAIN:
        if OLD.Cpf(value).format() != Cpf(value).format():
            mismatches.append(value)
    assert mismatches == []


@pytest.mark.parametrize(
    "value",
    ["0107874008a", "01078740 89", "a1078740089", "010.787.400-8#"],
)
def test_cpf_returns_false_where_0_1_4_raised(value: str) -> None:
    with pytest.raises(ValueError, match="invalid literal"):
        OLD.Cpf(value).validate()
    assert Cpf(value).validate() is False
    assert Cpf(value).validate(strict=False) is False


@pytest.mark.parametrize(
    "value",
    ["65025861000x70", "6502586100 170", "#5025861000170"],
)
def test_cnpj_returns_false_where_0_1_4_raised(value: str) -> None:
    with pytest.raises(ValueError, match="invalid literal"):
        OLD.Cnpj(value).validate()
    assert Cnpj(value).validate() is False
    assert Cnpj(value).validate(strict=False) is False


def test_cnpj_with_letters_raised_in_0_1_4_and_now_validates() -> None:
    with pytest.raises(ValueError, match="invalid literal"):
        OLD.Cnpj("12ABC34501DE35").validate()
    assert Cnpj("12ABC34501DE35").validate() is True


def test_format_of_masked_input_changed_on_purpose() -> None:
    # 0.1.4 sliced the raw input; format() now cleans it first.
    assert OLD.Cpf("010.787.400-89").format() == "010..78.7.4-00"
    assert Cpf("010.787.400-89").format() == "010.787.400-89"
    assert OLD.Cnpj("65.025.861/0001-70").format() == "65..02.5.8/61/0-00"
    assert Cnpj("65.025.861/0001-70").format() == "65.025.861/0001-70"
