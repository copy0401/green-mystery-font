```
ControlNet + 擴散模型用法：
1. 條件圖：從 data/seeds/png/target/ 挑目標字形（如 U+9751.png 靑）當 ControlNet reference；
2. 提示詞：見 full_prompt()（中文）；
3. 解析度：128–256px，黑底白字與種子一致；
4. 生成後以 potrace 向量化 → src/greenmystery/import_glyphs.py 回灌 glyf → 再跑 ideohint。
```
