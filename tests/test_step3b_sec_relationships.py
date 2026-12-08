"""Step 3b Part 2: SEC sentence classifier, text extraction and customer-group logic on literal toy inputs."""
import pandas as pd

from src.features.sec_relationships import (MAX_LEN, cap, classify_sentence, filing_label, groups, html_to_blocks,
                                            quarter_ends, split_sentences, term_sentences)


def test_rule_order_competitor_first():
    assert classify_sentence("We use Databricks and compete with Snowflake.") == "competitor"
    assert classify_sentence("Snowflake vs. Databricks") == "competitor"
    assert classify_sentence("an alternative to Snowflake") == "competitor"


def test_customer_rules():
    assert classify_sentence("We use Snowflake as our data warehouse.") == "customer"
    assert classify_sentence("Our data platform is built on Databricks.") == "customer"
    assert classify_sentence("We rely on third-party providers such as Datadog.") == "customer"
    assert classify_sentence("We migrated to MongoDB and partner with others.") == "customer"


def test_partner_and_other():
    assert classify_sentence("We announced a partnership with Databricks.") == "partner"
    assert classify_sentence("Our product integrates with Snowflake.") == "partner"
    assert classify_sentence("Our app is available on the Snowflake Marketplace.") == "partner"
    assert classify_sentence("Snowflake, Inc.") == "other"
    # stems are word-initial: "arrival" is not "rival", "reinvest" is not "invest"
    assert classify_sentence("The arrival of Snowflake weather.") == "other"


def test_filing_label():
    assert filing_label(["other", "partner", "customer"]) == "customer"
    assert filing_label(["partner", "competitor"]) == "partner"
    assert filing_label(["competitor", "other"]) == "competitor_or_other"
    assert filing_label([]) == "competitor_or_other"


def test_extraction_rejoins_wrapped_lines_and_is_case_sensitive():
    h = ("<div>Ecosystem partners let customers adopt our tools through data</div>"
         "<div>platforms, such as Snowflake. Next sentence.</div><table><tr><td>Revenue</td><td>snowflake</td></tr>")
    assert term_sentences(h, ["Snowflake"]) == [
        "Ecosystem partners let customers adopt our tools through data platforms, such as Snowflake."]
    assert html_to_blocks("<p>Competition</p><p>We compete.</p>") == ["Competition", "We compete."]


def test_abbreviations_do_not_split():
    assert split_sentences("Databricks vs. Snowflake Inc. is a rivalry. Next one.") == [
        "Databricks vs. Snowflake Inc. is a rivalry.", "Next one."]


def test_cap_window_contains_term():
    s = "x" * 1000 + " Databricks " + "y" * 1000
    c = cap(s, "Databricks")
    assert len(c) == MAX_LEN and "Databricks" in c


def test_quarter_ends():
    q = quarter_ends("2015-01-10", "2015-10-31")
    assert [str(x.date()) for x in q] == ["2015-01-31", "2015-04-30", "2015-07-31", "2015-10-31"]


def test_groups():
    q = quarter_ends("2020-01-01", "2022-01-31")  # 9 quarters, index 0..8
    qe = lambda i: q[i]
    f = pd.DataFrame({"cik": ["A", "A", "B", "C", "C"],
                      "quarter_end": [qe(0), qe(8), qe(2), qe(1), qe(5)]})
    g = groups(f, q).set_index(pd.RangeIndex(len(q)))
    # A: filed q0 and q8 -> active 0..3, returned at 8. B: active 2..5. C: filed q1, q5 -> active 1..8.
    assert g.loc[0, ["active", "new"]].tolist() == [1, 1]
    assert g.loc[3, ["active", "new"]].tolist() == [3, 3]
    # t=5: active B, C; t-4=1 active A, C -> retained C, lapsed A
    assert g.loc[5, ["active", "new", "retained", "lapsed", "returned"]].tolist() == [2, 1, 1, 1, 0]
    assert g.loc[5, "retention_rate"] == 0.5
    # t=8: active A (returned), C; t-4=4 active B, C -> retained C, lapsed B
    assert g.loc[8, ["active", "new", "retained", "lapsed", "returned"]].tolist() == [2, 0, 1, 1, 1]
    assert (g.active == g.new + g.retained + g.returned).all()
