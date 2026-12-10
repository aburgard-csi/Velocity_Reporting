"""Which ODD rows a client's Transaction Intelligence decks count, when its config says (ti/book.py).

Client 1100's extract (2026.11) carried legacy conversion records and accounts its core marks Active with
no balance and no card use: the Attrition & Retention deck compared 186,639 "open" accounts against the
client's own ~145,000. The rule is opt-in per client; without it the frame is returned untouched.
"""
import pandas as pd

from ti import book

RULE = {"BookProductCodes": ["CK01", "CK02"], "BookStatusCodes": ["ACT"], "BookActiveMonths": 12}


def _frame():
    rows = [
        # id, prod, status, closed, curr, avg, swipes in Oct26, swipes in Oct25 (13 months back)
        ("a", "CK01", "ACT", "", 120.0, 90.0, 0, 0),         # funded: counted
        ("b", "CK02", "ACT", "", 0.0, 0.0, 4, 0),            # $0 but swiping: counted
        ("c", "CK01", "ACT", "", 0.0, 0.0, 0, 0),            # idle: left out
        ("d", "CK01", "ACT", "", 0.0, 0.0, 0, 9),            # card use only 13 months back: idle
        ("e", "SD", "Open", "", 0.0, 0.0, 0, 0),             # legacy product: left out
        ("f", "CK01", "IACT", "", 50.0, 50.0, 0, 0),         # another status: left out
        ("g", "CK01", "CLS", "2026-06-15", 0.0, 0.0, 0, 0),  # closed: kept on product alone
        ("h", "SD", "Closed", "2019-02-01", 0.0, 0.0, 0, 0), # closed legacy product: left out
    ]
    f = pd.DataFrame(rows, columns=["Acct ID", "Prod Code", "Stat Code", "Date Closed", "Curr Bal", "Avg Bal",
                                    "Oct26 Swipes", "Oct25 Swipes"])
    f["Date Closed"] = f["Date Closed"].replace("", None)
    return f


def test_no_rule_returns_the_frame_untouched():
    f = _frame()
    out, summary = book.apply(f, {"EligibleStatusCodes": ["ACT"]}, (2026, 10), warn=lambda _m: None)
    assert out is f and summary is None
    assert book.note(None) is None and book.rule_words(None) is None


def test_the_rule_keeps_funded_or_used_open_accounts_and_closed_ones_on_product():
    said = []
    out, s = book.apply(_frame(), RULE, (2026, 10), warn=said.append)
    assert list(out["Acct ID"]) == ["a", "b", "g"]
    assert s["rows"] == 8 and s["kept"] == 3 and s["left_out"] == 5 and s["open_kept"] == 2
    assert s["other_product"] == 2 and s["other_status"] == 1 and s["idle"] == 2
    assert said and "3 of 8 ODD rows counted" in said[0], "what was left out is stated, never silent"


def test_a_closed_account_is_never_tested_on_status_or_balance():
    """A closed row reads Closed and $0 whatever it was while open: testing it would remove every closure."""
    out, _ = book.apply(_frame(), {"BookStatusCodes": ["ACT"], "BookActiveMonths": 12}, (2026, 10),
                        warn=lambda _m: None)
    assert {"g", "h"} <= set(out["Acct ID"])


def test_card_use_is_read_over_the_months_ending_at_the_anchor():
    f = _frame()
    f["Nov26 Swipes"] = [0, 0, 7, 0, 0, 0, 0, 0]      # a month past the anchor is not read
    out, _ = book.apply(f, {"BookActiveMonths": 12}, (2026, 10), warn=lambda _m: None)
    assert "c" not in set(out["Acct ID"]) and "d" not in set(out["Acct ID"])


def test_the_note_names_the_rule_and_the_count_left_out():
    _out, s = book.apply(_frame(), RULE, (2026, 10), warn=lambda _m: None)
    text = book.note(s)
    assert "status ACT" in text and "products CK01, CK02" in text and "12 months" in text
    assert "5 of 8 ODD rows left out" in text
