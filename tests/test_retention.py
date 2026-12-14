import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from retention import SAMPLE_VIDEOS, format_report, split_ranked


def v(title, views, retention):
    return {"title": title, "views": views, "retention": retention}


def test_ranked_only_real_audience():
    ranked, thin = split_ranked(SAMPLE_VIDEOS, min_views=10)
    assert [x["title"] for x in ranked] == [
        "SAMPLE Muse AI Social workflow",
        "SAMPLE JiDion reaction",
        "SAMPLE GTA 6 sucks",
        "SAMPLE desktop browser video",
    ]
    thin_titles = [x["title"] for x in thin]
    assert "SAMPLE one viewer stayed" in thin_titles
    assert "SAMPLE one viewer left" in thin_titles


def test_thin_extremes_never_ranked():
    ranked, thin = split_ranked([v("a", 1, 100.0), v("b", 1, 0.0), v("c", 50, 50.0)])
    assert [x["title"] for x in ranked] == ["c"]
    assert len(thin) == 2


def test_boundary_min_views():
    ranked, thin = split_ranked([v("at", 10, 80.0), v("under", 9, 99.0)])
    assert [x["title"] for x in ranked] == ["at"]
    assert [x["title"] for x in thin] == ["under"]


def test_missing_retention_and_zero_views():
    ranked, thin = split_ranked([v("none", 500, None), v("zero", 0, 0.0)])
    assert ranked == []
    assert len(thin) == 2


def test_ties_more_views_first():
    ranked, _ = split_ranked([v("small", 20, 70.0), v("big", 900, 70.0)])
    assert ranked[0]["title"] == "big"


def test_report_shows_retention_and_views_side_by_side():
    out = format_report(SAMPLE_VIDEOS)
    assert "99.0%" in out and "96 views" in out
    assert "not meaningful" in out
    assert "100.0%" in out  # thin section still shows it, unranked


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("ALL TESTS PASS")
