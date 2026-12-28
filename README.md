# cpf_cnpj

[![CI](https://github.com/adrianomargarin/cpf_cnpj/actions/workflows/ci.yml/badge.svg)](https://github.com/adrianomargarin/cpf_cnpj/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)
![Typed: mypy strict](https://img.shields.io/badge/typed-mypy%20strict-blue)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Validate, clean, format and generate Brazilian **CPF** and **CNPJ** numbers,
including the **alphanumeric CNPJ** that Receita Federal issues since July 2026.

- Numeric and alphanumeric CNPJ, with or without the mask
- Check digit calculation and random generators for test data
- Pure Python, no dependencies, fully typed (`py.typed`), Python 3.10+
- The 0.1.x `Cpf` and `Cnpj` classes still work

## Installation

```bash
pip install cpf-cnpj-br
```

The import package is `cpf_cnpj`.

> **Moved from `cpf-cnpj`.** Versions up to 0.1.4 were published on PyPI as
> `cpf-cnpj`. That PyPI project is no longer accessible, so new releases are
> published as `cpf-cnpj-br`. To upgrade, run
> `pip uninstall cpf-cnpj && pip install cpf-cnpj-br`. Import paths stay the
> same. Never install both distributions: they ship the same `cpf_cnpj`
> module and would overwrite each other.

## Usage

### CPF

```python
from cpf_cnpj import (
    calculate_cpf_check_digits,
    clean_cpf,
    format_cpf,
    generate_cpf,
    validate_cpf,
)

validate_cpf("010.787.400-89")  # True
validate_cpf("01078740089")  # True
validate_cpf("010.787.400-88")  # False

clean_cpf("010.787.400-89")  # '01078740089'
format_cpf("01078740089")  # '010.787.400-89'
calculate_cpf_check_digits("010787400")  # '89'

generate_cpf()  # e.g. '31605305073'
generate_cpf(formatted=True)  # e.g. '400.481.269-00'
```

### Numeric CNPJ

```python
from cpf_cnpj import (
    calculate_cnpj_check_digits,
    clean_cnpj,
    format_cnpj,
    generate_cnpj,
    validate_cnpj,
)

validate_cnpj("65.025.861/0001-70")  # True
validate_cnpj("65025861000170")  # True
validate_cnpj("61.882.613/0001-95")  # False

clean_cnpj("65.025.861/0001-70")  # '65025861000170'
format_cnpj("65025861000170")  # '65.025.861/0001-70'
calculate_cnpj_check_digits("650258610001")  # '70'

generate_cnpj()  # e.g. '53908211381561'
generate_cnpj(formatted=True)  # e.g. '63.500.264/3542-87'
```

### Alphanumeric CNPJ

The same functions handle the alphanumeric CNPJ. The first 12 characters can be
digits or letters `A`-`Z`; the last 2 (the check digits) are always digits.
Lowercase letters are uppercased.

```python
validate_cnpj("12.ABC.345/01DE-35")  # True
validate_cnpj("12ABC34501DE35")  # True
validate_cnpj("12.abc.345/01de-35")  # True
validate_cnpj("12.ABC.345/01DE-36")  # False

clean_cnpj("12.abc.345/01de-35")  # '12ABC34501DE35'
format_cnpj("12abc34501de35")  # '12.ABC.345/01DE-35'
calculate_cnpj_check_digits("12.ABC.345/01DE")  # '35'

generate_cnpj(alphanumeric=True)  # e.g. 'SP8KIVQAZ4FR31'
generate_cnpj(alphanumeric=True, formatted=True)  # e.g. '5H.1OR.KVB/PLKG-42'

# Tell the two formats apart:
not clean_cnpj("12.ABC.345/01DE-35").isdigit()  # True
```

### Strict mode

By default `validate_cpf` and `validate_cnpj` only check the check digits, so
every numeric document gets the same result as in 0.1.x. Pass `strict=True` to
also apply the extra rules of the Receita Federal reference routines:

| Input                                    | default | `strict=True` |
| ---------------------------------------- | ------- | ------------- |
| `12.abc.345/01de-35` (lowercase letters) | `True`  | `False`       |
| `00.000.000/0000-00`                     | `True`  | `False`       |
| `11.111.111/1111-80` (repeated digits)   | `True`  | `False`       |
| `111.111.111-11` (CPF, repeated digits)  | `True`  | `False`       |

### Input handling and errors

- Cleaning only removes the mask characters (`.` and `-` for CPF; `.`, `/`
  and `-` for CNPJ) and uppercases ASCII letters in a CNPJ. Whitespace and any
  other character are kept, so call `.strip()` first if your input may have
  them.
- `validate_cpf` and `validate_cnpj` never raise on a string: anything malformed
  returns `False`.
- `format_*` and `calculate_*_check_digits` raise `ValueError` when the input
  does not have the right length or characters. They do not check the check
  digits.
- The generators use `random` and are meant for tests and fixtures only.

### How the alphanumeric check digit works

The check digits still use modulo 11 with the weights `5,4,3,2,9,8,7,6,5,4,3,2`
(first digit) and `6,5,4,3,2,9,8,7,6,5,4,3,2` (second digit). Each character is
worth its ASCII code minus 48, so `0`-`9` keep their value and `A`-`Z` become
17-42. A remainder of 0 or 1 gives 0; otherwise the digit is 11 minus the
remainder. For `12.ABC.345/01DE` the weighted sums are 459 and 424, which give
the check digits `35`.

The implementation is tested against the official examples in:

- Receita Federal, [CNPJ Alfanumérico FAQ](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/cnpj/cnpj-alfanumerico.pdf) (question 14)
- Serpro, [Cálculo dos dígitos verificadores de CNPJ alfanumérico](https://serpro.gov.br/menu/noticias/videos/calculodvcnpjalfanaumerico.pdf)
- Receita Federal [reference routines](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj) (Java, Python and TypeScript)

## Legacy class API (0.1.x)

The original classes are still available under the same import paths. New code
should prefer the functions above.

```python
from cpf_cnpj import Cnpj, Cpf  # or: from cpf_cnpj.cpf_cnpj import Cnpj, Cpf

cpf = Cpf("857.252.625-02")
cpf.validate()  # True
cpf.validate_size()  # True
cpf.cleaning()  # '85725262502'
cpf.format()  # '857.252.625-02'

cnpj = Cnpj("97.373.439/0001-00")
cnpj.validate()  # True
cnpj.cleaning()  # '97373439000100'
cnpj.format()  # '97.373.439/0001-00'

Cnpj("12.ABC.345/01DE-35").validate()  # True
```

## Migrating from 0.1.x

- Install `cpf-cnpj-br` instead of `cpf-cnpj` (see [Installation](#installation)).
- Python 3.10 or newer is required. 0.1.4 only worked on Python 2: on
  Python 3, `import cpf_cnpj` failed with a circular `ImportError`.
- Import paths, class names, method names and return types are unchanged, and
  numeric CPFs and CNPJs get the same results as in 0.1.4. The test suite
  checks thousands of inputs against the original 0.1.4 code.
- Intended changes:
  - `Cnpj` accepts alphanumeric CNPJs, and `Cnpj.cleaning()` uppercases
    letters.
  - `validate()` returns `False` instead of raising `ValueError` when the
    input has characters other than digits, letters and the mask (for
    example `Cpf("0107874008a").validate()`).
  - `format()` cleans its input first. `Cpf("010.787.400-89").format()`
    now returns `'010.787.400-89'`; 0.1.4 returned `'010..78.7.4-00'`.
  - `Cnpj.calculating_first_digit()` and `calculating_second_digit()` also
    clean their input first. They still raise `ValueError` on characters that
    are not allowed.
  - The `cpf_cnpj.tests` package is no longer installed.
  - `cpf_cnpj.__version__` reports the real version (0.1.4 reported `0.1.0`).

## Development

```bash
git clone https://github.com/adrianomargarin/cpf_cnpj
cd cpf_cnpj
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
pre-commit install --hook-type pre-commit --hook-type commit-msg

pytest                                       # tests, doctests and coverage
ruff check src tests && ruff format --check src tests
mypy
```

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/).
Releases are cut from GitHub Actions: **Bump version** (commitizen bumps the
version, updates the changelog, tags and creates a GitHub release), then
**Release** with that tag (publishes to PyPI through trusted publishing).

## License

[MIT](LICENSE)
