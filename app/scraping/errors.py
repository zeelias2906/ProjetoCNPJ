class ScrapingError(Exception):
    """Erro na consulta externa."""


class PortalUnavailableError(ScrapingError):
    """O portal não pode ser acessado ou retornou erro HTTP."""


class PortalTimeoutError(ScrapingError):
    """O portal não respondeu dentro do prazo."""


class ExtractionError(ScrapingError):
    """Não foi possível extrair os campos obrigatórios."""
