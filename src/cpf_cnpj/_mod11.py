"""Modulo 11 rule shared by the CPF and CNPJ check digits."""


def check_digit(total: int) -> int:
    """Turn a weighted sum into a check digit.

    A remainder of 0 or 1 gives ``0``; any other remainder ``r`` gives
    ``11 - r``.
    """
    remainder = total % 11
    return 0 if remainder < 2 else 11 - remainder
