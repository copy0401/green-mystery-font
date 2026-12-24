# 驗證記錄（2026-12-24）

在 Omarchy 上完成一次端到端建置：

- 結構源：NotoSerifTC[wght].ttf（GF 版）+ NotoSerifCJK-Regular.ttc 全字集補漢字（U+7232 等 12,495 字）+ KR face 補諺文（11,531 字形）。
- 風格：wght=470，sx=0.985 / sy=0.96；全形 1000 / 半形 500；post.isFixedPitch=1；panose 9。
- 產出：`dist/GreenMysteryMonoTC-Regular.ttf`（30.8 MB, 34,304 glyphs）與 `.otf`（68.7 MB, CFF）；Nerd Fonts 變體 `dist/GreenMysteryMonoTCNerdFont-Regular.ttf`（33.1 MB, 44,916 glyphs）。
- 等寬驗證：latin_all_half=True（ASCII 全為 500）、cjk_all_full=True；半形 418 cps / 全形 33,172 cps。
- 傳承字形：青→靑、既→旣、為→爲（`cmap` 指向同一字形）。
- 原生 fontconfig：spacing=90（DUAL，omarchy 視為等寬）；使用 `dist/fonts.conf` 時 fc-match 回報 100。
- 1× 截圖：18/21 px 文本與字元總表已產出，含墨水寬度/行高報告。
- pytest：9 passed（等寬比例、傳承字形、GBK 簡體覆蓋、簡體獨立輪廓、lsb=xMin、日文假名、韓文諺文、Nerd 圖示/名稱/原字形與 hint 保留）。

## 12px 拉丁擠字微調（2026-12-24）

- 根因：`latin_condense` 把字形畫到未變換的 `pen`（`glyph.draw(pen, glyf)`），
  水平縮放實際未生效 → 大寫 A=704、W=1042 等原始寬度塞進 500 格，12px 時互相重疊。
- 修復：改為 `glyph.draw(tr, glyf)`（tr 為 TransformPen），並加入目標寬度因子：
  大寫 0.60 / 數字 0.78 / 小寫 0.72 / 標點 0.60，縮放後重新對稱置中。
- 結果：A 704→300、W 1042→300、m 915→360、0 471→390；側軸對稱。

## 拉丁粗細一致化（2026-12-24）

量測（200px 渲染主豎筆寬）發現 I=20px、J=15px，明顯比其他字母（8–12px）粗，
因 I/J 無斜筆/橫筆稀釋、水平壓縮影響最小。調整：

- `latin_condense` 對 I/J 用更小的目標寬度因子（I=0.40、J=0.46），
  使其主豎筆收斂到與 E/F/L/T（10–11px）一致。
- 結果：I 20→13px、J 15→12px；其餘字母維持 8–12px。
- 不影響 2:1 等寬（半形 500 / 全形 1000）與 CJK 字形。

## 簡體中文支援（2026-12-24，修訂）

- 目標：簡體碼位也要顯示「新細明體-like」明體輪廓（非 SC 字形）。
- 做法：簡體碼位直接使用 Noto Serif TC 全字集內建的**明體風格簡體字形**
  （国/学/问/题 等各有獨立簡體輪廓，不轉成繁體）。
- 字集：subset 改為 Big5 全字集 + **GBK 全部 20,902 漢字**（GB2312 + GBK 擴充，
  含 喆/镕/啰/堃/闫 等），CJK 形體一律 TC 明體風格。
- 修復 1（12,495 個補入字形位移）：`merge_full_tc` 把補入字形的 `hmtx` lsb 誤設為
  `UPM-30=970`（與 glyf xMin 不符），FreeType 因此將簡體字形水平右移約 0.93 em，
  看起來像「缺字／破字」。改為 `lsb = glyf xMin`，並在 `apply_style` 末尾 `sync_lsb()`
  全域校正所有字形。
- 修復 2（風格縮放未生效 + 重複縮放）：`scale_glyph` 先前把字形畫到未變換的 `pen`
  （`glyph.draw(pen, glyf)`），sx/sy 實際未套用；改為 `glyph.draw(tr, glyf)`。
  同時修正 `restyle` 對同一字形縮放兩次（CJK 第一次迴圈 + 全形第二次迴圈）與多碼位
  共用字形（青/靑）被縮放多次的問題，改以字形集合各縮一次，並同步 lsb=xMin。

