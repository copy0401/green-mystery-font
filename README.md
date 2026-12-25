# 青玄明體 Mono TC（GreenMystery Mono TC）

**可執行的繁體中文原創明體字型生成流程**——以 **Noto Serif TC**（SIL OFL 1.1）為結構源，
經原創「風格配方」（非等向縮放 + 等寬化 + 螢幕行高）產生新細明體-like 的螢幕優化明體，
保留 **靑 / 旣 / 爲** 等傳承字形與**橫細豎粗、三角襯線**；成對種子字形可餵給
**zi2zi-JiT**（pixel-space diffusion transformer）做 LoRA 微調；最後以 **ideohint**
最佳化 12–24 ppem 並輸出 **TTF / OTF**，附 1× 截圖可讀性檢查。

> ⚖️ **原創性**：本流程**不複製、不掃描任何受版權字型的輪廓**。所有外框來自 OFL 的
> Noto Serif TC / Noto Serif CJK TC，經程式化變形與重設指標產生新字形。輸出的字型仍為
> OFL 1.1，並保留 Noto 原作者的著作權聲明。

---

## 預覽

**CJK（繁體／簡體／日文／韓文／標點）**

![CJK 預覽](docs/images/preview-cjk.png)

**拉丁字母大小寫與數字**

![拉丁預覽](docs/images/preview-latin.png)

**特殊符號（半形／全形／常用符號）**

![符號預覽](docs/images/preview-symbols.png)

**Nerd Fonts 圖示（僅 Nerd 變體）**

![Nerd 預覽](docs/images/preview-nerd.png)

> 以上為 1× 渲染（未放大）；原始檔在 `dist/GreenMysteryMonoTC-Regular.ttf` 與
> `dist/GreenMysteryMonoTCNerdFont-Regular.ttf`。完整驗收截圖見 `dist/screens/`。

---

## 需求

- Linux（本專案在 Omarchy 上開發）、`python3 >= 3.10`
- `fonttools`、`numpy`、`pillow`（`pip install -e .`）
- `fontforge`、`nodejs`、`npm`（用於 OTF 轉換與 ideohint）
- 可選：`git` + 網路（`greenmystery nerd` 首次會稀疏下載 nerd-fonts 原始碼約 24MB 到
  `cache/tools/nerd-fonts/`）
- 可選：NVIDIA GPU + CUDA（`pip install -e .[model]`，zi2zi-JiT 微調）

## 快速開始

```bash
pip install -e .            # 安裝 greenmystery 指令與依賴
greenmystery fetch              # 下載 Noto Serif TC 結構源（OFL，~17MB + 全字集補字 ~26MB）
greenmystery source             # 實體化 wght=470 + 補全字集 + 傳承字形對照
greenmystery style              # 套用風格配方（等寬 500/1000、橫細豎粗、行高）→ cache/styled.ttf
greenmystery seeds              # 成對種子字形與 manifest → data/seeds/
greenmystery hint               # ideohint 12–24ppem（平行 4 路；Big5 L1 全字集約需 1–3 小時）
greenmystery build              # subset（Big5 L1）+ 命名 → dist/*.ttf 與 *.otf
greenmystery screenshot         # 18/21 px 1× 截圖與可讀性報告 → dist/screens/、dist/acceptance.json
greenmystery nerd               # 另產 Nerd Fonts 變體 → dist/GreenMysteryMonoTCNerdFont-Regular.ttf（需網路下載 patcher）
greenmystery install --alias    # 安裝到 ~/.local/share/fonts/greenmystery 並設為 monospace
```

對齊 omarchy：

```bash
omarchy font list           # 顯示 spacing=100 與 spacing=90 的等寬字型
omarchy font set "GreenMystery Mono TC"
```

## 等寬與 Fontconfig spacing = 100

