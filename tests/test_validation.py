import pytest
from pydantic import ValidationError

from app.models import CNPJQuery
from app.validation import validate_cnpj


@pytest.mark.parametrize("cnpj", ["04252011000110"])
def test_valid_cnpj(cnpj):
    assert validate_cnpj(cnpj) == cnpj
    assert CNPJQuery(cnpj=cnpj).cnpj == cnpj


@pytest.mark.parametrize(
    "cnpj", ["123", "00000000000000", "11222333000180", "abcdefghijklmn", "11.222.333/0001-81"]
)
def test_invalid_cnpj(cnpj):
    with pytest.raises(ValueError):
        validate_cnpj(cnpj)
    with pytest.raises(ValidationError):
        CNPJQuery(cnpj=cnpj)
