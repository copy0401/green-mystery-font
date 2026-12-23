#!/bin/bash
# 微調說明：拉丁字母在 12px 擠在一起的問題已修復。
# 根因：latin_condense 先前把字形畫到未變換的 pen 上（glyph.draw(pen,glyf)），
# 應為 glyph.draw(tr,glyf) —— 已修正於 src/greenmystery/style.py。
# 重建：
#   make style && make build && greenmystery install --alias
# 或單一指令：
#   greenmystery build && greenmystery install --alias
# foot 生效：
#   foot 設定 font=青玄明體 Mono TC:size=12 即可；如需確認：fc-match 'GreenMystery Mono TC'
