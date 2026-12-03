"""Transaction files whose name does not say what they are, and the layouts whose rows were lost (2026-12-02).

A file is judged by its own first line or rows, dated by its name, its zip's name or the day the export was made,
and read once. The loader takes an unknown header by position, reads "1,390.83", and finds the merchant's column.
"""
import zipfile
from types import SimpleNamespace

import pandas as pd
import pytest

from ti import completeness, txn_stage
from ti.transaction_intelligence import loader

BANNER = "9999|9/4/2026 7:54:04 AM|August 2026|507|Monthly Transaction File|6.0.8.0\n"
ROW = "08/{d:02d}/2026\tACCT{a}\tSIG\t12.50\t5411\tSTORE {a}\t\tT1\tM1\t001\tY\t0429\n"
BODY = "".join(ROW.format(d=1 + i % 28, a=i) for i in range(40))
ANCHOR = pd.Timestamp("2026-08-31")


@pytest.fixture
def root(tmp_path, monkeypatch):
    for d in ("Inputs/Txn Files/9999", "Outputs", "Build Artifacts"):
        (tmp_path / d).mkdir(parents=True)
    monkeypatch.setenv("RPE_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("TI_CACHE_DIR", str(tmp_path / "cache"))
    return tmp_path


def _put(root, outer, inner, body, when=(2026, 9, 4, 8, 0, 0)):
    with zipfile.ZipFile(root / "Inputs/Txn Files/9999" / outer, "w") as zf:
        zf.writestr(zipfile.ZipInfo(inner, date_time=when), body)


def _load(months=12):
    said = []
    frame, rpt = txn_stage.load("9999", months, ANCHOR, said.append)
    return frame, rpt, said


@pytest.mark.parametrize("outer,inner", [
    ("9999_507_combined transaction_9-1-26.txt.zip", "9999_507_combined.txt"),        # the date is on the zip only
    ("9999_3548_[2026.09.03][12.39.28]_velmtf.txt.zip", "9999_3548_[2026.09.03][12.39.28]_velmtf.txt"),
    ("9999_[2026.09.03][12.00.00]_transaction.zip", "9999_[2026.09.03][12.00.00]_transaction"),    # no extension
    ("9999_combined.txt.zip", "9999_combined.txt"),                                   # dated by its first line
])
def test_a_transaction_file_is_read_whatever_it_is_called(root, outer, inner):
    _put(root, outer, inner, BANNER + BODY)
    frame, rpt, said = _load()
    assert len(frame) == 40 and len(rpt.files) == 1
    again, rpt, said = _load()
    assert not said and rpt.cached == 1 and len(again) == 40, "a second build copies nothing"


def test_no_banner_is_judged_by_its_rows(root):
    (root / "Inputs/Txn Files/9999/9999_combined 0826.csv").write_text(BODY, encoding="utf-8")
    assert len(_load()[0]) == 40


def test_a_month_sent_twice_is_read_once(root):
    _put(root, "9999_combined.csv.zip", "9999_combined.csv", BANNER + BODY)
    (root / "Inputs/Txn Files/9999/9999_combined - 0826.csv").write_bytes((BANNER + BODY).encode())
    frame, _, said = _load()
    assert len(frame) == 40 and any("one copy is read" in s for s in said)


def test_other_files_are_left_out_and_named(root):
    _put(root, "9999_[2026.09.01][1.1.1]_dda master.csv.zip", "9999_[2026.09.01][1.1.1]_file.csv",
         BANNER.replace("Monthly Transaction File", "DDA Master File") + BODY)
    _put(root, "9999_notes.txt.zip", "9999_notes.txt", "call the client\n")
    frame, _, said = _load()
    assert frame.empty
    assert any("DDA Master File" in s and "no transaction rows" in s for s in said)


def test_a_file_outside_the_window_is_not_opened(root, monkeypatch):
    _put(root, "9999_[2024.09.03][1.1.1]_velmtf.txt.zip", "9999_[2024.09.03][1.1.1]_velmtf.txt", BANNER + BODY)
    monkeypatch.setattr(txn_stage, "identify", lambda *a: pytest.fail("opened"))
    assert _load()[0].empty


def _read(tmp_path, text, name="9999_[2026.09.03]_transactions.txt"):
    p = tmp_path / name
    p.write_text(text, encoding="latin-1")
    rpt = loader.LoadReport()
    return loader.read_file(p, tmp_path / "c", rpt), rpt


@pytest.mark.parametrize("header", [
    "Date of Transaction\tPrimary Account #\tTransaction Type\tTransaction Amount\tMCC Code\tTerminal Location 1",
    "Transaction Date (DDHI)\tAccount # (DDHI)\tTransaction Type\tTransaction Amount (DDHI)\tMCC Code\tTerminal Location 1",
    "Date of Transaction\tACCT NBR\tTransaction Type\tTXN AMT\tMCC Code\tSTMT MSG",
    "JHA Posting Date\tData Item1\tNETWORK+D/C\tRemove Pre-Auth\tMerchant Category\tMerchant Name",
    "Transaction Date\tDDA Account\tSource Transaction Type\tTransaction Amount\tMCC Code\tTerminal Location",
])
def test_an_unknown_header_is_taken_by_position(tmp_path, header):
    frame, _ = _read(tmp_path, BANNER + header + "\tLoc 2\tTerminal ID Number\tMerchant ID Number\tInst\tPresent\tCode\n" + BODY)
    assert len(frame) == 40 and frame["transaction_date"].notna().all()
    assert frame["primary_account_num"].iloc[3] == "ACCT3" and frame["amount"].sum() == 500
    assert frame["merchant_name"].iloc[3] == "STORE 3" and set(frame["transaction_type"]) == {"SIG"}


def test_an_amount_with_a_thousands_comma_is_not_zero(tmp_path):
    frame, _ = _read(tmp_path, BANNER + BODY.replace("12.50", "1,390.83", 1).replace("12.50", "$-5.00", 1))
    assert frame["amount"].iloc[0] == 1390.83 and frame["amount"].iloc[1] == -5 and frame["amount"].notna().all()


def _cols(*make):
    return "".join("08/03/2026\tA{0}\tSIG\t5.00\t5411\t{1}\t{2}\tT1\t{3}\n".format(i, *[m(i) for m in make]) for i in range(40))


def test_the_merchant_is_read_from_the_column_it_is_in(tmp_path):
    ref, shop, city = (lambda i: f"5430{i // 2}"), (lambda i: f"CORNER SHOP {i}"), (lambda i: "TAMPA FL")
    one, rpt = _read(tmp_path, BANNER + _cols(ref, shop, ref), "9999_[2026.09.03]_transactions_a.txt")
    assert one["merchant_name"].iloc[7] == "CORNER SHOP 7" and any("column 7" in w for w in rpt.warnings)
    two, _ = _read(tmp_path, BANNER + _cols(city, ref, shop), "9999_[2026.09.03]_transactions_b.txt")
    assert two["merchant_name"].iloc[7] == "CORNER SHOP 7"
    # the contract's own layout, an address beside it and one network code on every row: nothing moves
    three, rpt = _read(tmp_path, BANNER + _cols(shop, city, lambda i: "NETC"), "9999_[2026.09.03]_transactions_c.txt")
    assert three["merchant_name"].iloc[7] == "CORNER SHOP 7" and not rpt.warnings


def test_every_gap_is_named():
    odd = SimpleNamespace(year=2026, month=9)
    rows = pd.DataFrame({"amount": [1]})
    dep = pd.DataFrame({"date": pd.to_datetime(["2026-08-03"])})
    said = completeness.gaps("2026.11", 3, odd, {"txn_window_missing": ["Sep 2026"]}, rows, dep)
    assert len(said) == 3 and "Sep 2026" in said[0] and "1 of 3" in said[1] and "Aug 2026" in said[2]
    full = pd.DataFrame({"date": pd.to_datetime(["2026-10-30"])})
    assert completeness.gaps("2026.11", 3, SimpleNamespace(year=2026, month=10), {"txn_window_missing": []}, rows, full) == []
    assert len(completeness.gaps("2026.11", 3, SimpleNamespace(year=2026, month=10), None, None, None)) == 2


def test_the_deck_says_what_it_was_built_without():
    odd = SimpleNamespace(year=2026, month=10)
    rows, full = pd.DataFrame({"a": [1]}), pd.DataFrame({"date": [pd.Timestamp("2026-10-01")]})
    assert completeness.deck_note("2026.11", 12, odd, {"txn_window_missing": []}, rows, full) == ""
    note = completeness.deck_note("2026.11", 12, odd, {"txn_window_missing": ["Nov 2025", "Dec 2025", "Apr 2026"]}, rows, full)
    assert note == ("Card transactions cover 9 of the 12 months from Nov 2025 to Oct 2026; "
                    "not available: Nov 2025 to Dec 2025, Apr 2026.")
    note = completeness.deck_note("2026.11", 12, SimpleNamespace(year=2026, month=9), None, None, None)
    assert note == ("No card transactions were available for Nov 2025 to Oct 2026. Account data runs through Sep 2026. "
                    "The deposits file was not available.")


def test_the_gap_line_is_on_the_agenda_only_when_something_is_missing():
    from pptx import Presentation
    import build_ti_gen as G
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    assert G.state_gaps(slide, "") is None and G.state_gaps(slide, None) is None
    assert len(slide.shapes) == 0
    G.state_gaps(slide, "Deposits run through Sep 2026.")
    assert [(s.name, s.text_frame.text) for s in slide.shapes] == [(G.GAPS_NAME, "Deposits run through Sep 2026.")]


def test_sheila_counts_the_months_the_build_reads(root):
    """Her check before a build counted by name alone, so a month the build now reads showed as missing (2026-12-03)."""
    _put(root, "9999_velmtf.txt.zip", "9999_velmtf.txt", BANNER + BODY)
    _put(root, "9999_master.txt.zip", "9999_master.txt", BANNER.replace("Monthly Transaction File", "Account Master File") + BODY)
    (root / "Inputs/Txn Files/9999/9999_broken.zip").write_bytes(b"not a zip")
    assert txn_stage.months_on_hand("9999", 12, ANCHOR) == {2026 * 12 + 7}          # made in September: August's data
