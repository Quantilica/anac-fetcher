"""Aspas malformadas no MEIO do CSV (defeito da fonte), sem perder linhas.

Os arquivos de ``drones`` (histórico) e o RAB 2020-04 trazem, entre milhares de
registros corretos, alguns com aspas internas sem escape (``"NOME "APELIDO" X"``)
ou com ``""`` logo antes do separador. Todos os dados abaixo são sintéticos.
"""

from __future__ import annotations

import logging

import polars as pl
import pytest

from anac_fetcher import reader
from anac_fetcher.reader import _reescrever_aspas, _tokenizar, read_csv

CAB = "id;nome;obs;valor"


def _linha(i: int, nome: str | None = None, obs: str | None = None) -> str:
    return f'"{i:04d}";"{nome or f"EMPRESA {i}"}";"{obs or "ok"}";"1,5"'


def _arquivo(tmp_path, linhas: list[str], *, fim: str = "\r\n", enc="latin-1"):
    path = tmp_path / "dados.csv"
    texto = fim.join(['"id";"nome";"obs";"valor"', *linhas]) + fim
    path.write_bytes(texto.encode(enc))
    return path


def test_tokenizar_estrito_aceita_o_csv_correto():
    campos = _tokenizar('"a";"b ""c"" d";e;"";', ";", tolerante=False)
    assert campos == [
        ("a", True),
        ('b "c" d', True),
        ("e", False),
        ("", True),
        ("", False),
    ]


@pytest.mark.parametrize(
    "texto",
    ['"a";"b "c" d";"e"', '"a";"x"";"y"', '"a";"b"x";"c"'],
)
def test_tokenizar_estrito_recusa_aspas_invalidas(texto):
    assert _tokenizar(texto, ";", tolerante=False) is None


def test_tokenizar_tolerante_guarda_aspas_internas():
    assert _tokenizar('"a";"b "c" d";"e"', ";", tolerante=True) == [
        ("a", True),
        ('b "c" d', True),
        ("e", True),
    ]


def test_tokenizar_tolerante_aspas_dobradas_antes_do_separador():
    # o caso do RAB: "NOME JR"";"X" tem 3 campos, nao 2
    assert _tokenizar('"NOME JR"";"X";"Y"', ";", tolerante=True) == [
        ('NOME JR"', True),
        ("X", True),
        ("Y", True),
    ]


def test_tokenizar_registro_com_campo_aberto_nao_tem_reparo():
    assert _tokenizar('"a";"b', ";", tolerante=True) is None


def test_reescrever_so_muda_o_registro_ruim(tmp_path):
    ruim = _linha(2, nome='JOAO "ZE" EXEMPLO')
    path = _arquivo(tmp_path, [_linha(1), ruim, _linha(3)])
    destino = tmp_path / "fixo.csv"
    reescritos, total = _reescrever_aspas(path, destino, separator=";", skip_rows=0)
    assert (reescritos, total) == (1, 4)
    original = path.read_bytes().decode("latin-1").splitlines(keepends=True)
    novo = destino.read_bytes().decode("latin-1").splitlines(keepends=True)
    assert len(novo) == len(original)
    assert [
        i for i, (a, b) in enumerate(zip(original, novo, strict=True)) if a != b
    ] == [2]
    assert novo[2] == '"0002";"JOAO ""ZE"" EXEMPLO";"ok";"1,5"\r\n'


def test_reescrever_preserva_campo_que_atravessa_linhas(tmp_path):
    multi = '"0002";"EMPRESA 2";"linha um\r\nlinha dois";"1,5"'
    path = _arquivo(tmp_path, [_linha(1), multi, _linha(3)])
    destino = tmp_path / "fixo.csv"
    reescritos, _ = _reescrever_aspas(path, destino, separator=";", skip_rows=0)
    assert reescritos == 0
    assert destino.read_bytes() == path.read_bytes()


def test_reescrever_nao_engole_o_arquivo_com_campo_aberto(tmp_path):
    aberto = '"0002";"EMPRESA 2;"ok";"1,5"'
    path = _arquivo(tmp_path, [_linha(1), aberto, _linha(3)])
    destino = tmp_path / "fixo.csv"
    _reescrever_aspas(path, destino, separator=";", skip_rows=0)
    assert destino.read_bytes().count(b"\n") == path.read_bytes().count(b"\n")


