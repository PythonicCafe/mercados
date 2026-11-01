import datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest

from mercados.bcb import BancoCentral, Taxa


@pytest.mark.parametrize(
    "nome, codigo, valor",
    [
        ("Base monetária", 1788, "434922566"),
        ("Base monetária ampliada", 1833, "11717952562"),
        ("Papel-moeda em circulação", 1786, "382359095"),
        ("Reservas bancárias", 1787, "52563472"),
        ("Depósitos compulsórios em espécie", 1828, "723958952"),
        ("Depósitos voluntários remunerados", 28964, "192165364"),
        ("Títulos públicos federais", 7535, "10366905679"),
        ("Meios de pagamento - M1", 27791, "654222301"),
        ("Meios de pagamento - M2", 27810, "7870395191"),
        ("Meios de pagamento - M3", 27813, "14246711983"),
        ("Meios de pagamento - M4", 27815, "16048649973"),
    ],
)
def test_serie_temporal_agregado_monetario(nome: str, codigo: int, valor: str) -> None:
    resposta = MagicMock()
    resposta.ok = True
    resposta.json.return_value = [{"data": "01/09/2026", "valor": valor}]
    with patch("mercados.bcb.create_session") as cria_sessao:
        cria_sessao.return_value.get.return_value = resposta
        banco = BancoCentral(timeout=5.0)
        taxas = banco.serie_temporal(nome, inicio="2026-09-01", fim="2026-09-30")

    assert taxas == [Taxa(data=datetime.date(2026, 9, 1), valor=Decimal(valor))]
    cria_sessao.return_value.get.assert_called_once_with(
        f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados",
        params={"formato": "json", "dataInicial": "01/09/2026", "dataFinal": "30/09/2026"},
        timeout=5.0,
    )
