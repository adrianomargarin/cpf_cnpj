"""The original 0.1.x class-based API, kept for backward compatibility.

New code should prefer the functions exported by :mod:`cpf_cnpj`
(:func:`~cpf_cnpj.validate_cpf`, :func:`~cpf_cnpj.validate_cnpj`, ...). These
classes keep the 0.1.x names, signatures and return types, and :class:`Cnpj`
now understands the alphanumeric CNPJ.

``validate()`` follows the same strict rules as the functions by default.
Pass ``strict=False`` to get the 0.1.x result.
"""

from cpf_cnpj._mod11 import check_digit
from cpf_cnpj.cnpj import (
    _FIRST_WEIGHTS,
    _SECOND_WEIGHTS,
    _weighted_digit,
    clean_cnpj,
    validate_cnpj,
)
from cpf_cnpj.cpf import clean_cpf, validate_cpf

__all__ = ["Cnpj", "Cpf"]


class Cnpj:
    """A CNPJ, numeric or alphanumeric, with or without mask."""

    def __init__(self, cnpj: str) -> None:
        self.cnpj = cnpj

    def calculating_digit(self, result: int) -> str:
        """Turn a weighted sum into a check digit (modulo 11 rule)."""
        return str(check_digit(result))

    def calculating_first_digit(self) -> str:
        """Compute the first check digit from the first 12 characters.

        :raises ValueError: on a character outside ``0-9`` and ``A-Z``.
        """
        return str(_weighted_digit(self.cleaning(), _FIRST_WEIGHTS))

    def calculating_second_digit(self) -> str:
        """Compute the second check digit from the first 13 characters.

        :raises ValueError: on a character outside ``0-9`` and ``A-Z``.
        """
        return str(_weighted_digit(self.cleaning(), _SECOND_WEIGHTS))

    def validate(self, *, strict: bool = True) -> bool:
        """Return ``True`` if the CNPJ is valid, like :func:`~cpf_cnpj.validate_cnpj`.

        ``strict=False`` gives the 0.1.x result. As in 0.1.x, the cleaned
        value is stored back in :attr:`cnpj`.
        """
        valid = validate_cnpj(self.cnpj, strict=strict)
        self.cnpj = self.cleaning()
        return valid

    def cleaning(self) -> str:
        """Return the CNPJ without ``.``, ``/`` and ``-``, letters uppercased."""
        return clean_cnpj(self.cnpj)

    def format(self) -> str:
        """Return the CNPJ masked as ``XX.XXX.XXX/XXXX-DD``.

        Like 0.1.x it does not validate anything; use
        :func:`cpf_cnpj.format_cnpj` if you want an error on bad input.
        """
        cnpj = self.cleaning()
        return f"{cnpj[0:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:14]}"


class Cpf:
    """A CPF, with or without mask."""

    def __init__(self, cpf: str) -> None:
        self.cpf = cpf

    def validate_size(self) -> bool:
        """Return ``True`` if the cleaned CPF has 11 characters."""
        return len(self.cleaning()) == 11

    def validate(self, *, strict: bool = True) -> bool:
        """Return ``True`` if the CPF is valid, like :func:`~cpf_cnpj.validate_cpf`.

        ``strict=False`` gives the 0.1.x result.
        """
        return validate_cpf(self.cpf, strict=strict)

    def cleaning(self) -> str:
        """Return the CPF without ``.`` and ``-``."""
        return clean_cpf(self.cpf)

    def format(self) -> str:
        """Return the CPF masked as ``XXX.XXX.XXX-XX``.

        Like 0.1.x it does not validate anything; use
        :func:`cpf_cnpj.format_cpf` if you want an error on bad input.
        """
        cpf = self.cleaning()
        return f"{cpf[0:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:11]}"
