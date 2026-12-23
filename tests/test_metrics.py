
def test_advance_ratio():
    from fontTools.ttLib import TTFont
    import sys, pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / "dist/GreenMysteryMonoTC-Regular.ttf"
    if not p.exists():
        return  # run after build
    f = TTFont(str(p))
    cm = f.getBestCmap()
    half, full = f["hmtx"][cm[ord("A")]][0], f["hmtx"][cm[ord("中")]][0]
    assert (half, full) == (500, 1000)
