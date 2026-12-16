V37.8 圖片收集工具版（尚未完成圖片下載）
將 scripts/collect_move_icons.py 與 .github/workflows/collect-move-icons.yml 上傳至 GitHub 原專案。
Actions > Collect move icons > Run workflow。完成後下載 Artifacts 的 move-icons-and-report。
其中 assets/moves/ 可直接合併到原專案；move-icon-report.json 列出成功及缺失。
若有缺失，工作流程會標示失敗但仍保留已取得圖片及報告。不得視為完整版本。
圖片驗證包含可解碼及尺寸；不等於人工確認圖案與技能完全相符。來源候選網址仍需實際執行驗證。
現有 app.js 已優先讀取 assets/moves/ 下的同名 PNG，無須更改紀錄儲存方式。
