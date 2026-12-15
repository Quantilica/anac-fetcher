"""Codificação decidida antes da leitura do CSV (UTF-8, latin-1 puro ou erro).

UTF-8 estrito válido lê como UTF-8; um arquivo inválido e sem nenhuma sequência
multibyte UTF-8 válida é latin-1 puro; um arquivo que mistura as duas coisas é
recusado (nunca texto errado gravado em silêncio). Dados sintéticos.
"""

from __future__ import annotations

import polars as pl
import pytest

from anac_fetcher import reader
from anac_fetcher.reader import (
    CodificacaoMistaError,
    _contar_utf8,
    _decidir_codificacao,
    read_csv,
)


def _escreve(tmp_path, dados: bytes, nome: str = "dados.csv"):
    path = tmp_path / nome
    path.write_bytes(dados)
    return path


@pytest.mark.parametrize(
    ("dados", "esperado"),
    [
        (b"", "utf-8"),
        (b"a;b\n1;2\n", "utf-8"),  # ASCII
        ("a;b\nAÇÃO;2\n".encode(), "utf-8"),
        (b"\xef\xbb\xbfa;b\n1;2\n", "utf-8"),  # BOM
        (b"\xef\xbb\xbfa;b\nA\xc3\x87\xc3\x83O;2\n", "utf-8"),  # BOM + acentos
        ("a;b\nx�y;2\n".encode(), "utf-8"),  # U+FFFD literal e válido
        ("a;b\nAÇÃO;2\n".encode("latin-1"), "latin-1"),
        (b"a;b\nx\xe9;2\n", "latin-1"),  # um único byte inválido
    ],
)
def test_decisao(tmp_path, dados, esperado):
    assert _decidir_codificacao(_escreve(tmp_path, dados)) == esperado


@pytest.mark.parametrize(
    "dados",
    [
        b"a;b\nA\xc3\x87O;x\xe9\n",  # sequência válida + byte inválido
        b"a;b\nx\xe9;\xef\xbb\xbf\n",  # byte inválido + BOM no meio
        b"a;b\nA\xc3\x87O;x\xc3\n",  # sequência truncada no fim
    ],
)
def test_misto_levanta_erro_com_contagem(tmp_path, dados):
    path = _escreve(tmp_path, dados)
    with pytest.raises(CodificacaoMistaError, match=r"\d+ sequências UTF-8 válidas"):
        _decidir_codificacao(path)
    with pytest.raises(CodificacaoMistaError):
        read_csv(path, {})


def test_contagem_do_misto(tmp_path):
    # 2 sequências válidas (Ç, Ã) e 3 bytes inválidos
    path = _escreve(tmp_path, b"A\xc3\x87\xc3\x83O \xe9\xe9\xe9\n")
    assert _contar_utf8(path) == (2, 3)


def test_decisao_em_fluxo_com_sequencia_partida_entre_blocos(tmp_path, monkeypatch):
    texto = ("a;b\n" + "ÇÃÕ;é\n" * 50).encode()
    path = _escreve(tmp_path, texto)
    for bloco in (1, 2, 3, 5, 7):
        monkeypatch.setattr(reader, "_CHUNK_CODIFICACAO", bloco)
        assert _decidir_codificacao(path) == "utf-8"
        assert _contar_utf8(path) == (150 + 50, 0)
    latin = _escreve(tmp_path, ("a;b\n" + "Ç;é\n" * 50).encode("latin-1"))
    for bloco in (1, 2, 3):
        monkeypatch.setattr(reader, "_CHUNK_CODIFICACAO", bloco)
        assert _decidir_codificacao(latin) == "latin-1"


def test_decisao_nao_carrega_o_arquivo_inteiro(tmp_path, monkeypatch):
    path = _escreve(tmp_path, b"a;b\n" + b"1;2\n" * 1000)
    tamanhos: list[int] = []
    real_open = open

    class Espia:
        def __init__(self, fh):
            self.fh = fh

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.fh.close()

        def read(self, n=-1):
            tamanhos.append(n)
            return self.fh.read(n)

    def abrir(file, mode="r", *a, **kw):
        fh = real_open(file, mode, *a, **kw)
        return Espia(fh) if "b" in mode and str(file) == str(path) else fh

    monkeypatch.setattr("builtins.open", abrir)
    monkeypatch.setattr(reader, "_CHUNK_CODIFICACAO", 64)
    assert _decidir_codificacao(path) == "utf-8"
    assert tamanhos and all(n == 64 for n in tamanhos)


def test_read_csv_utf8(tmp_path):
    path = _escreve(tmp_path, "nome;valor\nAÇÃO;1\n".encode())
    assert read_csv(path, {})["nome"].to_list() == ["AÇÃO"]


