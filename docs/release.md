# 上傳 GitHub 前：發布檢查表

本文整理「編譯 → 驗收 → 授權 → 打包 → 上傳」的完整流程。詳細指令見
`docs/install.md`，授權細節見 `docs/license.md`。

## 1. 編譯與驗收

```bash
pip install -e .                 # 安裝 greenmystery 指令與 Python 依賴
greenmystery fetch               # 下載結構源（SHA-256 檢查）
greenmystery source --force      # wght=470 + 補漢字/諺文 + 傳承字形
greenmystery style --force       # 等寬 500/1000 + 風格配方
greenmystery hint --blocks 16 --force   # ideohint（34,304 字形約 30–60 分鐘）
greenmystery build --force       # dist/*.ttf + *.otf
greenmystery screenshot --force  # dist/screens/ + dist/acceptance.json
pytest -q tests/                 # 應為 8 passed
```

確認重點：

- `dist/acceptance.json` 的 `spacing`：`latin_all_half=True`、`cjk_all_full=True`。
- 主字型 `hmtx lsb == glyf xMin`（`tests/test_simplified.py::test_lsb_matches_xmin`）。

## 2. 這個字體應該用哪個授權？

| 資產 | 授權 |
|---|---|
| 主字型 `GreenMysteryMonoTC-Regular.{ttf,otf}` | **SIL OFL 1.1**（承自 Noto Serif TC / Noto Serif CJK TC/KR、Courier Prime，皆 OFL 1.1） |
| 程式碼 `src/`、`tests/`、`scripts/` | **MIT**（`LICENSE.code`） |
| 工具（otfcc、ideohint、potrace、zi2zi-JiT） | 各自授權（見 `NOTICE`、`docs/license.md`） |

理由：外框全部來自 OFL 1.1 的 Noto 系與 Courier Prime，本專案只做程式化變形
（非等向縮放、等寬重設、subset、hinting），不保留 Reserved Font Name「Noto」、
也不使用其名稱命名，因此主字型可合法以 OFL 1.1 散布；**不要**把整個專案標成單一
OFL 或單一 MIT——程式碼是 MIT、字型是 OFL，兩件事要分開聲明。

## 3. 準備上傳

```bash
# 3.1 更新版本號（pyproject.toml 的 version 與 config/pipeline.toml 的 font.version 一致）
# 3.2 打包發布資產
bash scripts/release-assets.sh
#    → release/GreenMysteryMonoTC-<version>.zip（含 TTF/OTF、截圖、acceptance、fonts.conf、LICENSE/NOTICE）

# 3.3 提交與標籤
git add -A
git commit -m "release v<version>: ..."
git tag v<version>

# 3.4 推到 GitHub（先建好 repo，例如 gh repo create）
git remote add origin <url>      # 若尚未設定
git push -u origin main
git push origin --tags
```

## 4. 上傳後在 GitHub 做的事

- 建立 **Release**（GitHub Releases），tag 用 `v<version>`。
- 上傳 `release/GreenMysteryMonoTC-<version>.zip` 為資產。
- 在 Release 描述貼上授權聲明（主字型 OFL 1.1；程式碼 MIT）。
- 因 `dist/` 不進版本控制（`.gitignore`），所有發布檔案都從 zip 資產取得，
  repo 內只放「產生流程＋文件」，保持乾淨。

## 5. 打包內容檢查

| 檔案 | 用途 |
|---|---|
| `GreenMysteryMonoTC-Regular.ttf` / `.otf` | 主字型（TTF 含 ideohint 指令；OTF 為 CFF） |
| `screens/`、`acceptance.json` | 1× 渲染驗收 |
| `fonts.conf` | 把 spacing 設為 100 的 fontconfig（供有需要者使用） |
| `LICENSE.font`、`LICENSE.code`、`NOTICE`、`license-texts/` | OFL/MIT 全文與來源聲明 |

> `cache/NotoSerifCJK-Regular.ttc`（約 26 MB）不會進 repo，也**不放入**發布 zip——
> 需要者由 `greenmystery fetch` 自行下載，避免把未授權原始素材直接散布。
