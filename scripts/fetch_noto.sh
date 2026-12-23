#!/bin/bash
# 下載 Noto Serif TC 結構源（OFL 1.1）與全字集補字（OFL 1.1）
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p cache
curl -sSL -o cache/NotoSerifTC-VF.ttf 'https://raw.githubusercontent.com/google/fonts/main/ofl/notoseriftc/NotoSerifTC%5Bwght%5D.ttf'
curl -sSL -o cache/NotoSerifCJK-Regular.ttc 'https://raw.githubusercontent.com/notofonts/noto-cjk/main/Serif/OTC/NotoSerifCJK-Regular.ttc'
curl -sSL -o cache/OFL-NotoSerifTC.txt 'https://raw.githubusercontent.com/google/fonts/main/ofl/notoseriftc/OFL.txt'
echo 'downloaded'
