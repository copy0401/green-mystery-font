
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


def test_no_ligatures_in_ttf_and_otf():
    """等寬字型必須移除 GSUB liga/dlig，避免 f+i、f+l 等 2→1 格連字破壞對齊。"""
    from fontTools.ttLib import TTFont
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1]
    for name in ("GreenMysteryMonoTC-Regular.ttf", "GreenMysteryMonoTC-Regular.otf"):
        p = root / "dist" / name
        if not p.exists():
            continue
        f = TTFont(str(p))
        gsub = f["GSUB"].table
        feats = {fr.FeatureTag for fr in gsub.FeatureList.FeatureRecord}
        assert "liga" not in feats, f"{name}: liga must be stripped"
        assert "dlig" not in feats, f"{name}: dlig must be stripped"
        assert "ccmp" in feats, f"{name}: ccmp must be preserved"
        # 剩餘 type-4 lookups（ccmp 合成）不得含拉丁字母連字
        cm = f.getBestCmap()
        rev = {g: chr(cp) for cp, g in cm.items()}
        for lu in gsub.LookupList.Lookup:
            if lu.LookupType != 4:
                continue
            for st in lu.SubTable:
                for first, ligs in st.ligatures.items():
                    for e in ligs:
                        seq = "".join(
                            [rev.get(first, "?")] + [rev.get(c, "?") for c in e.Component]
                        )
                        assert not any(
                            ch.isascii() and ch.isalpha() for ch in seq
                        ), f"{name}: latin ligature remains: {seq!r}"
