"""Validacao de CNPJ numerico, sem normalizacao de entradas."""


def validate_cnpj(value: str) -> str:
    """Retorna o CNPJ ou levanta ValueError para entradas invalidas."""
    if not isinstance(value, str) or len(value) != 14 or not value.isascii() or not value.isdigit():
        raise ValueError("CNPJ deve conter exatamente 14 digitos numericos ASCII.")
    if len(set(value)) == 1:
        raise ValueError("CNPJ com digitos repetidos e invalido.")

    def digit(base: str, weights: tuple[int, ...]) -> str:
        remainder = sum(int(n) * w for n, w in zip(base, weights, strict=True)) % 11
        return str(0 if remainder < 2 else 11 - remainder)

    first = digit(value[:12], (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    second = digit(value[:12] + first, (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    if value[-2:] != first + second:
        raise ValueError("Digitos verificadores do CNPJ invalidos.")
    return value
