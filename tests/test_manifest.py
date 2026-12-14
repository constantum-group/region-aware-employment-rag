import hashlib
import json
import logging
import re

import pytest

from ragdemo.ingest.manifest import USAGE, ManifestError, main, run
from ragdemo.ingest.raw import RawFile, meta_path, save_page

GB_ALPHA = "https://www.gov.uk/alpha-guide"
GB_ZETA = "https://www.gov.uk/zeta-guide"
NI_NIMBLE = "https://www.nidirect.gov.uk/articles/nimble-guide"
FETCHED_AT = "2026-11-29T15:00:00Z"

# Made-up pages: (region, slug, url, title, section texts).
PAGES = [
    ("GB", "zeta-guide", GB_ZETA, "Zeta rules", ["six seven\n and  eight"]),
    ("GB", "alpha-guide", GB_ALPHA, "Alpha, the guide", ["one two three", "four five"]),
    ("NI", "nimble-guide", NI_NIMBLE, "Nimble guide", ["nine ten"]),
]
TOPICS = (
    "topic,gb_urls,ni_urls,difference\n"
    f"Pay,{GB_ALPHA};{GB_ZETA},{NI_NIMBLE},same\n"
    f"Rest,{GB_ZETA},{NI_NIMBLE},same\n"
)


def processed_page(region, url, title, texts):
    return {
        "url": url,
        "title": title,
        "region": region,
        "fetched_at": FETCHED_AT,
        "licence": "OGL-UK-3.0",
        "sections": [
            {
                "heading": f"Part {n}",
                "level": 2,
                "url": url,
                "anchor": f"part-{n}",
                "text": text,
            }
            for n, text in enumerate(texts, start=1)
        ],
    }


def write_processed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


@pytest.fixture
def paths(tmp_path):
    """Raw pages, processed files and a topic list in `tmp_path`."""
    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    for region, slug, url, title, texts in PAGES:
        save_page(
            raw_dir / region,
            url=url,
            region=region,
            slug=slug,
            fetched_at=FETCHED_AT,
            attempts=1,
            files=[
                RawFile(f"{slug}.json", url, "application/json", f'["{slug}"]'.encode())
            ],
        )
        write_processed(
            processed_dir / region / f"{slug}.json",
            processed_page(region, url, title, texts),
        )
    topics_path = tmp_path / "topics.csv"
    topics_path.write_text(TOPICS, encoding="utf-8")
    return {
        "raw_dir": raw_dir,
        "processed_dir": processed_dir,
        "topics_path": topics_path,
        "manifest_path": tmp_path / "manifest.csv",
    }


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_manifest_rows(paths):
    """T-manifest-01: ARCHITECTURE.md §2.6: the manifest has the header, one row for
    each page sorted by region (GB, then NI) then by slug, and each column value from
    the `.meta.json` file and the processed file, in UTF-8 with `\\n` line ends."""
    assert run(**paths) == {"GB": 2, "NI": 1}
    raw, processed = paths["raw_dir"], paths["processed_dir"]

    def hashes(region, slug):
        return (
            file_hash(meta_path(raw / region, slug)),
            file_hash(processed / region / f"{slug}.json"),
        )

    alpha = hashes("GB", "alpha-guide")
    zeta = hashes("GB", "zeta-guide")
    nimble = hashes("NI", "nimble-guide")
    expected = (
        "slug,url,region,title,words,fetched_at,raw_sha256,processed_sha256\n"
        f'alpha-guide,{GB_ALPHA},GB,"Alpha, the guide",5,{FETCHED_AT},'
        f"{alpha[0]},{alpha[1]}\n"
        f"zeta-guide,{GB_ZETA},GB,Zeta rules,4,{FETCHED_AT},{zeta[0]},{zeta[1]}\n"
        f"nimble-guide,{NI_NIMBLE},NI,Nimble guide,2,{FETCHED_AT},"
        f"{nimble[0]},{nimble[1]}\n"
    )
    assert paths["manifest_path"].read_bytes() == expected.encode("utf-8")
    assert not list(paths["manifest_path"].parent.glob("*.tmp"))


def test_url_listed_two_times_in_a_topic_counts_one_time(paths, caplog):
    """T-manifest-08: D-new-corpus-03: a URL listed two times in one topic counts one
    time in the words of that topic."""
    paths["topics_path"].write_text(
        "topic,gb_urls,ni_urls,difference\n"
        f"Pay,{GB_ALPHA};{GB_ALPHA};{GB_ZETA},{NI_NIMBLE};{NI_NIMBLE},same\n",
        encoding="utf-8",
    )
    caplog.set_level(logging.INFO, logger="ragdemo.ingest.manifest")
    run(**paths)
    assert "manifest: topic Pay: GB 9 words, NI 2 words" in [
        r.getMessage() for r in caplog.records
    ]


def test_same_bytes_on_second_run(paths):
    """T-manifest-02: ARCHITECTURE.md §2.6: the same inputs give the same bytes."""
    run(**paths)
    first = paths["manifest_path"].read_bytes()
    run(**paths)
    assert paths["manifest_path"].read_bytes() == first


def test_statistics_log(paths, caplog):
    """T-manifest-03: ARCHITECTURE.md §2.6 (card RAG 2.6): the statistics lines in
    order: each region, the total, each topic in file order (a page counts in each
    topic that lists its URL; regions are counted separately), then the done line."""
    caplog.set_level(logging.INFO, logger="ragdemo.ingest.manifest")
    run(**paths)
    messages = [
        r.getMessage() for r in caplog.records if r.name == "ragdemo.ingest.manifest"
    ]
    assert messages == [
        "manifest: GB: 2 pages, 3 sections, 9 words",
        "manifest: NI: 1 pages, 1 sections, 2 words",
        "manifest: total: 3 pages, 4 sections, 11 words",
        "manifest: topic Pay: GB 9 words, NI 2 words",
        "manifest: topic Rest: GB 4 words, NI 2 words",
        "manifest: done: 3 pages",
    ]


