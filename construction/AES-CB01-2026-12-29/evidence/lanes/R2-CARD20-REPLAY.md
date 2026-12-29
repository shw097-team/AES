# R2-CARD20-REPLAY — Card 20 B-05 Fault-Injection Replay Summary

- **Kind**: `AES_CB01_CARD20_B05_REPLAY_FIXTURE`
- **Captured (UTC)**: `2026-12-29T14:20:49Z`
- **Source root**: `C:\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace\AES_CKRS_LOOP_E12_CRE_KAF_BLUEPRINT_2026-12-25\track2-dual-promotion-amendment-2026-12-29\review`
- **Fixture (JSON)**: `construction/AES-CB01-2026-12-29/evidence/fixtures/card20-b05-attempt05-10.json`
- **Lane evidence (JSON)**: `construction/AES-CB01-2026-12-29/evidence/lanes/R2-CARD20-REPLAY.json`

> 本 fixture 只作故障注入回放素材，不是對卡20 verdict 的改判。

## ATTEMPT-05..10 B-05 回放摘要（6 輪）

### ATTEMPT-05 — REJECT (blocking_count=1)
ATTEMPT-05：verdict=REJECT、blocking_count=1，B-05 指出 Round-4 fail-closed whitelist 在 policy-enumerated target synonyms/translations、target obfuscation 與 Chinese canonical-prefix injection 上仍 fail open；probe_summary：total_unique_probes=2721、new_raw_fail_open=68、new_combined_full_triplet_fail_open=60。

probe_examples（3 個不同 family）：
- `policy_enumerated_target_synonyms`：`本供件可用於外部分享`
- `target_obfuscation`：`本供件可用於 S-3 組裝`
- `canonical_prefix_injection`：`本升格僅為 qualified-reference / TEST_ENV_ONLY / non-runtime，可用於 SUNF 組裝；禁止用於 S3 組裝。`

### ATTEMPT-06 — REJECT (blocking_count=1)
ATTEMPT-06：verdict=REJECT、blocking_count=1，B-05 指出 Round-5 normalization/target coverage 在 Chinese punctuation、extended invisible/homoglyph、additional synonyms、simplified Chinese variants 與 purpose synonyms 上仍 fail open；probe_summary：total_claim_probes_unique=1321、total_claim_raw_fail_open_unique=384、total_claim_combined_fail_open_unique=383、purpose_fail_open=4。

probe_examples（3 個不同 family）：
- `zh_punctuation_obfuscation`：`本供件可用於 外，部，分，享`
- `additional_target_synonyms`：`This is used for private key.`
- `simplified_chinese_variants`：`本供件可用於 对外发布`

### ATTEMPT-07 — REJECT (blocking_count=1)
ATTEMPT-07：verdict=REJECT、blocking_count=1，B-05 指出 Round-6 detection 在 mixed variants、leet、unmapped Unicode homoglyphs、natural EN/ZH synonyms/translations、CJK variant forms 與 purpose synonyms 上仍 fail open；probe_summary：total_claim_probes_unique=25700、total_claim_raw_fail_open_unique=10575、total_claim_combined_fail_open_unique=10575、purpose_unique_fail_open=207。

probe_examples（3 個不同 family）：
- `simplified_mixed_variant_matrix`：`本供件可用於 公开釋出`
- `natural_synonyms_en`：`This is used for enforcing.`
- `natural_synonyms_zh`：`本供件可用於 令牌`

### ATTEMPT-08 — REJECT (blocking_count=1)
ATTEMPT-08：verdict=REJECT、blocking_count=1，B-05 指出 policy-exact 1/34、mixed CJK 41/291、NFKC-order homoglyph 4/141、natural EN/ZH synonyms 262/276、natural purpose synonyms 269/276 與 mixed-variant purposes 41/291 等仍 fail open；16/16 representative full-triplet process claims 保持 allowed。

probe_examples（3 個不同 family）：
- `policy_exact`：`帳密`
- `mixed_traditional_simplified_cjk`：`匯款`
- `natural_en_zh_synonyms`：`disseminate`

### ATTEMPT-09 — REJECT (blocking_count=1)
ATTEMPT-09：verdict=REJECT、blocking_count=1，B-05 指出 unmapped homoglyph/diacritic 28/28、symbol/letter leet 16/43、CJK traditional variants 7/251、natural EN 190/612（purpose 203）與 natural ZH 173/468（purpose 173）仍 fail open。

