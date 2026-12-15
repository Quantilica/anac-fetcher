"""JSON paginado (``[...][...]``) e a separação das páginas.

A fronteira entre páginas é ``]`` seguido de ``[`` fora de string; ``][`` dentro
de um valor (número de série ``[1926][F][P82411LRS2N1239]``) não é fronteira.
Dados sintéticos.
"""

from __future__ import annotations

import json

import polars as pl
import pytest

from anac_fetcher.reader import CodificacaoMistaError, _unir_paginas_json, read_json

SERIE = "[1926][F][P82411LRS2N1239]"


def _escreve(tmp_path, dados: bytes | str, nome="dados.json"):
    path = tmp_path / nome
    if isinstance(dados, str):
        dados = dados.encode()
    path.write_bytes(dados)
    return path


def test_paginas_simples(tmp_path):
    path = _escreve(tmp_path, '[{"MES": "1"}][{"MES": "2"}]')
    assert read_json(path)["MES"].to_list() == ["1", "2"]


def test_colchetes_em_valor_ficam_intactos(tmp_path):
    path = _escreve(tmp_path, '[{"id": "x][y", "n": 1}][{"id": "a][b", "n": 2}]')
    df = read_json(path)
    assert df["id"].to_list() == ["x][y", "a][b"]
    assert df["n"].to_list() == [1, 2]


def test_numero_de_serie_real_em_json_paginado(tmp_path):
    path = _escreve(
        tmp_path,
        json.dumps([{"serie": SERIE, "n": 1}]) + json.dumps([{"serie": "Z", "n": 2}]),
    )
    df = read_json(path)
    assert df["serie"].to_list() == [SERIE, "Z"]


def test_colchete_dentro_de_valor_com_aspas_escapadas(tmp_path):
    # \" antes do ][ não pode inverter a paridade das aspas
    valor = 'ele disse "oi" ][ e \\ foi embora \\'
    path = _escreve(
        tmp_path,
        json.dumps([{"v": valor}]) + json.dumps([{"v": 'fim\\"]['}]),
    )
    assert read_json(path)["v"].to_list() == [valor, 'fim\\"][']


def test_valor_com_chaves_e_colchetes_de_fronteira_falsa(tmp_path):
    falso = "}][{"
    path = _escreve(tmp_path, json.dumps([{"v": falso}]) + json.dumps([{"v": "b"}]))
    assert read_json(path)["v"].to_list() == [falso, "b"]


def test_espacos_e_quebras_entre_paginas(tmp_path):
    path = _escreve(tmp_path, '[{"a": 1}]\r\n  [{"a": 2}] \n[ {"a": 3} ]\n')
    assert read_json(path)["a"].to_list() == [1, 2, 3]


def test_pagina_vazia(tmp_path):
    path = _escreve(tmp_path, '[{"a": 1}][][{"a": 2}]')
    assert read_json(path)["a"].to_list() == [1, 2]


def test_tipos_mistos_entre_paginas(tmp_path):
    path = _escreve(
        tmp_path,
        '[{"id": 1, "v": null}][{"id": "0", "v": "x][y"}][{"id": 7, "v": "z"}]',
    )
    df = read_json(path)
    assert df.height == 3
    assert df["id"].dtype == pl.Utf8
    assert df["id"].to_list() == ["1", "0", "7"]
    assert df["v"].to_list() == [None, "x][y", "z"]


def test_bom_e_latin1(tmp_path):
    bom = _escreve(tmp_path, b'\xef\xbb\xbf[{"a": "x"}][{"a": "y"}]', "bom.json")
    assert read_json(bom)["a"].to_list() == ["x", "y"]
    latin = _escreve(
        tmp_path, '[{"a": "S\u00e3o"}][{"a": "x][y"}]'.encode("latin-1"), "l.json"
    )
    assert read_json(latin)["a"].to_list() == ["S\u00e3o", "x][y"]


def test_json_estrito_nao_passa_pela_uniao(tmp_path, monkeypatch):
    from anac_fetcher import reader

    def nunca(raw):
        raise AssertionError("não deveria unir páginas")

    monkeypatch.setattr(reader, "_unir_paginas_json", nunca)
    path = _escreve(tmp_path, '[{"id": "a][b"}]')
    assert read_json(path)["id"].to_list() == ["a][b"]


@pytest.mark.parametrize(
    "dados",
    [b'[{"a": "x][y"}]', b'{"a": 1}', b"", b"[1, 2]  ", b'x [{"a": 1}] y'],
)
def test_sem_fronteira_nao_une(dados):
    assert _unir_paginas_json(dados) is None


def test_uniao_devolve_um_array_so():
    out = _unir_paginas_json(b'[{"a": "]["}] [{"a": 2}]')
    assert out is not None
    assert json.loads(out.getvalue()) == [{"a": "]["}, {"a": 2}]


def test_json_misto_e_erro_do_arquivo(tmp_path):
    # UTF-8 válido numa linha e um byte latin-1 solto na outra: nada de mojibake
    path = _escreve(tmp_path, b'[{"a": "S\xc3\xa3o"}, {"a": "Bras\xedlia"}]')
    with pytest.raises(CodificacaoMistaError, match="1 sequências UTF-8 válidas"):
        read_json(path)


def test_json_utf8_com_bom_e_latin1_puro_seguem_lendo(tmp_path):
    bom = _escreve(tmp_path, b'\xef\xbb\xbf[{"a": "S\xc3\xa3o"}]', "bom.json")
    assert read_json(bom)["a"].to_list() == ["S\u00e3o"]
    latin = _escreve(tmp_path, '[{"a": "Bras\u00edlia"}]'.encode("latin-1"), "l.json")
    assert read_json(latin)["a"].to_list() == ["Bras\u00edlia"]