def test_read_csv_utf8_com_bom(tmp_path):
    path = _escreve(tmp_path, "﻿nome;valor\nAÇÃO;1\n".encode())
    df = read_csv(path, {})
    assert df.columns == ["nome", "valor"]
    assert df["nome"].to_list() == ["AÇÃO"]


def test_read_csv_latin1_puro(tmp_path):
    path = _escreve(tmp_path, "nome;valor\nAÇÃO;1\n".encode("latin-1"))
    assert read_csv(path, {})["nome"].to_list() == ["AÇÃO"]


def test_read_csv_ascii(tmp_path):
    path = _escreve(tmp_path, b"nome;valor\nacao;1\n")
    assert read_csv(path, {}).rows() == [("acao", "1")]


def test_read_csv_misto_nao_grava_mojibake(tmp_path):
    # UTF-8 válido numa linha e um byte latin-1 solto na outra
    path = _escreve(tmp_path, b"nome;valor\nA\xc3\x87O;1\nCAF\xc9;2\n")
    with pytest.raises(CodificacaoMistaError, match="1 sequências UTF-8 válidas"):
        read_csv(path, {})


def test_encoding_do_spec_prevalece(tmp_path):
    path = _escreve(tmp_path, b"nome;valor\nCAF\xc9;2\n")
    assert read_csv(path, {"encoding": "latin-1"})["nome"].to_list() == ["CAFÉ"]


def _com_aspas_ruins(enc: str, nome: str) -> bytes:
    linhas = [f'"{i:04d}";"{nome}";"ok";"1,5"' for i in range(1, 300)]
    linhas[100] = '"0101";"EMPRESA "APELIDO" X";"ok";"1,5"'
    linhas[200] = '"0201";"EMPRESA JR"";"ok";"1,5"'
    texto = "\r\n".join(['"id";"nome";"obs";"valor"', *linhas]) + "\r\n"
    return texto.encode(enc)


@pytest.mark.parametrize("enc", ["utf-8", "latin-1"])
def test_caminho_reparado_usa_a_codificacao_decidida(tmp_path, enc):
    path = _escreve(tmp_path, _com_aspas_ruins(enc, "AÇÃO LTDA"))
    df = read_csv(path, {})
    assert df.height == 299
    assert df["nome"][0] == "AÇÃO LTDA"
    assert df["nome"][100] == 'EMPRESA "APELIDO" X'


@pytest.mark.parametrize("enc", ["utf-8", "latin-1"])
def test_caminho_sem_aspas_usa_a_codificacao_decidida(tmp_path, enc, monkeypatch):
    path = _escreve(tmp_path, _com_aspas_ruins(enc, "AÇÃO LTDA"))
    # a cópia reparada é recusada: o recuo é a leitura sem aspas
    original = reader._read_csv_counting

    def recusa_o_reparado(arquivo, **kwargs):
        if kwargs.get("quote_char", '"') is not None:
            raise pl.exceptions.ComputeError("recusado")
        return original(arquivo, **kwargs)

    monkeypatch.setattr(reader, "_read_csv_counting", recusa_o_reparado)
    df = read_csv(path, {})
    assert df.height == 299
    assert df["nome"][0] == "AÇÃO LTDA"


def test_erro_de_leitura_nao_troca_de_codificacao(tmp_path, monkeypatch):
    # um arquivo UTF-8 válido nunca é relido como latin-1 (mojibake) por um erro
    # qualquer do leitor
    path = _escreve(tmp_path, "a;b\nAÇÃO;2\n".encode())
    usadas: list[str] = []

    def falha(arquivo, **kwargs):
        usadas.append(kwargs["encoding"])
        raise pl.exceptions.ComputeError("falha qualquer")

    monkeypatch.setattr(reader, "_read_csv_counting", falha)
    with pytest.raises(pl.exceptions.ComputeError):
        read_csv(path, {})
    assert set(usadas) == {"utf-8"}


def test_misto_com_bytes_invalidos_so_no_fim_sugere_arquivo_truncado(tmp_path):
    # sequência de dois bytes cortada no último byte do arquivo
    path = _escreve(tmp_path, b"a;b\nA\xc3\x87O;2\nCAF\xc3")
    with pytest.raises(CodificacaoMistaError, match="truncado ou corrompido"):
        read_csv(path, {})


def test_misto_com_invalido_no_meio_nao_fala_de_truncamento(tmp_path):
    path = _escreve(tmp_path, b"a;b\nA\xc3\x87O;x\xe9y\n")
    with pytest.raises(CodificacaoMistaError) as info:
        read_csv(path, {})
    assert "truncado" not in str(info.value)
    assert "nem ISO-8859-1 puro" in str(info.value)
