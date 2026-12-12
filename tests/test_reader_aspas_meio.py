"""Aspas malformadas no MEIO do CSV (defeito da fonte), sem perder linhas.

Os arquivos de ``drones`` (histórico) e o RAB 2020-04 trazem, entre milhares de
registros corretos, alguns com aspas internas sem escape (``"NOME "APELIDO" X"``)
ou com ``""`` logo antes do separador. Todos os dados abaixo são sintéticos.
"""

from __future__ import annotations

import logging
import tracemalloc

import polars as pl
import pytest

from anac_fetcher import reader
from anac_fetcher.reader import (
    DroppedRowsError,
    _reescrever_aspas,
    _tokenizar,
    read_csv,
)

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
    reescritos, nao_reparados, registros = _reescrever_aspas(
        path, destino, separator=";", skip_rows=0
    )
    assert (reescritos, nao_reparados, registros) == (1, 0, 3)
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
    reescritos, nao_reparados, registros = _reescrever_aspas(
        path, destino, separator=";", skip_rows=0
    )
    assert (reescritos, nao_reparados, registros) == (0, 0, 3)
    assert destino.read_bytes() == path.read_bytes()


def test_reescrever_nao_engole_o_arquivo_com_campo_aberto(tmp_path):
    aberto = '"0002";"EMPRESA 2;"ok";"1,5"'
    path = _arquivo(tmp_path, [_linha(1), aberto, _linha(3)])
    destino = tmp_path / "fixo.csv"
    reescritos, nao_reparados, registros = _reescrever_aspas(
        path, destino, separator=";", skip_rows=0
    )
    # a releitura daria 3 campos em vez de 4: fica como está e conta como não reparado
    assert (reescritos, nao_reparados, registros) == (0, 1, 3)
    assert destino.read_bytes() == path.read_bytes()


def test_read_csv_nao_perde_linhas_nem_separador_de_campo_quoted(tmp_path, caplog):
    linhas = [_linha(i, obs="a;b;c" if i % 7 == 0 else None) for i in range(1, 400)]
    linhas[100] = _linha(101, nome='MARIA "MARI" EXEMPLO')
    linhas[250] = '"0251";"EMPRESA JR"";"ok";"1,5"'  # "JR"";" do RAB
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


def test_byte_0x85_nao_quebra_o_registro_e_a_altura_bate(tmp_path):
    # 0x85 é byte de continuação do UTF-8 e reticências do cp1252; str.splitlines
    # o trata como quebra de linha e deixava o registro partido, sem reparo
    linhas = [_linha(i) for i in range(1, 3001)]
    linhas[999] = '"1000";"EMP"ABC\x85 LTDA";"ok";"1,5"'
    linhas[1999] = '"2000";"EMP"ABC LTDA";"ok";"1,5"'
    path = _arquivo(tmp_path, linhas)
    df = read_csv(path, {})
    assert df.height == 3000
    assert df.filter(pl.col("id") == "1000")["nome"].item() == 'EMP"ABC\x85 LTDA'
    assert df.filter(pl.col("id") == "2000")["nome"].item() == 'EMP"ABC LTDA'


def _df_com_altura(n):
    return pl.DataFrame({"id": [str(i) for i in range(n)]})


def test_pos_cheque_recusa_a_leitura_que_ainda_descarta_linhas(tmp_path, monkeypatch):
    linhas = [_linha(i) for i in range(1, 1001)]
    linhas[10] = '"11";"EMP"ABC LTDA";"ok";"1,5"'
    path = _arquivo(tmp_path, linhas)
    monkeypatch.setattr(
        reader, "_read_csv_counting", lambda *a, **k: _df_com_altura(500)
    )
    with pytest.raises(DroppedRowsError, match="500 de 1000 registros"):
        reader._read_csv_reparado(path, {"separator": ";"})


def test_pos_cheque_abaixo_do_limite_avisa_a_diferenca_sem_dizer_sem_descartar(
    tmp_path, monkeypatch, caplog
):
    linhas = [_linha(i) for i in range(1, 1001)]
    linhas[10] = '"11";"EMP"ABC LTDA";"ok";"1,5"'
    path = _arquivo(tmp_path, linhas)
    monkeypatch.setattr(
        reader, "_read_csv_counting", lambda *a, **k: _df_com_altura(995)
    )
    with caplog.at_level(logging.WARNING, logger="anac_fetcher.reader"):
        df = reader._read_csv_reparado(path, {"separator": ";"})
    assert df is not None
    avisos = " | ".join(r.getMessage() for r in caplog.records)
    assert "5 de 1000 registros" in avisos
    assert "sem descartar" not in avisos


