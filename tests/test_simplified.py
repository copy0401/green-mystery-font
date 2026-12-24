def _dist():
    from fontTools.ttLib import TTFont
    import pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / "dist/GreenMysteryMonoTC-Regular.ttf"
    if not p.exists():
        return None
    return TTFont(str(p))


def test_gbk_hanzi_coverage():
    f = _dist()
    if f is None:
        return
    cm = f.getBestCmap()
    missing = []
    for cp in range(0x4E00, 0xA000):
        ch = chr(cp)
        try:
            ch.encode("gbk")
        except UnicodeEncodeError:
            continue
        if cp not in cm:
            missing.append(ch)
    assert not missing, f"missing {len(missing)} GBK hanzi, e.g. {''.join(missing[:20])}"


def test_simplified_have_own_outlines():
    f = _dist()
    if f is None:
        return
    cm = f.getBestCmap()
    for s, t in [("简", "簡"), ("费", "費"), ("语", "語"), ("欢", "歡"),
                 ("来", "來"), ("题", "題"), ("问", "問"), ("国", "國")]:
        assert cm[ord(s)] != cm[ord(t)], (s, t, "should not alias traditional")
        glyph = f["glyf"][cm[ord(s)]]
        assert glyph.numberOfContours > 0, s


def test_lsb_matches_xmin():
    """hmtx lsb 必須等於 glyf xMin，否則 FreeType 會把字形水平位移。"""
    f = _dist()
    if f is None:
        return
    glyf, hmtx = f["glyf"], f["hmtx"]
    bad = []
    for gname in f.getGlyphOrder():
        g = glyf[gname]
        if g.numberOfContours == 0:
            continue
        g.recalcBounds(glyf)
        if hmtx.metrics[gname][1] != g.xMin:
            bad.append((gname, hmtx.metrics[gname][1], g.xMin))
    assert not bad, f"lsb mismatch {len(bad)} glyphs, e.g. {bad[:5]}"