def test_read_csv_nao_perde_linhas_nem_separador_de_campo_quoted(tmp_path, caplog):
    linhas = [_linha(i, obs="a;b;c" if i % 7 == 0 else None) for i in range(1, 400)]
    linhas[100] = _linha(101, nome='MARIA "MARI" EXEMPLO')
    linhas[250] = _linha(251, nome='JR"', obs="x")  # vira "JR"";"x" (RAB)
    linhas[250] = '"0251";"EMPRESA JR"";"ok";"1,5"'
    path = _arquivo(tmp_path, linhas)
    with caplog.at_level(logging.WARNING, logger="anac_fetcher.reader"):
        df = read_csv(path, {})
    assert df.shape == (399, 4)
    assert df.columns == ["id", "nome", "obs", "valor"]
    assert df.filter(pl.col("id") == "0101")["nome"].item() == 'MARIA "MARI" EXEMPLO'
    # campo com o proprio separador entre aspas continua inteiro
    assert df.filter(pl.col("id") == "0007")["obs"].item() == "a;b;c"
    assert df.filter(pl.col("id") == "0251")["nome"].item() == 'EMPRESA JR"'
    avisos = [r.getMessage() for r in caplog.records]
    assert any("com aspas malformadas na origem" in a for a in avisos)
    assert not any("lendo sem aspas" in a for a in avisos)
    # o aviso nao repete o conteudo dos campos
    assert not any("MARIA" in a or "EMPRESA" in a for a in avisos)


def test_read_csv_utf8_e_preambulo_com_aspas_no_meio(tmp_path):
    linhas = [_linha(i, nome="AÇÃO LTDA") for i in range(1, 300)]
    linhas[150] = _linha(151, nome='JOSÉ "ZÉ" EXEMPLO')
    linhas[200] = '"0201";"EMPRESA JR"";"ok";"1,5"'  # força a recusa do leitor estrito
    path = tmp_path / "dados.csv"
    path.write_bytes(
        (
            "﻿Atualizado em: 2026-12-01\r\n"
            + '"id";"nome";"obs";"valor"\r\n'
            + "\r\n".join(linhas)
            + "\r\n"
        ).encode("utf-8")
    )
    df = read_csv(path, {})
    assert df.height == 299
    assert df.filter(pl.col("id") == "0151")["nome"].item() == 'JOSÉ "ZÉ" EXEMPLO'
    assert df["nome"][0] == "AÇÃO LTDA"


def test_sem_registro_ruim_o_reparo_nao_age(tmp_path):
    path = _arquivo(tmp_path, [_linha(1), _linha(2)])
    assert reader._read_csv_reparado(path, {"separator": ";"}) is None


def test_read_csv_nao_perde_linhas_que_o_polars_engole_sem_erro(tmp_path):
    # aspas que fecha o campo no meio (``"EMP"ABC LTDA"``): o Polars lê o arquivo
    # sem erro algum e descarta as linhas seguintes, então a varredura prévia é
    # que dispara o reparo (histórico de drones 2024-01 a 05).
    linhas = [_linha(i) for i in range(1, 3001)]
    linhas[999] = '"1000";"EMP"ABC LTDA";"ok";"1,5"'
    linhas[1999] = '"2000";"EMP"ABC LTDA";"ok";"1,5"'
    path = _arquivo(tmp_path, linhas)
    df = read_csv(path, {})
    assert df.height == 3000
    assert df.filter(pl.col("id") == "1000")["nome"].item() == 'EMP"ABC LTDA'
    assert df["id"].to_list() == [f"{i:04d}" for i in range(1, 3001)]


def test_varredura_distingue_arquivo_bom_de_arquivo_com_aspas_invalidas(tmp_path):
    bom = _arquivo(tmp_path, [_linha(i) for i in range(1, 50)])
    assert reader._tem_aspas_invalidas(bom, ";", 0) is False
    ruim = _arquivo(tmp_path, [_linha(1), '"2";"EMP"ABC LTDA";"ok";"1,5"', _linha(3)])
    assert reader._tem_aspas_invalidas(ruim, ";", 0) is True


def test_varredura_aceita_campo_entre_aspas_que_atravessa_linhas(tmp_path):
    multi = '"0002";"EMPRESA 2";"um\r\ndois";"1,5"'
    path = _arquivo(tmp_path, [_linha(1), multi, _linha(3)])
    assert reader._tem_aspas_invalidas(path, ";", 0) is False
    assert read_csv(path, {}).height == 3
