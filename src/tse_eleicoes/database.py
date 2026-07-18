from __future__ import annotations

from pathlib import Path

import duckdb

from .documentation import FAMILIES


def _sql_path(path: Path) -> str:
    return path.resolve().as_posix().replace("'", "''")


def build_database(data_dir: Path) -> Path:
    destination = data_dir / "eleicoes.duckdb"
    connection = duckdb.connect(str(destination))
    available: set[str] = set()
    try:
        for view in (
            "candidate_metrics",
            "candidate_finances",
            "candidate_vote_totals",
            "expenses_paid",
            "expenses_contracted",
            "revenues",
            "votes",
            "candidates",
            *FAMILIES.keys(),
        ):
            connection.execute(f"DROP VIEW IF EXISTS {view}")
        for view, relative_root in FAMILIES.items():
            root = data_dir / relative_root
            if not any(root.rglob("*.parquet")):
                continue
            glob = _sql_path(root / "**" / "*.parquet")
            connection.execute(
                f"CREATE OR REPLACE VIEW {view} AS "
                f"SELECT * FROM read_parquet('{glob}', hive_partitioning=true, union_by_name=true)"
            )
            available.add(view)

        if "votes" in available:
            connection.execute("""
                CREATE OR REPLACE VIEW candidate_vote_totals AS
                SELECT year, uf, SQ_CANDIDATO,
                       max(NR_CANDIDATO) AS NR_CANDIDATO,
                       sum(QT_VOTOS_NOMINAIS) AS total_votes
                FROM votes
                GROUP BY year, uf, SQ_CANDIDATO
            """)

        finance_views = {"revenues", "expenses_contracted", "expenses_paid"}
        if finance_views <= available:
            connection.execute("""
                CREATE OR REPLACE VIEW candidate_finances AS
                WITH account_map AS (
                    SELECT DISTINCT year, uf, SQ_PRESTADOR_CONTAS, SQ_CANDIDATO FROM revenues
                    WHERE SQ_CANDIDATO IS NOT NULL
                    UNION
                    SELECT DISTINCT year, uf, SQ_PRESTADOR_CONTAS, SQ_CANDIDATO FROM expenses_contracted
                    WHERE SQ_CANDIDATO IS NOT NULL
                ), revenue_totals AS (
                    SELECT year, uf, SQ_PRESTADOR_CONTAS,
                           sum(VR_RECEITA) AS total_revenues,
                           count(*) AS revenue_records,
                           count(DISTINCT NR_CPF_CNPJ_DOADOR) AS donor_count
                    FROM revenues
                    WHERE strip_accents(upper(TP_PRESTACAO_CONTAS)) IN ('FINAL', 'REGULARIZACAO DA OMISSAO')
                    GROUP BY year, uf, SQ_PRESTADOR_CONTAS
                ), contracted_totals AS (
                    SELECT year, uf, SQ_PRESTADOR_CONTAS,
                           sum(VR_DESPESA_CONTRATADA) AS total_expenses_contracted,
                           count(*) AS contracted_records,
                           count(DISTINCT NR_CPF_CNPJ_FORNECEDOR) AS supplier_count
                    FROM expenses_contracted
                    WHERE strip_accents(upper(TP_PRESTACAO_CONTAS)) IN ('FINAL', 'REGULARIZACAO DA OMISSAO')
                    GROUP BY year, uf, SQ_PRESTADOR_CONTAS
                ), paid_totals AS (
                    SELECT year, uf, SQ_PRESTADOR_CONTAS,
                           sum(VR_PAGTO_DESPESA) AS total_expenses_paid,
                           count(*) AS payment_records
                    FROM expenses_paid
                    WHERE strip_accents(upper(TP_PRESTACAO_CONTAS)) IN ('FINAL', 'REGULARIZACAO DA OMISSAO')
                    GROUP BY year, uf, SQ_PRESTADOR_CONTAS
                ), accounts AS (
                    SELECT year, uf, SQ_PRESTADOR_CONTAS FROM revenue_totals
                    UNION SELECT year, uf, SQ_PRESTADOR_CONTAS FROM contracted_totals
                    UNION SELECT year, uf, SQ_PRESTADOR_CONTAS FROM paid_totals
                )
                SELECT a.year, a.uf, a.SQ_PRESTADOR_CONTAS, max(m.SQ_CANDIDATO) AS SQ_CANDIDATO,
                       r.total_revenues, c.total_expenses_contracted, p.total_expenses_paid,
                       c.total_expenses_contracted - p.total_expenses_paid AS contracted_minus_paid,
                       r.revenue_records, r.donor_count, c.contracted_records,
                       c.supplier_count, p.payment_records
                FROM accounts a
                LEFT JOIN account_map m USING (year, uf, SQ_PRESTADOR_CONTAS)
                LEFT JOIN revenue_totals r USING (year, uf, SQ_PRESTADOR_CONTAS)
                LEFT JOIN contracted_totals c USING (year, uf, SQ_PRESTADOR_CONTAS)
                LEFT JOIN paid_totals p USING (year, uf, SQ_PRESTADOR_CONTAS)
                GROUP BY ALL
            """)

        if (
            "candidates" in available
            and "votes" in available
            and finance_views <= available
        ):
            connection.execute("""
                CREATE OR REPLACE VIEW candidate_metrics AS
                WITH candidate_base AS (
                    SELECT year, uf, SQ_CANDIDATO,
                           max(NR_CANDIDATO) AS NR_CANDIDATO,
                           max(NM_CANDIDATO) AS NM_CANDIDATO,
                           max(SG_PARTIDO) AS SG_PARTIDO,
                           max(DS_CARGO) AS DS_CARGO
                    FROM candidates
                    GROUP BY year, uf, SQ_CANDIDATO
                ), finances AS (
                    SELECT year, uf, SQ_CANDIDATO,
                           sum(total_revenues) AS total_revenues,
                           sum(total_expenses_contracted) AS total_expenses_contracted,
                           sum(total_expenses_paid) AS total_expenses_paid,
                           sum(donor_count) AS donor_count,
                           sum(supplier_count) AS supplier_count
                    FROM candidate_finances
                    WHERE SQ_CANDIDATO IS NOT NULL
                    GROUP BY year, uf, SQ_CANDIDATO
                )
                SELECT c.*, v.total_votes,
                       f.total_revenues, f.total_expenses_contracted, f.total_expenses_paid,
                       f.donor_count, f.supplier_count
                FROM candidate_base c
                LEFT JOIN candidate_vote_totals v USING (year, uf, SQ_CANDIDATO)
                LEFT JOIN finances f USING (year, uf, SQ_CANDIDATO)
            """)
        connection.execute("CHECKPOINT")
    finally:
        connection.close()
    print(f"database  {destination}")
    return destination