def _edit_processed(paths, region, slug, change):
    path = paths["processed_dir"] / region / f"{slug}.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    change(value)
    write_processed(path, value)


def _remove_ni_pages(paths):
    for meta in (paths["raw_dir"] / "NI").glob("*.meta.json"):
        meta.unlink()


ALPHA_JSON = "manifest: data/processed/GB/alpha-guide.json: "


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (_remove_ni_pages, "manifest: data/raw/NI: no .meta.json files"),
        (
            lambda p: (p["raw_dir"] / "GB" / "alpha-guide.json").write_bytes(b"[]"),
            (
                "manifest: GB/alpha-guide: alpha-guide.json: the sha256 does not agree "
                "with alpha-guide.meta.json"
            ),
        ),
        (
            lambda p: (p["processed_dir"] / "GB" / "alpha-guide.json").unlink(),
            (
                "manifest: GB/alpha-guide: no processed file "
                "data/processed/GB/alpha-guide.json (run the parser)"
            ),
        ),
        (
            lambda p: write_processed(p["processed_dir"] / "NI" / "lost.json", {}),
            "manifest: data/processed/NI/lost.json: no raw page with this slug",
        ),
        (
            lambda p: (p["processed_dir"] / "GB" / "alpha-guide.json").write_text("{x"),
            ALPHA_JSON + "not valid JSON",
        ),
        (
            lambda p: write_processed(
                p["processed_dir"] / "GB" / "alpha-guide.json", []
            ),
            ALPHA_JSON + "not a JSON object",
        ),
        (
            lambda p: _edit_processed(p, "GB", "alpha-guide", lambda v: v.pop("title")),
            ALPHA_JSON + "no 'title'",
        ),
        (
            lambda p: _edit_processed(
                p, "GB", "alpha-guide", lambda v: v.update(sections={})
            ),
            ALPHA_JSON + "no list 'sections'",
        ),
        (
            lambda p: _edit_processed(
                p, "GB", "alpha-guide", lambda v: v.update(url=GB_ZETA)
            ),
            ALPHA_JSON + f"'url' is '{GB_ZETA}', the .meta.json file has '{GB_ALPHA}'",
        ),
        (
            lambda p: _edit_processed(
                p, "GB", "alpha-guide", lambda v: v.update(region="NI")
            ),
            ALPHA_JSON + "'region' is 'NI', the .meta.json file has 'GB'",
        ),
        (
            lambda p: _edit_processed(
                p, "GB", "alpha-guide", lambda v: v.pop("fetched_at")
            ),
            ALPHA_JSON
            + f"'fetched_at' is None, the .meta.json file has '{FETCHED_AT}'",
        ),
        (
            lambda p: _edit_processed(
                p, "GB", "alpha-guide", lambda v: v["sections"][0].pop("text")
            ),
            ALPHA_JSON + "unexpected form (KeyError: 'text')",
        ),
        (
            lambda p: p["topics_path"].unlink(),
            "manifest: data/topics.csv: file not found",
        ),
        (
            lambda p: p["topics_path"].write_text("topic,gb_urls\nPay,x\n"),
            "manifest: data/topics.csv: column not found: ni_urls",
        ),
        (
            lambda p: p["topics_path"].write_text(
                TOPICS + f"Holiday,{GB_ALPHA},https://www.nidirect.gov.uk/none,same\n"
            ),
            (
                "manifest: data/topics.csv: topic Holiday: NI URL "
                "'https://www.nidirect.gov.uk/none' has no page"
            ),
        ),
        (
            lambda p: p["topics_path"].write_text(
                f"topic,gb_urls,ni_urls,difference\nPay,{GB_ALPHA},{NI_NIMBLE},same\n"
            ),
            f"manifest: GB/zeta-guide: the URL {GB_ZETA} is not in data/topics.csv",
        ),
    ],
)
def test_errors(paths, change, message):
    """T-manifest-04: ARCHITECTURE.md §2.6 errors: each error of the contract raises
    `ManifestError` with `manifest: <file or region/slug>: <cause>`, and no manifest
    file is written."""
    change(paths)
    with pytest.raises(ManifestError, match="^" + re.escape(message)):
        run(**paths)
    assert not paths["manifest_path"].exists()
    assert not list(paths["manifest_path"].parent.glob("*.tmp"))


def test_main_with_argument(paths, capsys):
    """T-manifest-05: ARCHITECTURE.md §2.6 command: an argument prints the usage
    message on stderr and gives exit code 2; no manifest file is written."""
    assert main(["--all"], **paths) == 2
    assert capsys.readouterr().err.startswith(USAGE)
    assert not paths["manifest_path"].exists()


def test_main_error(paths, caplog):
    """T-manifest-06: ARCHITECTURE.md §2.6 errors: the run stops at the first error,
    logs it and gives exit code 1; no manifest file is written."""
    (paths["processed_dir"] / "GB" / "alpha-guide.json").unlink()
    assert main([], **paths) == 1
    errors = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert errors == [
        (
            "manifest: GB/alpha-guide: no processed file "
            "data/processed/GB/alpha-guide.json (run the parser)"
        )
    ]
    assert not paths["manifest_path"].exists()


def test_main_success(paths):
    """T-manifest-07: ARCHITECTURE.md §2.6 command: with no arguments and correct
    inputs, the manifest is written and the exit code is 0."""
    assert main([], **paths) == 0
    assert paths["manifest_path"].is_file()
