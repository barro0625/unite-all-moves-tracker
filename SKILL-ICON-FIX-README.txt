# 技能圖示顯示修正說明

基準：使用者本次上傳的 unite-all-moves-tracker-2-main 專案。

## 已確認的根因
- pokemon.json 共列出 102 隻寶可夢。
- pokemon.json 的 moveIcons 只有 24 隻寶可夢具有技能英文名稱對照。
- app.js 的技能圖示網址由 Unite-DB 資料夾 + moveIcons 英文名稱組合；沒有對照時，會退回依英文名稱及技能名稱猜測 Bulbagarden 檔名。
- 這兩種外部網址只要檔名不一致、資源移動或外部主機拒絕請求，就會造成部分圖示無法顯示。

## 本次修改
- 保留既有 Unite-DB 與 Bulbagarden 兩段圖片來源，不改動技能資料、技能名稱或勝利紀錄。
- 圖片載入失敗時，先嘗試第二來源；第二來源也失敗時，改顯示該技能名稱首字的可存取替代圖示，不再留下破圖或空白。
- 加入 `decoding="async"`、`referrerpolicy="no-referrer"`，並保留 lazy loading。
- 替代圖示會帶有技能名稱的 aria-label 與 title。
- 未經驗證的外部圖片網址不會被宣稱為已修復或已本地化。

## 尚未完成的工作
本修正版改善「圖片載入失敗時的呈現」，但沒有憑空補造缺失的 78 隻寶可夢技能圖片網址。若要讓所有技能都顯示官方技能美術，需要逐一取得並驗證正確圖片資產，再納入本地 assets/skills。此 ZIP 不包含未經確認的圖片。

## 檢查
- app.js：Node.js 語法檢查通過。
- pokemon.json：JSON 解析通過。
- 寶可夢數量：102。
- moveIcons 覆蓋數：24。
