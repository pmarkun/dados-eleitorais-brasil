# Dicionário dos Parquets eleitorais

Gerado automaticamente em `2026-07-18T15:19:28.729725+00:00` a partir dos arquivos presentes.

Os arquivos usam compressão ZSTD e particionamento Hive por `year` e `uf`.
Os consolidados `BRASIL` não são gravados por padrão para evitar duplicação.

## candidates

- Caminho: `parquet/candidates`
- Granularidade: Uma candidatura por eleição e unidade eleitoral.
- Chaves de junção: `year + SQ_CANDIDATO`
- Cobertura: anos [2018, 2020, 2022, 2024], 28 UFs, 1,081,246 linhas
- Armazenamento: 61.7 MB em 108 arquivos

| Coluna | Tipo | Anos | Descrição |
|---|---|---|---|
| `ANO_ELEICAO` | `int64` | 2018, 2020, 2022, 2024 | Ano da eleição. |
| `CD_CARGO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_COR_RACA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ESTADO_CIVIL` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_GENERO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_GRAU_INSTRUCAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_OCUPACAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_SITUACAO_CANDIDATURA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_SIT_TOT_TURNO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `DS_CARGO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_COMPOSICAO_COLIGACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_COMPOSICAO_FEDERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_COR_RACA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_EMAIL` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ESTADO_CIVIL` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_GENERO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_GRAU_INSTRUCAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_OCUPACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_SITUACAO_CANDIDATURA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_SIT_TOT_TURNO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DT_ELEICAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_GERACAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_NASCIMENTO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `HH_GERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_COLIGACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_FEDERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_SOCIAL_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_UE` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_URNA_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NR_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Número do candidato na urna; preservado como texto. |
| `NR_CPF_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_FEDERACAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_TITULO_ELEITORAL_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_TURNO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `SG_FEDERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UE` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UF` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UF_NASCIMENTO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SQ_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Identificador sequencial do candidato no TSE. |
| `SQ_COLIGACAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `TP_ABRANGENCIA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `TP_AGREMIACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |

## votes

- Caminho: `parquet/votes`
- Granularidade: Votos nominais por candidato, município e zona eleitoral.
- Chaves de junção: `year + SQ_CANDIDATO`
- Cobertura: anos [2018, 2020, 2022, 2024], 28 UFs, 19,758,780 linhas
- Armazenamento: 218.8 MB em 108 arquivos

| Coluna | Tipo | Anos | Descrição |
|---|---|---|---|
| `ANO_ELEICAO` | `int64` | 2018, 2020, 2022, 2024 | Ano da eleição. |
| `CD_CARGO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_DETALHE_SITUACAO_CAND` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_MUNICIPIO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_SITUACAO_CANDIDATURA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_SITUACAO_CASSACAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_SITUACAO_DCONST_DIPLOMA` | `string` | 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_SITUACAO_DIPLOMA` | `string` | 2018 | Código ou identificador original do TSE; preservado como texto. |
| `CD_SITUACAO_JULGAMENTO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_SIT_TOT_TURNO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `DS_CARGO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_COMPOSICAO_COLIGACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_COMPOSICAO_FEDERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_DETALHE_SITUACAO_CAND` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_SITUACAO_CANDIDATURA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_SITUACAO_CASSACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_SITUACAO_DCONST_DIPLOMA` | `string` | 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_SITUACAO_DIPLOMA` | `string` | 2018 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_SITUACAO_JULGAMENTO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_SIT_TOT_TURNO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DT_ELEICAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_GERACAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `HH_GERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_COLIGACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_FEDERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_MUNICIPIO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_SOCIAL_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_TIPO_DESTINACAO_VOTOS` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_UE` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_URNA_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NR_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Número do candidato na urna; preservado como texto. |
| `NR_FEDERACAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_TURNO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_ZONA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `QT_VOTOS_NOMINAIS` | `int64` | 2018, 2020, 2022, 2024 | Quantidade informada pelo TSE. |
| `QT_VOTOS_NOMINAIS_VALIDOS` | `int64` | 2018, 2020, 2022, 2024 | Quantidade informada pelo TSE. |
| `SG_FEDERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UE` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UF` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SQ_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Identificador sequencial do candidato no TSE. |
| `SQ_COLIGACAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `ST_VOTO_EM_TRANSITO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `TP_ABRANGENCIA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `TP_AGREMIACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |

## revenues

- Caminho: `parquet/revenues`
- Granularidade: Um registro de receita de campanha.
- Chaves de junção: `year + SQ_CANDIDATO; finanças por SQ_PRESTADOR_CONTAS`
- Cobertura: anos [2018, 2020, 2022, 2024], 26 UFs, 4,964,810 linhas
- Armazenamento: 306.2 MB em 104 arquivos

