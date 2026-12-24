import pathlib


def _dist():
    from fontTools.ttLib import TTFont
    p = pathlib.Path(__file__).resolve().parents[1] / "dist/GreenMysteryMonoTC-Regular.ttf"
    if not p.exists():
        return None
    return TTFont(str(p))


def test_japanese_kana_coverage():
    f = _dist()
    if f is None:
        return
    cm = f.getBestCmap()
    hm = f["hmtx"]
    glyf = f["glyf"]
    # 平假名/片假名（扣除 Unicode 未定義的 3040/3097/3098）
    for cp in range(0x3041, 0x30FF + 1):
        if cp in (0x3097, 0x3098):
            continue
        assert cp in cm, f"missing kana U+{cp:04X}"
    # 長音 ー、中點 ・、濁點/半濁點、迭字號、ヴ、ヵ、ヶ
    for ch in "ー・゛゜ヽヾヴヵヶ":
        cp = ord(ch)
        assert cp in cm, f"missing {ch}"
        gname = cm[cp]
        assert glyf[gname].numberOfContours > 0, ch
        assert hm[gname][0] == 1000, (ch, hm[gname][0])
    # 片假名音標擴充、半形片假名、全形波浪號
    for cp in range(0x31F0, 0x3200):
        assert cp in cm, f"missing kana ext U+{cp:04X}"
    for cp in range(0xFF61, 0xFFA0):
        assert cp in cm, f"missing halfwidth kana U+{cp:04X}"
        assert hm[cm[cp]][0] == 500, (hex(cp), hm[cm[cp]][0])
    assert 0xFF5E in cm, "missing ～ U+FF5E"
    # 組合濁點維持零寬
    for cp in (0x3099, 0x309A):
        assert hm[cm[cp]][0] == 0, (hex(cp), hm[cm[cp]][0])


def test_korean_hangul_coverage():
    f = _dist()
    if f is None:
        return
    cm = f.getBestCmap()
    hm = f["hmtx"]
    glyf = f["glyf"]
    # 11,172 個諺文音節全收
    missing = [cp for cp in range(0xAC00, 0xD7A4) if cp not in cm]
    assert not missing, f"missing {len(missing)} Hangul syllables, e.g. {[hex(c) for c in missing[:10]]}"
    for cp in range(0xAC00, 0xD7A4):
        gname = cm[cp]
        assert glyf[gname].numberOfContours > 0, hex(cp)
        assert hm[gname][0] == 1000, (hex(cp), hm[gname][0])
    # Jamo / 相容 Jamo / 擴充 A、B / 半形諺文
    for lo, hi, minimum in [
        (0x1100, 0x11FF, 256),
        (0x3130, 0x318F, 94),
        (0xA960, 0xA97F, 29),
        (0xD7B0, 0xD7FF, 72),
        (0xFFA0, 0xFFDC, 52),
    ]:
        have = [cp for cp in range(lo, hi + 1) if cp in cm]
        assert len(have) >= minimum, (hex(lo), len(have), minimum)
        for cp in have:
            assert hm[cm[cp]][0] == 1000, (hex(cp), hm[cm[cp]][0])
    for word in ["안녕하세요", "한국어", "가나다라", "서울", "부산"]:
        for ch in word:
            assert ord(ch) in cm, ch
