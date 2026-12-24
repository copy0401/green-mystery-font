# 編譯 / 安裝 / 移除

以下指令可在 repo 根目錄直接執行。先把管線安裝進本機：

```bash
pip install -e .          # 安裝 greenmystery 指令與依賴（見 pyproject.toml）
```

> 所有指令等號前綴 `greenmystery`（或 `PYTHONPATH=src python3 -m greenmystery.cli`）。
> 若不安裝，可用 `PYTHONPATH=src` 搭配任一指令。

## 需求

| 項目 | 說明 |
|---|---|
| Python ≥ 3.10 | `fontTools >= 4.45`、`numpy >= 1.24`、`pillow >= 10`（`tomli` 只用在 < 3.11） |
| `fontforge` | 用於 TTF → OTF (CFF) 轉換；Linux 包裝者可 `sudo apt install fontforge` |
| `nodejs` + `npm` | 用於 `greenmystery hint`（ideohint） |
| `git` + 網路 | 首次 `greenmystery nerd` 會稀疏 clone `ryanoasis/nerd-fonts`（約 24 MB） |
| 可選 GPU | `opencv`、`torch` 等用於 zi2zi-JiT LoRA 微調（不影響預設管線） |

系統工具 `potrace`（若用於回灌種子字形）、`fontforge`、`nodejs` 需先手動裝。腳本固定下載
Noto Serif TC VF 與 NotoSerifCJK-Regular.ttc（SHA-256 檢查），位於 `cache/`，**不進 git**。

## 編譯（從零開始）

```bash
greenmystery fetch                    # 下載結構源（含 SHA-256 檢查）
greenmystery source --force           # 實體化 wght=470 + 補漢字 / 諺文 + 傳承字形
greenmystery style --force            # 等寬 500/1000 + 橫細豎粗 + 行高 → cache/styled.ttf
greenmystery hint --blocks 16 --force # ideohint 12–24ppem（大型子集約 30–60 分鐘）
greenmystery build --force            # subset + 命名 + fontforge OTF → dist/
greenmystery screenshot --force       # 18/21 px 1× 截圖 + acceptance.json
greenmystery nerd --force             # （可選）另產 Nerd Fonts 變體
```

- `hint` 只在 `cache/styled.ttf` 不存在或 `--force` 時跑；`build` 會自動使用 `cache/hinted.ttf`。
- 單步重編某階段時可加 `--force`，例如 `greenmystery style --force`。
- 建議在 commit 前以 `pytest -q tests/` 驗證（需要 `dist/GreenMysteryMonoTC-Regular.ttf`）。

### 一鍵建置

```bash
make fetch source style               # 中間檔（styled-*.ttf）暫存，不進 git
make hint build screenshot nerd
```

### 預期產物

| 檔案 | 說明 |
|---|---|
| `dist/GreenMysteryMonoTC-Regular.ttf` | 主字型（quadratic TTF，含 ideohint 指令） |
| `dist/GreenMysteryMonoTC-Regular.otf` | CFF/OpenType（來自 fontforge 轉換，無 TT 指令） |
| `dist/GreenMysteryMonoTCNerdFont-Regular.ttf` | Nerd Fonts 變體（另含圖示；見 `docs/license.md`） |
| `dist/screens/*.png`、`dist/acceptance.json` | 1× 渲染驗收（含等寬比例與墨水量測） |
| `dist/fonts.conf` | fontconfig 設定（spacing=100，非預設使用者設定） |

> `dist/` 與 `cache/styled*.ttf`、`cache/hinted.ttf`、`run/` 皆為建置產物，
> 刻意不進版本控制。

## 安裝

步驟一：安裝到使用者字型目錄（預設 `~/.local/share/fonts/greenmystery`）：

```bash
greenmystery install
```

該指令只複製 `dist/GreenMysteryMonoTC-*.ttf` 與 `GreenMysteryMonoTCNerdFont-Regular.ttf`
到字型目錄並執行 `fc-cache -f`。**不會**自動改你的 `~/.config/foot/foot.ini` 或
`~/.config/fontconfig/fonts.conf`。

步驟二：指定終端字型（foot / 其他）：

```ini
# ~/.config/foot/foot.ini 的 [main]
font=GreenMystery Mono TC:size=12
```

要用 Nerd 變體時改為：

```ini
font=GreenMystery Mono TC Nerd Font:size=12
```

或在 omarchy 內使用：

```bash
omarchy font set "GreenMystery Mono TC"
```

步驟三：重啟 foot（`pkill -x foot`）。

### 進階：把 monospace 綁定指向本字型（`--alias`）

`greenmystery install --alias` 會把下面內容**覆寫**進 `~/.config/fontconfig/fonts.conf`，
把 `monospace` 優先指向 `GreenMystery Mono TC`。**這會改你的 dotfiles，請先備份：**

```ini
<match target="pattern">
  <test name="family" qual="any">
    <string>monospace</string>
  </test>
  <edit name="family" mode="prepend_first" binding="strong">
    <string>GreenMystery Mono TC</string>
  </edit>
</match>
<match target="font">
  <test name="family" compare="contains">
    <string>GreenMystery Mono TC</string>
  </test>
  <edit name="spacing" mode="assign" binding="strong">
    <int>100</int>
  </edit>
</match>
```

若你已有 alias（例如 omarchy 的 `Heiti TC + Menlo Mix`），改成其它字型時請先備份該檔案。

## 移除

```bash
# 1) 移除已安裝字型
rm -f ~/.local/share/fonts/greenmystery/GreenMysteryMonoTC-Regular.ttf \
       ~/.local/share/fonts/greenmystery/GreenMysteryMonoTCNerdFont-Regular.ttf

# 2) 若曾用 --alias：還原 / 刪除 ~/.config/fontconfig/fonts.conf（或自行手動編輯）
#    若沒用過 --alias，此步驟可略過。

# 3) 刷新字型快取
fc-cache -f

# 4) （可選）刪除本機安裝目錄與編譯產物
rmdir ~/.local/share/fonts/greenmystery 2>/dev/null || true
rm -rf dist/screens dist/acceptance.json dist/*.ttf dist/*.otf dist/fonts.conf
```

終端設定中（foot）請去掉或改回你原本的 `font=...`。

## 常見問題

- `GreenMystery Mono TC` 不是唯一等寬字型：foot/fontconfig 可能先回傳其他等寬字型
  （例如 omarchy 預設 `Heiti TC + Menlo Mix`）。用最小 `fontconfig` 測試或直接
  `fc-list | grep GreenMystery` 確認本字型已安裝。
- Nerd 變體缺 `Tomoe`/其它字形：Nerd 圖示集已排除 **Font Logos**（upstream 未授權），
  其不再視為合法授權來源。
- `hint` 需 30+ 分鐘：這是 ideohint 對 34,304 個字形的正常耗時；可用 `--blocks 16` 平行。
