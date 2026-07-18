from tse_eleicoes import cli
from tse_eleicoes.ckan import DiscoveryError


def test_list_continues_after_unavailable_resource(monkeypatch, capsys):
    catalog = cli.load_catalog()

    def fake_resolve(spec, year, ufs=None):
        if spec.name == "revenues":
            raise DiscoveryError("layout histórico")
        return [
            type(
                "Resource",
                (),
                {
                    "year": year,
                    "resource_name": "Arquivo oficial",
                    "package": "pacote",
                    "url": "https://example.test/dados.zip",
                },
            )()
        ]

    monkeypatch.setattr(cli, "resolve_resources", fake_resolve)

    result = cli._list_resources(catalog, [2016], ["candidates", "revenues"])

    output = capsys.readouterr().out
    assert result == 1
    assert "2016  candidates" in output
    assert "2016  revenues" in output
    assert "indisponível" in output
