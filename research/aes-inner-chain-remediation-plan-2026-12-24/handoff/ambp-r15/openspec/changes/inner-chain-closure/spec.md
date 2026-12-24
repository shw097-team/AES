# r15 inner-chain closure — additive specification

Normative additive deltas:

## REQ-AES-131 (P0)

PA runtime 可安裝化：PA-ASES Blueprint Compiler 0.6.0 與 FDE Stack 0.5.0（或後續新 SemVer；不得重用或覆寫歷史版本） 的每個可發布 plugin 套件（plugin-dist 與 release bundle/可安裝 ZIP/distribution）必須內含 canonical `src/pa_ases` runtime（或等價已核准 `runtime/pa_ases` / wheel payload）、`runtime.json` 必含 `kind=PA_ASES_PLUGIN_RUNTIME`、`plugin_version`、`build_revision`、`runtime_root`、`runtime_digest`（canonical runtime tree digest；不得用不相容的 runtime_tree_sha256-only schema）、完整 CLI entrypoint 與必要檔案；不得只含 plugin.json/skills/references。canonical plugin-dist 輸出固定 `plugin-dist/<plugin_id>.zip`（新 commit 取代 current pointer；歷史 git bytes/tags 不改），release bundle 可另存版本限定副本。乾淨暫存 HOME、非 workspace cwd、無 PYTHONPATH 或 sibling repo 時，從安裝 artifact 載入 pa_ases.{oirp_v1,compiler_v1,sbb_v1,fde_v1,assure_v1,delivery_v1} 必須成功；建置必須 deterministic、LF 正規化、固定 ZIP timestamp，且不得覆寫已發布歷史 ZIP。Owner=PA-ASES；AES 只消費。

## REQ-AES-132 (P0)

child_runtime 決定性解析與 cache：AES child_runtime 必須依 `core/AES.lock.json` 鎖定的 child version/commit/tree/runtime_digest 與明確 root 優先序解析；禁止 reverse-lexicographic 或目錄名猜測命中舊 0.6.0/metadata-only cache。explicit env 指向無效或錯版 root 必須以 CHILD_RUNTIME_INVALID_ENV fail-closed；多個內容不同的 pinned candidates 必須以 CHILD_RUNTIME_AMBIGUOUS 拒絕；缺 runtime 或缺必要模組必須具名失敗；非 pinned root/ambient site-packages 模組必須拒絕或驅逐；同內容多份 cache 可接受，但不得混用不同 digest 或舊 tree。

## REQ-AES-133 (P0)

CKRS production CLI consumption/__version__：CKRS 0.8.0 production CLI（或後續一致的新 SemVer） 的 register 與 實際命令必須註冊並消費 canonical `ckrs_runtime.knowledge_v1`（含 knowledge-v1 store/retrieval 路徑），不得只被 test 或 AES facade import。`plugin.json` version、runtime `__version__`、release manifest、ZIP 內 plugin.json 與 `version`/`capabilities` 讀回必須一致（0.8.0 或後續新 release 自身一致），移除 stale 0.6.x 斷言；舊 duplicate model 只能 deprecated 或委派，不得形成兩套 production 真相。

## REQ-AES-134 (P0)

PA CLI canonical v1 consumption：PA-ASES production CLI/chain（compile、chain、execute、assure、deliver 對應路徑）必須消費 canonical `*_v1` runtime（oirp_v1、compiler_v1、sbb_v1、fde_v1、assure_v1、delivery_v1），並以 compiler_v1.validate_bundle_v1 / v1 receipt 做六 payload fail-closed 驗證；不得讓舊 oirp.py/compiler.py/sbb.py/rca.py/gate.py/deliver.py 成為未標示的第二套 production 真相。相容 wrapper 只能委派 canonical v1；import graph、CLI receipt 與production consumer 必須可證，不能只由 tests 或 AES facade 呼叫。

## REQ-AES-135 (P0)

