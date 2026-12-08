"""Unit tests for the peer KPI text parsers (src/collectors/peer_kpis.py).

Snippets below are short literal sentences in the style of 10-Q key-metric text; they test parsing only.
"""
import pandas as pd

from src.collectors.peer_kpis import choose, extract, html_to_text, parse_dates, parse_value, sentences


def _pick(rows, metric, status):
    return sorted((r["value"], r["bound"]) for r in rows if r["metric"] == metric and r["status"] == status)


def test_parse_value_bounds():
    assert parse_value("over 4,900") == (4900.0, "floor", "over")
    assert parse_value("approximately 9,500") == (9500.0, "approx", "approximately")
    assert parse_value("slightly below 130%") == (130.0, "ceiling", "slightly below")
    assert parse_value("162%") == (162.0, "exact", "")
    assert parse_value("in the low-120%'s") == (120.0, "floor", "low-120s")
    assert parse_value("between 120% and 125%")[:2] == (120.0, "floor")


def test_parse_dates_carries_month_day_to_bare_years():
    s = "was 688 and 490 as of October 31, 2019 and 2018, respectively."
    (g,) = parse_dates(s)
    assert g[2] == [pd.Timestamp("2019-10-31"), pd.Timestamp("2018-10-31")]


def test_respectively_maps_values_to_dates_in_order():
    s = ("The number of customers with $100,000 or greater in ARR was 3,080 and 2,694 as of "
         "October 31, 2026 and 2025, respectively.")
    rows = extract("MDB", s, "2026-10-31")
    assert _pick(rows, "customers_large", "current") == [(3080.0, "exact")]
    assert _pick(rows, "customers_large", "prior") == [(2694.0, "exact")]
    assert rows[0]["threshold"] == ">=$100,000 ARR"


def test_compared_to_clause_is_prior_year_and_other_dates_ignored():
    s = ("As of January 31, 2018, we had over 5,700 customers across a wide range of industries, compared to "
         "over 3,200 customers and 1,700 customers as of January 31, 2017 and 2016, respectively.")
    rows = extract("MDB", s, "2018-01-31")
    assert _pick(rows, "customers_total", "current") == [(5700.0, "floor")]
    s2 = "As of October 31, 2026, we had 15,129 total customers, increasing from 13,215 customers as of January 31, 2026."
    rows2 = extract("SNOW", s2, "2026-10-31")
    assert _pick(rows2, "customers_total", "current") == [(15129.0, "exact")]
    assert _pick(rows2, "customers_total", "prior") == []  # Jan 31 is not the year-ago date


def test_each_of_assigns_one_value_to_both_dates():
    s = "As of each of March 31, 2022 and 2021, our dollar-based net retention rate was above 130%."
    rows = extract("DDOG", s, "2022-03-31")
    assert _pick(rows, "nrr", "current") == [(130.0, "floor")]
    assert _pick(rows, "nrr", "prior") == [(130.0, "floor")]


def test_nrr_hypothetical_and_large_tier_not_counted_as_total():
    s = ("For instance, if each customer renewed for the same amount, the Net Expansion Rate would be 100%. "
         "Our Net Expansion Rate was approximately 111% as of October 31, 2026.")
    rows = extract("ESTC", s, "2026-10-31")
    assert _pick(rows, "nrr", "current") == [(111.0, "approx")]
    s2 = ("As of March 31, 2022 and December 31, 2021, we had 791 customers and 734 customers with $100,000 "
          "or greater in ARR, respectively.")
    rows2 = extract("CFLT", s2, "2022-03-31")
    assert _pick(rows2, "customers_total", "current") == []
    assert _pick(rows2, "customers_large", "current") == [(791.0, "exact")]


def test_choose_prefers_tightest_floor_and_precise_count():
    floors = [dict(value=120.0, bound="floor"), dict(value=130.0, bound="floor")]
    assert choose(floors, "nrr")[0]["value"] == 130.0
    counts = [dict(value=14200.0, bound="approx"), dict(value=14200.0, bound="approx"),
              dict(value=14170.0, bound="approx")]
    assert choose(counts, "customers_total")[0]["value"] == 14170.0


def test_html_to_text_and_sentences_join_table_cells_and_page_breaks():
    t = html_to_text("<table><tr><td>Total customers</td><td>3,554</td><td>3,117</td></tr></table>"
                     "<p>The</p><p>26</p><p>Table of Contents</p><p>number of customers was over 830.</p>")
    assert "Total customers | 3,554 | 3,117" in t
    assert any("The number of customers was over 830." in s for s in sentences(t))
