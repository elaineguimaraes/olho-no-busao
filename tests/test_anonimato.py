"""Anonimato: telefone ou e-mail digitado no relato nunca chega ao banco."""
import pytest

from app.whatsapp.privacidade import remover_contatos


@pytest.mark.parametrize("texto", ["meu tel 21 99999-1234", "+55 (21) 99999-1234", "liga 21999991234", "21.99999.1234",
                                   "email fulano.silva@gmail.com"])
def test_remove_contatos(texto):
    limpo = remover_contatos(texto)
    assert "9999" not in limpo and "@" not in limpo and "removido" in limpo


@pytest.mark.parametrize("texto", ["o 629 passou direto às 10:15", "ônibus B27064 linha 483", "esperei 40 min no ponto 12"])
def test_mantem_linha_horario_e_onibus(texto):
    assert remover_contatos(texto) == texto


def test_criar_denuncia_remove_telefone(session):
    from app.servicos.denuncias import criar_denuncia

    den = criar_denuncia(session, {"canal": "web", "tipo": "outro", "servico": "629", "descricao": "me liga 21 99999-1234"})
    assert "9999" not in den.descricao
