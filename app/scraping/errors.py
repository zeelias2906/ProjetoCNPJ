"""Falhas esperadas durante a consulta ao portal."""


class ScrapingError(Exception):
    """Erro na consulta externa."""


class PortalUnavailableError(ScrapingError):
    """O portal nao pode ser acessado ou retornou erro HTTP."""


class PortalTimeoutError(ScrapingError):
    """O portal nao respondeu dentro do prazo."""


class ExtractionError(ScrapingError):
    """Nao foi possivel extrair os campos obrigatorios."""
