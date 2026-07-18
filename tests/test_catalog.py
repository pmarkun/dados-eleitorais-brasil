from tse_eleicoes.catalog import load_catalog


def test_catalog_has_initial_datasets():
    catalog = load_catalog()
    assert set(catalog) == {"candidates", "votes", "revenues", "expenses"}
    assert catalog["candidates"].package_for(2020) == "candidatos-2020-subtemas"
    assert catalog["revenues"].package_for(2022).startswith("dadosabertos-")
