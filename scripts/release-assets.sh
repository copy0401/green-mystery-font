#!/usr/bin/env bash
# 打包發布資產：dist/ 的字型/截圖/報告 + 授權文件 → release/GreenMysteryMonoTC-<version>.zip
# 用法：bash scripts/release-assets.sh
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${VERSION:-$(grep -m1 '^version' pyproject.toml | cut -d'"' -f2)}"
STAGE="release/GreenMysteryMonoTC-${VERSION}"
ZIP="release/GreenMysteryMonoTC-${VERSION}.zip"
rm -rf "$STAGE" "$ZIP"
mkdir -p "$STAGE/license-texts"

# 字型（主字型 TTF/OTF + Nerd 變體）
for f in \
    dist/GreenMysteryMonoTC-Regular.ttf \
    dist/GreenMysteryMonoTC-Regular.otf \
    dist/GreenMysteryMonoTCNerdFont-Regular.ttf; do
    [ -f "$f" ] && cp "$f" "$STAGE/"
done

# 驗收與設定
[ -d dist/screens ] && cp -r dist/screens "$STAGE/"
for f in dist/acceptance.json dist/fonts.conf; do
    [ -f "$f" ] && cp "$f" "$STAGE/"
done

# 授權與來源聲明
cp LICENSE.font LICENSE.code NOTICE "$STAGE/"
[ -f cache/OFL-NotoSerifTC.txt ] && cp cache/OFL-NotoSerifTC.txt "$STAGE/license-texts/"
[ -f cache/latin/OFL-CourierPrime.txt ] && cp cache/latin/OFL-CourierPrime.txt "$STAGE/license-texts/"

if command -v zip >/dev/null; then
    (cd release && zip -rq "$(basename "$ZIP")" "$(basename "$STAGE")")
    echo "→ $ZIP"
else
    echo "zip 未安裝；已暫存於 $STAGE/"
fi
