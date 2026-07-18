from __future__ import annotations


VALID_UFS = {
    "AC",
    "AL",
    "AM",
    "AP",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MG",
    "MS",
    "MT",
    "PA",
    "PB",
    "PE",
    "PI",
    "PR",
    "RJ",
    "RN",
    "RO",
    "RR",
    "RS",
    "SC",
    "SE",
    "SP",
    "TO",
}


def parse_years(value: str) -> list[int]:
    years: set[int] = set()
    for token in value.split(","):
        token = token.strip()
        if not token:
            continue
        if ":" in token:
            parts = [int(part) for part in token.split(":")]
            if len(parts) not in (2, 3):
                raise ValueError(f"Intervalo de anos inválido: {token}")
            start, end = parts[:2]
            step = parts[2] if len(parts) == 3 else 1
            if step <= 0 or end < start:
                raise ValueError(f"Intervalo de anos inválido: {token}")
            years.update(range(start, end + 1, step))
        else:
            years.add(int(token))
    if not years:
        raise ValueError("Informe pelo menos um ano")
    return sorted(years)


def parse_names(value: str, available: set[str]) -> list[str]:
    if value.strip().lower() == "all":
        return sorted(available)
    names = [item.strip() for item in value.split(",") if item.strip()]
    unknown = sorted(set(names) - available)
    if unknown:
        raise ValueError(f"Datasets desconhecidos: {', '.join(unknown)}")
    return names


def parse_ufs(value: str | None) -> set[str] | None:
    if not value or value.strip().lower() == "all":
        return None
    ufs = {item.strip().upper() for item in value.split(",") if item.strip()}
    unknown = sorted(ufs - VALID_UFS)
    if unknown:
        raise ValueError(f"UFs inválidas: {', '.join(unknown)}")
    return ufs
