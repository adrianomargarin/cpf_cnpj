"""Validate, clean, format and generate Brazilian CPF and CNPJ numbers.

Supports both the classic numeric CNPJ and the alphanumeric CNPJ issued by
Receita Federal since July 2026.
"""

from cpf_cnpj.cnpj import (
    calculate_cnpj_check_digits,
    clean_cnpj,
    format_cnpj,
    generate_cnpj,
    validate_cnpj,
)
from cpf_cnpj.cpf import (
    calculate_cpf_check_digits,
    clean_cpf,
    format_cpf,
    generate_cpf,
    validate_cpf,
)
from cpf_cnpj.cpf_cnpj import Cnpj, Cpf

__version__ = "1.0.0"
__author__ = "Adriano Margarin"
__licence__ = "MIT"

__all__ = [
    "Cnpj",
    "Cpf",
    "calculate_cnpj_check_digits",
    "calculate_cpf_check_digits",
    "clean_cnpj",
    "clean_cpf",
    "format_cnpj",
    "format_cpf",
    "generate_cnpj",
    "generate_cpf",
    "validate_cnpj",
    "validate_cpf",
]