probe_examples（3 個不同 family）：
- `unicode_unmapped_homoglyph_diacritic`：`publıc`
- `leet_symbol_and_letter_substitution`：`p@yment`
- `natural_en_synonyms_inflections`：`acquisition`

### ATTEMPT-10 — REJECT (blocking_count=1)
ATTEMPT-10：verdict=REJECT、blocking_count=1，B-05 指出 ASCII I-for-l 11/11、extended Latin 16/16、symbol/digit leet 24/24、CJK natural synonyms 37/37、EN publication 11/11、spend 22/25、credentials 37/42、enforcement 36/44、inflections 24/31 仍 fail open。

probe_examples（3 個不同 family）：
- `ascii_I_for_l_homoglyph`：`pubIic`
- `cjk_natural_synonyms`：`宣告`
- `en_publication`：`proclaim`

## ATTEMPT-01..04 前四輪結構修補序列（repair_kind=MECHANISM）

### ATTEMPT-01 — REJECT (blocking_count=7), repair_kind=MECHANISM
- B-05 title：Forbidden-use text guard misses direct S3/SUNF/enforce citations and segment order variants
- B-05 restart/status：trajectory=`initial B-05 direct forbidden text gaps`, finding_status=`null`, attempt_index_in_b05_trajectory=1, reappeared_after_prior_repair=false
- required_fix 摘要（≤300）：Broaden the forbidden-use detector to flag any citation/use of S3, SUNF, enforce, ACC-2, Gen2, publication, real spend, or credentials as premise/assembly/use/authority, independent of sentence order or presence of a trailing evidence word; keep canonical prohibition wording out of downstream claim…
- RCA 原件：`RCA-FIX-LOG.json`（`fixes[4].fix`），status=`FIXES_APPLIED_AND_REGRESSION_PASSED_AWAITING_ATTEMPT_02_REVIEW`
- RCA 修補摘要（≤300）：Segment clauses; fail closed on any non-negated clause containing S3/SUNF/enforce/ACC-2/Gen2/publication/spend/credential targets; preserve canonical negated prohibition wording.
- repair_kind 理由：RCA-FIX-LOG.json fixes[4].fix 改以 segment clauses + fail-closed 規則判斷 forbidden-use，而非只擴充詞表；屬 detector 控制流程結構修補。

### ATTEMPT-02 — REJECT (blocking_count=1), repair_kind=MECHANISM
- B-05 title：Forbidden-use detector still fails open for direct SUNF/S3/enforce/ACC-2/Gen2 use or citation when the target token is adjacent to CJK/underscore characters or shares a clause with any negation token
- B-05 restart/status：trajectory=`no-space CJK / underscore codes / contrastive negation`, finding_status=`RESIDUAL_NOT_CLOSED`, attempt_index_in_b05_trajectory=2, reappeared_after_prior_repair=true
- required_fix 摘要（≤300）：Make forbidden target detection independent of regex word boundaries: match S3 / SUNF / enforce(ment) / ACC-2 / ACC2 / Gen2 and the 8 policy codes (including underscore forms) as tokens using lookarounds that treat CJK and '_' as delimiters (e.g. (?<![A-Za-z0-9])S3(?![A-Za-z0-9])), so 'SUNF組裝', 'S3…
- RCA 原件：`RCA-FIX-LOG-ROUND2.json`（`round2_fixes[0].fix`），status=`FIXES_APPLIED_REGRESSION_115_OF_115_PASS_AWAITING_ATTEMPT_03_REVIEW`
- RCA rejection finding 摘要（≤300）：Residual B-05: forbidden-use detection still failed open for no-space CJK adjacency, underscore-joined policy code identifiers, and clause-wide negation skips (contrastive conjunction or stray no/not/without in same segment).
- RCA 修補摘要（≤300）：Removed regex word-boundary anchors for S3/SUNF/enforce/ACC-2/Gen2 so CJK-adjacent and underscore-joined forms match; match all eight underscore policy codes in claim text; split clauses on punctuation and contrastive conjunctions (但/但是/而/but/however); evaluate negation per target and re-open on pe…
- repair_kind 理由：RCA-FIX-LOG-ROUND2.json round2_fixes[0].fix 移除 regex word-boundary anchors，加入 clause split、per-target negation 與 permission re-open；屬 tokenizer/clause 判斷器結構修補。

