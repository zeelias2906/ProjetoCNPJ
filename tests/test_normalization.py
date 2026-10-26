import pytest

from app.domain import CompanyData
from app.normalization import normalize_company, normalize_text


def test_normalize_company_is_idempotent_and_removes_special_characters():
    raw = CompanyData("04.252.011/0001-10", "  come\u0301rcio\t &\n serviços  ltda ", " ativa ")
    normalized = normalize_company(raw)
    assert normalized == CompanyData("04252011000110", "COMERCIO SERVICOS LTDA", "ATIVA")
    assert normalize_company(normalized) == normalized


@pytest.mark.parametrize("value", ["", "&.-/"])
def test_empty_or_nontext_fields(value):
    with pytest.raises(ValueError):
        normalize_text(value)


def test_unknown_status_rejected():
    with pytest.raises(ValueError):
        normalize_company(CompanyData("04252011000110", "Empresa", "desconhecida"))
