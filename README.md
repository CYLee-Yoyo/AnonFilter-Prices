# AnonFilter Prices

[AnonFilter](https://github.com/CYLee-Yoyo/AnonFilter) 的獨立白裝基底行情庫。

- 資料來自 [POE2WAY](https://www.poe2way.com/market/bases) 的 Conquerors of Wraeclast 一般白裝刊登統計，並非實際成交紀錄。
- GitHub Actions 預定於每日台灣時間 00、04、08、12、16、20 時的第 17 分執行。來源資料日與抓取時間可能不同。
- `bases.json` 是追蹤清單。`prices.json` 包含 UTC 抓取時間、7 日與 14 日的報價及獨立簽章。兩個期間可能回傳相同數據。
- 每個基底依序列出物等 75–79、80、81、82 的 [崇高石中位數, 刊登筆數]。null 表示缺值。
- 資料檢查失敗時保留上一份行情。[查看執行紀錄](https://github.com/CYLee-Yoyo/AnonFilter-Prices/actions/workflows/prices.yml)。