- 字型是**等寬字型**：拉丁/半形一律 **500**，CJK/全形一律 **1000**，寬度比 **2:1**。
- `post.isFixedPitch = 1`、`OS/2.panose.bProportion = 9`。
- 原生 fontconfig 對 2:1 字型會報 `spacing=90 (DUAL)`——omarchy 也把 90 視為等寬字型
  （見 `omarchy-font-list`）。為滿足「spacing=100」，專案提供 `dist/fonts.conf`
  內含 `<edit name="spacing" mode="assign"><int>100</int></edit>`，使用該設定檔時
  `fc-match` / `fc-list` 即回報 **100**。安裝時（`greenmystery install`）會把這個設定併入
  `~/.config/fontconfig/fonts.conf`。

## 輸出檔案

| 檔案 | 說明 |
|---|---|
| `dist/GreenMysteryMonoTC-Regular.ttf` | 主輸出（quadratic TrueType，含 ideohint 指令） |
| `dist/GreenMysteryMonoTC-Regular.otf` | CFF/OpenType 版（無 TT 指令，由 FreeType autohinter 處理） |
| `dist/GreenMysteryMonoTCNerdFont-Regular.ttf` | **Nerd Fonts 變體**（另含 3,580 BMP + 6,896 Plane 15 圖示；原字型不變動） |
| `dist/fonts.conf` | fontconfig 設定（spacing=100） |
| `dist/screens/greenmystery-{18,21}px.*.png` | 1× 截圖 |
| `dist/acceptance.json` | 尺寸/間距/對齊量測報告 |
| `data/seeds/{manifest.jsonl,png/}` | 成對種子字形 |
| `run/zi2zi-dataset/` | zi2zi-JiT 1024×256 資料集 |

## 管線結構

```
NotoSerifTC[wght].ttf ─┬─ 實體化 wght=470 ──┬─ 補漢字(U+7232 等 12,495) ──┬─ 傳承字形對照
                       │                    │                               │  青→靑 既→旣 為→爲
NotoSerifCJK-Regular.ttc┴─ TC face          └─ 補諺文(KR face 11,531 字形) ─┘
      ┌──────────────────────── 風格配方 ────────────────────────┐
      │ 等寬 500/1000（2:1）│ 水平/垂直非等向縮放（橫細豎粗）│ 螢幕行高 │
      │ 諺文 966 格平移置中→1000│ 假名/半形片假名 500/1000 完整   │
      └──────────────────────────────────────────────────────────┘
      ├─ subset（Big5 全字集 + GBK 20,902 + 日文假名 + 韓文諺文，約 3.4 萬字形）
      │    ├─ ideohint（otfccdump→otd2hgl→hint 12–24→instruct→apply→build）→ TTF
      │    ├─ FontForge → OTF（CFF）
      │    └─ greenmystery nerd（font-patcher）→ 獨立 Nerd Fonts 變體 TTF
      └─ 種子字形 → zi2zi-JiT LoRA 微調（可選）→ 生成字形可向量化回灌
```

## zi2zi-JiT 微調（可選）

```bash
git clone --depth 1 https://github.com/kaonashi-tyc/zi2zi-JiT cache/tools/zi2zi-JiT
greenmystery seeds --zi2zi       # 依 manifest 產生 train/ 資料集（163 字）
# 放入預訓練 checkpoint：cache/models/zi2zi-JiT-B-16.pth（Google Drive）
greenmystery train               # LoRA 微調（約需 4GB VRAM，1 小時內）
```

微調產生的字形（`generate_chars.py --output_dir run/zi2zi-gen`）是 256×256 點陣圖；
可用 `potrace`（已安裝）向量化後以 `src/greenmystery/import_glyphs.py`（範本）回灌。
**本專案預設路徑完全不依賴模型**：風格配方本身就是確定性的原創字形生成器。

## 設計配方（config/pipeline.toml）

