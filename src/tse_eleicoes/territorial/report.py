"""Relatório de validação das partições territoriais."""

from __future__ import annotations

import html
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault(
    "MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "tse-eleicoes-matplotlib")
)

import geopandas as gpd
import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _fmt(value: object, digits: int = 1) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{float(value):.{digits}f}"


def _table(frame: pd.DataFrame, columns: list[tuple[str, str]]) -> str:
    header = "".join(f"<th>{html.escape(label)}</th>" for _, label in columns)
    rows = []
    for _, row in frame.iterrows():
        cells = "".join(
            f"<td>{html.escape(str(row.get(name, '')))}</td>" for name, _ in columns
        )
        rows.append(f"<tr>{cells}</tr>")
    return (
        f"<table><thead><tr>{header}</tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )


def generate_territory_report(
    data_dir: Path,
    *,
    election_year: int,
    census_year: int,
    uf: str,
) -> Path:
    partition = (
        Path(f"election_year={election_year}")
        / f"census_year={census_year}"
        / f"uf={uf}"
    )
    root = data_dir / "parquet"
    sites = gpd.read_parquet(root / "polling_sites" / partition / "data.parquet")
    assignments = gpd.read_parquet(
        root / "sector_site_assignments" / partition / "data.parquet"
    )
    comparison = pd.read_parquet(
        root / "site_profile_comparison" / partition / "data.parquet"
    )
    turnout = pd.read_parquet(root / "site_turnout" / partition / "data.parquet")
    profiles = pd.read_parquet(
        root / "site_demographic_profiles" / partition / "data.parquet"
    )
    quality_path = (
        data_dir
        / "quality"
        / "territory"
        / f"election_year={election_year}"
        / f"uf={uf}"
        / "summary.json"
    )
    quality = json.loads(quality_path.read_text(encoding="utf-8"))

    report_dir = data_dir / "reports" / "territory" / partition
    assets = report_dir / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(9, 9), dpi=150)
    distance = assignments.copy()
    distance["distance_km"] = distance["distance_m"] / 1000
    distance.plot(
        column="distance_km",
        ax=ax,
        cmap="YlOrRd",
        linewidth=0,
        legend=True,
        legend_kwds={"label": "Distância ao local mais próximo (km)"},
    )
    sites.to_crs(assignments.crs).plot(
        ax=ax, color="#183153", markersize=1.5, alpha=0.65
    )
    ax.set_axis_off()
    ax.set_title(f"Áreas de influência estimadas — {uf}")
    fig.tight_layout()
    distance_map = assets / "sector_distance.png"
    fig.savefig(distance_map, bbox_inches="tight")
    plt.close(fig)

    mean_discrepancy = comparison.groupby("site_id", as_index=False)[
        "total_variation_distance"
    ].mean()
    discrepancy_sites = sites.merge(mean_discrepancy, on="site_id", how="left")
    fig, ax = plt.subplots(figsize=(9, 9), dpi=150)
    assignments.to_crs("EPSG:4326").plot(ax=ax, color="#f1eee9", linewidth=0)
    discrepancy_sites.plot(
        column="total_variation_distance",
        ax=ax,
        cmap="magma_r",
        markersize=4,
        legend=True,
        missing_kwds={"color": "#bbbbbb"},
        legend_kwds={"label": "Distância média entre os perfis (0–1)"},
    )
    ax.set_axis_off()
    ax.set_title("Discrepância Censo × eleitorado TSE")
    fig.tight_layout()
    discrepancy_map = assets / "profile_discrepancy.png"
    fig.savefig(discrepancy_map, bbox_inches="tight")
    plt.close(fig)

    known = profiles[profiles["known"]].copy()
    state_profile = known.groupby(["source", "dimension", "category"], as_index=False)[
        "count"
    ].sum()
    state_profile["proportion"] = state_profile["count"] / state_profile.groupby(
        ["source", "dimension"]
    )["count"].transform("sum")
    dimensions = [("age", "Idade"), ("sex", "Sexo"), ("race", "Raça/cor")]
    fig, axes = plt.subplots(3, 1, figsize=(10, 12), dpi=150)
    for ax, (dimension, title) in zip(axes, dimensions):
        subset = state_profile[state_profile["dimension"] == dimension]
        pivot = subset.pivot(
            index="category", columns="source", values="proportion"
        ).fillna(0)
        pivot.rename(columns={"census": "Censo", "tse": "TSE"}).plot.bar(
            ax=ax, color=["#4c78a8", "#f58518"]
        )
        ax.set_title(title)
        ax.set_xlabel("")
        ax.set_ylabel("Proporção")
        ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    profile_chart = assets / "state_profiles.png"
    fig.savefig(profile_chart, bbox_inches="tight")
    plt.close(fig)

    ranked = (
        comparison.merge(
            sites[["site_id", "NM_MUNICIPIO", "NM_LOCAL_VOTACAO"]],
            on="site_id",
            how="left",
        )
        .sort_values("total_variation_distance", ascending=False)
        .head(20)
    )
    ranked["dimensão"] = ranked["dimension"].map(
        {"age": "Idade", "sex": "Sexo", "race": "Raça/cor"}
    )
    ranked["distância"] = ranked["total_variation_distance"].map(
        lambda value: _fmt(value, 3)
    )
    ranked["maior diferença"] = ranked["max_delta_pp"].map(
        lambda value: f"{_fmt(value)} pp"
    )

    turnout_summary = (
        turnout.merge(
            sites[["site_id", "NM_MUNICIPIO", "NM_LOCAL_VOTACAO"]],
            on="site_id",
            how="left",
        )
        .sort_values("abstention_rate", ascending=False)
        .head(20)
    )
    turnout_summary["abstenção"] = turnout_summary["abstention_rate"].map(
        lambda value: f"{100 * value:.1f}%"
    )

    median_distance = float(assignments["distance_m"].median() / 1000)
    p95_distance = float(assignments["distance_m"].quantile(0.95) / 1000)
    avg_tvd = float(comparison["total_variation_distance"].mean())
    body = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Validação territorial TSE × Censo</title>
