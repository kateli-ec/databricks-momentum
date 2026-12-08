"""Step 3b Part 3: employer normalisation and customer-group logic on toy inputs."""
import pandas as pd

from src.features.customer_groups import add_shares, employer, groups, normalise, quarter_grid


def test_normalise():
    assert normalise("  Acme, Inc.  ") == "acme inc"
    assert normalise("Foo-Bar\tLabs!") == "foobar labs"
    assert normalise("Aha! (https://www.aha.io)") == "aha httpswwwahaio"


def test_employer_pipe_and_first_line():
    assert employer("Grist Labs | Systems Engineer | Remote") == ("grist labs", True)
    assert employer("Clerk &amp; Co. | SWE<p>body") == ("clerk co", True)
    # no pipe: first line (before <p> or newline), max 60 chars
    assert employer("Acme Corp is hiring<p>We use Spark") == ("acme corp is hiring", False)
    assert employer("Beta Ltd - Remote\nmore text") == ("beta ltd remote", False)
    long = "X" * 80 + "<p>rest"
    assert employer(long) == ("x" * 60, False)
    # emails never survive
    assert "@" not in employer("Contact jobs@example.com | SWE")[0]


def _ev(rows):
    qs = quarter_grid("2019-02-01", "2022-01-31")  # 12 fiscal quarters
    ev = pd.DataFrame([{"entity": e, "unit": u, "quarter_end": qs[i], "usd": d} for e, u, i, d in rows])
    return ev, qs


def test_group_logic():
    # unit a: quarters 0 and 5 -> new at 0..3, retained at 5..7 (active at t-4 via q0..q3? q0 window ends at 3)
    # unit b: quarter 0 and 10 -> lapsed at 4..7 (no), returned at 10
    # unit c: quarter 6 only -> new at 6..9
    ev, qs = _ev([("x", "a", 0, 10), ("x", "a", 5, 5), ("x", "b", 0, 1), ("x", "b", 10, 2), ("x", "c", 6, 7)])
    g = groups(ev, qs, usd=True).set_index("quarter_end")
    r = lambda t: g.loc[qs[t]]
    assert (r(0).active, r(0).new) == (2, 2)
    assert (r(3).active, r(3).new) == (2, 2)
    # t=4: a and b were active at t-4=0; neither has an event in q1..q4
    assert (r(4).active, r(4).lapsed, r(4).retention_rate) == (0, 2, 0)
    # t=5: a active (q5); active at t-4=1 (window q0..q1 incl q0) -> retained
    assert (r(5).active, r(5).retained, r(5).new, r(5).lapsed) == (1, 1, 0, 1)
    assert r(5).retention_rate == 0.5
    # t=6: c new, a retained (t-4=2 window q0..q2 has q0)
    assert (r(6).active, r(6).new, r(6).retained) == (2, 1, 1)
    assert (r(6).new_usd, r(6).retained_usd, r(6).active_usd) == (7, 5, 12)
    # t=10: b returns (no event in q3..q6, event in q0), a and c lapsed? a's last q5 -> window at t=10 is q7..q10: no
    assert (r(10).active, r(10).returned, r(10).new, r(10).retained) == (1, 1, 0, 0)
    assert r(10).lapsed == 2  # a (q5) and c (q6) active at t-4=6, not at 10
    # partition holds everywhere
    assert (g.active == g.new + g.retained + g.returned).all()


def test_shares():
    ev, qs = _ev([("x", "a", 0, 0), ("x", "b", 0, 0), ("y", "a", 0, 0), ("z", "q", 0, 0)])
    g = add_shares(groups(ev, qs), ["x", "y"]).set_index(["entity", "quarter_end"])
    assert g.loc[("x", qs[0]), "new_share"] == 2 / 3
    assert g.loc[("y", qs[0]), "active_share"] == 1 / 3
    assert g.loc[("z", qs[0]), "active_share"] == 1 / 3  # outside the set: numerator only
