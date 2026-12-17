"""O host dos dados abertos da ANAC tem política de cortesia declarada."""

from __future__ import annotations

from anac_fetcher.plugin import ANAC_HOST, fetcher


def test_host_policy_declarada() -> None:
    policy = fetcher.client.host_policies[ANAC_HOST]
    assert ANAC_HOST == "sistemas.anac.gov.br"
    assert policy.max_concurrency == 2
    assert policy.min_interval == 0.2
    assert policy.backoff_base == 2.0


def test_falha_rapida_de_conexao_continua_ligada() -> None:
    assert fetcher.probe_fail_fast_on_connect is True


def test_host_sem_probe_vira_mensagem_clara(monkeypatch) -> None:
    import pytest

    from anac_fetcher import plugin

    def host_antigo(self, *args, **kwargs):
        raise TypeError(
            "FetcherApp.__init__() got an unexpected keyword argument 'probe_timeout'"
        )

    monkeypatch.setattr(plugin.AnacFetcherApp, "__init__", host_antigo)
    with pytest.raises(ImportError, match=r"quantilica-cli >= 0\.33\.0"):
        plugin._build_fetcher()


def test_outro_typeerror_do_host_nao_e_traduzido(monkeypatch) -> None:
    import pytest

    from anac_fetcher import plugin

    def quebra(self, *args, **kwargs):
        raise TypeError("outra coisa")

    monkeypatch.setattr(plugin.AnacFetcherApp, "__init__", quebra)
    with pytest.raises(TypeError, match="outra coisa"):
        plugin._build_fetcher()


def test_host_sem_o_gancho_download_skip_reason_vira_mensagem_clara(
    monkeypatch,
) -> None:
    import pytest

    from anac_fetcher import plugin

    monkeypatch.delattr(plugin.FetcherApp, "download_skip_reason")
    with pytest.raises(
        ImportError, match=r"quantilica-cli >= 0\.33\.0.*download_skip_reason"
    ):
        plugin._build_fetcher()
