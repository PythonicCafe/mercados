import csv
import json
from argparse import Namespace
from datetime import date
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock
from zipfile import ZipFile

import pytest

from mercados.b3 import B3, main


@pytest.fixture
def sessao(monkeypatch: pytest.MonkeyPatch) -> Mock:
    sessao = Mock()
    sessao.request.return_value.status_code = 200
    monkeypatch.setattr("mercados.b3.create_session", Mock(return_value=sessao))
    return sessao


def test_negociacao_bolsa_arquivo_vazio(sessao: Mock) -> None:
    sessao.get.return_value.content = b""
    with pytest.raises(ValueError, match="2024-12-08.*vazio"):
        list(B3().negociacao_bolsa("dia", date(2024, 12, 8)))


def test_cli_negociacao_bolsa_preserva_csv_se_arquivo_vazio(
    sessao: Mock, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sessao.get.return_value.content = b""
    destino = tmp_path / "cotacoes.csv"
    destino.write_text("codigo_negociacao\nITSA4\n")
    args = Namespace(comando="negociacao-bolsa", frequencia="dia", data=date(2024, 12, 8), csv_filename=destino)
    assert main(args) != 0
    assert destino.read_text() == "codigo_negociacao\nITSA4\n"
    assert "2024-12-08" in capsys.readouterr().err


def test_cli_negociacao_bolsa_nao_cria_csv_para_zip_sem_cotacoes(sessao: Mock, tmp_path: Path) -> None:
    arquivo = BytesIO()
    with ZipFile(arquivo, "w") as compactado:
        compactado.writestr("COTAHIST.TXT", "")
    sessao.get.return_value.content = arquivo.getvalue()
    destino = tmp_path / "cotacoes.csv"
    args = Namespace(comando="negociacao-bolsa", frequencia="dia", data=date(2024, 12, 8), csv_filename=destino)
    assert main(args) != 0
    assert not destino.exists()


def test_cli_negociacao_bolsa_grava_todas_as_cotacoes(sessao: Mock, tmp_path: Path) -> None:
    arquivo = BytesIO()
    with ZipFile(arquivo, "w") as compactado:
        linhas = [
            f"012024120902{codigo:<12}010".ljust(202, "0") + "99991231" + "0" * 35 + "\n"
            for codigo in ("ITSA4", "XPML11")
        ]
        compactado.writestr("COTAHIST.TXT", "".join(linhas))
    sessao.get.return_value.content = arquivo.getvalue()
    destino = tmp_path / "cotacoes.csv"
    args = Namespace(comando="negociacao-bolsa", frequencia="dia", data=date(2024, 12, 9), csv_filename=destino)
    assert main(args) == 0
    with destino.open() as csv_fobj:
        assert [registro["codigo_negociacao"] for registro in csv.DictReader(csv_fobj)] == ["ITSA4", "XPML11"]


@pytest.mark.parametrize("objeto", [{"id": 1}, {}])
def test_paginate_objeto_unico(sessao: Mock, objeto: dict[str, int]) -> None:
    b3 = B3()
    sessao.request.side_effect = [Mock(status_code=200, text=json.dumps(objeto))]
    assert list(b3.paginate("https://example.org/")) == [objeto]


def test_paginate_lista_sem_paginacao(sessao: Mock) -> None:
    b3 = B3()
    sessao.request.side_effect = [Mock(status_code=200, text='[{"id": 1}, {"id": 2}]')]
    assert list(b3.paginate("https://example.org/")) == [{"id": 1}, {"id": 2}]


def test_paginate_varias_paginas(sessao: Mock) -> None:
    b3 = B3()
    sessao.request.side_effect = [
        Mock(status_code=200, text='{"results": [{"id": 1}], "page": {"totalPages": 2}}'),
        Mock(status_code=200, text='{"results": [{"id": 2}], "page": {"totalPages": 2}}'),
    ]
    assert list(b3.paginate("https://example.org/")) == [{"id": 1}, {"id": 2}]


def test_paginate_resposta_inesperada(sessao: Mock) -> None:
    b3 = B3()
    sessao.request.side_effect = [Mock(status_code=200, text="null")]
    with pytest.raises(ValueError, match="example.org"):
        list(b3.paginate("https://example.org/"))
