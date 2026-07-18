# Territórios eleitorais — SP 2024 × Censo 2022

Primeiro pacote territorial público do projeto. Ele aproxima a área de
influência de cada local de votação ao atribuir cada setor censitário ao local
válido mais próximo dentro do mesmo município.

## Conteúdo

| Família | Linhas | Bytes compactados no Parquet |
|---|---:|---:|
| `polling_sites` | 10.526 | 1.216.310 |
| `sector_site_assignments` | 102.072 | 96.355.439 |
| `site_demographic_profiles` | 314.916 | 3.890.054 |
| `site_context_indicators` | 322.389 | 4.728.941 |
| `site_profile_comparison` | 31.304 | 760.591 |
| `site_turnout` | 10.526 | 422.696 |
| `site_vote_results` | 2.077.202 | 31.237.426 |
| **Total** | **2.868.935** | **138.611.457** |

O pacote também inclui o relatório de validação, as imagens do relatório e a
auditoria de locais excluídos/atribuições.

## Uso

Extraia o arquivo na mesma raiz de dados usada pelos pacotes eleitorais:

```bash
tar --zstd -xf territory-sp-election-2024-census-2022.tar.zst -C tse-data
```

Depois use `TerritoryPartition` conforme o README do projeto ou regenere as
views com `tse-eleicoes database --data-dir tse-data`.

## Limitações

- A associação é ecológica e não representa o endereço individual do eleitor.
- O setor é atribuído integralmente; não há rateio populacional entre locais.
- Locais sem coordenadas válidas ou fora do município são excluídos e auditados.
- A faixa de idade inicial compara Censo 15–19 com TSE 16–19.
- Experimentos de candidaturas não estão incluídos neste pacote.
