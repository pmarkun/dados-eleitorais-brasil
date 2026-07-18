from tse_eleicoes.catalog import load_catalog


def test_catalog_has_initial_datasets():
    catalog = load_catalog()
    assert {"candidates", "votes", "revenues", "expenses"} <= set(catalog)
    assert catalog["candidates"].package_for(2020) == "candidatos-2020-subtemas"
    assert catalog["revenues"].package_for(2022).startswith("dadosabertos-")
    assert catalog["electorate_profiles"].resource_scope == "per_uf"
    assert not catalog["polling_places"].included_in_all
