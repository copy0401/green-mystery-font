#!/usr/bin/env bash
# 打包 Nerd Fonts 變體發布資產：release/GreenMysteryMonoTCNerdFont-<version>.zip
# 用法：bash scripts/release-nerd-assets.sh   （可用 VERSION=v0.1.3 覆寫版本名）
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${VERSION:-$(grep -m1 '^version' pyproject.toml | cut -d'"' -f2)}"
STAGE="release/GreenMysteryMonoTCNerdFont-${VERSION}"
ZIP="release/GreenMysteryMonoTCNerdFont-${VERSION}.zip"
rm -rf "$STAGE" "$ZIP"
mkdir -p "$STAGE/license-texts"

# Nerd 變體字型（必須存在）
cp dist/GreenMysteryMonoTCNerdFont-Regular.ttf "$STAGE/"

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
