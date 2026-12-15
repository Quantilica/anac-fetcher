"""Primeira linha de mais de 1 MB (``empresas-aereas``): recusa com diagnóstico.

O CSV da fonte começa por uma "linha" de uns 10 MB: o próprio conjunto reescrito
como texto (``\\r\\n`` literal), terminada no cabeçalho verdadeiro. Decodificar esse
bloco é ambíguo e descartá-lo perde registros, então o leitor recusa o arquivo e
diz o motivo; o JSON do mesmo dia tem os dados. Todos os dados abaixo são
sintéticos.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from anac_fetcher.reader import _MAX_LINE_BYTES, read_csv, read_file

CAB = "grupo,cep,cidade,id"
REGISTROS = ["a,11.111-111,SAO PAULO,1001", "b,22.222-222,RIO,1002"]
ESCAPADO = rb"\r\n"  # a quebra escrita como texto (quatro caracteres)


def _lixo(minimo: int = _MAX_LINE_BYTES + 1) -> bytes:
    camada = b"".join(
        ln.replace(",", '\\"\\"').encode() + ESCAPADO for ln in [CAB, *REGISTROS]
    )
    saida = b""
    while len(saida) <= minimo:
        saida += camada
    return saida


def _arquivo(tmp_path: Path, conteudo: bytes) -> Path:
    path = tmp_path / "empresas-aereas-nacionais-csv@20261213.csv"
    path.write_bytes(conteudo)
    return path


def _recusa(path: Path) -> str:
    with pytest.raises(ValueError) as exc:
        read_csv(path, {})
    return str(exc.value)


def test_conjunto_reescrito_como_texto_e_recusado_com_diagnostico(
    tmp_path: Path,
) -> None:
    lixo = _lixo()
    corpo = CAB.encode() + b"\n" + "\n".join(REGISTROS).encode() + b"\n"
    path = _arquivo(tmp_path, lixo + corpo)
    msg = _recusa(path)
    assert msg.startswith(f"{path.name}: linha com mais de 1 MB; CSV quebrado")
    assert f"primeira linha de {len(lixo) + len(CAB)} bytes" in msg
    assert f"{lixo.count(ESCAPADO)} sequências" in msg
    assert "empresas-aereas" in msg
    assert "use o JSON do mesmo dia" in msg
    # só medidas: nada do conteúdo dos registros na mensagem
    assert "SAO PAULO" not in msg
    assert "1001" not in msg


def test_read_file_tambem_recusa(tmp_path: Path) -> None:
    path = _arquivo(tmp_path, _lixo() + b"x\n")
    with pytest.raises(ValueError, match="use o JSON do mesmo dia"):
        read_file(path, {})


def test_cr_como_fim_de_linha_com_quebra_escrita_num_campo_e_recusado(
    tmp_path: Path,
) -> None:
    # falso positivo da revisão: fim de linha só CR, "\n" só no final do arquivo e
    # "\\r\\n" escrito como texto num campo; nunca pode virar tabela de 0 linhas
    campo = b"x" * 100 + ESCAPADO + b"y"
    linhas = [CAB.encode(), *[(r + ",").encode() + campo for r in REGISTROS]]
    corpo = b"\r".join(linhas * 8000) + b"\n"
    assert len(corpo) > _MAX_LINE_BYTES
    path = _arquivo(tmp_path, corpo)
    msg = _recusa(path)
    assert "linha com mais de 1 MB" in msg
    assert "\\r reais" in msg


def test_linha_longa_sem_nenhuma_quebra_e_recusada(tmp_path: Path) -> None:
    path = _arquivo(tmp_path, b"a;b;c;" * (_MAX_LINE_BYTES // 3))
    assert "sem quebra de linha nos primeiros" in _recusa(path)


def test_arquivo_de_um_so_registro_curto_sem_quebra_continua_recusado(
    tmp_path: Path,
) -> None:
    msg = _recusa(_arquivo(tmp_path, b"a;b;c"))
    assert "arquivo de 5 bytes sem quebra de linha" in msg
    # não é uma linha longa: a mensagem do limite de 1 MB não se aplica
    assert "mais de 1 MB" not in msg


def test_arquivo_vazio_tem_mensagem_propria(tmp_path: Path) -> None:
    path = _arquivo(tmp_path, b"")
    msg = _recusa(path)
    assert msg == f"{path.name}: arquivo vazio (0 byte); nada a ler"
    assert "1 MB" not in msg
    with pytest.raises(ValueError, match="arquivo vazio"):
        read_file(path, {})


def test_arquivo_vazio_em_xls_texto_tambem(tmp_path: Path) -> None:
    path = tmp_path / "aero-lista.xls"
    path.write_bytes(b"")
    with pytest.raises(ValueError, match="arquivo vazio"):
        read_file(path, {})


def test_arquivo_no_limite_sem_quebra_continua_sendo_linha_longa(
    tmp_path: Path,
) -> None:
    msg = _recusa(_arquivo(tmp_path, b"a" * _MAX_LINE_BYTES))
    assert "linha com mais de 1 MB" in msg


def test_json_ou_html_numa_linha_so_e_recusado(tmp_path: Path) -> None:
    corpo = b'{"a": "' + b"y" * _MAX_LINE_BYTES + b'"}\n'
    msg = _recusa(_arquivo(tmp_path, corpo))
    assert "primeira linha de" in msg
    assert "parece o conjunto" not in msg


def test_csv_normal_nao_e_afetado(tmp_path: Path) -> None:
    path = _arquivo(tmp_path, (CAB + "\n" + "\n".join(REGISTROS) + "\n").encode())
    assert read_csv(path, {}).height == 2
