import pytest

from tse_eleicoes.selectors import parse_names, parse_ufs, parse_years


def test_parse_years_supports_lists_and_ranges():
    assert parse_years("2024,2018:2022:2") == [2018, 2020, 2022, 2024]


def test_parse_names_all_and_validation():
    assert parse_names("all", {"votes", "candidates"}) == ["candidates", "votes"]
    with pytest.raises(ValueError):
        parse_names("unknown", {"votes"})


def test_parse_ufs():
    assert parse_ufs("sp,rj") == {"SP", "RJ"}
    assert parse_ufs("all") is None
    with pytest.raises(ValueError):
        parse_ufs("XX")