## 拉丁/數字/標點改用 Courier Prime（2026-12-24）

- 拉丁結構源改為 Courier Prime（OFL 1.1，打字機等寬風格），取代原本的 Noto Latin。
- 半形格 500 內置中，advance 固定 500（與 CJK 1000 成 2:1）；不再二次壓窄。
- `latin_from_courier` 同步 `hmtx lsb = xMin`，修正拉丁字形輕微右移。

## 日文缺字補齊（2026-12-24）

- 預設字集 `_charset_big5_l1` 新增 `EXTRA_RANGES`：U+3040–30FF（平假名/片假名，含
  `ー` U+30FC、`・` U+30FB、濁點/半濁點、ヽヾ、ヴ、ヵ、ヶ）、U+31F0–31FF（片假名音標擴充）、
  U+FF01–FF5E（全形表單，含 `～` U+FF5E）、U+FF61–FF9F（半形片假名/半形標點）。
- 驗證：U+3041–30FF 除 Unicode 未定義的 U+3097/3098 外全數涵蓋；全形假名 advance 1000、
  半形片假名 500；組合濁點 U+3099/309A 維持 0 寬（`make_halfwidth_advance` 保留 advance 0）。
- 日文漢字仍用 TC 字形（JIS X 0208 4,376 字全數涵蓋），未另做 JP 字形變體。

## 韓文諺文支援（2026-12-24）

- `source.py::merge_full_kr` 從 `cache/NotoSerifCJK-Regular.ttc` 的 **Noto Serif CJK KR**
  （OFL 1.1）補入 TC VF 缺少的諺文：11,172 音節 + 256 Jamo + 相容 Jamo（共 94）+
  擴充 A/B（29/72）+ 半形諺文（52），合計 11,531 字形（CFF→quadratic、lsb=xMin）。
- 風格層 `normalize_fullwidth_hangul`：KR 原設計 advance 966，水平平移 `(1000-966)/2=17`
  置中到全形格並改 advance=1000，再套用同一 `sx/sy` 風格縮放；半形諺文在 KR face 內
  即為全形輪廓（與相容 Jamo 共用字形），統一當全形處理。
- 結果：全部 11,172 音節 advance=1000、有輪廓；`안녕하세요`/`한국어`/`서울` 等正常顯示；
  12px 與 21px 截圖確認與 CJK 對齊、無重疊。`lsb mismatch 0`。

## Nerd Fonts 變體（2026-12-24）

- 新增 `greenmystery nerd`（`src/greenmystery/nerd.py`、Makefile `nerd` target）：以官方
  `font-patcher` v3.5.1 對主 TTF 執行明確圖示集合（不含 Font Logos）
  `--single-width-glyphs --careful`，輸出獨立檔 `dist/GreenMysteryMonoTCNerdFont-Regular.ttf`；
  主字型不變。圖示集合與上游授權見 `docs/license.md`。
- **不可用 `--mono`**：實測 `--mono` 會把既有 CJK advance 1000 改成 500（破壞 2:1 等寬）；
  `--single-width-glyphs` 只讓新增圖示為單格 500，既有 CJK 1000/拉丁 500 保留。
- 結果：44,916 glyphs（+10,612），BMP PUA 3,580 + Plane 15 6,896 圖示，全部 advance 500、
  有輪廓；**排除授權不明的 Font Logos（unlicensed）**；cmap 新增 format 12 承載 Plane 15；
  既有 33,596 個碼位 0 遺失；取樣 A/中/青/簡/한 輪廓與 hint bytecode 與主字型一致（hint 保留）。
- 後處理：名稱修正為 `GreenMystery Mono TC Nerd Font` / `青玄明體 Mono TC Nerd` /
  `GreenMysteryMonoTCNerdFont-Regular`、ID3=`0.1.0;QJ;GreenMysteryMonoTCNerdFont-Regular`；
  `post.isFixedPitch=1`、`panose.bProportion=9`、`hhea/OS2 880/-120`；修正 fontforge 造成的
  491 個 lsb 差 1，全部 `lsb=xMin`。授權：主字型 OFL 1.1，圖示來源各自授權（見
  `docs/license.md`）。
