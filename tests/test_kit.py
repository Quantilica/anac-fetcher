"""Testes-padrão do molde de fetcher (identidade, CLI autônoma, convert, docs)."""

from quantilica.core.testing import FetcherKitTests


class TestKit(FetcherKitTests):
    package = "anac_fetcher"
    source_id = "anac"
    docs_strict = True
