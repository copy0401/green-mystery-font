import pathlib


def _fonts():
    from fontTools.ttLib import TTFont
    root = pathlib.Path(__file__).resolve().parents[1]
    base_p = root / "dist/GreenMysteryMonoTC-Regular.ttf"
    nerd_p = root / "dist/GreenMysteryMonoTCNerdFont-Regular.ttf"
    if not base_p.exists() or not nerd_p.exists():
        return None, None
    return TTFont(str(base_p)), TTFont(str(nerd_p))


def test_nerd_variant_icons_and_names():
    base, nerd = _fonts()
    if nerd is None:
        return
    cm = nerd.getBestCmap()
    bcm = base.getBestCmap()
    hm = nerd["hmtx"]
    glyf = nerd["glyf"]

    # 原始碼位不能遺失
    lost = set(bcm) - set(cm)
    assert not lost, f"lost base codepoints: {len(lost)}"

    # PUA BMP + Plane 15
    bmp_pua = [cp for cp in cm if 0xE000 <= cp <= 0xF8FF]
    plane15 = [cp for cp in cm if 0xF0000 <= cp <= 0xFFFFD]
    assert len(bmp_pua) >= 3500, len(bmp_pua)
    assert len(plane15) >= 6800, len(plane15)
    # Font Logos（unlicensed）必須排除
    assert not any(cm[cp].startswith("linux-") for cp in cm), "Font Logos (unlicensed) must not be included"
    assert any(t.format == 12 for t in nerd["cmap"].tables), "Nerd variant needs cmap format 12"

    # Nerd 圖示為單格 500；CJK 仍是全形 1000（不可被 --mono 壓成 500）
    for cp in [0xE0B0, 0xE0B2, 0xE700, 0xF000, 0xF400, 0xE62B, 0xF0001, 0xF0002]:
        assert cp in cm, hex(cp)
        assert hm[cm[cp]][0] == 500, (hex(cp), hm[cm[cp]][0])
        assert glyf[cm[cp]].numberOfContours > 0, hex(cp)
    for ch in "中青簡한":
        assert hm[cm[ord(ch)]][0] == 1000, ch
    assert hm[cm[ord("A")]][0] == 500

    # 名稱與等寬旗標
    name = nerd["name"]
    assert name.getDebugName(1) == "GreenMystery Mono TC Nerd Font"
    assert name.getName(1, 3, 1, 0x404).toUnicode() == "青玄明體 Mono TC Nerd"
    assert name.getDebugName(6) == "GreenMysteryMonoTCNerdFont-Regular"
    assert name.getDebugName(3) == "0.1.0;QJ;GreenMysteryMonoTCNerdFont-Regular"
    assert nerd["post"].isFixedPitch == 1
    assert nerd["OS/2"].panose.bProportion == 9

    # 連字規則（liga/dlig）必須移除：等寬字型 2→1 格連字會破壞對齊與游標位置
    gsub = nerd["GSUB"].table
    feats = {fr.FeatureTag for fr in gsub.FeatureList.FeatureRecord}
    assert "liga" not in feats, "liga must be stripped in Nerd variant"
    assert "dlig" not in feats, "dlig must be stripped in Nerd variant"
    assert "ccmp" in feats, "ccmp must be preserved"
    # 剩餘 type-4 lookups（ccmp：假名濁點/長破折號合成）不得含拉丁字母連字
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
                    ), f"latin ligature remains: {seq!r}"

    # lsb = xMin
    bad = []
    for gname in nerd.getGlyphOrder():
        g = glyf[gname]
        if g.numberOfContours == 0:
            continue
        g.recalcBounds(glyf)
        if hm.metrics[gname][1] != g.xMin:
            bad.append(gname)
    assert not bad, f"lsb mismatch {len(bad)} glyphs, e.g. {bad[:5]}"


def test_nerd_variant_preserves_base_glyphs_and_hints():
    base, nerd = _fonts()
    if nerd is None:
        return
    from fontTools.pens.recordingPen import RecordingPen

    bcm = base.getBestCmap()
    cm = nerd.getBestCmap()
    bgs, ngs = base.getGlyphSet(), nerd.getGlyphSet()
    for cp in [ord("A"), ord("m"), ord("0"), ord("中"), ord("青"), ord("簡"), 0xAC00]:
        bp = RecordingPen()
        bgs[bcm[cp]].draw(bp)
        np_ = RecordingPen()
        ngs[cm[cp]].draw(np_)
        assert bp.value == np_.value, f"outline changed for U+{cp:04X}"

    # 既有 CJK 的 ideohint 指令應保留
    for cp in [ord("中"), ord("體"), ord("青")]:
        bg = base["glyf"][bcm[cp]]
        ng = nerd["glyf"][cm[cp]]
        bprog = getattr(bg, "program", None)
        nprog = getattr(ng, "program", None)
        bcode = bprog.getBytecode() if bprog is not None and hasattr(bprog, "getBytecode") else b""
        ncode = nprog.getBytecode() if nprog is not None and hasattr(nprog, "getBytecode") else b""
        assert bcode == ncode and len(ncode) > 0, (hex(cp), len(bcode), len(ncode))
