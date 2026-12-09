"""A bank's name in a description is not always the bank that was paid: an arena, a street, a town and a person
paid through an app carry one too (ti/transaction_intelligence/financial_services.py, competition_layers.py).

Merchant descriptions as card files print them, cut to the field; synthetic institutions and branches. Both
matchers are held to the same list: `classify_strings` (financial services, competition) and the layers' Matcher.

    python -m pytest tests/test_ti_bank_name_places.py -q
"""
import pandas as pd
import pytest

from ti import dictionaries
from ti.core.market import BANK, CREDIT_UNION, Book, Branch, BranchIndex, Institution
from ti.transaction_intelligence import competition, competition_layers as CL, financial_services as F

NOT_THE_BANK = [
    # the arena: its caterer, its ticket seller, or its own name cut to the field
    "ARMK FROST BANK 1 FROST BANK CENTERSAN ANTONIO TXUS", "AMK FROST BANK 1 SBC PARKWAY SAN ANTONIO TXUS",
    "SPURS SPORTS & 1 FROST BANK CENTERSAN ANTONIO TXUS", "TM *FROST BANK 7060 HOLLYWOOD BLVDHOLLYWOOD CAUS",
    "FROST BANK CENT ONE AT&T CENTER PARSAN ANTONIO TXUS", "AMERICAN BANK CE CORPUS CHRISTI TXUS",
    "AMERICAN BANK C 1901 N SHORELINE BLCORPUS CHRIST TXUS", "AMERICAN BANK C N SHORELINE BLVD CORPUS CHRIST TXUS",
    "LEVY2@M&T STADI 1101 RUSSELL ST BALTIMORE MDUS", "AMK CBP CONCESS 1 CITIZENS BANK WAYPHILADELPHIA PAUS",
    "TRUIST PARK CON 755 BATTERY AVE SE ATLANTA GAUS", "CITI FIELD CONC 125TH & ROOSEVELT AFLUSHING NYUS", "ARMK FROST BANK CONC",
    # the street or the town
    "FRWY / BAJA INS HUNTINGTON BE CAUS", "EXXON JERRY'S R 30575 HUNTINGTON RDAPPLE GROVE WVUS",
    "RENT A CENTER 7 110 W HUNTINGTON ST JONESBORO ARUS", "CVS/PHARMACY #0 15607 CHASE HILL BLSAN ANTONIO TXUS",
    "PINOY FOOD TRIP 6913 WIND CHIME DR CORP CHRISTI TXUS", "IKEA LIVE OAK LIVE OAK TXUS", "LIVE OAK RESTAU 305 SOUTH HARBORTH THREE RIVERS TXUS",
    "QT 4025 7501 N LOOP 1604 E LIVE OAK TXUS", "DILLARDS 762 OA 197 WEST BANK EXPREGRETNA LAUS",
    "WAL-MART #3401 6149 OLD NATIONAL HCOLLEGE PARK GAUS",
    # a person or a shop
    "CASH APP*CHASE 1955 BROADWAY OAKLAND CAUS", "CASH APP*ALLY S 1955 BROADWAY OAKLAND CAUS", "VENMO *CHASE MILLER",
    "ALLY OUTDOORS MIDLAND TXUS", "CHASE TOWING 204 W FM RD 351 BEEVILLE TXUS", "CHASE SUITE HOT 6791 MONTANA AVE EL PASO TXUS",
    "SQ *HOOK M UP T 1631 STATE HWY 35 ROCKPORT TXUS"]

THE_BANK = [
    ("CITIBANK, N.A. 701 E 60TH ST NO SIOUX FALLS SDUS", "Citi"), ("PNM*SANTANDER 1601 ELM STREET SUI8882224227 TXUS", "Santander"),
    ("CHIME 77 MAIDEN LN-SIXTH SAN FRANCISCO CAUS", "Chime"), ("CHIME MYPAY REP 77 MAIDEN LN-SIXTH SAN FRANCISCO CAUS", "Chime"),
    ("DAVE INC 1265 SOUTH COCHRAN LOS ANGELES CAUS", "Dave"), ("CAPITAL ONE CAR 15000 CAPITAL ONE DRICHMOND VAUS", "Capital One"),
    ("ACI*ALLY BANK # 6060 COVENTRY DR ELKHORN NEUS", "Ally"), ("WELLS FARGO AUT 90 SOUTH 7TH STREETMINNEAPOLIS MNUS", "Wells Fargo"),
    ("WELLS FARGO C/A 6000 S PADRE ISLANDCORPUS CHRIST TXUS", "Wells Fargo"), ("PNC BANK CASH A 5015 AYERS ST CORPUS CHRIST TXUS", "PNC"),
    ("NFCU BRANCHES 820 FOLLIN LANE VIENNA VAUS", "Navy Federal"),
    ("ACI* CITIZENS B 1 CITIZENS BANK WAYJOHNSTON RIUS", "Citizens")]          # on its own street, its name cut in front of it


def _inst(key, name, kind, state, branches=()):
    i = Institution(key=key, name=name, fi_type=kind, city="", state=state, zip_code="", assets_thousands=1, website=None)
    i.branches = [Branch(inst_key=key, inst_name=name, fi_type=kind, name=n, city=c, state=s, zip_code="", lat=30.0, lon=-97.0,
                         coord_source="exact") for n, c, s in branches or [("MAIN BRANCH", "Elsewhere", state)]]
    return i


