# 驗證記錄（2026-12-24）

在 Omarchy 上完成一次端到端建置：

- 結構源：NotoSerifTC[wght].ttf（GF 版）+ NotoSerifCJK-Regular.ttc 全字集補字（U+7232 等 12,495 字）。
- 風格：wght=470，sx=0.985 / sy=0.96；全形 1000 / 半形 500；post.isFixedPitch=1；panose 9。
- 產出：`dist/GreenMysteryMonoTC-Regular.ttf`（7.0 MB, 14,588 glyphs）與 `.otf`（25 MB, CFF）。
- 等寬驗證：latin_all_half=True（ASCII 全為 500）、cjk_all_full=True。
- 傳承字形：青→靑、既→旣、為→爲（`cmap` 指向同一字形）。
- 原生 fontconfig：spacing=90（DUAL，omarchy 視為等寬）；使用 `dist/fonts.conf` 時 fc-match 回報 100。
- 1× 截圖：18/21 px 文本與字元總表已產出，含墨水寬度/行高報告。
- pytest：2 passed（等寬比例、傳承字形）。

## 12px 拉丁擠字微調（2026-12-24）

- 根因：`latin_condense` 把字形畫到未變換的 `pen`（`glyph.draw(pen, glyf)`），
  水平縮放實際未生效 → 大寫 A=704、W=1042 等原始寬度塞進 500 格，12px 時互相重疊。
- 修復：改為 `glyph.draw(tr, glyf)`（tr 為 TransformPen），並加入目標寬度因子：
  大寫 0.60 / 數字 0.78 / 小寫 0.72 / 標點 0.60，縮放後重新對稱置中。
- 結果：A 704→300、W 1042→300、m 915→360、0 471→390；側軸對稱。
