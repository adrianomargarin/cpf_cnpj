"""The 0.1.x class API: import paths, alphanumeric support and the intended
behaviour changes from 0.1.4 (documented in the README migration notes)."""

import pytest

import cpf_cnpj
from cpf_cnpj import Cnpj, Cpf, validate_cnpj, validate_cpf


def test_import_paths_from_0_1_x() -> None:
    from cpf_cnpj.cpf_cnpj import Cnpj as LegacyCnpj
    from cpf_cnpj.cpf_cnpj import Cpf as LegacyCpf

    assert LegacyCnpj is Cnpj
    assert LegacyCpf is Cpf


def test_package_metadata() -> None:
    assert cpf_cnpj.__version__ == "1.0.0"
    assert cpf_cnpj.__author__ == "Adriano Margarin"
    assert cpf_cnpj.__licence__ == "MIT"


# --- Cnpj -----------------------------------------------------------------------


def test_cnpj_alphanumeric() -> None:
    cnpj = Cnpj("12.ABC.345/01DE-35")
    assert cnpj.cleaning() == "12ABC34501DE35"
    assert cnpj.format() == "12.ABC.345/01DE-35"
    assert cnpj.calculating_first_digit() == "3"
    assert cnpj.calculating_second_digit() == "5"
    assert cnpj.validate() is True
    assert cnpj.cnpj == "12ABC34501DE35"  # validate() stores the cleaned value


def test_cnpj_lowercase_rejected_by_default() -> None:
    cnpj = Cnpj("12.abc.345/01de-35")
    assert cnpj.cleaning() == "12ABC34501DE35"
    assert cnpj.format() == "12.ABC.345/01DE-35"
    assert cnpj.calculating_first_digit() == "3"
    assert cnpj.validate() is False
    assert cnpj.cnpj == "12ABC34501DE35"  # the cleaned value is still stored
    assert Cnpj("12.abc.345/01de-35").validate(strict=False) is True


def test_cnpj_alphanumeric_invalid() -> None:
    assert Cnpj("12.ABC.345/01DE-36").validate() is False


def test_cnpj_calculating_digit() -> None:
    cnpj = Cnpj("")
    assert cnpj.calculating_digit(459) == "3"  # 459 % 11 == 8
    assert cnpj.calculating_digit(424) == "5"  # 424 % 11 == 6
    assert cnpj.calculating_digit(22) == "0"  # remainder 0
    assert cnpj.calculating_digit(12) == "0"  # remainder 1


def test_cnpj_calculating_digits_accept_short_input_like_0_1_4() -> None:
    assert Cnpj("123").calculating_first_digit() == "0"
    assert Cnpj("").calculating_second_digit() == "0"


def test_cnpj_all_zeros_rejected_by_default() -> None:
    assert Cnpj("00.000.000/0000-00").validate() is False
    assert Cnpj("00.000.000/0000-00").validate(strict=False) is True  # 0.1.4


def test_cnpj_format_cleans_first() -> None:
    # 0.1.4 returned "65..02.5.8/61/0-00" for a masked input.
    assert Cnpj("65.025.861/0001-70").format() == "65.025.861/0001-70"


def test_cnpj_format_does_not_validate() -> None:
    assert Cnpj("6188261300019").format() == "61.882.613/0001-9"


@pytest.mark.parametrize(
    "value", ["65025861000x70", "65.025.861/0001-7 ", "#5025861000170"]
)
def test_cnpj_validate_returns_false_on_bad_characters(value: str) -> None:
    # 0.1.4 raised ValueError (from int()) for some of these.
    assert Cnpj(value).validate() is False


@pytest.mark.parametrize("value", ["65 025861000170", "#5025861000170"])
def test_cnpj_calculating_digits_raise_on_bad_characters(value: str) -> None:
    # Same exception type as 0.1.4.
    with pytest.raises(ValueError, match="invalid CNPJ character"):
        Cnpj(value).calculating_first_digit()
    with pytest.raises(ValueError, match="invalid CNPJ character"):
        Cnpj(value).calculating_second_digit()


# --- Cpf ------------------------------------------------------------------------


def test_cpf_format_cleans_first() -> None:
    # 0.1.4 returned "010..78.7.4-00" for a masked input.
    assert Cpf("010.787.400-89").format() == "010.787.400-89"


def test_cpf_format_does_not_validate() -> None:
    assert Cpf("0107874008").format() == "010.787.400-8"


def test_cpf_validate_returns_false_on_letters() -> None:
    # 0.1.4 raised ValueError (from int()).
    assert Cpf("0107874008a").validate() is False


def test_cpf_validate_does_not_mutate() -> None:
    cpf = Cpf("010.787.400-89")
    assert cpf.validate() is True
    assert cpf.cpf == "010.787.400-89"


def test_cpf_repeated_digits_rejected_by_default() -> None:
    assert Cpf("111.111.111-11").validate() is False
    assert Cpf("111.111.111-11").validate(strict=False) is True  # 0.1.4


AGREEMENT_CNPJ = [
    "12.ABC.345/01DE-35",
    "12.abc.345/01de-35",
    "12.ABC.345/01DE-36",
    "65.025.861/0001-70",
    "00.000.000/0000-00",
    "11.111.111/1111-80",
    "AAAAAAAAAAAA45",  # repeated letters are not a numeric base
    "",
    "65025861000x70",
]
AGREEMENT_CPF = [
    "010.787.400-89",
    "111.111.111-11",
    "00000000000",
    "010.787.400-88",
    "",
]


@pytest.mark.parametrize("strict", [True, False])
@pytest.mark.parametrize("value", AGREEMENT_CNPJ)
def test_cnpj_class_and_function_agree(value: str, strict: bool) -> None:
    assert Cnpj(value).validate(strict=strict) == validate_cnpj(value, strict=strict)
    assert Cnpj(value).validate() == validate_cnpj(value)


@pytest.mark.parametrize("strict", [True, False])
@pytest.mark.parametrize("value", AGREEMENT_CPF)
def test_cpf_class_and_function_agree(value: str, strict: bool) -> None:
    assert Cpf(value).validate(strict=strict) == validate_cpf(value, strict=strict)
    assert Cpf(value).validate() == validate_cpf(value)
