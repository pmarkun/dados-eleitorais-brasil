# Dados Eleitorais Brasil

Pipeline e biblioteca Python para transformar dados oficiais do TSE em
Parquet/DuckDB e cruzar locais de votação com setores do Censo 2022.

[![Release](https://img.shields.io/github/v/release/pmarkun/dados-eleitorais-brasil?include_prereleases&label=dados)](https://github.com/pmarkun/dados-eleitorais-brasil/releases)
[![Tests](https://img.shields.io/badge/tests-pytest-brightgreen)](#desenvolvimento)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

O projeto tem dois domínios públicos:

- `tse_eleicoes.electoral`: acesso às famílias eleitorais e ao DuckDB;
- `tse_eleicoes.territorial`: sincronização, construção, relatório e leitura dos
  produtos eleição × Censo × UF.

Análises de candidaturas e peças editoriais são experimentos, não fazem parte
da API. Por padrão ficam em `$TSE_DATA_DIR/experiments/index.html`, fora do
repositório e dos releases de dados reutilizáveis.

## Instalação e ambiente

No NixOS, entre sempre pelo ambiente do projeto:

```bash
nix develop
uv sync --all-groups
uv run tse-eleicoes --help
```

Também é possível executar um comando isolado:

```bash
nix develop --command uv run tse-eleicoes catalog
```

## Módulo eleitoral

A release `v1.0.0` contém 48.845.914 registros das eleições de 2018, 2020,
2022 e 2024, em 528 partições e aproximadamente 1,4 GB. Os pacotes independentes
incluem candidaturas, votos, receitas, despesas e metadados com SHA-256.

Para reconstruir os dados:

```bash
export TSE_DATA_DIR=/caminho/para/tse-data
nix develop --command uv run tse-eleicoes sync \
  --years 2018:2024:2 --datasets all --data-dir "$TSE_DATA_DIR"
nix develop --command uv run tse-eleicoes database --data-dir "$TSE_DATA_DIR"
```

Use a API para carregar somente uma família/partição:

```python
from tse_eleicoes.electoral import ElectoralDataset

data = ElectoralDataset("/caminho/para/tse-data")
vereadores_sp = data.read("candidates", year=2024, uf="SP")

with data.connect() as con:
    maiores = con.sql("""
        SELECT NM_CANDIDATO, total_votes
        FROM candidate_metrics
        WHERE year = 2024 AND uf = 'SP' AND DS_CARGO = 'VEREADOR'
        ORDER BY total_votes DESC
        LIMIT 20
    """).df()
```

Famílias públicas: `candidates`, `votes`, `revenues`,
`expenses_contracted`, `expenses_paid`, `polling_places`,
`electorate_profiles`, `section_votes`, `section_turnout` e
`municipality_codes`.

## Módulo territorial

O módulo associa cada setor censitário inteiro ao local de votação válido mais
próximo dentro do mesmo município. É uma aproximação territorial por Voronoi
discreto: ela descreve a vizinhança do local, não afirma onde cada eleitor mora.

Uma execução completa baixa as fontes, transforma, cruza, documenta e gera o
relatório de validação:

```bash
export TSE_DATA_DIR=/caminho/para/tse-data
nix develop --command uv run tse-eleicoes territory-sync \
  --election-year 2024 --census-year 2022 --ufs SP \
  --data-dir "$TSE_DATA_DIR"
```

Para reprocessar somente o cruzamento ou o relatório:

```bash
nix develop --command uv run tse-eleicoes territory-build \
  --election-year 2024 --census-year 2022 --ufs SP \
  --data-dir "$TSE_DATA_DIR"
nix develop --command uv run tse-eleicoes territory-report \
  --election-year 2024 --census-year 2022 --ufs SP \
  --data-dir "$TSE_DATA_DIR"
```

Leitura programática de uma partição:

```python
from tse_eleicoes.territorial import TerritoryPartition

sp = TerritoryPartition(
    "/caminho/para/tse-data",
    election_year=2024,
    census_year=2022,
    uf="SP",
)
locais = sp.read("polling_sites")             # GeoDataFrame
indicadores = sp.read("site_context_indicators")
print(sp.report_path)
```

Produtos territoriais reutilizáveis:

| Família | Granularidade | SP 2024 × Censo 2022 |
|---|---|---:|
| `polling_sites` | local físico de votação | 10.526 |
| `sector_site_assignments` | setor atribuído a um local | 102.072 |
| `site_demographic_profiles` | categoria demográfica por local e fonte | 314.916 |
| `site_context_indicators` | indicador contextual por local | 322.389 |
| `site_profile_comparison` | discrepância Censo × eleitorado TSE | 31.304 |
| `site_turnout` | comparecimento por local | 10.526 |
| `site_vote_results` | votação por local e votável | 2.077.202 |

Os sete objetos do piloto ocupam aproximadamente 133 MiB em
Parquet/GeoParquet. A distribuição territorial nos releases inclui também o
relatório HTML, auditoria e checksums, mas exclui fontes brutas e experimentos.

### Fontes e limites

As fontes são o [Portal de Dados Abertos do TSE](https://dadosabertos.tse.jus.br/),
os [Agregados por Setores Censitários do Censo
2022](https://www.ibge.gov.br/estatisticas/sociais/trabalho/22827-censo-demografico-2022.html)
e a [Malha de Setores
Censitários](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/26565-malhas-de-setores-censitarios-divisoes-intramunicipais.html).

Locais sem coordenadas válidas, inclusive o sentinela `(-1, -1)`, ou fora do
município são excluídos e registrados em `quality/territory/`. A comparação de
idade começa em Censo 15–19 versus TSE 16–19. Valores protegidos com `X` pelo
IBGE não são imputados. O perfil censitário é ecológico e não substitui o perfil
real do eleitorado do local; por isso o produto mantém as duas fontes e mede sua
discrepância.

Para limitar o risco de pressão de memória em estados grandes:

```bash
systemd-run --user --scope --collect \
  -p MemoryHigh=8G -p MemoryMax=10G -p MemorySwapMax=2G \
  nix develop --command uv run tse-eleicoes territory-build \
  --election-year 2024 --census-year 2022 --ufs SP \
  --data-dir "$TSE_DATA_DIR"
```

O DuckDB usa por padrão `2GB` e duas threads. Ajuste com
`TSE_DUCKDB_MEMORY_LIMIT` e `TSE_DUCKDB_THREADS`.

## Organização do código e dos dados

```text
src/tse_eleicoes/
  electoral/                  # API de leitura eleitoral
  territorial/                # API, fontes, construção e relatório territorial
  cli.py                      # comandos operacionais
  catalog.py + catalog.toml   # descoberta das fontes
  transform.py                # normalização TSE -> Parquet
  documentation.py            # dicionário/schema gerados
  database.py                 # views DuckDB

$TSE_DATA_DIR/
  manifest.json
  eleicoes.duckdb
  parquet/
    candidates/year=2024/uf=SP/data.parquet
    polling_sites/election_year=2024/census_year=2022/uf=SP/data.parquet
    sector_site_assignments/election_year=2024/census_year=2022/uf=SP/data.parquet
  reports/territory/
  quality/territory/
  documentation/
  experiments/index.html     # análises locais, fora do repositório
```

O dicionário em [`docs/parquets.md`](docs/parquets.md) e os
[`schemas em JSON`](docs/parquets.schema.json) são gerados dos arquivos reais e
registram tipos, granularidade, chaves, cobertura e colunas.

## Tipagem e validação

Todas as colunas originais do TSE são preservadas. Quantidades são inteiros,
valores monetários são `DECIMAL(20,2)`, datas são datas e códigos/documentos são
texto. Conversões inválidas interrompem a partição e produzem relatório em
`quality/failures/`; não viram nulos silenciosamente. O `manifest.json` registra
fonte, SHA-256, linhas, bytes e status de validação.

## Desenvolvimento

```bash
nix develop --command uv run pytest -q
nix develop --command ruff check src tests
nix develop --command ruff format --check src tests
nix develop --command uv build
```

## Licença

O código usa a [licença MIT](LICENSE). Os dados publicados são transformações
de fontes oficiais e mantêm a atribuição ao TSE e ao IBGE. Este projeto não é
mantido nem endossado por esses órgãos.
