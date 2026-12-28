## v1.0.0

First release since 2014: the package is rewritten for Python 3, supports the
alphanumeric CNPJ and is now published on PyPI as `cpf-cnpj-br` (the import
package is still `cpf_cnpj`).

### BREAKING CHANGE

- Validation is strict by default, following the Receita Federal rules:
  `validate_cpf`, `validate_cnpj`, `Cpf.validate()` and `Cnpj.validate()`
  reject CPFs with all digits the same (`111.111.111-11`), numeric CNPJs whose
  12 base digits are all the same (`00.000.000/0000-00`) and CNPJs with
  lowercase letters. Pass `strict=False` to restore the 0.1.x behaviour.
- Python 3.10 or newer is required; Python 2 is no longer supported. (0.1.4
  could not be imported on Python 3 at all.)
- The PyPI distribution is renamed from `cpf-cnpj` to `cpf-cnpj-br`. Uninstall
  `cpf-cnpj` before installing `cpf-cnpj-br`: both ship the `cpf_cnpj` module.

### Feat

- Alphanumeric CNPJ (Receita Federal, July 2026): validation, cleaning,
  formatting, check digit calculation and generation. The check digits of
  numeric CNPJs are computed exactly as before.
- Functional API: `validate_cpf`, `clean_cpf`, `format_cpf`,
  `calculate_cpf_check_digits`, `generate_cpf` and the matching `*_cnpj`
  functions.
- `strict` keyword (default `True`) on `validate_cpf`, `validate_cnpj`,
  `Cpf.validate()` and `Cnpj.validate()`; `strict=False` keeps the 0.1.x
  checksum-only behaviour.
- The `Cnpj` class accepts alphanumeric CNPJs.
- Type hints and `py.typed`.

### Fix

- `import cpf_cnpj` works on Python 3 (circular import in `__init__.py`).
- `Cpf.format()` and `Cnpj.format()` clean their input before applying the
  mask.
- `Cpf.validate()` and `Cnpj.validate()` return `False` instead of raising
  `ValueError` on characters that are not allowed.
- `__version__` reports the real version.

### Build

- `pyproject.toml` with hatchling replaces `setup.py` and `requirements.txt`.
- ruff, mypy (strict), pytest with 100% coverage, commitizen and pre-commit.
- GitHub Actions: CI on Python 3.10-3.14, manual version bump and manual PyPI
  release through trusted publishing.

## v0.1.4 (2014-05-13)

- Last release of the original Python 2 package, published as `cpf-cnpj`.
