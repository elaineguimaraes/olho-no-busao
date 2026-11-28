"""Utilitários de anonimato.

Regra do projeto: o wa_id (telefone) do cidadão NUNCA vai para banco, arquivo ou log em claro.
Use `mascarar_telefone` sempre que um número aparecer em log, e `mascarar_texto` para textos
de terceiros (ex.: corpo de erro da Meta) que possam conter números.
"""
import re

_NAO_DIGITO = re.compile(r"\D")
_SEQUENCIA_LONGA = re.compile(r"\d{8,}")


def mascarar_telefone(numero: str | None) -> str:
    """Mascara um telefone/wa_id para log. Ex.: 5521900001234 -> 5521*****1234."""
    if not numero:
        return "<sem-numero>"
    digitos = _NAO_DIGITO.sub("", str(numero))
    n = len(digitos)
    if n <= 4:
        return "*" * n
    if n <= 8:
        return "*" * (n - 2) + digitos[-2:]
    return digitos[:4] + "*" * (n - 8) + digitos[-4:]


def mascarar_texto(texto: str | None) -> str:
    """Mascara qualquer sequência de 8 ou mais dígitos dentro de um texto livre."""
    if not texto:
        return ""
    return _SEQUENCIA_LONGA.sub(lambda m: mascarar_telefone(m.group()), texto)
