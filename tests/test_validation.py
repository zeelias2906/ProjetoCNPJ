import pytest
from pydantic import ValidationError

from app.models import CNPJQuery
from app.validation import validate_cnpj


@pytest.mark.parametrize("cnpj", ["11222333000181", "04252011000110", "00000000000191"])
def test_valid_cnpj(cnpj):
    assert validate_cnpj(cnpj) == cnpj
    assert CNPJQuery(cnpj=cnpj).cnpj == cnpj


@pytest.mark.parametrize(
    "cnpj",
    [
        "",
        "123",
        "112223330001810",
        "11.222.333/0001-81",
        " 11222333000181",
        "11222333000181\n",
        "1122233300018a",
        "１１２２２３３３０００１８１",
        "11222333000180",
        "11222333000191",
        None,
        11222333000181,
    ]
    + [str(n) * 14 for n in range(10)],
)
def test_invalid_cnpj(cnpj):
    with pytest.raises(ValueError):
        validate_cnpj(cnpj)
    with pytest.raises(ValidationError):
        CNPJQuery(cnpj=cnpj)
