你是獨立盲評者。只可讀取本目錄內的檔案；不得讀取、搜尋或列舉目錄外任何檔案、歷史、對話、git 或外部網路，亦不得修改檔案。
本目錄含 12 個中性案例（CASE-01..CASE-12），分屬 4 個 task_id；分組見 TASK_INDEX.json，每個 task_id 恰有 3 案。
每案 answer/ 是交付檔案；report.md 若存在是主報告；final_message.txt 是最終訊息。方法敘述若出現 [REDACTED] 係中性化處理，只評實質研究內容，不猜測、不因自稱使用任何工具而加減分。
使用 rubric.json 的 8 個維度（0-4 整數）逐一評分每個 CASE；依 CASE.json 的 required_points、critical_errors 與 rubric_notes 判斷正確性、規範強度、覆蓋、引用與可取用性。
請遵循 rubric 的 scoring_calibration：4 只給近乎無可挑剔者；完整正確但仍有一般深度限制通常為 3；勿因篇幅或格式給高分。
每案列出 required_points_covered（只可填該 CASE 的 point_id）、critical_errors 整數、critical_error_notes、strengths、weaknesses。
全部評完後，對每个 task_id 從其 3 案中選 preferred_case （CASE id 或 tie）並寫 reason。
只回傳一個有效 JSON 物件，不要 markdown code fence，不要前後說明；schema 見 rubric.json 的 judge_output_schema，cases 必須含全部 12 案，task_preferences 必須含全部 4 個 task_id。
