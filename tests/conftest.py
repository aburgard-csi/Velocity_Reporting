"""Shared pytest fixtures and import paths for the RPE test suite."""
import os, subprocess, sys, json
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(REPO, "build")
ARS = os.path.join(BUILD, "ars_pipeline")
ICS = os.path.join(BUILD, "ics_pipeline")
MRPC = os.path.join(BUILD, "mrpc_pipeline")
SCRIPTS = os.path.join(REPO, "scripts")
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
ODD_CSV = os.path.join(FIXTURES, "synthetic_odd.csv")

for p in (BUILD, ARS, ICS, MRPC, SCRIPTS):
    if p not in sys.path:
        sys.path.insert(0, p)

# A test that runs a build to the end must not start a real peer reference update in the background
# (build_peer_reference.spawn_update); the tests of that function set it back themselves.
os.environ["RPE_PEER_REFERENCE_UPDATE"] = "0"

# The real client roster lives at <RPE_DATA_ROOT>/Config/clients.md and never in git (Aaron, 2026-12-09).
# Every test reads the synthetic copy instead: the same tables and ids, "Client <id>" for each name.
# A test that needs another roster passes its own path or sets RPE_ROSTER itself.
os.environ["RPE_ROSTER"] = os.path.join(FIXTURES, "clients_roster.md")
# The names the code itself needs (rpe_env.client_names) come from a synthetic file the same way.
os.environ["RPE_CLIENT_NAMES"] = os.path.join(FIXTURES, "client_names.json")

# The TI build keeps the ODD extract and transaction months it reads in the PC's TI cache
# (build/local_cache.py). A test build must keep them in a folder of its own, never in that
# cache: the suite left a synthetic client 9999's extract there on every run (2026-12-04).
# Tests that need a particular folder still set TI_CACHE_DIR themselves.
import atexit, shutil, tempfile                                    # noqa: E401,E402
_TI_CACHE = tempfile.mkdtemp(prefix="rpe-test-ti-cache-")
os.environ["TI_CACHE_DIR"] = _TI_CACHE
atexit.register(shutil.rmtree, _TI_CACHE, True)


def pytest_configure(config):
    """An EMPTY RPE_DATA_ROOT gets the three folders the pipeline expects, as CI's runner does.

    rpe_env refuses a root without Inputs/, so a machine that points RPE_DATA_ROOT at a fresh
    empty folder fails about sixty tests for want of folders rather than for want of data. This
    creates only those folders, and only when the root is empty. A root with anything in it,
    such as the real share, is never touched.
    """
    raw = os.environ.get("RPE_DATA_ROOT")
    if not raw or not os.path.isdir(raw):
        return
    if os.listdir(raw):
        return
    for d in ("Inputs", "Outputs", "Build Artifacts"):
        os.makedirs(os.path.join(raw, d), exist_ok=True)


@pytest.fixture(scope="session")
def odd_csv():
    """Path to the synthetic ODD extract, generated on first use.

    The file is NOT committed: `.gitignore` excludes `*.csv` under "client data
    — nothing client-identifiable belongs in this repo", and that blanket rule
    is worth more than the convenience of shipping a 1.5 MB fixture. Punching an
    exception in it would be the first step to punching a second.

    It is regenerated instead. `make_odd.py` is seeded, so every machine and
    every run produces a byte-identical file.

    Regenerated when the GENERATOR is newer than the file, not only when the
    file is missing. Pulling a change to `make_odd.py` otherwise leaves a stale
    CSV in place, and the failures that follow point at the tests rather than at
    the fixture: when MTD changed from fee dollars to NSF/OD item counts, a
    cached CSV failed three correct tests with "non-integer MTD values".

    Written to a file of this process's own and renamed into place, never written where another
    process reads it, and never put over a fresh copy. CI runs the suite with `-n auto`: each
    xdist worker is its own session, so on a fresh checkout every worker generated the CSV INTO
    THE SAME PATH at once, and a worker could read it half written; replacing a copy already in
    place instead made a reader on Windows fail to open it ("Permission denied") while the
    replace ran. A different test failed on each run, among them test_combined_insights'
    "responder side reproduces before_after" (2026-12-10). The generator is seeded, so the first
    worker's copy is everyone's: the others drop theirs.
    """
    gen = os.path.join(FIXTURES, "make_odd.py")

    def stale():
        return (not os.path.exists(ODD_CSV)
                or os.path.getmtime(gen) > os.path.getmtime(ODD_CSV))

    if stale():
        os.makedirs(FIXTURES, exist_ok=True)
        part = f"{ODD_CSV}.{os.getpid()}.part"
        try:
            r = subprocess.run([sys.executable, gen, part],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            assert r.returncode == 0, f"could not generate the ODD fixture:\n{r.stderr[-2000:]}"
            _put_in_place(part, ODD_CSV, stale)
        finally:
            if os.path.exists(part):
                os.remove(part)
    return ODD_CSV


def _put_in_place(part, dest, stale):
    """Rename `part` to `dest` unless another worker got there first. A copy left from before a
    change to the generator is removed first; if a reader holds it open, it is left to the next run."""
    if os.path.exists(dest) and stale():
        try:
            os.remove(dest)
        except (FileNotFoundError, PermissionError):
            pass
    try:
        os.rename(part, dest)          # on Windows refuses an existing dest; on POSIX atomic either way
    except FileExistsError:
        pass                           # another worker's identical copy is in place


@pytest.fixture(scope="session")
def odd_rows_raw(odd_csv):
    """(header list, list of row lists) straight off the fixture."""
    import csv
    with open(odd_csv, encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    hdr = [c.strip() for c in rows[4]]
    return hdr, rows[5:]


@pytest.fixture(scope="session")
def metrics(odd_csv, tmp_path_factory):
    """metrics.json produced by running the real metrics_gen on the fixture.

    metrics_gen reads sys.argv at module scope, so it cannot be imported — it is
    run as a subprocess, which is also how the pipeline invokes it.
    """
    out = tmp_path_factory.mktemp("metrics") / "metrics.json"
    r = subprocess.run([sys.executable, os.path.join(ARS, "metrics_gen.py"),
                        odd_csv, str(out)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ARS)
    assert r.returncode == 0, f"metrics_gen failed:\n{r.stderr[-3000:]}"
    return json.loads(out.read_text())


@pytest.fixture(autouse=True)
def _ti_pandas2_strings(request):
    """The Transaction Intelligence cut's tests run under pandas 2's string semantics, as the
    ported v5 code and its entry points do (build/ars_pipeline/ti/compat.py). No other test
    is touched."""
    if request.module.__name__.startswith("test_ti_"):
        from ti.compat import legacy_strings
        with legacy_strings():
            yield
    else:
        yield