@pytest.fixture(scope="module")
def layers():
    insts = [_inst("f1", "Frost Bank", BANK, "TX"), _inst("f2", "American Bank, National Association", BANK, "TX"),
             _inst("f3", "West Bank", BANK, "IA"), _inst("f4", "River Bank", BANK, "WI"), _inst("f6", "Capital Bank", BANK, "MD"),
             _inst("f5", "JPMorgan Chase Bank, National Association", BANK, "OH",
                   [("SHARYLAND BRANCH", "Mission", "TX"), ("BOCA CHICA BRANCH", "Brownsville", "TX"), ("SOUTH BROADWAY BRANCH", "Lompoc", "CA")]),
             _inst("c1", "UNIVERSITY", CREDIT_UNION, "TX"), _inst("c2", "TTCU", CREDIT_UNION, "OK"), _inst("c3", "ISLAND", CREDIT_UNION, "NY")]
    branches = [b for i in insts for b in i.branches]
    book = Book(institutions={i.key: i for i in insts}, branches=branches, index=BranchIndex(branches), unplaced=[])
    spec = CL.load_dictionary(dictionaries.folder())
    return CL.build_matcher(book, {"profile": {"state": "TX"}, "branches": [{"lat": 30.0, "lon": -97.0}]}, {}, spec, CL.settings({}))[1]


@pytest.fixture(scope="module")
def named():
    folder = dictionaries.folder()
    comp, fin = competition.load_config(folder, {}), F.load_patterns(folder, {})
    texts = pd.Index([*NOT_THE_BANK, *(t for t, _ in THE_BANK)])
    return competition._classify(texts, comp), F.classify_strings(texts, fin)


@pytest.mark.parametrize("text", NOT_THE_BANK)
def test_a_place_a_street_or_a_person_is_not_a_bank(layers, named, text):
    assert layers.match(text) is None
    comp, fin = named
    assert comp.loc[text, "kind"] != "competitor"
    assert fin.loc[text, "category"] != "Online Banks / Savings"


@pytest.mark.parametrize("text, bank", THE_BANK)
def test_the_bank_itself_still_matches(layers, named, text, bank):
    assert layers.match(text)[0] == bank
    assert named[0].loc[text, "category"] == bank


@pytest.mark.parametrize("text, bank", [
    ("FROST BANK-THE 3835 S ALAMEDA ST CORPUS CHRIST TXUS", "Frost Bank"), ("OPENSKY - CAPITAL BANK", "Capital Bank"),
    ("UNIVERSITY CU 100 CUMMINGS CENTERBEVERLY MAUS", "UNIVERSITY"), ("OBP* TTCU FEDR 9815 E 81ST STREET TULSA OKUS", "TTCU"),
    ("UNIVERSITY FCU 100 CITY CENTER AUSTIN TXUS", "UNIVERSITY")])              # CENTER in the address, not the name
def test_a_registry_bank_still_matches(layers, text, bank):
    assert layers.match(text)[0] == bank


@pytest.mark.parametrize("text", ["CASH APP*TEN CU 1201 EAST KENEDY AVKINGSVILLE TXUS", "AFFIRM PAY MTB SAN FRANCISCO CAUS",
                                  "FUEL AMERICA MINES RIVER BANK LAREDO TXUS", "NORTH ISLAND CREDIT UN"])
def test_another_business_in_front_of_the_name_is_who_was_paid(layers, text):
    assert layers.match(text) is None


@pytest.mark.parametrize("text, found", [
    ("CHASE SHARYLAND 207 S SHARY RD MISSION TXUS", True), ("CHASE BOCA CHIC 2300 BOCA CHICA BROWNSVILLE TXUS", True),
    ("CHASE LOMPOC", True), ("CHASE S BRDWY", True),                            # no state printed: any of its branches
    ("CHASE WESLEY 5906 WESLEY GREENVILLE TXUS", True),                         # named after its street
    ("CHASE LOMPOC 10 H ST AUSTIN TXUS", False),                                # no such branch in Texas
    ("CHASE INC PISMO", False), ("CHASE BLISS AUDIO", False), ("CHASE IRONS FOR 3366 NORTH PULASKI CHICAGO ILUS", False)])
def test_words_after_a_one_word_name_must_be_one_of_its_branches(layers, text, found):
    assert (layers.match(text) is not None) is found


def test_the_app_keeps_the_payment_the_bank_loses(named):
    comp, fin = named
    assert comp.loc["CASH APP*CHASE 1955 BROADWAY OAKLAND CAUS", "category"] == "Cash App"
    assert fin.loc["VENMO *CHASE MILLER", "provider"] == "VENMO"


def test_a_reference_number_is_not_a_house_number():
    assert not F.in_address("POS 1234 CHASE AUTOPAY TX".split(), 2, 3)
    assert F.in_address("QT 4025 7501 HUNTINGTON RD".split(), 3, 4)


@pytest.mark.parametrize("text, bank", [("POS 1234 FROST BANK", "Frost Bank"), ("CHECKCARD 0412 FROST BANK", "Frost Bank"),
                                        ("DEBIT 1234 CAPITAL BANK PMT", "Capital Bank")])
def test_a_reference_number_before_the_name_still_matches(layers, text, bank):
    """2026-12-09: the layers refused these while financial services took them; a number after a word that only says how
    the money moved is a reference (`house_number`), so both matchers read it the same."""
    assert layers.match(text)[0] == bank


@pytest.mark.parametrize("before, opens", [(["POS", "1234"], True), (["ACH", "WD", "5678"], True), (["30575"], False),
                                           (["EXXON", "1234"], False), (["1234", "POS"], False)])
def test_only_a_money_word_makes_a_number_a_reference(before, opens):
    assert F.opens_description(before) is opens