def test_tolerante_nao_muda_a_largura_cenario_e(tmp_path):
    # ``A "B";C`` daria 5 campos em vez de 4: fica como está, não reparado
    ruim = '"0101";"A "B";C";"ok";"1,5"'
    path = _arquivo(tmp_path, [_linha(1), ruim, _linha(3)])
    destino = tmp_path / "fixo.csv"
    reescritos, nao_reparados, _ = _reescrever_aspas(
        path, destino, separator=";", skip_rows=0
    )
    assert (reescritos, nao_reparados) == (0, 1)
    assert destino.read_bytes() == path.read_bytes()


def test_tolerante_tenta_a_aspas_dobrada_como_escape_cenario_n(tmp_path):
    ruim = '"EMP "X" Y";"ele disse ""oi"";tchau"'
    path = tmp_path / "dados.csv"
    path.write_bytes(('"a";"b"\r\n' + ruim + '\r\n"c";"d"\r\n').encode("latin-1"))
    destino = tmp_path / "fixo.csv"
    reescritos, nao_reparados, registros = _reescrever_aspas(
        path, destino, separator=";", skip_rows=0
    )
    assert (reescritos, nao_reparados, registros) == (1, 0, 2)
    texto = destino.read_bytes().decode("latin-1")
    assert '"EMP ""X"" Y";"ele disse ""oi"";tchau"' in texto


def test_campo_multilinha_valido_com_mais_de_cinco_quebras_e_aspas_dobrada(tmp_path):
    multi = (
        '"0051";"EMPRESA";"disse ""ok""\r\n'
        + "\r\n".join(f"l{i}" for i in range(2, 9))
        + ' fim";"1,5"'
    )
    path = _arquivo(tmp_path, [_linha(1), multi, _linha(3)])
    destino = tmp_path / "fixo.csv"
    reescritos, nao_reparados, registros = _reescrever_aspas(
        path, destino, separator=";", skip_rows=0
    )
    assert (reescritos, nao_reparados, registros) == (0, 0, 3)
    assert destino.read_bytes() == path.read_bytes()
    assert reader._tem_aspas_invalidas(path, ";", 0) is False


def test_campo_aberto_alem_do_limite_fica_intacto_e_nao_reparado(tmp_path):
    aberto = '"0051";"EMPRESA";"disse ""ok""'  # nunca fecha
    resto = [_linha(i) for i in range(60, 130)]
    path = _arquivo(tmp_path, [_linha(1), aberto, *resto])
    destino = tmp_path / "fixo.csv"
    reescritos, nao_reparados, _ = _reescrever_aspas(
        path, destino, separator=";", skip_rows=0
    )
    assert (reescritos, nao_reparados) == (0, 1)
    assert destino.read_bytes() == path.read_bytes()


def test_separador_virgula(tmp_path):
    linhas = [f'"{i}","EMPRESA {i}","ok"' for i in range(1, 3001)]
    linhas[999] = '"1000","EMP"ABC LTDA","ok"'
    linhas[1999] = '"2000","EMP "X" LTDA","ok"'
    path = tmp_path / "dados.csv"
    path.write_bytes(('"id","nome","obs"\r\n' + "\r\n".join(linhas) + "\r\n").encode())
    df = read_csv(path, {"separator": ","})
    assert df.shape == (3000, 3)
    assert df.filter(pl.col("id") == "1000")["nome"].item() == 'EMP"ABC LTDA'
    assert df.filter(pl.col("id") == "2000")["nome"].item() == 'EMP "X" LTDA'


def test_varredura_nao_materializa_o_arquivo(tmp_path):
    # ~13 MB em 200 mil linhas: materializar as linhas custaria mais de 100 MB
    path = tmp_path / "grande.csv"
    with open(path, "wb") as fh:
        fh.write(b'"id";"nome";"obs";"valor"\r\n')
        for i in range(200_000):
            fh.write(f'"{i:07d}";"EMPRESA {i}";"ok";"1,5"\r\n'.encode())
    tracemalloc.start()
    try:
        assert reader._tem_aspas_invalidas(path, ";", 0) is False
        _, pico = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert pico < 5_000_000, pico


def test_logs_de_recuo_nao_trazem_o_conteudo_dos_campos(tmp_path, caplog):
    # registro com campo aberto: sem reparo possível, o recuo é a leitura sem aspas
    linhas = ['"a";"b"'] + ['"1";"2"'] * 300 + ['"SEGREDO";"JR"";"x']
    path = tmp_path / "dados.csv"
    path.write_bytes(("\r\n".join(linhas) + "\r\n").encode("latin-1"))
    with caplog.at_level(logging.DEBUG, logger="anac_fetcher.reader"):
        try:
            read_csv(path, {})
        except Exception:  # noqa: BLE001 - só o log importa aqui
            pass
    assert "SEGREDO" not in " | ".join(r.getMessage() for r in caplog.records)
