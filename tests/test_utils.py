from datetime import date
from decimal import Decimal
from io import StringIO
from textwrap import dedent

import pytest

from mercados.utils import create_session, dicts_to_file, remove_espacos

data = [
    {"data": date(2024, 11, 2)},
    {"valor": 0.123},
    {"data": date(2024, 11, 4), "valor": 0.040168},
    {"data": "2024-11-05", "valor": Decimal("0.040168")},
]


def assert_dicts_to_file(data, fmt, esperado):
    with StringIO() as fobj:
        dicts_to_file(data, fmt, fobj)
        fobj.seek(0)
        resultado = fobj.read()

    # Chamar .splitlines evita \r\n vs \n
    assert resultado.strip().splitlines() == esperado.strip().splitlines()


def test_dicts_to_file_csv():
    esperado = dedent("""
        data,valor
        2024-11-02,
        ,0.123
        2024-11-04,0.040168
        2024-11-05,0.040168
    """)
    assert_dicts_to_file(data, "csv", esperado)


def test_dicts_to_file_tsv():
    esperado = dedent("""
        data\tvalor
        2024-11-02\t
        \t0.123
        2024-11-04\t0.040168
        2024-11-05\t0.040168
    """)
    assert_dicts_to_file(data, "tsv", esperado)


@pytest.mark.parametrize("fmt", ["txt", "md", "markdown"])
def test_dicts_to_file_preserva_zero_e_false(fmt: str) -> None:
    dados = [{"inteiro": 0, "decimal": Decimal("0.00"), "ativo": False, "nulo": None}]
    saida = StringIO()
    dicts_to_file(dados, fmt, saida)
    assert "|       0 |    0.00 | False |      |" in saida.getvalue().splitlines()


def test_dicts_to_file_txt():
    esperado = dedent("""
        +------------+----------+
        |       data |    valor |
        +------------+----------+
        | 2024-11-02 |          |
        |            |    0.123 |
        | 2024-11-04 | 0.040168 |
        | 2024-11-05 | 0.040168 |
        +------------+----------+
    """)
    assert_dicts_to_file(data, "txt", esperado)


def test_dicts_to_file_md():
    esperado = dedent("""
        |       data |    valor |
        | ---------- | -------- |
        | 2024-11-02 |          |
        |            |    0.123 |
        | 2024-11-04 | 0.040168 |
        | 2024-11-05 | 0.040168 |
    """)
    assert_dicts_to_file(data, "md", esperado)
    assert_dicts_to_file(data, "markdown", esperado)


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("  texto simples  ", "texto simples"),
        ("texto   com    muitos     espaços", "texto com muitos espaços"),
        ("texto\ncom\nquebra\nde\nlinha", "texto com quebra de linha"),
        ("texto\tcom\ttabulação", "texto com tabulação"),
        (
            "\r\n  Emissor Estrangeiro  (entidade de investimentos)\r\n  ",
            "Emissor Estrangeiro (entidade de investimentos)",
        ),
        ("", ""),
        ("   ", ""),
    ],
)
def test_remove_espacos(entrada: str, esperado: str) -> None:
    assert remove_espacos(entrada) == esperado


def test_create_session_configura_retry_com_status_forcelist() -> None:
    session = create_session()
    adapter = session.adapters["https://"]
    assert adapter.max_retries.total == 7
    assert adapter.max_retries.backoff_factor == 0.5
    assert set(adapter.max_retries.status_forcelist) == {429, 500, 502, 503, 504}
    assert adapter.max_retries.raise_on_status is False
