# 授權說明（LICENSE 規劃）

## 這個字體應該設成哪個授權？

**字型（`GreenMystery Mono TC-Regular.ttf/.otf`）：SIL Open Font License 1.1（OFL 1.1）。**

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

### 程式碼（`src/`、`tests/`、`scripts/`）

MIT License（`LICENSE.code`）。

### 其他來源（非字形）

| 項目 | 授權 |
|---|---|
| `otfcc` 0.10.4 | Apache 2.0（由 `cache/tools/src/otfcc-0.10.4/LICENSE` 內嵌） |
| `ideohint` 1.17.4 | MIT |
| `zi2zi-JiT`（可選，本專案不預設安裝） | MIT（Chen / Yuchen Tian） |
| `potrace`（若用於回灌種子字形） | GPL v2 |
| `data/seeds/*.png` 與 `manifest.jsonl` | 本專案生成；結構源為 OFL 作品；不作為額外專利/商標 |

## 建議上傳 GitHub 前的動作

1. `LICENSE.code`：保留 MIT（含專案版權）。
2. `LICENSE.font`：保留 OFL 1.1 摘要與 Noto 版權說明（已存在）。
3. `NOTICE`：保留每個來源的版權與授權摘要（見 `NOTICE`）。
4. `.gitignore`：`cache/styled*.ttf`、`dist/*.ttf`、`run/` 等一律不進版本控制。
5. 在 README 與 LICENSE 檔案中清楚註明：**字型 = OFL 1.1；程式碼 = MIT**。
