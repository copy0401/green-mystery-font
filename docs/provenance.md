# 字型來源與原創性

- 所有字形外框均來自 **Noto Serif TC / Noto Serif CJK TC**（SIL OFL 1.1，
  版權 2014–2024 Adobe Systems Incorporated，http://www.adobe.com/）。
- 本專案**未掃描、未複製**新細明體（PMingLiU）或任何受版權字型的輪廓；
  PMingLiU 僅作為「螢幕優化明體」的風格參考（橫細豎粗、三角襯線、小字可讀性）。
- 轉換方式：
  1. `source.py`：wght=470 實體化 + 全字集補字（例：U+7232 爲）+ 傳承字形對照。
  2. `style.py`：等寬化（500/1000）＋非等向縮放（sx=0.985, sy=0.96）＋行高。
  3. `hint.py`：ideohint 12–24ppem（otfccdump→hint→instruct→apply→build）。
  4. `build.py`：subset + 命名 + FontForge CFF 輸出。
- 因此成品屬於 OFL 1.1 的衍生字型，附原作者版權；命名不使用「Noto」。
