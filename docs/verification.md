# 驗證記錄（2026-12-24）

在 Omarchy 上完成一次端到端建置：

- 結構源：NotoSerifTC[wght].ttf（GF 版）+ NotoSerifCJK-Regular.ttc 全字集補字（U+7232 等 12,495 字）。
- 風格：wght=470，sx=0.985 / sy=0.96；全形 1000 / 半形 500；post.isFixedPitch=1；panose 9。
- 產出：`dist/GreenMysteryMonoTC-Regular.ttf`（19.7 MB, 22,453 glyphs）與 `.otf`（40 MB, CFF）。
- 等寬驗證：latin_all_half=True（ASCII 全為 500）、cjk_all_full=True。
- 傳承字形：青→靑、既→旣、為→爲（`cmap` 指向同一字形）。
- 原生 fontconfig：spacing=90（DUAL，omarchy 視為等寬）；使用 `dist/fonts.conf` 時 fc-match 回報 100。
- 1× 截圖：18/21 px 文本與字元總表已產出，含墨水寬度/行高報告。
- pytest：5 passed（等寬比例、傳承字形、GBK 簡體覆蓋、簡體獨立輪廓、lsb=xMin）。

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
