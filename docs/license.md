# 授權說明（LICENSE 規劃）

## 這個字體應該設成哪個授權？

**主字型（`GreenMystery Mono TC-Regular.ttf/.otf`）：SIL Open Font License 1.1（OFL 1.1）。**

理由：

- 所有 CJK/拉丁輪廓來自 **Noto Serif TC**（Google Fonts）與 **Noto Serif CJK TC / KR**
  （Adobe Systems Incorporated / Google Fonts），都是 OFL 1.1 作品。
- 拉丁種子字形與 **Courier Prime**（OFL 1.1）同樣是 OFL 1.1。
- 程式碼則為 **MIT**。
- 在 OFL 1.1 下，衍生字型（含非等向縮放、等寬重設、subset、hinting）可以被合理
  修改並再散布，前提是：保留原始版權（Adobe 2014–2024 Noto）與本專案自身的版權聲明、
  不保留 Reserved Font Names（Noto 的保留名稱要求以不同家族命名，本專案使用
  `GreenMystery Mono TC` / `青玄明體 Mono TC`，不使用「Noto」）、且字型不以
  `Noto` 命名。
- 結論：**字型 = OFL 1.1（以「GreenMystery Mono TC」命名）；原始授權檔中保留 Noto
  版權；程式碼 = MIT**。完整授權見 `LICENSE.code`、`LICENSE.font`、`cache/OFL-NotoSerifTC.txt`、
  `cache/latin/OFL-CourierPrime.txt`，參見 `NOTICE` 與 `cache/NotoSerifCJK-Regular.ttc` 的 name 表。

### Nerd Fonts 變體（`dist/GreenMysteryMonoTCNerdFont-Regular.ttf`）

根除：主字型 OFL 1.1，圖示集合 = 不同來源、不同授權。**總體不能標為「OFL 1.1 全部」**，
而是：

- 主字型（CJK/拉丁等）＝ OFL 1.1，其上外掛的圖示依上游各自授權。
- 我們刻意排除授權不明（**unlicensed**）的 **Font Logos**（134 個 `linux-*` 字形），
  這是把本變體合法化上傳 GitHub 的必要修正。
- 已納入（保留自 `cache/tools/nerd-fonts/src/glyphs/` 的授權）的集合：

| 圖示集 | 上游 | 授權 | 版本 / 備註 |
|---|---|---|---|
| Codicons | microsoft/vscode-codicons | CC BY 4.0 | v0.0.45 |
| Devicons | devicons/devicon | MIT | v2.17.0 |
| Font Awesome | FortAwesome/Font-Awesome | CC BY 4.0 | v6.5.1 |
| Font Awesome Extension | AndreLZGava/font-awesome-extension | MIT | v0.0.3 |
| Material Design Icons | Templarian/MaterialDesign-Font | Apache 2.0 | 2022-10-06 |
| Octicons | primer/octicons | MIT | v18.3.0 |
| Pomicons | gabrielelana/pomicons | SIL OFL 1.1（RFN） | v1.001 |
| Powerline Symbols | powerline/powerline | MIT / Free License（上游未明確單一授權，見 LICENSE 檔） | ~2013 |
| Powerline Extra Symbols | ryanoasis/powerline-extra-symbols | MIT | v1.200 |
| IEC Power Symbols | jloughry/Unicode | MIT | 2023-02-20 |
| Weather Icons | erikflowers/weather-icons | SIL OFL 1.1 | v2.0.10 |
| Seti-UI + extraglyphs（基本集合，由 font-patcher 內建） | jesseweed/seti-ui | MIT | v0.8.1 |
| Courier Prime（拉丁） | Courier Prime Project | OFL 1.1 | 2015 |

- 完整上游授權表（含各集合版本與作者）見 `cache/tools/nerd-fonts/license-audit.md`（由
  `greenmystery nerd` 稀疏 clone 時取得，未進 repo；發布前可把摘要併入本文件）。

### 程式碼（`src/`、`tests/`、`scripts/`）

MIT License（`LICENSE.code`）。若未來含 Nerd 圖示，其輪廓已經包含在上游圖示檔中
（OFL/MIT/CC BY 4.0/Apache 2.0/CC BY-SA 4.0 等）——所以 Nerd 變體的「全部」 =
OFL 1.1 + 各圖示上游授權的交集；單獨使用者應在分發前清楚標注此混合集合。

### 其他來源（非字形）

| 項目 | 授權 |
|---|---|
| `otfcc` 0.10.4 | Apache 2.0（由 `cache/tools/src/otfcc-0.10.4/LICENSE` 內嵌） |
| `ideohint` 1.17.4 | MIT |
| `zi2zi-JiT`（可選，本專案不預設安裝） | MIT（Chen / Yuchen Tian） |
| `font-patcher`（nerd-fonts） | MIT（ryanlmcintyre） |
| `potrace`（若用於回灌種子字形） | GPL v2 |
| `data/seeds/*.png` 與 `manifest.jsonl` | 本專案生成；結構源為 OFL 作品；不作為額外專利/商標 |

## 建議上傳 GitHub 前的動作

1. `LICENSE.code`：保留 MIT（含專案版權）。
2. `LICENSE.font`：保留 OFL 1.1 摘要與 Noto 版權說明（已存在）。
3. `NOTICE`：保留每個來源的版權與授權摘要（見 `NOTICE`）。
4. `.gitignore`：`cache/styled*.ttf`、`dist/*.ttf`、`run/` 等一律不進版本控制。
5. 在 README 與 LICENSE 檔案中清楚註明：**主字型 = OFL 1.1；Nerd 變體 = OFL 1.1 + 各圖示上游授權**。
6. 若未來要重新散布 Nerd 變體，請於發布說明中列明「包含 Nerd Fonts 圖示，部分為 CC BY 4.0/Apache 2.0/MIT/OFL 1.1，詳見上游來源與 `NOTICE`」。

> ⚠️ 注意：Nerd 變體與主 `dist/GreenMysteryMonoTC-Regular.ttf` 不應用同一聲明方式；
> 混合授權的字型不能冒充單一 OFL 作品。
