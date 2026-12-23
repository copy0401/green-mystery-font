
def test_variants():
    from fontTools.ttLib import TTFont
    import pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / "dist/GreenMysteryMonoTC-Regular.ttf"
    if not p.exists():
        return
    f = TTFont(str(p)); cm = f.getBestCmap()
    for std, trad in [("青","靑"),("既","旣"),("為","爲")]:
        assert cm[ord(std)] == cm[ord(trad)], (std, trad)