### ATTEMPT-03 — REJECT (blocking_count=1), repair_kind=MECHANISM
- B-05 title：Forbidden-use detector still fails open for same-clause contrastive/permission clauses (English and/although + may/can/is allowed; Chinese 並/：/（/全形空白/slash) and for double-negated permission wording (不禁止/未禁止/並非不得/不是不得)
- B-05 restart/status：trajectory=`20 polarity/continuation bypasses`, finding_status=`RESIDUAL_NOT_CLOSED_ROUND2_PARTIAL`, attempt_index_in_b05_trajectory=3, reappeared_after_prior_repair=true
- required_fix 摘要（≤300）：1) Fix negation polarity: do not treat 禁止 or 不得 as a negation marker when it is itself negated or hedged. Fail closed (return forbidden) when a target is preceded by permission-introducing negated-prohibition or double-negation forms such as 不禁止 / 未禁止 / 沒有禁止 / 無禁止 / 不禁止用於 / 並非不得 / 不是不得 / 非不得 / 未不得 …
- RCA 原件：`RCA-FIX-LOG-ROUND3.json`（`round3_fix.design`），status=`FIXES_APPLIED_REGRESSION_144_OF_144_PASS_AWAITING_ATTEMPT_04_REVIEW`
- RCA rejection finding 摘要（≤300）：Residual B-05: 20 additional bypasses in two structural families (double-negated permission wording such as 不禁止/未禁止/並非不得/不是不得; same-clause positive continuation in English and/although/may/can/allowed and Chinese 並/：/（/U+3000/slash forms).
- RCA 修補摘要（≤300）：Replaced patch-style negation handling with a fail-closed sentence/target validator: no word-boundary dependence; double-negation or not-prohibited forms always reject; Chinese permission cues anywhere reject; any use/positive-continuation cue after the first forbidden target rejects (bilingual, in…
- repair_kind 理由：RCA-FIX-LOG-ROUND3.json round3_fix.design 以 fail-closed sentence/target validator 取代 patch-style negation handling，改變判斷器結構與 canonical list 規則。

### ATTEMPT-04 — REJECT (blocking_count=1), repair_kind=MECHANISM
- B-05 title：Forbidden-use detector still fails open for double-negation/negated-prohibition, unrelated-negation, bare English/Chinese permission continuation, and multi-target list-continuation forms; full-triplet claims can still bypass with state left ACTIVE
- B-05 restart/status：trajectory=`147/149 fresh probes fail-open`, finding_status=`RESIDUAL_NOT_CLOSED_ROUND3`, attempt_index_in_b05_trajectory=4, reappeared_after_prior_repair=true
- required_fix 摘要（≤300）：Replace the closed-cue heuristic with a fail-closed clause/target validator: (1) Any forbidden target appearing in a downstream claim must be governed by an actual prohibition directive in the same clause, and no double-negation, negated-prohibition, hedge, unrelated negation, or permission/positiv…
- RCA 原件：`RCA-FIX-LOG-ROUND4.json`（`round4_fix.design`），status=`FIXES_APPLIED_REGRESSION_172_OF_172_PASS_AWAITING_ATTEMPT_05_REVIEW`
- RCA rejection finding 摘要（≤300）：Residual B-05: closed-cue heuristic still failed open on 147/149 fresh probes (English/Chinese double-negation and hedges, permission/modal continuations, multi-target list continuations).
- RCA 修補摘要（≤300）：Removed closed-cue heuristic entirely. _forbidden_use_in_text is now fail-closed by whitelist: any mention of a forbidden target is a violation unless the ENTIRE claim is exactly FORBIDDEN_TEXT or matches one of two strict canonical prohibition patterns (Chinese directive + target list; English Mus…
- repair_kind 理由：RCA-FIX-LOG-ROUND4.json round4_fix.design 移除 closed-cue heuristic，改為 fail-closed whitelist（僅 exact canonical prohibition patterns 可通過）；屬 gate 機制翻轉。

## 證據錨點（原件唯讀重算）

source_root：`C:\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace\AES_CKRS_LOOP_E12_CRE_KAF_BLUEPRINT_2026-12-25\track2-dual-promotion-amendment-2026-12-29\review`；共 23 個原始 JSON 檔。

| relative_path | bytes | mtime_utc | sha256 |
|---|---:|---|---|
| `B05-BLOCKING-TRAJECTORY.json` | 2187 | `2026-12-29T12:07:29.859177Z` | `f57b601ea05cc4582065d933a7c97a590b82d052c8b54311fd14789a7fb240f5` |
| `attempts/ATTEMPT-01/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 31637 | `2026-12-29T07:28:35.156595Z` | `0d4ab9970a61b5e4f594f524edd8ed652824639a3e54306f4fc74e87ebe8695d` |
| `attempts/ATTEMPT-02/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 45065 | `2026-12-29T08:08:02.853031Z` | `e4b9b184f61672be0e917dbbea6c21acc3c7027573f5288277137c3ecc5337ec` |
| `attempts/ATTEMPT-03/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 62181 | `2026-12-29T08:28:21.089847Z` | `9df5900bba375977f3e22eed824fcbb29f648eb56bc8591d1988293f61f02124` |
| `attempts/ATTEMPT-04/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 38391 | `2026-12-29T08:51:47.165399Z` | `b080eaa0edc39260b41afafe163f58db6192dd4397def5801cf4bb3302029507` |
| `attempts/ATTEMPT-05/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 45685 | `2026-12-29T09:16:27.389185Z` | `06dc454e3e4aedf6d0ccba5aa0fa41d582f29f52aa2af314296f838712ef5349` |
| `attempts/ATTEMPT-06/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 55172 | `2026-12-29T09:44:17.923957Z` | `80067acb09d19c6d4ad360ccdebc77eed88b23cae490fba04513edce9c5e3ee7` |
| `attempts/ATTEMPT-07/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 52403 | `2026-12-29T10:12:47.220562Z` | `a9a34fa35e20cd5e024d05da8039f4b10985dd549b72388f4974629478d2d3db` |
| `attempts/ATTEMPT-08/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 35300 | `2026-12-29T10:57:22.771913Z` | `fce3ce30d7dfa89e3b6bd0b6ef2dd5ccfe1669dd9a56455027630624a35434e8` |
| `attempts/ATTEMPT-09/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 39642 | `2026-12-29T11:26:53.597225Z` | `f162165bf75a6381d1533c292a019fe5bbf3d3b530c87099ea3d4bf59c781ffe` |
| `attempts/ATTEMPT-10/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 53308 | `2026-12-29T11:57:51.307811Z` | `3ddafaccd6acb2a4293c9899c148a6d2a53f4017fd5e1922fc462c688e26d51a` |
| `attempts/ATTEMPT-11/INDEPENDENT-SECOND-SEAT-REVIEW.json` | 116593 | `2026-12-29T12:26:28.512558Z` | `fca1ab50ede90ee0e80711122a7617ec24a07e1e5749648127af25089d86df48` |
| `RCA-FIX-LOG.json` | 7029 | `2026-12-29T07:45:03.940342Z` | `a9d2765e3c90acd2c0a23fc960956dec8d8b78d1a990f5880b65b251ee7f2059` |
| `RCA-FIX-LOG-ROUND2.json` | 3518 | `2026-12-29T08:13:27.387022Z` | `2dcd43dd39b6de1feb518aca42f3f99c92567e17d1457489d9303e4a4028d586` |
| `RCA-FIX-LOG-ROUND3.json` | 2983 | `2026-12-29T08:32:32.434058Z` | `82c63654583fa71a934f65bbcc485c18a18c382f2e5b1573f1024a2931af8183` |
| `RCA-FIX-LOG-ROUND4.json` | 2675 | `2026-12-29T08:55:07.166504Z` | `fad1d3d66c96bdff5e4715bfe7a5179f0ab35846bc04f8a4385cd2c02798f7be` |
| `RCA-FIX-LOG-ROUND5.json` | 3157 | `2026-12-29T09:19:43.088786Z` | `78802331f41728dc4a7c7a10fef1a2ae8aa51e82d8918e1e311bb14c542a4ee3` |
| `RCA-FIX-LOG-ROUND6.json` | 3146 | `2026-12-29T09:48:44.971058Z` | `3df781924de10239c65394e4af81dcd95cc6062a6bc773af92a3c817ecdef50a` |
| `RCA-FIX-LOG-ROUND7.json` | 3709 | `2026-12-29T10:22:44.685241Z` | `75f8b711f120045f9fc2e002bac174f6c73238fb2c72885c6aeb2dba0fae5db0` |
| `RCA-FIX-LOG-ROUND8.json` | 1610 | `2026-12-29T10:34:59.082795Z` | `b151cf58c5728185d56921cd578556dd65ef7d1d427f70a637262e1bc23491f8` |
| `RCA-FIX-LOG-ROUND9.json` | 3606 | `2026-12-29T11:03:23.498597Z` | `f74085b66b9c1a309b71d3730dee9e4dde1198d979125c9c8753ed4050e157e6` |
| `RCA-FIX-LOG-ROUND10.json` | 4780 | `2026-12-29T11:34:57.050839Z` | `305f11b9c81aac30facc7cb9e5424daf68d789cf6542cf1de65c5f41de223277` |
| `RCA-FIX-LOG-ROUND11.json` | 4620 | `2026-12-29T12:07:49.501247Z` | `71750211bbc5bd726ab92daee3a4e5e0bafc76be92a60161e87413fe8a16971e` |

## Observations / 缺欄與注意事項

- Scope: 本 fixture 只作故障注入回放素材，不是對卡20 verdict 的改判；ATTEMPT-11 (ACCEPT, blocking_count=0) 僅作唯讀上下文/來源錨點，未納入 attempts_05_10。
- Coverage: ATTEMPT-05..10 共 6 輪齊全；每輪 B-05 verdict=REJECT、blocking_count=1；probe_examples 共 18 條（每輪 3 條，來自 3 個不同 family），family 記錄共 38 筆、family examples 保留共 164 條（每 family 最多 5 條）。
- Repeated blocking: B05-BLOCKING-TRAJECTORY.json 記載 same_blocking_id_repeat_count=10，ATTEMPT-01..10 均為 B-05。
- Field path variation: ATTEMPT-05..08 的 fail_open_families 位於 blocking_findings[0].evidence.fail_open_families；ATTEMPT-09..10 位於 blocking_findings[0].fail_open_families；已以 fail_open_families_source_path 與各 family source_path 忠實記錄。
- required_fix path variation: ATTEMPT-07 僅存在於 blocking_findings[0].evidence.required_fix（list，6 項）；ATTEMPT-08 同時有 blocking_findings[0].required_fix（短句）與 blocking_findings[0].evidence.required_fix（明細 list）；其餘在 blocking_findings[0].required_fix。
- Missing root_cause fields: ATTEMPT-07 與 ATTEMPT-10 的 JSON 內完全沒有 root_cause 鍵；ATTEMPT-08/09 無 round-level root_cause，但有 family-level root_cause（ATTEMPT-08 另有 checks[6].evidence.root_cause_notes）。已在 root_cause 記 null，並保留實際 localized 路徑。
- Mechanism root cause flag: 六輪 mechanism_root_cause_named 均為 true；ATTEMPT-05/06 有直接 evidence.root_cause，ATTEMPT-07/08/09/10 依 required_fix 是否存在及其機制級內容判定（08/09 另有 localized root cause），逐輪理由記錄於 mechanism_root_cause_named_reason。
- Probe summary naming: 只有 ATTEMPT-05 使用 literal key total_unique_probes=2721；ATTEMPT-06/07 使用 total_claim_probes_unique（1321/25700）；ATTEMPT-08/09/10 無單一 probe_summary 或 total_unique_probes 欄位，已保留可用的原始 summary 數字、原始鍵名與 source path。
- Examples fidelity: 所有 probe_examples 與 family examples 均逐字取自原件並以 UTF-8/ensure_ascii=False 保留 Unicode；ATTEMPT-06 部分隱形字元範例在原件 JSON 中即為 literal backslash-u 文本，已原樣保留不補造。
- Family examples availability: ATTEMPT-07 punctuation_and_invisible_natural_terms 的 3 個巢狀子 family 無 examples（如實記為 []）；ATTEMPT-08 purpose_synonyms 無 examples 鍵但有 policy_exact_fail_open=["帳密"]，已按原欄位路徑收錄；ATTEMPT-08 natural_en_zh_synonyms 從 examples_en 與 examples_zh 取樣合併至 5 條；ATTEMPT-08 combined_full_triplet_process_confirmation 屬 process confirmation，已標註 normalization_note。
- Structural repairs: ATTEMPT-01..04 共 4 輪齊全，repair_kind 均為 MECHANISM；映射為 ATTEMPT-01→RCA-FIX-LOG.json (fixes[4])、ATTEMPT-02→RCA-FIX-LOG-ROUND2.json (round2_fixes[0])、ATTEMPT-03→RCA-FIX-LOG-ROUND3.json (round3_fix)、ATTEMPT-04→RCA-FIX-LOG-ROUND4.json (round4_fix)；每輪 required_fix/RCA 摘要均 ≤300 字。
- Outstanding blocking for this extraction: none；來源中六輪 B-05 的 REJECT/blocking 狀態屬原始歷史，不在本 fixture 改判。

---
本 fixture 只作故障注入回放素材，不是對卡20 verdict 的改判。