AMBP write_scope exclusivity + v1/tests scope：r15 additive tasks 必須按 owner/repo 排他：CKRS task 只可寫 AES-CKRS/**，PA task 只可寫 AES-PA-ASES/**，AES task 只可寫 AES/**（且須明確包含 v1/tests/**），AMBP/governance 與 validation 各自獨立 scope；不得再沿用 `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release` wide scope 讓 AES 合法吸收 child 實作。v1/tests 必須被至少一組 scoped task 明列；T209–T225 兩兩 scope 不得相同或目錄前綴重疊；checker 對重疊、越界、未列 v1/tests、owner mismatch 必須 fail-closed。active root AMBP/dag.tsv 的歷史 T138–T149 列可由 T218 收斂為 closure-only 單一 repo scope（指向 AMBP/r15/legacy-closure/Txxx.md），不得改動 AMBP/r14 immutable snapshot 的歷史 rows。

## REQ-AES-136 (P1)

CR closure evidence 指向 child：不得再以 AES facade、舊 binding_v1、版本標籤或 AES-only tests 單獨關閉內鏈 CR；所有以 `src/aes/*_v1.py` 或 facade 為 closure evidence 的 CR 必須新增 additive closure amendment，把驗收指向 child canonical module、child production CLI consumer、child tests/receipts、installed-only E2E 與 child remote readback。保留 r14 CR 歷史列 bytes/status 不改寫，以新 CR-INNER-CHAIN-CLOSURE-01 與 amendment mapping 表達 superseding closure；未取得 child 證據前只能 OPEN/HOLD。

## REQ-AES-137 (P1)

AMBP archive/active mirror 政策：AMBP/r14/** 是不可變歷史快照，必須保持 pinned baseline bytes（不得因 r15 修復而修改）；現行 active root AMBP/** 與 AMBP/r15/** 的共用 live 檔案必須 byte-identical。AMBP/MIRROR-SYNC.json 必須列 immutable r14 snapshot digest、active root/r15 mirror 檔案 hash pairs 與 policy；checker 驗 r14 未改、active pairs 相同、無未聲明 mismatch。歷史 CR rows 只能 additive append/accompanying amendment，不得重寫；mirror 不得再用修改 r14 README/CR 來製造一致。

## REQ-AES-138 (P0)

binding_v1 installed cache/runtime hash/receipt：移除 legacy hardcoded `created-by-me-remote`/`ckrs-local` cache 路徑與空 HOME 仍 PASS 的 fail-open；binding/doctor 必須從官方 installed cache/marketplace 或明示 --cache 讀取實際 mount，驗證 pinned version、child commit/tree（dirty=false）、plugin tree digest、canonical runtime 檔案 hash（CKRS knowledge_v1.py、PA 六個 v1 modules 與 runtime.json digest）、package manifest、release receipt 與 archive sha256。missing、metadata-only、stale、tampered、ambiguous 或多 marketplace 必須 FAIL；無 installed cache 最多只能 DEVELOPMENT_ONLY/NOT_INSTALLED，不得 PASS 或當 release evidence。

## REQ-AES-139 (P0)

installed-only non-workspace E2E：在乾淨暫存 HOME、非 workspace cwd、無 sibling AES-CKRS/AES-PA-ASES 與無 PYTHONPATH 的環境，只用官方或授權 installer 安裝四個 release artifact（AES、CKRS、Compiler、FDE）後，必須載入 AES facade 委派 installed child runtime、執行 CKRS production CLI、PA canonical CLI/compile/validate 與 delivery/assure 路徑；所有 loaded module 的 __file__ 必須位於 installed cache/plugin root，不得回退 workspace。缺任一 plugin/runtime 或命中舊 cache 必須 fail-closed；成功收據標 TEST_ENV_ONLY、host_authenticity_verified=false。

## REQ-AES-140 (P0)

child-owned reproducible packaging/archive identity：CKRS 與 PA 的 canonical plugin-dist/<plugin_id>.zip 與 release artifacts 必須由 child-owned builder 產生，具 deterministic bytes、LF 正規化、固定 timestamp、完整 package manifest/report；PA runtime.json 使用 runtime_digest（不可 runtime_tree_sha256-only）；versioned release bundle 可另存 version/build-revision 限定檔名，但不得覆寫已發布歷史 ZIP/hash。release receipt 必綁 source_commit/source_tree/release_tag 與 canonical artifact sha/bytes：CKRS 欄位 plugin_tree_sha256/plugin_manifest_sha256/release_artifact{path,sha256,bytes}；PA kind=PAASESV1OwnerRuntimeReleaseReceipt、runtime_payload_sha256、plugins.<id>.{version,zip_sha256}，路徑 delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json。extracted archive tree（依明示 LF policy）必須等於 released plugin tree，cache/install 必須自 archive 解出且 identity 相符，不得以 repo dist 或 AES 重封 ZIP 冒充 child release。plugin.json、runtime/__version__、manifest 與 receipt 必須一致。

## REQ-AES-141 (P0)

child remote publication/readback：CKRS 與 PA child repo 必須有明確且不含憑證的 approved remote/branch/tag 設定。取得另行 Owner release grant 後，把新 commit、immutable tags 與 Release assets 推送；harness 必須實際執行 git ls-remote 觀測 namespaced branch/tag，並實際讀取 Release asset bytes 驗 sha256/bytes 等於 local/package manifest（不得只信本地 JSON 的 status/boolean）。無 grant 時只允許 sealed remote-readback.json 明示 status=HOLD_NO_RELEASE、claimed_published=false、assets=[]、無 remote sha，且不得宣稱已發布；無 grant 卻有 published claim 必須 FAIL。憑證只由 helper 在記憶體使用，secret scan 0 findings。

## REQ-AES-142 (P1)

docs/status sync：更新現行狀態文件（AES README/AGENTS/CLOSEOUT/HANDOFF 由 T224；active AMBP README 與 AMBP/r15 README 由 T219；CKRS README/AGENTS/RELEASE-STATUS/VERSION 由 T214；PA README/AGENTS/QUALIFICATION-STATUS 由 T212）使其準確描述 canonical v1 位置、installed runtime/packaging、版本、測試、限制與 TEST_ENV_ONLY 邊界；不得再稱 runtime 未實作、skills-only、legacy cache 或依賴 workspace。AMBP/r14 是不可變歷史快照，不得修改其 README/CR bytes；只可在 active root/r15 文件說明 r14 immutable 與 MIRROR-SYNC.json。歷史 release notes/evidence 以 additive errata/附註更新，不改寫已發布歷史 bytes；文件不得把 WIP、pytest 綠燈或版本字串當 release 完成。

## REQ-AES-143 (P0)

anti-regression tests/harness：新增 required anti-regression suite，至少覆蓋 stale CKRS 0.6 cache、metadata-only cache、missing PA runtime、workspace-source/PYTHONPATH fallback、tampered hash、duplicate/ambiguous pinned trees、invalid explicit env、legacy CLI shadow production path、version-only upgrade、AES reimplementation/import bypass、wide/AES-child-mixed/overlapping T209–T225 write_scope、r15 active root/r15 mirror drift、r14 immutable snapshot drift、docs drift、dirty/untracked WIP、self-reported receipt、resealed forged subject、tampered remote asset/readback、missing remote readback 與 release-gate bypass 負例。Harness 對 committed HEAD baseline 必須先 RED/FAIL，對 synthetic fixed fixture 必須 GREEN/PASS；同包需正測 no-grant HOLD_NO_RELEASE 條件式 25/25 PASS。舊 stale 版本斷言與 LF reproducibility tests 必須修正，並納入 child full suite、AES v1 suite、CI/release gate 的 required 集合。

## REQ-AES-144 (P1)

CEE/JIT/prefab shared-owner formalization：以 additive ADR/ownership matrix 與 AMBP/governance/OWNERSHIP-BOUNDARY.json、capability-placement.json 明定 cee_v1.py、jit_v1.py、prefab_v1.py 的單一 owner、canonical path、consumer、import 邊界與不複製規則。預設裁決：三者均為 AES control-plane shared harness，AES Owner 唯一擁有；CEE 僅 DESCRIPTIVE_ONLY 且不作 superiority/release gate；JIT/prefab 僅供 AES orchestration/round_guard/full_scope，CKRS/PA 不得 import 或複製 AES。若 Owner 以明確 CR 將 CEE 移回 Compiler owner，必須同次完成單一 canonical owner、consumer 改接、AES duplicate 移除與 tests/receipts，不得雙重 ownership。Import graph checker 與 ownership tests 必須證明決策，不留模糊 HOLD。

## REQ-AES-145 (P0)

release gate anti-substance-bypass：release gate 必須 fail-closed 要求四元件 substance 證據：AES 控制面、CKRS、PA Compiler、PA FDE 各自 clean commit/tree、immutable tag、runtime/substance diff、child production consumer、full tests/receipts、reproducible package manifest、installed-only E2E 與（取得 release grant 後的）remote readback。任何只有 AES-only tests/自報、版本或 tag 標籤、plugin.json/README、metadata-only cache、archive 存在但無 consumer、dirty WIP、缺 child commit/package/install/remote receipt 均必須 BLOCK，不得寫成 PASS/ACCEPTED；gate 結果須有穩定 error codes 與 rollback/補件指令；CR-INNER-CHAIN-CLOSURE-01 未全關或 Owner HOLD 時不得自動 release。

## REQ-AES-146 (P0)

WIP absorption without completion credit：committed baseline 固定 AES 6d38d96、CKRS 7104d26 （v0.7.0）、PA 6333584（Compiler 0.5.0/FDE 0.4.0）與 r14 bundle digest 3bfb9bf0...。工作區既有 dirty/untracked WIP 只能列為待吸收 patch 候選並映射到 r15 tasks，不得計為已實作或已驗收。施工必須從 clean branch/worktree 開始；dirty tree 或 untracked WIP 在 preflight 必須 FAIL。每一 WIP file 經 owner repo 重新套用、測試並 commit 後才取得 acceptance credit；不得以 stash/工作樹檔案存在、未提交版號或改寫歷史通過。

## Additive acceptance criteria

- **AC-AES-229** (positive, REQ-AES-131): REQ-AES-131 positive: Compiler/FDE plugin-dist 與新 ZIP 均含 src/pa_ases、runtime.json 與六個 v1 runtime；clean temp HOME/non-workspace 載入全部 module 成功，ZIP 可重現且不覆寫舊檔。
- **AC-AES-230** (negative, REQ-AES-131): REQ-AES-131 negative: 任一 plugin 只有 skills/references、缺 runtime.json/必要 module、tampered digest、依賴 workspace/PYTHONPATH 或在非 pinned env 可載入 → RELEASE BLOCK。
- **AC-AES-231** (audit, REQ-AES-131): REQ-AES-131 audit: 兩個 PA plugin artifact 的檔案清單、runtime_digest、manifest、ZIP bytes 與 installed-only import 收據交叉一致且無 workspace 路徑。
- **AC-AES-232** (positive, REQ-AES-132): REQ-AES-132 positive: lock-pinned version/tree/digest 在舊 0.6 cache、新 pinned cache、明示 env 與同內容多 copy 下選到唯一有效 runtime，load path 位於 pinned root。
- **AC-AES-233** (negative, REQ-AES-132): REQ-AES-132 negative: metadata-only 0.6、錯誤 tree/hash、invalid explicit env、兩個內容不同的 pinned candidates、ambient site-packages 或缺少必要 module → named fail-closed error。
- **AC-AES-234** (audit, REQ-AES-132): REQ-AES-132 audit: cache 解析決策記錄 pinned version/tree/digest、candidate 清單與選中 root；所有來源與 child lock/commit 一致，無 reverse-lexicographic fallback。
- **AC-AES-235** (positive, REQ-AES-133): REQ-AES-133 positive: CKRS production CLI 註冊並實際執行 knowledge-v1 command/store path，plugin.json、__version__、manifest、ZIP 與 version/capabilities 全一致為 0.8.0。
- **AC-AES-236** (negative, REQ-AES-133): REQ-AES-133 negative: knowledge_v1 僅被 test/facade import、CLI 無 production consumer、__version__ 仍 0.6.0、ZIP/manifest 版本不一致或 stale 0.6 測試仍斷言 → FAIL。
- **AC-AES-237** (audit, REQ-AES-133): REQ-AES-133 audit: CKRS source/import graph/CLI raw receipt/package manifest/ZIP 五方對照一致，production consumer 數大於 0 且非 test-only。
- **AC-AES-238** (positive, REQ-AES-134): REQ-AES-134 positive: PA production compile/chain/CLI 路徑呼叫 canonical *_v1 modules 並產生 validation/consumer receipt；compatibility wrapper 明確只委派。
- **AC-AES-239** (negative, REQ-AES-134): REQ-AES-134 negative: 標準 CLI/chain 仍走舊 oirp/compiler/sbb/rca/gate/deliver 影子模型、無 v1 validation receipt、或只有 tests/AES facade 使用 *_v1 → FAIL。
- **AC-AES-240** (audit, REQ-AES-134): REQ-AES-134 audit: PA production import graph 與 CLI receipt 證明六個 v1 modules 均有 production consumer，duplicate legacy path 已移除或標示 deprecated 且不參與決策。
- **AC-AES-241** (positive, REQ-AES-135): REQ-AES-135 positive: root active T209-T225 每 task 只有單一 owner/repo scope、無 broad/overlap；active T138-T149 已收斂為 closure-only 或保持有效單一 repo scope；AES/v1/tests 被明列；r14 snapshot 130/208/228 全保留且 additive compile 有效。
- **AC-AES-242** (negative, REQ-AES-135): REQ-AES-135 negative: task scope 跨 AES/PA/CKRS、未列 v1/tests、owner mismatch、任兩 task scope 重疊（含目錄前綴）、改動 r14 rows 或產生 orphan task/AC → FAIL_CLOSED。
- **AC-AES-243** (audit, REQ-AES-135): REQ-AES-135 audit: 對 16 REQ/17 task/48 AC 做雙向 trace 與 scope 聯集/交集檢查，overlap=0、out-of-repo=0、orphan=0、v1/tests covered=true。
- **AC-AES-244** (positive, REQ-AES-136): REQ-AES-136 positive: CR-CLOSURE-AMENDMENT-R15.tsv 與 CR-INNER-CHAIN-CLOSURE-01 將受影響 CR closure 指向存在且實際的 child canonical module、child production consumer/test、child receipt 與 installed E2E/readback；r14 CR 歷史列不改。
- **AC-AES-245** (negative, REQ-AES-136): REQ-AES-136 negative: 仍以 src/aes/*_v1 facade、trust_anchors.py、舊 binding_v1、版本字串或 AES-only test 單獨 CLOSED、引用不存在的 child path、覆寫歷史 r14 CR 列或省去 child/test/receipt 證據 → HOLD/FAIL。
- **AC-AES-246** (audit, REQ-AES-136): REQ-AES-136 audit: 每個受影響 CR 均有 child 路徑/task/AC/receipt 對照；歷史 bytes 未變，未完成者狀態為 OPEN/HOLD 而非 CLOSED。
- **AC-AES-247** (positive, REQ-AES-137): REQ-AES-137 positive: AMBP/MIRROR-SYNC.json 聲明 immutable r14 snapshot baseline commit 與全檔案 sha256、active root/r15 mirror hash pairs；r14 與 baseline bytes 相符，root 與 r15 逐檔 byte-identical。
- **AC-AES-248** (negative, REQ-AES-137): REQ-AES-137 negative: 任一共用 active root/r15 檔案 hash/bytes 不同、r14 檔案與 baseline/manifest 不同、未申報 hash pair、symlink 或改寫 r14 sources/bundle/README/CR → FAIL。
- **AC-AES-249** (audit, REQ-AES-137): REQ-AES-137 audit: manifest 逐檔重算 sha256，active root/r15 mismatch=0、undeclared active pair=0、r14 baseline commit 物件存在且 bytes unchanged=true。
- **AC-AES-250** (positive, REQ-AES-138): REQ-AES-138 positive: binding/doctor 讀取實際 installed cache/marketplace，驗證 version/commit/tree/runtime hashes/archive/release receipt 並在真實 mount 產生 PASS receipt。
- **AC-AES-251** (negative, REQ-AES-138): REQ-AES-138 negative: 空 HOME、legacy hardcoded cache、metadata-only、stale 0.6、tampered runtime hash、dirty child、缺 receipt 或 conflict marketplace → FAIL，不得以 workspace-only 宣稱 installed PASS。
- **AC-AES-252** (audit, REQ-AES-138): REQ-AES-138 audit: doctor/binding raw receipt 記錄實際 cache path、runtime hashes、commit/tree、archive/receipt digests；無 hardcoded legacy path，空 HOME 結果非 PASS。
- **AC-AES-253** (positive, REQ-AES-139): REQ-AES-139 positive: 乾淨 TEMP HOME、非 workspace cwd、無 PYTHONPATH/sibling 時，四個 installed plugin 可完成 AES facade、CKRS CLI、PA CLI/compile/validate/assure 的 installed-only E2E。
- **AC-AES-254** (negative, REQ-AES-139): REQ-AES-139 negative: 任一 runtime 來自 workspace/sibling/site-packages、cache 缺 PA runtime 或命中舊 0.6、tampered package、或使用測試 stub 冒充 child consumer → FAIL_CLOSED。
- **AC-AES-255** (audit, REQ-AES-139): REQ-AES-139 audit: E2E raw 記錄所有 loaded module __file__ 均在 temp installed root，四 plugin version/digest 與 manifest 一致，receipt 標 TEST_ENV_ONLY 且 host_authenticity_verified=false。
- **AC-AES-256** (positive, REQ-AES-140): REQ-AES-140 positive: child builder 產生 deterministic LF ZIP + manifest/report；解壓 tree 與 plugin-dist 明示 policy 一致；install 從 archive 解出且 identity 相符。
- **AC-AES-257** (negative, REQ-AES-140): REQ-AES-140 negative: AES 重封、repo dist 冒充 archive install、ZIP 解壓 tree≠source、timestamp/換行不穩定、覆寫歷史 ZIP 或 plugin.json/runtime/manifest 版本不一致 → FAIL。
- **AC-AES-258** (audit, REQ-AES-140): REQ-AES-140 audit: CKRS/PA archive sha、manifest sha、source tree、extracted tree、installed cache tree 與 commit 可重算一致，歷史 artifact hash 未改變。
- **AC-AES-259** (positive, REQ-AES-141): REQ-AES-141 positive: 取得另行 Owner release grant 後，child remote refs/tags/Release assets 的 commit/tree/ZIP sha 與 local/readback 一致且無 secret 外洩。
- **AC-AES-260** (negative, REQ-AES-141): REQ-AES-141 negative: 未取得 grant 即 push/release、移動舊 tag/main、remote readback 缺 commit/asset/hash、只上傳 asset 無 git ref 血緣或 secret scan finding → HOLD/FAIL。
- **AC-AES-261** (audit, REQ-AES-141): REQ-AES-141 audit: publication receipt 列 remote URL/refs/commit/tree/tag/asset digests 與 grant id，readback 全相符且 secret scan 0 findings。
- **AC-AES-262** (positive, REQ-AES-142): REQ-AES-142 positive: AES README/AGENTS/CLOSEOUT/HANDOFF、AMBP active/r15 README、CKRS README/AGENTS/RELEASE-STATUS/VERSION 與 PA README/AGENTS/QUALIFICATION-STATUS 同步描述 canonical v1、installed runtime、版本、production consumer、測試與 TEST_ENV_ONLY 邊界；r14 snapshot 不改字。
- **AC-AES-263** (negative, REQ-AES-142): REQ-AES-142 negative: 文件仍稱 runtime 未實作/skills-only/legacy cache、把 WIP/版本字串/pytest 當 release、缺少 child 文件或改寫歷史/r14 bytes → FAIL。
- **AC-AES-264** (audit, REQ-AES-142): REQ-AES-142 audit: AES/AMBP/CKRS/PA 文件與 VERSION.json、實際 package/版本/receipt 交叉比對，stale claim=0；r14 snapshot bytes unchanged=true；TEST_ENV_ONLY 邊界存在。
- **AC-AES-265** (positive, REQ-AES-143): REQ-AES-143 positive: required suite 對 committed HEAD baseline 呈現 RED、對 synthetic fixed fixture 呈現 GREEN，所有新增正反/audit 節點可重現。
- **AC-AES-266** (negative, REQ-AES-143): REQ-AES-143 negative: 任一 negative mutant（stale cache、missing PA、shadow model、wide scope、mirror/docs drift、dirty WIP、self-report、missing readback）仍 PASS，或 baseline 未先 RED → FAIL。
- **AC-AES-267** (audit, REQ-AES-143): REQ-AES-143 audit: 產生 baseline-red 與 fixed-green raw 清單、pytest 節點計數、mutant map；所有 16 REQ 至少各有 positive/negative/audit 節點且 CI/release required。
- **AC-AES-268** (positive, REQ-AES-144): REQ-AES-144 positive: ADR/matrix 明定 cee_v1/jit_v1/prefab_v1 單一 owner、canonical path、consumer 與 import 邊界；預設 AES shared harness 或經 CR 的單一遷移分支可驗。
- **AC-AES-269** (negative, REQ-AES-144): REQ-AES-144 negative: 無 owner、雙重 ownership、child 靜默複製/import AES、CEE 成為 superiority/release gate 或留模糊 HOLD → FAIL。
- **AC-AES-270** (audit, REQ-AES-144): REQ-AES-144 audit: ownership matrix 與 import graph/tests 一致，三個模組各僅一個 canonical home/owner，consumer 清單具體且無越界 copy。
- **AC-AES-271** (positive, REQ-AES-145): REQ-AES-145 positive: release gate 在四元件 clean commit/tree/tag/runtime diff/consumer/tests/receipts/package/install/readback（或明示 no-grant HOLD_NO_RELEASE）齊全且 CR closure 完成時才 PASS。
- **AC-AES-272** (negative, REQ-AES-145): REQ-AES-145 negative: AES-only tests、version-only/tag-only、metadata cache、workspace PYTHONPATH fallback、dirty WIP、self-report、resealed forged subject、缺 child commit/consumer/package/install/remote receipt 或未完成 CR → BLOCK，禁止自動 release。
- **AC-AES-273** (audit, REQ-AES-145): REQ-AES-145 audit: gate receipt 列每個 required evidence 的 path/digest/result 與 error codes；任何 PASS 均可追溯四元件 substance，無 bypass 欄位或 fallback。
- **AC-AES-274** (positive, REQ-AES-146): REQ-AES-146 positive: baseline 固定於 committed HEAD；從 clean branch/worktree 套用 WIP 候選、補測試、commit 後才獲得 acceptance credit。
- **AC-AES-275** (negative, REQ-AES-146): REQ-AES-146 negative: dirty/untracked WIP 被計為完成、preflight 在 dirty tree 仍 PASS、以 stash/工作樹存在或未提交版號替代 commit/test/receipt → FAIL_CLOSED。
- **AC-AES-276** (audit, REQ-AES-146): REQ-AES-146 audit: baseline commit/tree、WIP file→task/REQ map、preflight dirty-FAIL 與 clean-commit 後 acceptance 收據齊全，WIP 零提前得分。

## Verification bindings

- AC-AES-229: `planned:v1/tests/test_req_131_positive.py::test_req_131_positive`
- AC-AES-230: `planned:v1/tests/test_req_131_negative.py::test_req_131_negative`
- AC-AES-231: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_131_audit`
- AC-AES-232: `planned:v1/tests/test_req_132_positive.py::test_req_132_positive`
- AC-AES-233: `planned:v1/tests/test_req_132_negative.py::test_req_132_negative`
- AC-AES-234: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_132_audit`
- AC-AES-235: `planned:v1/tests/test_req_133_positive.py::test_req_133_positive`
- AC-AES-236: `planned:v1/tests/test_req_133_negative.py::test_req_133_negative`
- AC-AES-237: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_133_audit`
- AC-AES-238: `planned:v1/tests/test_req_134_positive.py::test_req_134_positive`
- AC-AES-239: `planned:v1/tests/test_req_134_negative.py::test_req_134_negative`
- AC-AES-240: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_134_audit`
- AC-AES-241: `planned:v1/tests/test_req_135_positive.py::test_req_135_positive`
- AC-AES-242: `planned:v1/tests/test_req_135_negative.py::test_req_135_negative`
- AC-AES-243: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_135_audit`
- AC-AES-244: `planned:v1/tests/test_req_136_positive.py::test_req_136_positive`
- AC-AES-245: `planned:v1/tests/test_req_136_negative.py::test_req_136_negative`
- AC-AES-246: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_136_audit`
- AC-AES-247: `planned:v1/tests/test_req_137_positive.py::test_req_137_positive`
- AC-AES-248: `planned:v1/tests/test_req_137_negative.py::test_req_137_negative`
- AC-AES-249: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_137_audit`
- AC-AES-250: `planned:v1/tests/test_req_138_positive.py::test_req_138_positive`
- AC-AES-251: `planned:v1/tests/test_req_138_negative.py::test_req_138_negative`
- AC-AES-252: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_138_audit`
- AC-AES-253: `planned:v1/tests/test_req_139_positive.py::test_req_139_positive`
- AC-AES-254: `planned:v1/tests/test_req_139_negative.py::test_req_139_negative`
- AC-AES-255: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_139_audit`
- AC-AES-256: `planned:v1/tests/test_req_140_positive.py::test_req_140_positive`
- AC-AES-257: `planned:v1/tests/test_req_140_negative.py::test_req_140_negative`
- AC-AES-258: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_140_audit`
- AC-AES-259: `planned:v1/tests/test_req_141_positive.py::test_req_141_positive`
- AC-AES-260: `planned:v1/tests/test_req_141_negative.py::test_req_141_negative`
- AC-AES-261: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_141_audit`
- AC-AES-262: `planned:v1/tests/test_req_142_positive.py::test_req_142_positive`
- AC-AES-263: `planned:v1/tests/test_req_142_negative.py::test_req_142_negative`
- AC-AES-264: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_142_audit`
- AC-AES-265: `planned:v1/tests/test_req_143_positive.py::test_req_143_positive`
- AC-AES-266: `planned:v1/tests/test_req_143_negative.py::test_req_143_negative`
- AC-AES-267: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_143_audit`
- AC-AES-268: `planned:v1/tests/test_req_144_positive.py::test_req_144_positive`
- AC-AES-269: `planned:v1/tests/test_req_144_negative.py::test_req_144_negative`
- AC-AES-270: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_144_audit`
- AC-AES-271: `planned:v1/tests/test_req_145_positive.py::test_req_145_positive`
- AC-AES-272: `planned:v1/tests/test_req_145_negative.py::test_req_145_negative`
- AC-AES-273: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_145_audit`
- AC-AES-274: `planned:v1/tests/test_req_146_positive.py::test_req_146_positive`
- AC-AES-275: `planned:v1/tests/test_req_146_negative.py::test_req_146_negative`
- AC-AES-276: `planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_146_audit`
