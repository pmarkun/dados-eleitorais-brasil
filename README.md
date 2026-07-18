# Dados Eleitorais Brasil

Pipeline reproduzível para baixar dados oficiais do Tribunal Superior Eleitoral
(TSE), convertê-los diretamente para **Parquet analítico** e disponibilizar uma
camada SQL com **DuckDB**.

[![Release](https://img.shields.io/github/v/release/pmarkun/dados-eleitorais-brasil?label=dados)](https://github.com/pmarkun/dados-eleitorais-brasil/releases/latest)
[![Tests](https://img.shields.io/badge/tests-15%20passing-brightgreen)](#desenvolvimento)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

O projeto preserva todas as colunas publicadas pelo TSE, aplica tipos
conservadores, valida cada partição e elimina os ZIPs temporários somente depois
da conversão. A base pronta pode ser baixada na página de
[Releases](https://github.com/pmarkun/dados-eleitorais-brasil/releases/latest).

## Base publicada

A release `v1.0.0` cobre as eleições de 2018, 2020, 2022 e 2024:

| Tabela | Registros | Conteúdo |
|---|---:|---|
| `candidates` | 1.081.246 | Candidaturas e características eleitorais |
| `votes` | 19.758.780 | Votação nominal por município e zona |
| `revenues` | 4.964.810 | Receitas declaradas por candidatos |
| `expenses_contracted` | 12.341.121 | Despesas contratadas |
| `expenses_paid` | 10.699.957 | Pagamentos associados às despesas |
| **Total** | **48.845.914** | 528 partições, aproximadamente 1,4 GB |

Os dados são distribuídos em pacotes independentes para permitir downloads
seletivos:

- `candidates-2018-2024.tar.zst`
- `votes-2018-2024.tar.zst`
- `revenues-2018-2024.tar.zst`
- `expenses-2018-2024.tar.zst`
- `metadata-2018-2024.tar.zst`
- `SHA256SUMS`

O pacote `metadata` contém o manifesto de proveniência, o dicionário em Markdown
e o schema JSON. Todos os arquivos possuem checksum SHA-256.

## Começando pela release

Depois de baixar os pacotes desejados, extraia-os para a mesma pasta:

```bash
mkdir tse-data
tar --zstd -xf candidates-2018-2024.tar.zst -C tse-data
tar --zstd -xf votes-2018-2024.tar.zst -C tse-data
tar --zstd -xf revenues-2018-2024.tar.zst -C tse-data
tar --zstd -xf expenses-2018-2024.tar.zst -C tse-data
tar --zstd -xf metadata-2018-2024.tar.zst -C tse-data
```

Para criar o banco DuckDB com views portáveis para o local onde os arquivos
foram extraídos:

```bash
uv sync
uv run tse-eleicoes database --data-dir ./tse-data
```

O arquivo `tse-data/eleicoes.duckdb` contém views, não uma segunda cópia dos
dados. Uma consulta simples em Python:

```python
import duckdb

with duckdb.connect("tse-data/eleicoes.duckdb", read_only=True) as con:
    resultado = con.sql("""
        SELECT year, NR_CANDIDATO, NM_CANDIDATO,
               total_votes, total_revenues, total_expenses_paid
        FROM candidate_metrics
        WHERE DS_CARGO = 'VEREADOR' AND uf = 'SP'
        ORDER BY total_votes DESC
        LIMIT 20
    """).df()
```

## Reconstruindo a base

O projeto usa [uv](https://docs.astral.sh/uv/) para gerenciar o ambiente:

```bash
uv sync --all-groups
```

Uma execução baixa, converte e valida todos os datasets suportados, remove os
ZIPs e atualiza documentação e DuckDB:

```bash
uv run tse-eleicoes sync \
  --years 2018:2024:2 \
  --datasets all \
  --data-dir /caminho/para/tse-data
```

Também é possível executar as etapas separadamente:

```bash
uv run tse-eleicoes catalog
uv run tse-eleicoes list --years 2020,2024 --datasets all
uv run tse-eleicoes download --years 2024 --datasets all --data-dir ./tse-data
uv run tse-eleicoes transform --years 2024 --datasets all --data-dir ./tse-data
uv run tse-eleicoes docs --data-dir ./tse-data
uv run tse-eleicoes database --data-dir ./tse-data
```

Use `--keep-raw` no `sync` para preservar os ZIPs ou `--ufs SP,RJ` para gerar
somente algumas UFs. Os arquivos nacionais `*_BRASIL.csv`, que repetem as
partições estaduais, são ignorados por padrão.

## Organização

```text
tse-data/
  manifest.json
  eleicoes.duckdb
  documentation/
    parquets.md
    parquets.schema.json
  quality/
  parquet/
    candidates/year=2024/uf=SP/data.parquet
    votes/year=2024/uf=SP/data.parquet
    revenues/year=2024/uf=SP/data.parquet
    expenses/type=contracted/year=2024/uf=SP/data.parquet
    expenses/type=paid/year=2024/uf=SP/data.parquet
  raw/                         # temporário
```

O catálogo [`catalog.toml`](catalog.toml) separa a descoberta dos recursos da
lógica do pipeline, permitindo incluir novos datasets e exceções históricas sem
reescrever o downloader.

## Tipagem e validação

Existe apenas uma camada Parquet analítica. Todas as colunas originais são
preservadas:

- `ANO_ELEICAO`, `AA_ELEICAO` e `QT_*`: inteiro;
- `VR_*`: `DECIMAL(20,2)`, sem arredondamento de ponto flutuante;
- `DT_*`: data;
- códigos, documentos, sequências e números de urna: texto;
- campos vazios: `null`.

Uma conversão inválida interrompe a partição e gera um relatório em
`quality/failures/`; valores problemáticos nunca são transformados em nulos
silenciosamente. Cada Parquet incorpora URL e SHA-256 da fonte, membro do ZIP e
versão do schema. O `manifest.json` registra linhas, bytes, checksums e status da
validação.

## Views analíticas

Além das cinco views de fonte, o DuckDB cria:

- `candidate_vote_totals`: votos agregados por candidatura;
- `candidate_finances`: receitas, contratado e pago agregados separadamente;
- `candidate_metrics`: candidatos, votos e finanças em uma única visão.

As finanças consideram prestações `FINAL` e `REGULARIZAÇÃO DA OMISSÃO`. Versões
`PARCIAL` e `RELATÓRIO FINANCEIRO` são excluídas dos agregados para reduzir
duplicação. Despesas contratadas e pagamentos permanecem tabelas distintas
porque sua relação não é necessariamente um para um.

## Documentação dos campos

- [Dicionário dos Parquets](docs/parquets.md)
- [Schemas em JSON](docs/parquets.schema.json)

Esses documentos são gerados a partir dos arquivos reais e informam tipos,
granularidade, chaves de junção, cobertura por ano e presença de cada coluna.

## Fonte e limitações

Os arquivos são obtidos do [Portal de Dados Abertos do
TSE](https://dadosabertos.tse.jus.br/). Esta versão cobre os layouts padronizados
de 2018 a 2024. Dados financeiros de 2002 a 2016 usam formatos históricos e ainda
não fazem parte do pipeline.

Este repositório não é mantido nem endossado pelo TSE. Os dados eleitorais
permanecem sujeitos às definições, revisões e condições de uso da fonte oficial.

## Desenvolvimento

```bash
uv run pytest -q
uvx ruff check src tests
uvx ruff format --check src tests
uv build
```

## Licença

O código do pipeline é distribuído sob a [licença MIT](LICENSE). Os dados
publicados são reproduções transformadas de dados oficiais do TSE e mantêm sua
atribuição à fonte.