<style>
body{{font-family:Inter,system-ui,sans-serif;max-width:1180px;margin:0 auto;padding:32px;color:#25211f;background:#fffdf9}}
h1{{font-size:2.2rem;margin-bottom:4px}} h2{{margin-top:42px}} .muted{{color:#6d625c}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin:24px 0}}
.card{{background:#f4eee7;border-radius:12px;padding:18px}} .number{{font-size:1.7rem;font-weight:700}}
.maps{{display:grid;grid-template-columns:1fr 1fr;gap:18px}} img{{width:100%;background:white;border:1px solid #ddd;border-radius:8px}}
table{{width:100%;border-collapse:collapse;font-size:.9rem}} th,td{{text-align:left;padding:8px;border-bottom:1px solid #ddd}} th{{background:#eee7df}}
.note{{border-left:4px solid #d97706;padding:12px 16px;background:#fff7ed}} a{{color:#1d4ed8}}
@media(max-width:800px){{.maps{{grid-template-columns:1fr}}}}
</style></head><body>
<p class="muted">ELEIÇÕES {election_year} · CENSO {census_year} · {uf}</p>
<h1>Validação territorial dos locais de votação</h1>
<p>Comparação entre a população residente nos setores associados por proximidade e o perfil dos eleitores cadastrados nos respectivos locais.</p>
<div class="cards">
<div class="card"><div class="number">{len(sites):,}</div><div>locais territoriais válidos</div></div>
<div class="card"><div class="number">{len(assignments):,}</div><div>setores atribuídos</div></div>
<div class="card"><div class="number">{quality["excluded_or_warned_polling_places"]:,}</div><div>locais excluídos ou sinalizados</div></div>
<div class="card"><div class="number">{median_distance:.2f} km</div><div>distância mediana setor–local</div></div>
<div class="card"><div class="number">{p95_distance:.2f} km</div><div>percentil 95 da distância</div></div>
<div class="card"><div class="number">{avg_tvd:.3f}</div><div>discrepância média dos perfis</div></div>
</div>
<div class="note"><strong>Como ler:</strong> cada setor censitário foi mantido inteiro e atribuído ao local válido mais próximo dentro do mesmo município. O universo inclui locais com eleitores aptos comprovados na eleição, mesmo que seu status administrativo atual seja “bloqueado”. Isso estima uma área de influência; não identifica onde cada eleitor mora.</div>
<h2>Geografia e discrepância</h2><div class="maps"><img src="assets/{distance_map.name}" alt="Mapa de distâncias"><img src="assets/{discrepancy_map.name}" alt="Mapa de discrepâncias"></div>
<h2>Perfis agregados</h2><img src="assets/{profile_chart.name}" alt="Comparação dos perfis estaduais">
<p class="muted">Na idade, a primeira categoria compara Censo 15–19 com TSE 16–19, pois os agregados setoriais do IBGE não separam a idade de 15 anos.</p>
<h2>Maiores discrepâncias por dimensão</h2>
{_table(ranked, [("NM_MUNICIPIO", "Município"), ("NM_LOCAL_VOTACAO", "Local"), ("dimensão", "Dimensão"), ("distância", "Distância"), ("maior diferença", "Maior diferença")])}
<h2>Maiores taxas de abstenção</h2>
{_table(turnout_summary, [("NM_MUNICIPIO", "Município"), ("NM_LOCAL_VOTACAO", "Local"), ("QT_APTOS", "Aptos"), ("QT_ABSTENCOES", "Abstenções"), ("abstenção", "Taxa")])}
<h2>Fontes e limitações</h2>
<ul><li><a href="https://dadosabertos.tse.jus.br/dataset/eleitorado-{election_year}">Eleitorado e locais de votação — TSE</a></li>
<li><a href="https://dadosabertos.tse.jus.br/dataset/resultados-{election_year}">Resultados por seção — TSE</a></li>
<li><a href="https://www.ibge.gov.br/estatisticas/sociais/trabalho/22827-censo-demografico-2022.html">Agregados do Censo 2022 — IBGE</a></li>
<li><a href="https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/26565-malhas-de-setores-censitarios-divisoes-intramunicipais.html">Malha censitária definitiva — IBGE</a></li></ul>
<p>A diferença temporal 2022–{election_year}, mudanças de endereço eleitoral, coordenadas ausentes e categorias não informadas devem ser consideradas. As métricas descrevem associação territorial e não sustentam inferência causal ou individual.</p>
</body></html>"""
    destination = report_dir / "territory_validation.html"
    destination.write_text(body, encoding="utf-8")
    print(f"report    {destination}")
    return destination