| Coluna | Tipo | Anos | Descrição |
|---|---|---|---|
| `AA_ELEICAO` | `int64` | 2018, 2020, 2022, 2024 | Ano da eleição. |
| `CD_CARGO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_CARGO_CANDIDATO_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_CNAE_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ESFERA_PARTIDARIA_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ESPECIE_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_FONTE_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_MUNICIPIO_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_NATUREZA_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ORIGEM_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `DS_CARGO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_CARGO_CANDIDATO_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_CNAE_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_COR_RACA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ESFERA_PARTIDARIA_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ESPECIE_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_FONTE_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_GENERO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_NATUREZA_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_NATUREZA_RECURSO_ESTIMAVEL` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ORIGEM_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DT_ELEICAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_GERACAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_PRESTACAO_CONTAS` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_RECEITA` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `HH_GERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_DOADOR_RFB` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_MUNICIPIO_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_PARTIDO_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_UE` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NR_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Número do candidato na urna; preservado como texto. |
| `NR_CANDIDATO_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_CNPJ_PRESTADOR_CONTA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_CPF_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_CPF_CNPJ_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_CPF_VICE_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_DOCUMENTO_DOACAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_PARTIDO_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_RECIBO_DOACAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `SG_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_PARTIDO_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UE` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UF` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UF_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SQ_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Identificador sequencial do candidato no TSE. |
| `SQ_CANDIDATO_DOADOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `SQ_PRESTADOR_CONTAS` | `string` | 2018, 2020, 2022, 2024 | Identificador da prestação de contas no TSE. |
| `SQ_RECEITA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `ST_TURNO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `TP_PRESTACAO_CONTAS` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `VR_RECEITA` | `decimal128(20, 2)` | 2018, 2020, 2022, 2024 | Valor monetário em reais, com duas casas decimais. |

## expenses_contracted

- Caminho: `parquet/expenses/type=contracted`
- Granularidade: Uma despesa contratada pelo prestador de contas.
- Chaves de junção: `year + SQ_CANDIDATO; pagamentos por SQ_PRESTADOR_CONTAS + SQ_DESPESA`
- Cobertura: anos [2018, 2020, 2022, 2024], 26 UFs, 12,341,121 linhas
- Armazenamento: 595.4 MB em 104 arquivos

| Coluna | Tipo | Anos | Descrição |
|---|---|---|---|
| `AA_ELEICAO` | `int64` | 2018, 2020, 2022, 2024 | Ano da eleição. |
| `CD_CARGO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_CARGO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_CNAE_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ESFERA_PART_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_MUNICIPIO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ORIGEM_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_TIPO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `DS_CARGO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_CARGO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_CNAE_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ESFERA_PART_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ORIGEM_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_TIPO_DOCUMENTO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_TIPO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DT_DESPESA` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_ELEICAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_GERACAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_PRESTACAO_CONTAS` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `HH_GERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_FORNECEDOR_RFB` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_MUNICIPIO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_PARTIDO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_UE` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NR_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Número do candidato na urna; preservado como texto. |
| `NR_CANDIDATO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_CNPJ_PRESTADOR_CONTA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_CPF_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_CPF_CNPJ_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_CPF_VICE_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_DOCUMENTO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `NR_PARTIDO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `SG_PARTIDO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_PARTIDO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UE` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UF` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SG_UF_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SQ_CANDIDATO` | `string` | 2018, 2020, 2022, 2024 | Identificador sequencial do candidato no TSE. |
| `SQ_CANDIDATO_FORNECEDOR` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `SQ_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `SQ_PRESTADOR_CONTAS` | `string` | 2018, 2020, 2022, 2024 | Identificador da prestação de contas no TSE. |
| `ST_TURNO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `TP_PRESTACAO_CONTAS` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `VR_DESPESA_CONTRATADA` | `decimal128(20, 2)` | 2018, 2020, 2022, 2024 | Valor monetário em reais, com duas casas decimais. |

## expenses_paid

- Caminho: `parquet/expenses/type=paid`
- Granularidade: Um pagamento associado a uma despesa contratada.
- Chaves de junção: `year + SQ_PRESTADOR_CONTAS + SQ_DESPESA`
- Cobertura: anos [2018, 2020, 2022, 2024], 26 UFs, 10,699,957 linhas
- Armazenamento: 306.4 MB em 104 arquivos

| Coluna | Tipo | Anos | Descrição |
|---|---|---|---|
| `AA_ELEICAO` | `int64` | 2018, 2020, 2022, 2024 | Ano da eleição. |
| `CD_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ESPECIE_RECURSO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_FONTE_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_NATUREZA_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_ORIGEM_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `CD_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `DS_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ESPECIE_RECURSO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_FONTE_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_NATUREZA_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_ORIGEM_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DS_TIPO_DOCUMENTO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `DT_ELEICAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_GERACAO` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_PAGTO_DESPESA` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `DT_PRESTACAO_CONTAS` | `date32[day]` | 2018, 2020, 2022, 2024 | Data informada pelo TSE. |
| `HH_GERACAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NM_TIPO_ELEICAO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `NR_DOCUMENTO` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `SG_UF` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `SQ_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `SQ_PARCELAMENTO_DESPESA` | `string` | 2018, 2020, 2022, 2024 | Código ou identificador original do TSE; preservado como texto. |
| `SQ_PRESTADOR_CONTAS` | `string` | 2018, 2020, 2022, 2024 | Identificador da prestação de contas no TSE. |
| `ST_TURNO` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `TP_PRESTACAO_CONTAS` | `string` | 2018, 2020, 2022, 2024 | Campo original do TSE; sem descrição específica catalogada. |
| `VR_PAGTO_DESPESA` | `decimal128(20, 2)` | 2018, 2020, 2022, 2024 | Valor monetário em reais, com duas casas decimais. |

## Views DuckDB

As views de fonte são `candidates`, `votes`, `revenues`, `expenses_contracted` e `expenses_paid`.
As views analíticas são `candidate_vote_totals`, `candidate_finances` e `candidate_metrics`.
`candidate_finances` considera prestações FINAL e REGULARIZAÇÃO DA OMISSÃO e exclui versões parciais.
Receitas, despesas contratadas e pagamentos são agregados separadamente antes da junção.

Manifesto consultado: versão 2.
