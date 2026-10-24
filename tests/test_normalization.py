import pytest

from app.normalization import normalize_cnpj, normalize_company, normalize_text
from app.scraping.finder import CompanyData


@pytest.mark.parametrize("value", ["04252011000110", " 04.252.011/0001-10\n"])
def test_normalize_cnpj_preserves_leading_zero(value):
    assert normalize_cnpj(value) == "04252011000110"


@pytest.mark.parametrize(
    "value",
    [None, 4252011000110, "04x252011000110", "04/252011000110", "00000000000000", "04252011000111"],
)
def test_invalid_cnpj_is_not_silently_repaired(value):
    with pytest.raises(ValueError):
        normalize_cnpj(value)


def test_normalize_company_is_idempotent_and_preserves_accents():
    raw = CompanyData("04.252.011/0001-10", "  come\u0301rcio\t &\n serviços  ltda ", " ativa ")
    normalized = normalize_company(raw)
    assert normalized == CompanyData("04252011000110", "COMÉRCIO & SERVIÇOS LTDA", "ATIVA")
    assert normalize_company(normalized) == normalized


@pytest.mark.parametrize("value", [None, 12, "", " \t\n"])
def test_empty_or_nontext_fields(value):
    with pytest.raises(ValueError):
        normalize_text(value)


@pytest.mark.parametrize("status", ["ativa", " Baixada ", "SUSPENSA", "inapta", "nula"])
def test_supported_status(status):
    assert (
        normalize_company(CompanyData("04252011000110", "Empresa", status)).situacao_cadastral
        == status.strip().upper()
    )


def test_unknown_status_rejected():
    with pytest.raises(ValueError):
        normalize_company(CompanyData("04252011000110", "Empresa", "desconhecida"))