- `source_weight = 470`：取較重母版讓垂直筆畫加粗。
- `sx = 0.985, sy = 0.96`：水平略縮使豎筆仍粗、垂直縮小使橫筆更細 → 橫細豎粗對比更大。
- 三角襯線：Noto Serif 的楔形襯線在較重母版與縮放下變得更明確。
- 拉丁結構源：`latin_source = cache/latin/CourierPrime-Regular.ttf`——**Courier Prime（OFL 1.1，
  打字機等寬）**，非受版權的 Courier New。方形襯線、均勻筆畫，替換進半形格（500）並置中。
- 簡體中文：預設字集含 Big5 全字集 + **GBK 全部 20,902 漢字**（涵蓋 GB2312 常用簡體與
  喆/镕/啰 等擴充簡體）。簡體碼位（国/学/问/题 等）使用 Noto Serif TC 全字集內建的
  **明體風格簡體字形**（serif、橫細豎粗），經風格配方統一明體化——簡體輸入顯示
  「類似細明體」的簡體輪廓，非轉成繁體。
- 日文：平假名/片假名/濁點/長音 **ー**/中點 **・**/ヽヾ/ヴ/ヵ/ヶ、片假名擴充、半形片假名
  全部納入；全形假名 advance 1000、半形片假名 500，組合濁點維持零寬。日文漢字使用
  TC 字形（不另做 JP 字形變體；JIS X 0208 的 4,376 字全數涵蓋）。
- 韓文：從 `NotoSerifCJK-Regular.ttc` 的 **KR face** 補入 11,172 個諺文音節 + Jamo 256 +
  相容 Jamo 94 + 擴充 A/B + 半形諺文 52；原 966 格字形水平平移置中為全形 **1000**
  並套用同一風格縮放，與 CJK 同高、同為 2:1 等寬。
- Nerd Fonts：`greenmystery nerd` 以官方 `font-patcher --single-width-glyphs
  --careful` 由主 TTF 產生獨立變體（**不可用 `--mono`**，會把 CJK 全形壓成 500）；含
  BMP PUA 3,580 + Plane 15 6,896 個圖示，全部 500 單格、cmap 加上 format 12；原主字型
  不變。patch 後以 fontTools 校正名稱（`GreenMystery Mono TC Nerd Font` /
  `青玄明體 Mono TC Nerd`）、`isFixedPitch=1`、`hmtx lsb = glyf xMin`。主字型授權 OFL 1.1，
  圖示來源各自授權（見 `docs/license.md`；Codicons/Font Awesome CC BY 4.0、Material
  Apache 2.0、Devicons/Octicons/Powerline MIT、Pomicons/Weather OFL 1.1 等）；
  **刻意排除授權不明的 Font Logos（unlicensed）**。
- 傳承字形：`config/variants.toml` 對照 青/既/為 → 靑/旣/爲（U+9751/65E3/7232）。

## 驗收（18 / 21 px 渲染）

`greenmystery screenshot` 會用 PangoCairo + fontconfig 以 96 DPI（1×）渲染 18px 與 21px：

- 多行文本截圖與字元總表（`dist/screens/`）。
- `dist/acceptance.json` 記錄：字元寬度比例（拉丁半形/全形 = 500/1000 = 1:2）、
  行高、墨水分佈、左右對齊。

人工檢查重點：18px 下「永」「國」的豎筆應清晰、橫筆應為 1px；21px 下「靑旣爲」的
傳承字形與三角襯線應可辨識。

## 重新建置

```bash
greenmystery --force fetch source style seeds   # 依序強制重建
greenmystery hint --blocks 8                     # 更多平行
greenmystery build --full                        # 另出 BIG5L1L2 與 FULL 檔（目前 hinted 字集約 3.4 萬字）
greenmystery nerd --force                        # 重建 Nerd Fonts 變體
```

## 授權

- 字型（dist/*）: **SIL Open Font License 1.1**（承自 Noto Serif TC / Noto Serif CJK TC，
  版權屬 Adobe Systems Incorporated 2014–2024）。
- 程式碼（src/、scripts/、tools/）: **MIT**。
- zi2zi-JiT 為其各自作者所有，微調輸出僅供字型研究/個人使用。
