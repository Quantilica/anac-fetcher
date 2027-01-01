"""Testes-padrão do molde de fetcher (identidade, CLI autônoma, convert, docs)."""

from quantilica.core.testing import FetcherKitTests


class TestKit(FetcherKitTests):
    package = "anac_fetcher"
    source_id = "anac"
    docs_strict = True
    # Variantes que o conversor grava sem declarar em ``datasets()``.
    extra_doc_datasets = ("drones-atual", "rab-atual")
