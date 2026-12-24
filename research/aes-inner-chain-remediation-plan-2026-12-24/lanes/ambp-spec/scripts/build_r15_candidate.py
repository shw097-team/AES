#!/usr/bin/env python3
"""Build the additive AMBP r15 candidate for AES inner-chain closure.

Only writes inside this lane.  The r14 sources and bundle remain untouched.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from copy import deepcopy
from pathlib import Path


LANE = Path(__file__).resolve().parents[1]
WORKSPACE = LANE.parents[3]
R14_SOURCES = WORKSPACE / "AES" / "AMBP" / "sources.json"
R15_REVISION = "2026.12.24-r15-inner-chain-closure-candidate"
R15_BASE_REF = (
    "bundle-digest:3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def tsv(rows: list[dict], columns: list[str]) -> str:
    out = ["\t".join(columns)]
    for row in rows:
        out.append("\t".join(str(row.get(c, "")).replace("\t", " ").replace("\n", " ")
                             for c in columns))
    return "\n".join(out) + "\n"


def git(repo: Path, *args: str) -> str:
    cp = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return cp.stdout.rstrip("\r\n") if cp.returncode == 0 else ""


REQUIREMENTS = [
    {
        "id": "REQ-AES-131",
        "priority": "P0",
        "text": (
            "PA runtime 可安裝化：PA-ASES Blueprint Compiler 0.5.x 與 FDE Stack 0.4.x "
            "的每個可發布 plugin 套件（plugin-dist 與可安裝 ZIP/distribution）必須內含 canonical "
            "`src/pa_ases` runtime 或等價已核准 wheel payload、`runtime.json`（plugin_version、"
            "build_revision、runtime_root、runtime_digest）、完整 CLI entrypoint 與必要檔案；"
            "不得只含 plugin.json/skills/references。乾淨暫存 HOME、非 workspace cwd、無 PYTHONPATH 或 "
            "sibling repo 時，從安裝 artifact 載入 pa_ases.{oirp_v1,compiler_v1,sbb_v1,fde_v1,"
            "assure_v1,delivery_v1} 必須成功；建置必須 deterministic、LF 正規化、固定 ZIP timestamp、"
            "版本/build revision 限定檔名，且不得覆寫歷史 ZIP。Owner=PA-ASES；AES 只消費。"
        ),
    },
    {
        "id": "REQ-AES-132",
        "priority": "P0",
        "text": (
            "child_runtime 決定性解析與 cache：AES child_runtime 必須依 `core/AES.lock.json` "
            "鎖定的 child version/commit/tree/runtime_digest 與明確 root 優先序解析；禁止 "
            "reverse-lexicographic 或目錄名猜測命中舊 0.6.0/metadata-only cache。explicit env 指向"
            "無效或錯版 root 必須以 CHILD_RUNTIME_INVALID_ENV fail-closed；多個內容不同的 pinned "
            "candidates 必須以 CHILD_RUNTIME_AMBIGUOUS 拒絕；缺 runtime 或缺必要模組必須具名失敗；"
            "非 pinned root/ambient site-packages 模組必須拒絕或驅逐；同內容多份 cache 可接受，但不得"
            "混用不同 digest 或舊 tree。"
        ),
    },
    {
        "id": "REQ-AES-133",
        "priority": "P0",
        "text": (
            "CKRS production CLI consumption/__version__：CKRS 0.8.0 production CLI 的 register 與 "
            "實際命令必須註冊並消費 canonical `ckrs_runtime.knowledge_v1`（含 knowledge-v1 store/retrieval "
            "路徑），不得只被 test 或 AES facade import。`plugin.json` version、runtime `__version__`、"
            "release manifest、ZIP 內 plugin.json 與 `version`/`capabilities` 讀回必須一致（0.7.0 或後續"
            "新 release 自身一致），移除 stale 0.6.x 斷言；舊 duplicate model 只能 deprecated 或委派，"
            "不得形成兩套 production 真相。"
        ),
    },
    {
        "id": "REQ-AES-134",
        "priority": "P0",
        "text": (
            "PA CLI canonical v1 consumption：PA-ASES production CLI/chain（compile、chain、execute、"
            "assure、deliver 對應路徑）必須消費 canonical `*_v1` runtime（oirp_v1、compiler_v1、sbb_v1、"
            "fde_v1、assure_v1、delivery_v1），並以 compiler_v1.validate_bundle_v1 / v1 receipt 做六 payload "
            "fail-closed 驗證；不得讓舊 oirp.py/compiler.py/sbb.py/rca.py/gate.py/deliver.py 成為未標示的"
            "第二套 production 真相。相容 wrapper 只能委派 canonical v1；import graph、CLI receipt 與"
            "production consumer 必須可證，不能只由 tests 或 AES facade 呼叫。"
        ),
    },
    {
        "id": "REQ-AES-135",
        "priority": "P0",
        "text": (
            "AMBP write_scope exclusivity + v1/tests scope：r15 additive tasks 必須按 owner/repo 排他："
            "CKRS task 只可寫 AES-CKRS/**，PA task 只可寫 AES-PA-ASES/**，AES task 只可寫 AES/**（且"
            "須明確包含 v1/tests/**），AMBP/governance 與 validation 各自獨立 scope；不得再沿用 "
            "`src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release` wide scope 讓 AES 合法吸收 "
            "child 實作。v1/tests 必須被至少一組 scoped task 明列；checker 對重疊、越界、未列 v1/tests、"
            "owner mismatch 必須 fail-closed；r14 歷史 rows 保留不改。"
        ),
    },
    {
        "id": "REQ-AES-136",
        "priority": "P1",
        "text": (
            "CR closure evidence 指向 child：不得再以 AES facade、舊 binding_v1、版本標籤或 AES-only tests "
            "單獨關閉內鏈 CR；所有以 `src/aes/*_v1.py` 或 facade 為 closure evidence 的 CR 必須新增 "
            "additive closure amendment，把驗收指向 child canonical module、child production CLI consumer、"
            "child tests/receipts、installed-only E2E 與 child remote readback。保留 r14 CR 歷史列 bytes/"
            "status 不改寫，以新 CR-INNER-CHAIN-CLOSURE-01 與 amendment mapping 表達 superseding closure；"
            "未取得 child 證據前只能 OPEN/HOLD。"
        ),
    },
    {
        "id": "REQ-AES-137",
        "priority": "P1",
        "text": (
            "active root/r15 mirror sync with immutable r14 snapshot：`AES/AMBP/` 與 `AES/AMBP/r14/` 的共用 canonical 檔案必須 byte-identical "
            "（sha256 相同）；mirror 不得保留與 root 矛盾的 runtime/CR/status/README 敘述。歷史 r14 "
            "sources/bundle/dag/requirements/AC 不改寫；新增 mirror sync manifest 列出每個檔案 hash 與"
            "允許的 root-only 歷史檔；checker 必須偵測缺檔、未聲明多餘檔、hash mismatch 與狀態欄矛盾。"
        ),
    },
    {
        "id": "REQ-AES-138",
        "priority": "P0",
        "text": (
            "binding_v1 installed cache/runtime hash/receipt：移除 legacy hardcoded `created-by-me-remote`/"
            "`ckrs-local` cache 路徑與空 HOME 仍 PASS 的 fail-open；binding/doctor 必須從官方 installed "
            "cache/marketplace 或明示 --cache 讀取實際 mount，驗證 pinned version、child commit/tree"
            "（dirty=false）、plugin tree digest、canonical runtime 檔案 hash（CKRS knowledge_v1.py、PA "
            "六個 v1 modules 與 runtime.json digest）、package manifest、release receipt 與 archive sha256。"
            "missing、metadata-only、stale、tampered、ambiguous 或多 marketplace 必須 FAIL；無 installed "
            "cache 最多只能 DEVELOPMENT_ONLY/NOT_INSTALLED，不得 PASS 或當 release evidence。"
        ),
    },
    {
        "id": "REQ-AES-139",
        "priority": "P0",
        "text": (
            "installed-only non-workspace E2E：在乾淨暫存 HOME、非 workspace cwd、無 sibling AES-CKRS/"
            "AES-PA-ASES 與無 PYTHONPATH 的環境，只用官方或授權 installer 安裝四個 release artifact"
            "（AES、CKRS、Compiler、FDE）後，必須載入 AES facade 委派 installed child runtime、執行 "
            "CKRS production CLI、PA canonical CLI/compile/validate 與 delivery/assure 路徑；所有 loaded "
            "module 的 __file__ 必須位於 installed cache/plugin root，不得回退 workspace。缺任一 plugin/"
            "runtime 或命中舊 cache 必須 fail-closed；成功收據標 TEST_ENV_ONLY、host_authenticity_verified=false。"
        ),
    },
    {
        "id": "REQ-AES-140",
        "priority": "P0",
        "text": (
            "child-owned reproducible packaging/archive identity：CKRS 與 PA 的 release ZIP/artifact "
            "必須由 child-owned builder 產生，具 deterministic bytes、LF 正規化、固定 timestamp、完整 "
            "package manifest/report；extracted archive tree（依明示 LF policy）必須等於 released plugin "
            "tree，cache/install 必須自 archive 解出且 identity 相符，不得以 repo dist 或 AES 重封 ZIP "
            "冒充 child release。新 build 使用 build-revision 或新版本限定檔名，歷史 ZIP/hash 不覆寫；"
            "plugin.json、runtime/__version__、manifest 與 receipt 必須一致。"
        ),
    },
    {
        "id": "REQ-AES-141",
        "priority": "P0",
        "text": (
            "child remote publication/readback：CKRS 與 PA child repo 必須有明確且不含憑證的 approved "
            "remote/branch/tag 設定，並在另行取得 Owner release grant 後把新 commit、immutable tags 與 "
            "Release assets 推送；git ls-remote/GitHub API readback 的 commit/tree/tag/asset sha256 "
            "必須等於 local 與 package manifest。不得移動或覆蓋既有 tags、main 歷史或重封歷史資產；"
            "未取得 release grant 或無 remote readback 時必須 HOLD/NO_RELEASE，不得宣稱已發布。憑證只由 "
            "helper 在記憶體使用，secret scan 0 findings。"
        ),
    },
    {
        "id": "REQ-AES-142",
        "priority": "P1",
        "text": (
            "docs/status sync：更新現行狀態文件（AES README/AGENTS/CLOSEOUT/HANDOFF、AMBP README 與 r14 "
            "mirror README、CKRS README/AGENTS/RELEASE-STATUS/VERSION、PA README/AGENTS/QUALIFICATION-STATUS）"
            "使其準確描述 canonical v1 位置、installed runtime/packaging、版本、測試、限制與 TEST_ENV_ONLY "
            "邊界；不得再稱 runtime 未實作、skills-only、legacy cache 或依賴 workspace。歷史 release notes/"
            "evidence 以 additive errata/附註更新，不改寫已發布歷史 bytes；文件不得把 WIP、pytest 綠燈"
            "或版本字串當 release 完成。"
        ),
    },
    {
        "id": "REQ-AES-143",
        "priority": "P0",
        "text": (
            "anti-regression tests/harness：新增 required anti-regression suite，至少覆蓋 stale CKRS "
            "0.6 cache、metadata-only cache、missing PA runtime、tampered hash、duplicate/ambiguous pinned "
            "trees、invalid explicit env、legacy CLI shadow production path、version-only upgrade、AES "
            "reimplementation/import bypass、wide/cross-owner write_scope、root/r14 mirror drift、docs "
            "drift、dirty/untracked WIP、self-reported receipt、missing remote readback 與 release-gate "
            "bypass 負例。Harness 對 committed HEAD baseline 必須先 RED/FAIL，對 synthetic fixed fixture "
            "必須 GREEN/PASS；舊 stale 版本斷言與 LF reproducibility tests 必須修正，並納入 child full "
            "suite、AES v1 suite、CI/release gate 的 required 集合。"
        ),
    },
    {
        "id": "REQ-AES-144",
        "priority": "P1",
        "text": (
            "CEE/JIT/prefab shared-owner formalization：以 additive ADR/ownership matrix 明定 cee_v1.py、"
            "jit_v1.py、prefab_v1.py 的單一 owner、canonical path、consumer、import 邊界與不複製規則。"
            "預設裁決：三者均為 AES control-plane shared harness，AES Owner 唯一擁有；CEE 僅 "
            "DESCRIPTIVE_ONLY 且不作 superiority/release gate；JIT/prefab 僅供 AES orchestration/round_guard/"
            "full_scope，CKRS/PA 不得 import 或複製 AES。若 Owner 以明確 CR 將 CEE 移回 Compiler owner，"
            "必須同次完成單一 canonical owner、consumer 改接、AES duplicate 移除與 tests/receipts，"
            "不得雙重 ownership。Import graph checker 與 ownership tests 必須證明決策，不留模糊 HOLD。"
        ),
    },
    {
        "id": "REQ-AES-145",
        "priority": "P0",
        "text": (
            "release gate anti-substance-bypass：release gate 必須 fail-closed 要求四元件 substance "
            "證據：AES 控制面、CKRS、PA Compiler、PA FDE 各自 clean commit/tree、immutable tag、runtime/"
            "substance diff、child production consumer、full tests/receipts、reproducible package "
            "manifest、installed-only E2E 與（取得 release grant 後的）remote readback。任何只有 AES-only "
            "tests/自報、版本或 tag 標籤、plugin.json/README、metadata-only cache、archive 存在但無 "
            "consumer、dirty WIP、缺 child commit/package/install/remote receipt 均必須 BLOCK，不得寫成 "
            "PASS/ACCEPTED；gate 結果須有穩定 error codes 與 rollback/補件指令；CR-INNER-CHAIN-CLOSURE-01 "
            "未全關或 Owner HOLD 時不得自動 release。"
        ),
    },
    {
        "id": "REQ-AES-146",
        "priority": "P0",
        "text": (
            "WIP absorption without completion credit：committed baseline 固定 AES 6d38d96、CKRS 7104d26 "
            "（v0.7.0）、PA 6333584（Compiler 0.5.0/FDE 0.4.0）與 r14 bundle digest 3bfb9bf0...。工作區"
            "既有 dirty/untracked WIP 只能列為待吸收 patch 候選並映射到 r15 tasks，不得計為已實作或"
            "已驗收。施工必須從 clean branch/worktree 開始；dirty tree 或 untracked WIP 在 preflight "
            "必須 FAIL。每一 WIP file 經 owner repo 重新套用、測試並 commit 後才取得 acceptance credit；"
            "不得以 stash/工作樹檔案存在、未提交版號或改寫歷史通過。"
        ),
    },
]


AC_SPECS = {
    "REQ-AES-131": (
        "positive: Compiler/FDE plugin-dist 與新 ZIP 均含 src/pa_ases、runtime.json 與六個 v1 runtime；clean temp HOME/non-workspace 載入全部 module 成功，ZIP 可重現且不覆寫舊檔。",
        "negative: 任一 plugin 只有 skills/references、缺 runtime.json/必要 module、tampered digest、依賴 workspace/PYTHONPATH 或在非 pinned env 可載入 → RELEASE BLOCK。",
        "audit: 兩個 PA plugin artifact 的檔案清單、runtime_digest、manifest、ZIP bytes 與 installed-only import 收據交叉一致且無 workspace 路徑。",
    ),
    "REQ-AES-132": (
        "positive: lock-pinned version/tree/digest 在舊 0.6 cache、新 pinned cache、明示 env 與同內容多 copy 下選到唯一有效 runtime，load path 位於 pinned root。",
        "negative: metadata-only 0.6、錯誤 tree/hash、invalid explicit env、兩個內容不同的 pinned candidates、ambient site-packages 或缺少必要 module → named fail-closed error。",
        "audit: cache 解析決策記錄 pinned version/tree/digest、candidate 清單與選中 root；所有來源與 child lock/commit 一致，無 reverse-lexicographic fallback。",
    ),
    "REQ-AES-133": (
        "positive: CKRS production CLI 註冊並實際執行 knowledge-v1 command/store path，plugin.json、__version__、manifest、ZIP 與 version/capabilities 全一致為 0.8.0。",
        "negative: knowledge_v1 僅被 test/facade import、CLI 無 production consumer、__version__ 仍 0.6.0、ZIP/manifest 版本不一致或 stale 0.6 測試仍斷言 → FAIL。",
        "audit: CKRS source/import graph/CLI raw receipt/package manifest/ZIP 五方對照一致，production consumer 數大於 0 且非 test-only。",
    ),
    "REQ-AES-134": (
        "positive: PA production compile/chain/CLI 路徑呼叫 canonical *_v1 modules 並產生 validation/consumer receipt；compatibility wrapper 明確只委派。",
        "negative: 標準 CLI/chain 仍走舊 oirp/compiler/sbb/rca/gate/deliver 影子模型、無 v1 validation receipt、或只有 tests/AES facade 使用 *_v1 → FAIL。",
        "audit: PA production import graph 與 CLI receipt 證明六個 v1 modules 均有 production consumer，duplicate legacy path 已移除或標示 deprecated 且不參與決策。",
    ),
    "REQ-AES-135": (
        "positive: r15 每 task 只有單一 owner/repo scope；v1/tests 被明列；並行 task 無交集，AMBP r14 130/208/228 全保留且 additive compile 有效。",
        "negative: task scope 跨 AES/PA/CKRS、未列 v1/tests、owner mismatch、並行 scope 重疊、刪改 r14 ID 或產生 orphan task/AC → FAIL_CLOSED。",
        "audit: 對 16 REQ/17 task/48 AC 做雙向 trace 與 scope 聯集/交集檢查，overlap=0、out-of-repo=0、orphan=0、v1/tests covered=true。",
    ),
    "REQ-AES-136": (
        "positive: CR-INNER-CHAIN-CLOSURE-01 與 amendment mapping 將受影響 CR closure 指向 child module、child CLI consumer、child tests/receipts、installed E2E 與 readback，r14 CR 歷史列不改。",
        "negative: 仍以 src/aes/*_v1 facade、舊 binding_v1、版本字串或 AES-only test 單獨 CLOSED、覆寫歷史 CR 列或省去 child/install/remote 證據 → HOLD。",
        "audit: 每個受影響 CR 均有 child 路徑/task/AC/receipt 對照；歷史 bytes 未變，未完成者狀態為 OPEN/HOLD 而非 CLOSED。",
    ),
    "REQ-AES-137": (
        "positive: root AMBP 與 r14 mirror 共用 canonical 檔案 sha256 全相同，README 狀態一致，sync manifest 聲明所有 root-only 歷史檔。",
        "negative: 任一共用檔案 hash/bytes 不同、mirror 顯示舊 runtime 未實作或矛盾 CR 狀態、symlink/extra undeclared file、或改寫 r14 sources/bundle → FAIL。",
        "audit: mirror manifest 逐檔重算 sha256 與 root 對照，shared mismatch=0、undeclared extra=0、r14 requirement/bundle bytes unchanged=true。",
    ),
    "REQ-AES-138": (
        "positive: binding/doctor 讀取實際 installed cache/marketplace，驗證 version/commit/tree/runtime hashes/archive/release receipt 並在真實 mount 產生 PASS receipt。",
        "negative: 空 HOME、legacy hardcoded cache、metadata-only、stale 0.6、tampered runtime hash、dirty child、缺 receipt 或 conflict marketplace → FAIL，不得以 workspace-only 宣稱 installed PASS。",
        "audit: doctor/binding raw receipt 記錄實際 cache path、runtime hashes、commit/tree、archive/receipt digests；無 hardcoded legacy path，空 HOME 結果非 PASS。",
    ),
    "REQ-AES-139": (
        "positive: 乾淨 TEMP HOME、非 workspace cwd、無 PYTHONPATH/sibling 時，四個 installed plugin 可完成 AES facade、CKRS CLI、PA CLI/compile/validate/assure 的 installed-only E2E。",
        "negative: 任一 runtime 來自 workspace/sibling/site-packages、cache 缺 PA runtime 或命中舊 0.6、tampered package、或使用測試 stub 冒充 child consumer → FAIL_CLOSED。",
        "audit: E2E raw 記錄所有 loaded module __file__ 均在 temp installed root，四 plugin version/digest 與 manifest 一致，receipt 標 TEST_ENV_ONLY 且 host_authenticity_verified=false。",
    ),
    "REQ-AES-140": (
        "positive: child builder 產生 deterministic LF ZIP + manifest/report；解壓 tree 與 plugin-dist 明示 policy 一致；install 從 archive 解出且 identity 相符。",
        "negative: AES 重封、repo dist 冒充 archive install、ZIP 解壓 tree≠source、timestamp/換行不穩定、覆寫歷史 ZIP 或 plugin.json/runtime/manifest 版本不一致 → FAIL。",
        "audit: CKRS/PA archive sha、manifest sha、source tree、extracted tree、installed cache tree 與 commit 可重算一致，歷史 artifact hash 未改變。",
    ),
    "REQ-AES-141": (
        "positive: 取得另行 Owner release grant 後，child remote refs/tags/Release assets 的 commit/tree/ZIP sha 與 local/readback 一致且無 secret 外洩。",
        "negative: 未取得 grant 即 push/release、移動舊 tag/main、remote readback 缺 commit/asset/hash、只上傳 asset 無 git ref 血緣或 secret scan finding → HOLD/FAIL。",
        "audit: publication receipt 列 remote URL/refs/commit/tree/tag/asset digests 與 grant id，readback 全相符且 secret scan 0 findings。",
    ),
    "REQ-AES-142": (
        "positive: 現行 status/release/AGENTS/README 與 AMBP mirror 描述一致的 canonical v1、installed runtime、版本、測試與限制；歷史 release 以 errata 補充。",
        "negative: 文件仍稱 runtime 未實作/skills-only/legacy cache、把 WIP/版本字串/pytest 當 release、或改寫歷史 release bytes → FAIL。",
        "audit: 文件字串/路徑/版本與程式及 receipt 交叉比對，stale claim=0；歷史 release bytes unchanged=true，TEST_ENV_ONLY 邊界存在。",
    ),
    "REQ-AES-143": (
        "positive: required suite 對 committed HEAD baseline 呈現 RED、對 synthetic fixed fixture 呈現 GREEN，所有新增正反/audit 節點可重現。",
        "negative: 任一 negative mutant（stale cache、missing PA、shadow model、wide scope、mirror/docs drift、dirty WIP、self-report、missing readback）仍 PASS，或 baseline 未先 RED → FAIL。",
        "audit: 產生 baseline-red 與 fixed-green raw 清單、pytest 節點計數、mutant map；所有 16 REQ 至少各有 positive/negative/audit 節點且 CI/release required。",
    ),
    "REQ-AES-144": (
        "positive: ADR/matrix 明定 cee_v1/jit_v1/prefab_v1 單一 owner、canonical path、consumer 與 import 邊界；預設 AES shared harness 或經 CR 的單一遷移分支可驗。",
        "negative: 無 owner、雙重 ownership、child 靜默複製/import AES、CEE 成為 superiority/release gate 或留模糊 HOLD → FAIL。",
        "audit: ownership matrix 與 import graph/tests 一致，三個模組各僅一個 canonical home/owner，consumer 清單具體且無越界 copy。",
    ),
    "REQ-AES-145": (
        "positive: release gate 在四元件 clean commit/tree/tag/runtime diff/consumer/tests/receipts/package/install/readback 齊全且 CR closure 完成時才 PASS。",
        "negative: AES-only tests、version-only/tag-only、metadata cache、dirty WIP、self-report、缺 child commit/consumer/package/install/remote receipt 或未完成 CR → BLOCK，禁止自動 release。",
        "audit: gate receipt 列每個 required evidence 的 path/digest/result 與 error codes；任何 PASS 均可追溯四元件 substance，無 bypass 欄位或 fallback。",
    ),
    "REQ-AES-146": (
        "positive: baseline 固定於 committed HEAD；從 clean branch/worktree 套用 WIP 候選、補測試、commit 後才獲得 acceptance credit。",
        "negative: dirty/untracked WIP 被計為完成、preflight 在 dirty tree 仍 PASS、以 stash/工作樹存在或未提交版號替代 commit/test/receipt → FAIL_CLOSED。",
        "audit: baseline commit/tree、WIP file→task/REQ map、preflight dirty-FAIL 與 clean-commit 後 acceptance 收據齊全，WIP 零提前得分。",
    ),
}


TASKS = [
    {
        "task_id": "T209", "depends_on": "T208",
        "write_scope": "AES/AMBP/r15/baseline; AES/AMBP/governance/R15-WIP-ABSORPTION.tsv; AES/v1/tests/test_r15_wip_preflight.py",
        "expected": "Committed baseline 6d38d96/7104d26/6333584 與 r14 bundle 3bfb9bf0 凍結；dirty/untracked WIP 只列吸收清單且 preflight FAIL，不給完成信用 [REQ:135,146]",
        "owner": "Main+Governance",
        "acceptance": "AC-AES-275,AC-AES-276",
        "rollback": "不改產品 repo；移除本次新增 r15 baseline/preflight 檔，恢復 preflight 文件至上一個 committed 基線；不 reset/rebase 歷史。",
    },
    {
        "task_id": "T210", "depends_on": "T209",
        "write_scope": "AES-PA-ASES/scripts/build-plugins.py; AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler; AES-PA-ASES/plugin-dist/pa-ases-fde-stack",
        "expected": "兩個 PA plugin build 內含 canonical src/pa_ases、runtime.json digest/version/build revision、完整 entrypoint；deterministic LF ZIP；installed-only 載入成功 [REQ:131,140]",
        "owner": "PA-ASES Owner+Main",
        "acceptance": "AC-AES-229,AC-AES-230,AC-AES-256,AC-AES-257",
        "rollback": "還原 build-plugins.py 與 plugin-dist 至 child HEAD bytes，只刪本次新 build 目錄/未發布產物；不覆寫歷史 ZIP。",
    },
    {
        "task_id": "T211", "depends_on": "T210",
        "write_scope": "AES-PA-ASES/src/pa_ases/cli.py; AES-PA-ASES/src/pa_ases/chain.py; AES-PA-ASES/src/pa_ases/compiler.py; AES-PA-ASES/tests/test_v1_cli_consumption.py",
        "expected": "Production CLI/chain/compile 路徑委派 canonical *_v1 modules 並以 compiler_v1 做六 payload 驗證；舊影子模型移除或 deprecated，import-graph/receipt 可證 [REQ:134]",
        "owner": "PA-ASES Owner+Main",
        "acceptance": "AC-AES-238,AC-AES-239,AC-AES-240",
        "rollback": "revert PA task commit 並重跑 PA full suite；保留舊 wrapper/tests 歷史，不改寫已發布 ZIP/tag。",
    },
    {
        "task_id": "T212", "depends_on": "T210,T211",
        "write_scope": "AES-PA-ASES/pyproject.toml; AES-PA-ASES/tests/test_plugin_runtime_packaging.py",
        "expected": "Installed package/entrypoint metadata 與 artifact tests 證明無 workspace import 且 v1 module 完整；可重現封裝與版本/hash 斷言通過 [REQ:131,140,143]",
        "owner": "PA-ASES Owner+Validation",
        "acceptance": "AC-AES-231,AC-AES-258,AC-AES-265",
        "rollback": "移除新測試並還原 pyproject 至 child HEAD；保留失敗 raw 與 RCA，不改歷史 release bytes。",
    },
    {
        "task_id": "T213", "depends_on": "T209",
        "write_scope": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py; AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py; AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py; AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py; AES-CKRS/plugin-dist/ckrs/tests/test_c01.py",
        "expected": "CKRS production CLI 註冊並消費 knowledge_v1；runtime __version__ 與 plugin.json 0.8.0 一致；stale 0.6 斷言移除，version/capabilities 測試通過 [REQ:133]",
        "owner": "CKRS Owner+Main",
        "acceptance": "AC-AES-235,AC-AES-236,AC-AES-237",
        "rollback": "revert CKRS task commit 並重跑 CKRS full suite；保留 0.6.0 歷史檔與舊 tag，不修改已發布 ZIP。",
    },
    {
        "task_id": "T214", "depends_on": "T213",
        "write_scope": "AES-CKRS/scripts/build_release.py; AES-CKRS/plugin-dist/ckrs/plugin.json; AES-CKRS/releases/r15; AES-CKRS/tests/integration/test_release_identity.py",
        "expected": "CKRS child builder 產生 revision-qualified deterministic ZIP/manifest/report；解壓 tree 與 plugin-dist LF policy 一致；install probe 使用 archive 而非 repo dist [REQ:133,140]",
        "owner": "CKRS Owner+Main",
        "acceptance": "AC-AES-237,AC-AES-256,AC-AES-257,AC-AES-258",
        "rollback": "只刪新 r15 產物並還原 builder/manifest 至 child HEAD；保留先前 0.7.0 ZIP/tag/receipt。",
    },
    {
        "task_id": "T215", "depends_on": "T211,T212,T214",
        "write_scope": "AES-CKRS/releases/r15-publication; AES-PA-ASES/releases/r15-publication; AES/evidence/r15/remote",
        "expected": "取得另行 Owner release grant 後才 push 新 child commit/immutable tags/Release assets 並讀回 local=remote tree/ZIP sha；未取得 grant 為 HOLD_NO_RELEASE [REQ:141]",
        "owner": "Release+Main",
        "acceptance": "AC-AES-259,AC-AES-260,AC-AES-261",
        "rollback": "未取得 grant 僅撤回 staging 計畫/新 staging receipt；已 push 的新 tag 以 Owner 核准新版本 revert，不 force-push、不移動既存 tags。",
    },
    {
        "task_id": "T216", "depends_on": "T209",
        "write_scope": "AES/src/aes/child_runtime.py; AES/v1/tests/test_inner_chain_runtime_resolution.py; AES/v1/tests/test_req_132_negative.py",
        "expected": "Lock-pinned deterministic resolver 拒絕 stale 0.6/metadata/invalid env/ambiguous/corrupt root 與 ambient site-packages；同內容多 copy 可接受，正反/audit 測試通過 [REQ:132]",
        "owner": "AES Owner+Main",
        "acceptance": "AC-AES-232,AC-AES-233,AC-AES-234",
        "rollback": "還原 child_runtime.py 與 v1 tests 至 AES HEAD，保留 negative raw 作 RCA；不改寫歷史產品證據。",
    },
    {
        "task_id": "T217", "depends_on": "T210,T216",
        "write_scope": "AES/src/aes/binding_v1.py; AES/src/aes/doctor.py; AES/src/aes/cli.py; AES/v1/tests/test_req_138_positive.py; AES/v1/tests/test_req_138_negative.py",
        "expected": "binding/doctor 讀實際 installed cache/marketplace，驗 child commit/tree/runtime hash/archive/release receipt；empty HOME/metadata/tampered fail-closed，最多 DEVELOPMENT_ONLY [REQ:138]",
        "owner": "AES Owner+Main",
        "acceptance": "AC-AES-250,AC-AES-251,AC-AES-252",
        "rollback": "revert AES task commit；保留上一版 binding receipt 為歷史，不覆寫舊 evidence。",
    },
    {
        "task_id": "T218", "depends_on": "T209",
        "write_scope": "AES/AMBP/r15/sources.json; AES/AMBP/r15/dag.tsv; AES/AMBP/r15/acceptance; AES/AMBP/r15/traceability; AES/v1/tests/test_r15_write_scope_exclusivity.py",
        "expected": "r14 130/208/228 全保留下 additive r15；tasks 按 owner/repo 排他、明列 v1/tests、無 orphan；overlap/越界 checker fail-closed [REQ:135]",
        "owner": "Main+Governance",
        "acceptance": "AC-AES-241,AC-AES-242,AC-AES-243",
        "rollback": "刪除本次新增 r15 目錄與 checker test，保留 r14 sources/bundle 原 bytes；不刪歷史資料。",
    },
    {
        "task_id": "T219", "depends_on": "T218",
        "write_scope": "AES/AMBP/governance/CR-REGISTER.tsv; AES/AMBP/governance/CR-INNER-CHAIN-CLOSURE-01.md; AES/AMBP/governance/CR-CLOSURE-AMENDMENT-R15.tsv; AES/AMBP/README.md; AES/AMBP/r14/README.md; AES/AMBP/r14/MIRROR-SYNC.json",
        "expected": "Append CR-INNER-CHAIN-CLOSURE-01/amendment 指向 child module/CLI/tests/receipts/installed E2E/readback；root/r14 mirror hash 與狀態 README 同步且不改歷史 r14 requirements/bundle [REQ:136,137]",
        "owner": "Main+Governance",
        "acceptance": "AC-AES-244,AC-AES-245,AC-AES-246,AC-AES-247,AC-AES-248,AC-AES-249",
        "rollback": "移除追加 CR row/amendment/mirror manifest，還原 README 至 r14 committed 版本；不得刪除未變更的 r14 歷史。",
    },
    {
        "task_id": "T220", "depends_on": "T209,T218",
        "write_scope": "AES/AMBP/governance/ADR-R15-SHARED-OWNER.md; AES/AMBP/governance/OWNERSHIP-MATRIX-R15.tsv; AES/src/aes/governance_v1.py; AES/v1/tests/test_req_144_positive.py; AES/v1/tests/test_req_144_negative.py; AES/v1/tests/test_req_144_audit.py",
        "expected": "ADR/matrix 明定 CEE/JIT/prefab 單一 owner/consumer/import boundary；預設 AES shared harness（CEE DESCRIPTIVE_ONLY）或明確 CR 遷移分支；tests 拒 duplicate/unowned import [REQ:144]",
        "owner": "Main+Architecture Owner",
        "acceptance": "AC-AES-268,AC-AES-269,AC-AES-270",
        "rollback": "revert ADR/matrix/governance_v1 change 至 HEAD；保留 review 失敗證據為歷史。",
    },
    {
        "task_id": "T221", "depends_on": "T210,T211,T213,T214,T216,T217,T220",
        "write_scope": "AES/src/aes/release_gate_r15.py; AES/scripts/release_gate_r15.py; AES/v1/tests/test_req_145_positive.py; AES/v1/tests/test_req_145_negative.py; AES/v1/tests/test_req_145_audit.py",
        "expected": "Fail-closed release gate 檢查四元件 commit/tag/runtime/substance diff/consumer/tests/packages/install/readback；AES-only、version-only、cache-only、dirty WIP、self-report bypass 全 BLOCK [REQ:145]",
        "owner": "AES Owner+Main",
        "acceptance": "AC-AES-271,AC-AES-272,AC-AES-273",
        "rollback": "revert gate files 並停止宣稱 release；保留 failed raw、不得刪除失敗證據或降級 gate。",
    },
    {
        "task_id": "T222", "depends_on": "T210,T211,T212,T213,T214,T215,T216,T217",
        "write_scope": "AES/scripts/r15_installed_only_e2e.py; AES/v1/tests/test_req_139_positive.py; AES/v1/tests/test_req_139_negative.py; AES/evidence/r15/installed-e2e",
        "expected": "Clean temp HOME/non-workspace cwd 安裝四 artifact，執行 AES facades 與 CKRS/PA production CLIs，loaded paths 僅 installed root；missing/stale/tampered fail [REQ:139,131,132,133,134,138,140,141]",
        "owner": "Validation+Main",
        "acceptance": "AC-AES-253,AC-AES-254,AC-AES-255,AC-AES-229",
        "rollback": "只移除本次 r15 e2e harness/temp HOME receipts；不改產品檔；保留任何失敗 raw。",
    },
    {
        "task_id": "T223", "depends_on": "T209,T210,T211,T212,T213,T214,T216,T217,T218,T219,T220,T221,T222",
        "write_scope": "AES/v1/tests/test_r15_anti_regression.py; AES/v1/tests/test_r15_baseline_red_fixed_green.py; AES/tests/test_r15_release_gate_matrix.py; AES/evidence/r15/anti-regression",
        "expected": "Required suite 覆蓋 16 REQ；committed HEAD baseline RED、fixed fixture GREEN、negative mutants FAIL；含 stale cache/missing PA/duplicate model/wide scope/mirror/docs drift/dirty WIP/self-report [REQ:143]",
        "owner": "Validation+Main",
        "acceptance": "AC-AES-265,AC-AES-266,AC-AES-267,AC-AES-275",
        "rollback": "只移除新 r15 tests/harness 輸出；保留 baseline RED raw；不還原或刪除歷史證據。",
    },
    {
        "task_id": "T224", "depends_on": "T215,T218,T219,T222",
        "write_scope": "AES/README.md; AES/AGENTS.md; AES/CLOSEOUT.md; AES/HANDOFF.md; AES-CKRS/README.md; AES-CKRS/AGENTS.md; AES-CKRS/RELEASE-STATUS.md; AES-CKRS/VERSION.json; AES-PA-ASES/README.md; AES-PA-ASES/AGENTS.md; AES-PA-ASES/QUALIFICATION-STATUS.md",
        "expected": "Docs 與 errata 同步真實 canonical v1/packaging/installed 狀態及 TEST_ENV_ONLY 邊界；不以 WIP/版本字串宣稱完成，歷史 release bytes 不改 [REQ:142]",
        "owner": "Main+Docs",
        "acceptance": "AC-AES-262,AC-AES-263,AC-AES-264",
        "rollback": "還原 docs 至 committed 文字並移除新增 errata；保留歷史 release notes。",
    },
    {
        "task_id": "T225", "depends_on": "T209,T210,T211,T212,T213,T214,T215,T216,T217,T218,T219,T220,T221,T222,T223,T224",
        "write_scope": "AES/evidence/r15/final-acceptance; AES/evidence/r15/final-acceptance/ACCEPTANCE-RECEIPT.json; AES/DELIVERY-MANIFEST-r15.json",
        "expected": "Clean-branch 全量 replay：all AC pass、child suites/receipts/install/remote gate 齊全或明示 HOLD；dirty WIP/missing release grant 必 BLOCK；final receipt TEST_ENV_ONLY 且不誤宣 release [REQ:139,143,145,146]",
        "owner": "Main+Reviewer",
        "acceptance": "AC-AES-271,AC-AES-273,AC-AES-274,AC-AES-276",
        "rollback": "只撤回本次新增 final-acceptance/manifest 檔；任何 gate 失敗保持 OPEN/HOLD，不以 rollback 當通過。",
    },
]


TRACE = [
    ("REQ-AES-131", "T210,T212,T222", "E08,E09,E12,FDE-08,FDE-09,FDE-10", "AC-AES-229,AC-AES-230,AC-AES-231"),
    ("REQ-AES-132", "T216,T222", "E01,E08,CORE-10", "AC-AES-232,AC-AES-233,AC-AES-234"),
    ("REQ-AES-133", "T213,T214,T222", "K01,K02,E04,E08", "AC-AES-235,AC-AES-236,AC-AES-237"),
    ("REQ-AES-134", "T211,T222", "E06,E08,FDE-01,FDE-08", "AC-AES-238,AC-AES-239,AC-AES-240"),
    ("REQ-AES-135", "T209,T218", "E01,CORE-01,R0-01", "AC-AES-241,AC-AES-242,AC-AES-243"),
    ("REQ-AES-136", "T219", "CORE-11,G03,G04", "AC-AES-244,AC-AES-245,AC-AES-246"),
    ("REQ-AES-137", "T219", "G00,G01,G02", "AC-AES-247,AC-AES-248,AC-AES-249"),
    ("REQ-AES-138", "T217,T222", "E11,E12,G08,FDE-12", "AC-AES-250,AC-AES-251,AC-AES-252"),
    ("REQ-AES-139", "T222,T225", "E11,E12,G08,FDE-12", "AC-AES-253,AC-AES-254,AC-AES-255"),
    ("REQ-AES-140", "T210,T212,T214,T222", "E08,E12,K12,FDE-12", "AC-AES-256,AC-AES-257,AC-AES-258"),
    ("REQ-AES-141", "T215,T222", "G08,E12,FDE-12", "AC-AES-259,AC-AES-260,AC-AES-261"),
    ("REQ-AES-142", "T224", "G09,FINAL", "AC-AES-262,AC-AES-263,AC-AES-264"),
    ("REQ-AES-143", "T212,T221,T223,T225", "G04,G05,G08", "AC-AES-265,AC-AES-266,AC-AES-267"),
    ("REQ-AES-144", "T220", "R0-13,R0-14,CORE-09,CORE-11", "AC-AES-268,AC-AES-269,AC-AES-270"),
    ("REQ-AES-145", "T221,T225", "G08,G09,FINAL", "AC-AES-271,AC-AES-272,AC-AES-273"),
    ("REQ-AES-146", "T209,T223,T225", "G00,G03,E01", "AC-AES-274,AC-AES-275,AC-AES-276"),
]


def build() -> None:
    # Committed HEAD is the sole baseline; never trust concurrent dirty WIP.
    cp = subprocess.run(
        ["git", "-C", str(WORKSPACE / "AES"), "show", "HEAD:AMBP/sources.json"],
        capture_output=True, check=True,
    )
    r14_bytes = cp.stdout
    r14 = json.loads(r14_bytes.decode("utf-8-sig"))
    r14_snapshot = deepcopy(r14)
    assert len(r14["requirements"]) == 130
    assert len(r14["dag"]) == 208
    assert len(r14["acceptance_cases"]) == 228

    sources = deepcopy(r14)
    sources["revision"] = R15_REVISION
    sources["base_ref"] = R15_BASE_REF
    sources["target_ref"] = "refs/heads/research/aes-inner-chain-remediation-r15-2026-12-24"
    sources["scope_ref"] = "scope:aes-fullstack-r15-inner-chain-closure-candidate"
    sources["acceptance_ref"] = "AMBP/acceptance/cases.tsv"

    # Preserve r14 turns verbatim, append only Owner-explicit r15 source statements.
    sources["turns"] = deepcopy(r14["turns"]) + [
        {
            "id": "O-R15-01", "role": "explicit", "speaker": "Owner",
            "text": "設計真正可執行的 additive AMBP r15 remediation candidate：保留 r14 130 REQ/208 DAG/228 AC 全部，additive 追加 REQ-AES-131..，覆蓋 PA runtime packaging、child_runtime deterministic resolution/cache、CKRS production CLI consumption/__version__、PA CLI canonical v1 consumption、AMBP write_scope exclusivity + v1/tests scope、CR closure evidence 改指 child、active root/r15 mirror sync with immutable r14 snapshot、binding_v1 installed cache/runtime hash/receipt、installed-only nonworkspace E2E、child remote publication/readback、docs sync、anti-regression tests、CEE/JIT/prefab shared-owner formalization、release gate anti-substance-bypass。",
        },
        {
            "id": "O-R15-02", "role": "explicit", "speaker": "Owner",
            "text": "不能用目前工作區 dirty WIP 當已完成；必須說明 addendum 如何吸收已在途但未提交工作，committed HEAD 才是基線。",
        },
        {
            "id": "O-R15-03", "role": "explicit", "speaker": "Owner",
            "text": "Owner authorization draft 限制語義：可施工，但不得自動 release、不得改歷史。",
        },
    ]

    attachment_specs = [
        ("research/aes-inner-chain-deep-rca-2026-12-24/deliverable/AES_INNER_CHAIN_DEEP_RCA.md", WORKSPACE / "research/aes-inner-chain-deep-rca-2026-12-24/deliverable/AES_INNER_CHAIN_DEEP_RCA.md"),
        ("research/aes-ckrs-loop-rca-2026-12-24/deliverable/AES_CKRS_LOOP_RCA.md", WORKSPACE / "research/aes-ckrs-loop-rca-2026-12-24/deliverable/AES_CKRS_LOOP_RCA.md"),
        ("research/aes-inner-chain-remediation-plan-2026-12-24/GOAL.md", WORKSPACE / "research/aes-inner-chain-remediation-plan-2026-12-24/GOAL.md"),
    ]
    existing_attachment_names = {a.get("name") for a in r14["attachments"]}
    sources["attachments"] = deepcopy(r14["attachments"])
    for rel, path in attachment_specs:
        if rel not in existing_attachment_names:
            data = path.read_bytes()
            sources["attachments"].append({
                "name": rel, "bytes": len(data), "sha256": sha256_bytes(data)
            })

    sources["non_goals"] = deepcopy(r14["non_goals"]) + [
        "r15 candidate 不自動 release、不建立或移動 release tags、不 push 到遠端；child remote publication 需另行 Owner release grant。",
        "不改寫 r14 130 REQ/208 DAG/228 AC、歷史 tags、已發布 ZIP bytes、r12/r14 evidence 或 CR 歷史列。",
        "不把工作區 dirty/untracked WIP、pytest 綠燈、版本字串、metadata-only cache 或 AES-only 自報視為 completed/accepted/released。",
    ]

    sources["domain_terms"] = deepcopy(r14["domain_terms"]) + [
        {"term": "R15 Inner-Chain Closure", "meaning": "對 PA runtime packaging、deterministic child resolver、child CLI v1 consumption、installed-only E2E 與 release gate 的 additive 修復集合"},
        {"term": "Installed-Only E2E", "meaning": "只從 installed cache/plugin artifact 載入四元件執行；禁止 workspace sibling/PYTHONPATH 回退"},
        {"term": "Runtime Digest", "meaning": "canonical runtime Python 檔案依相對路徑與 sha256 組成的穩定 digest；用於 plugin runtime.json、resolver 與 binding 比對"},
        {"term": "Metadata-Only Cache", "meaning": "僅有 plugin.json/skills/references 而無可執行 canonical runtime 的 cache；只能 observation，不能被當 runtime 或 PASS 證據"},
        {"term": "Substance Bypass", "meaning": "以 AES-only tests、版本/tag 字串、文件、自報 receipt 或 dirty WIP 冒充 child 實作、consumer、package、install、readback 完成"},
        {"term": "WIP Absorption", "meaning": "把既有 dirty/untracked 修改列為候選 patch 並映射到 r15 task；必須在 clean branch 重新測試與 commit 後才取得 credit"},
        {"term": "Child-Owned Release", "meaning": "由 CKRS/PA child repo 自己 commit/tag/package/release；AES 只消費與審查，不重封 child ZIP"},
        {"term": "Additive Closure Amendment", "meaning": "不改寫歷史 CR 列，以新 row/mapping 將 closure evidence 指向 child canonical module、consumer、tests/receipts 與 installed E2E"},
    ]

    sources["components"] = deepcopy(r14["components"]) + [
        {"name": "PA-ASES installed runtime payload", "role": "Compiler/FDE plugin 內的 canonical pa_ases runtime、runtime.json 與 deterministic build/release；AES 僅委派消費"},
        {"name": "CKRS production knowledge CLI", "role": "CKRS 0.8.0 runtime 中註冊並消費 knowledge_v1 的 production command；非 test-only"},
        {"name": "R15 release-integrity gate", "role": "AES fail-closed release gate；驗四元件 child substance、package、installed-only E2E 與 readback"},
        {"name": "R15 shared-harness ownership register", "role": "CEE/JIT/prefab 的單一 owner、consumer、import boundary 與不複製規則"},
    ]

    sources["contracts"] = deepcopy(r14["contracts"]) + [
        {"name": "R15-pa-runtime-packaging", "rule": "Compiler/FDE 可發布 plugin 必須含 canonical pa_ases runtime、runtime.json 版本/digest 與完整 entrypoint；deterministic 新檔名且不動歷史 ZIP。"},
        {"name": "R15-child-runtime-deterministic", "rule": "child_runtime 只能依 lock pin 與明示優先序選 root；stale/metadata/invalid env/ambiguous/ambient 全部 fail-closed。"},
        {"name": "R15-production-consumption", "rule": "CKRS CLI 必須消費 knowledge_v1；PA production CLI/chain 必須消費 *_v1；test/facade-only 或影子第二真相不得通過。"},
        {"name": "R15-write-scope-exclusive", "rule": "每個 r15 task 只寫單一 owner/repo scope；v1/tests 必須明列；重疊、越界、owner mismatch 或 orphan 全部 fail-closed。"},
        {"name": "R15-cr-closure-child", "rule": "CR closure 必須指 child module/consumer/tests/receipts/installed E2E/readback；歷史 CR bytes 不改，以 additive amendment supersede。"},
        {"name": "R15-mirror-sync", "rule": "AMBP root 與 r14 mirror 共用檔案 sha256 byte-identical；狀態敘述一致；sync manifest 宣告 root-only 歷史檔。"},
        {"name": "R15-binding-installed", "rule": "binding/doctor 必須查 actual installed cache/marketplace、child commit/tree/runtime hash/archive/release receipt；empty HOME/metadata-only 不得 PASS。"},
        {"name": "R15-installed-only-e2e", "rule": "clean temp HOME、非 workspace cwd、無 PYTHONPATH 時四 plugin 可執行；所有 loaded module 必須位於 installed root，receipt 為 TEST_ENV_ONLY。"},
        {"name": "R15-child-owned-release", "rule": "child builder 產生 deterministic LF archive；source/extracted/installed tree 一致；child remote refs/Release readback 等於 local，須另行 release grant。"},
        {"name": "R15-wip-no-credit", "rule": "committed HEAD 才是 baseline；dirty/untracked WIP 零完成信用、preflight FAIL，只能在 clean branch 重新實作/測試/commit 後驗收。"},
        {"name": "SBB_DECISION:R15-shared-owner-cee-jit-prefab", "rule": "預設 AES control-plane shared harness 單一 owner：CEE DESCRIPTIVE_ONLY、JIT/prefab AES orchestration consumer；CKRS/PA 不 import/copy AES；遷移至 Compiler 需明確 CR 同次完成單一 owner/consumer/duplicate 移除。"},
        {"name": "SBB_DECISION:R15-release-gate-anti-substance-bypass", "rule": "release gate 無 fallback：四元件 clean commit/tree/tag/substance diff/consumer/tests/package/install/readback 缺一即 BLOCK；AES-only、version-only、cache-only、dirty WIP、self-report 全拒，未全關不得自動 release。"},
    ]

    # Append requirements, tasks, acceptance cases and traceability.
    sources["requirements"] = deepcopy(r14["requirements"]) + [
        {"id": r["id"], "text": r["text"]} for r in REQUIREMENTS
    ]
    sources["dag"] = deepcopy(r14["dag"]) + deepcopy(TASKS)

    acceptance_cases = deepcopy(r14["acceptance_cases"])
    ac_counter = 229
    ac_by_req: dict[str, list[str]] = {}
    additive_ac: list[dict] = []
    for req in REQUIREMENTS:
        rid = req["id"]
        pos, neg, audit = AC_SPECS[rid]
        ac_by_req[rid] = []
        for kind, text in (("positive", pos), ("negative", neg), ("audit", audit)):
            aid = f"AC-AES-{ac_counter}"
            ac_counter += 1
            slug = rid.split("-")[-1]
            if kind == "audit":
                verification = f"planned:v1/tests/test_ambp_r15_final_audit.py::test_req_aes_{slug}_audit"
            else:
                verification = f"planned:v1/tests/test_req_{slug}_{kind}.py::test_req_{slug}_{kind}"
            case = {
                "id": aid,
                "requirement": rid,
                "expected": f"{rid} {text}",
                "verification": verification,
            }
            acceptance_cases.append(case)
            additive_ac.append({**case, "kind": kind})
            ac_by_req[rid].append(aid)
    assert ac_counter == 277
    sources["acceptance_cases"] = acceptance_cases

    source_refs_common = (
        "sources.json O-R15-01/O-R15-02/O-R15-03; "
        "research/aes-inner-chain-deep-rca-2026-12-24/deliverable/AES_INNER_CHAIN_DEEP_RCA.md; "
        "research/aes-ckrs-loop-rca-2026-12-24/deliverable/AES_CKRS_LOOP_RCA.md; "
        "research/aes-inner-chain-remediation-plan-2026-12-24/GOAL.md"
    )
    trace_additive = []
    for rid, tasks, workstreams, acs in TRACE:
        assert acs == ",".join(ac_by_req[rid])
        trace_additive.append({
            "requirement": rid,
            "tasks": tasks,
            "workstreams": workstreams,
            "acceptance_cases": acs,
            "source_refs": source_refs_common,
        })
    sources["requirement_traceability"] = deepcopy(r14["requirement_traceability"]) + trace_additive

    sources["lineage"] = deepcopy(r14["lineage"])
    sources["lineage"]["r15_addendum"] = {
        "base_revision": "2026.12.23-r14",
        "base_bundle_digest": R15_BASE_REF.removeprefix("bundle-digest:"),
        "preserved_counts": {"requirements": 130, "dag": 208, "acceptance_cases": 228},
        "new_requirement_ids": [r["id"] for r in REQUIREMENTS],
        "new_task_ids": [t["task_id"] for t in TASKS],
        "new_acceptance_ids": [a["id"] for a in additive_ac],
        "counts": {"requirements": 146, "dag": 225, "acceptance_cases": 276},
        "compatibility": "Additive append only; r14 130 REQ/208 DAG/228 AC and all earlier fields preserved verbatim; candidate not released and not history-rewritten.",
        "authorization_draft_ref": "research/aes-inner-chain-remediation-plan-2026-12-24/lanes/ambp-spec/owner-authorization-draft.md",
    }
    sources["r15_authorization_draft_ref"] = sources["lineage"]["r15_addendum"]["authorization_draft_ref"]

    # Verify additive invariants before writing.
    assert sources["requirements"][:130] == r14_snapshot["requirements"]
    assert sources["dag"][:208] == r14_snapshot["dag"]
    assert sources["acceptance_cases"][:228] == r14_snapshot["acceptance_cases"]
    assert len(sources["requirements"]) == 146
    assert len(sources["dag"]) == 225
    assert len(sources["acceptance_cases"]) == 276

    # DAG structural checks including all dependencies and cycles.
    known_tasks = {row["task_id"] for row in sources["dag"]}
    graph = {}
    for row in sources["dag"]:
        deps = [d.strip() for d in re.split(r"[,;]", str(row.get("depends_on", ""))) if d.strip()]
        assert all(d in known_tasks for d in deps), (row["task_id"], deps)
        graph[row["task_id"]] = deps
    visiting, visited = set(), set()
    def dfs(node: str) -> None:
        assert node not in visiting, f"cycle at {node}"
        if node in visited:
            return
        visiting.add(node)
        for dep in graph[node]:
            dfs(dep)
        visiting.remove(node)
        visited.add(node)
    for node in graph:
        dfs(node)

    # Acceptance/orphan checks for additive IDs.
    new_req_ids = {r["id"] for r in REQUIREMENTS}
    new_task_ids = {t["task_id"] for t in TASKS}
    new_ac_ids = {a["id"] for a in additive_ac}
    assert len(new_req_ids) == 16 and len(new_task_ids) == 17 and len(new_ac_ids) == 48
    tasks_in_trace = set()
    acs_in_trace = set()
    for row in trace_additive:
        assert row["requirement"] in new_req_ids
        task_ids = [x for x in row["tasks"].split(",") if x]
        assert all(t in new_task_ids for t in task_ids)
        that_acs = [x for x in row["acceptance_cases"].split(",") if x]
        assert all(a in new_ac_ids for a in that_acs)
        tasks_in_trace.update(task_ids)
        acs_in_trace.update(that_acs)
    assert tasks_in_trace == new_task_ids
    assert acs_in_trace == new_ac_ids
    assert {c["requirement"] for c in additive_ac} == new_req_ids

    # Verify every task's expected references an additive REQ and acceptance references additive ACs.
    for task in TASKS:
        refs = [part for part in task["expected"].split("[REQ:")[1].rstrip("]").split(",")]
        assert all(f"REQ-AES-{n}" in new_req_ids for n in refs), task["task_id"]
        acc_refs = [x for x in task["acceptance"].split(",") if x]
        assert all(a in new_ac_ids for a in acc_refs), task["task_id"]

    # Write canonical additive sources and sibling readable outputs.
    sources_path = LANE / "sources-r15-candidate.json"
    sources_path.write_text(json.dumps(sources, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8", newline="\n")

    req_payload = {
        "schema_version": 1,
        "base_revision": "2026.12.23-r14",
        "revision": R15_REVISION,
        "base_ref": R15_BASE_REF,
        "preserved_counts": {"requirements": 130, "dag": 208, "acceptance_cases": 228},
        "additive_counts": {"requirements": 16, "dag": 17, "acceptance_cases": 48},
        "total_counts": {"requirements": 146, "dag": 225, "acceptance_cases": 276},
        "requirements": REQUIREMENTS,
    }
    (LANE / "additive-requirements.json").write_text(
        json.dumps(req_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n"
    )
    (LANE / "additive-requirements.tsv").write_text(
        tsv([{"req_id": r["id"], "priority": r["priority"], "requirement": r["text"]}
             for r in REQUIREMENTS],
            ["req_id", "priority", "requirement"]),
        encoding="utf-8", newline="\n"
    )
    (LANE / "dag-additive.tsv").write_text(
        tsv(TASKS, ["task_id", "depends_on", "write_scope", "expected",
                    "owner", "acceptance", "rollback"]),
        encoding="utf-8", newline="\n"
    )
    (LANE / "acceptance-additive.tsv").write_text(
        tsv(additive_ac, ["id", "requirement", "kind", "expected", "verification"]),
        encoding="utf-8", newline="\n"
    )
    (LANE / "traceability-additive.tsv").write_text(
        tsv(trace_additive, ["requirement", "tasks", "workstreams",
                             "acceptance_cases", "source_refs"]),
        encoding="utf-8", newline="\n"
    )

    # Baseline/WIP evidence, read-only snapshot of committed identity and dirty work.
    wip_map = {
        "AES/src/aes/child_runtime.py": ["REQ-AES-132", "T216", "REQ-AES-146"],
        "AES/v1/tests/test_inner_chain_runtime_resolution.py": ["REQ-AES-132", "T216", "REQ-AES-146"],
        "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py": ["REQ-AES-133", "T213"],
        "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py": ["REQ-AES-133", "T213"],
        "AES-CKRS/plugin-dist/ckrs/plugin.json": ["REQ-AES-133,REQ-AES-140", "T214"],
        "AES-CKRS/scripts/build_release.py": ["REQ-AES-140", "T214"],
        "AES-PA-ASES/scripts/build-plugins.py": ["REQ-AES-131,REQ-AES-140", "T210"],
        "AES-PA-ASES/src/pa_ases/cli.py": ["REQ-AES-134", "T211"],
        "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler": ["REQ-AES-131,REQ-AES-140", "T210"],
        "AES-PA-ASES/plugin-dist/pa-ases-fde-stack": ["REQ-AES-131,REQ-AES-140", "T210"],
    }
    wip_prefix_map = [
        ("AES/AMBP/", ["REQ-AES-135,REQ-AES-137,REQ-AES-146", "T209,T218,T219"]),
        ("AES/src/aes/binding_v1.py", ["REQ-AES-138", "T217"]),
        ("AES/src/aes/full_scope.py", ["REQ-AES-144", "T220"]),
        ("AES/core/AES.lock.json", ["REQ-AES-132,REQ-AES-146", "T209,T216"]),
        ("AES/AGENTS.md", ["REQ-AES-142,REQ-AES-146", "T224"]),
        ("AES/README.md", ["REQ-AES-142,REQ-AES-146", "T224"]),
        ("AES/HANDOFF.md", ["REQ-AES-142,REQ-AES-146", "T224"]),
    ]
    repos = {
        "AES": WORKSPACE / "AES",
        "AES-CKRS": WORKSPACE / "AES-CKRS",
        "AES-PA-ASES": WORKSPACE / "AES-PA-ASES",
    }
    baseline = {"schema_version": 1, "kind": "R15_COMMITTED_BASELINE_AND_WIP_SNAPSHOT",
                "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
                "r14_bundle_digest": R15_BASE_REF.removeprefix("bundle-digest:"),
                "captured_at_utc": datetime.now(timezone.utc).isoformat(),
                "pinned_baseline": {
                    "AES": "6d38d9628b62ee467151f026543fb2bc81f6372f",
                    "AES-CKRS": "7104d26814309ac4635366db44775df5d9710447",
                    "AES-PA-ASES": "633358414f4d98318646799dda250a323e9d4008",
                },
                "interpretation": "pinned_baseline is the only construction baseline; repos below are live observations that may drift because other active sessions can write/commit concurrently.",
                "wip_policy": "Dirty/untracked files are candidate patches only; zero acceptance/release credit until clean-branch commit+test+receipt.",
                "repos": {}}
    for name, path in repos.items():
        status = git(path, "status", "--porcelain")
        rows = []
        for line in status.splitlines():
            code = line[:2]
            rel = line[3:].strip()
            rows.append({"code": code, "path": rel})
        mapped = []
        for row in rows:
            row_abs = f"{name}/{row['path']}"
            match = None
            for prefix, mapping in wip_map.items():
                if row_abs == prefix or row_abs.startswith(prefix + "/"):
                    match = mapping
                    break
            if match is None:
                for prefix, mapping in wip_prefix_map:
                    if row_abs.startswith(prefix):
                        match = mapping
                        break
            mapped.append({**row, "absorption": match or ["REQ-AES-146", "T209", "map during T209-T225 clean-branch replay"]})
        baseline["repos"][name] = {
            "observed_commit": git(path, "rev-parse", "HEAD"),
            "observed_head_matches_pinned": git(path, "rev-parse", "HEAD") == baseline["pinned_baseline"][name],
            "tree": git(path, "rev-parse", "HEAD^{tree}"),
            "branch": git(path, "rev-parse", "--abbrev-ref", "HEAD"),
            "tags_at_head": [t for t in git(path, "tag", "--points-at", "HEAD").splitlines() if t],
            "remotes": [r for r in git(path, "remote", "-v").splitlines() if r],
            "dirty": bool(rows),
            "wip": mapped,
        }
    ev = LANE / "evidence"
    (ev / "r14-committed-sources.json").write_bytes(r14_bytes)
    (ev / "baseline-wip-snapshot.json").write_text(
        json.dumps(baseline, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n"
    )
    append_audit = {
        "schema_version": 1,
        "source_mode": "git show HEAD:AMBP/sources.json",
        "r14_sources_bytes": len(r14_bytes),
        "r14_counts": {"requirements": 130, "dag": 208, "acceptance_cases": 228},
        "r14_sources_sha256": sha256_bytes(r14_bytes),
        "r14_sources_commit": git(WORKSPACE / "AES", "rev-parse", "HEAD"),
        "r15_counts": {"requirements": len(sources["requirements"]),
                       "dag": len(sources["dag"]),
                       "acceptance_cases": len(sources["acceptance_cases"])},
        "preserved_prefix_equal": {
            "requirements": sources["requirements"][:130] == r14_snapshot["requirements"],
            "dag": sources["dag"][:208] == r14_snapshot["dag"],
            "acceptance_cases": sources["acceptance_cases"][:228] == r14_snapshot["acceptance_cases"],
            "turns": sources["turns"][:len(r14_snapshot["turns"])] == r14_snapshot["turns"],
        },
        "additive_ids": {
            "requirements": [r["id"] for r in REQUIREMENTS],
            "tasks": [t["task_id"] for t in TASKS],
            "acceptance_cases": [a["id"] for a in additive_ac],
        },
        "traceability_orphans": {
            "orphan_tasks": sorted(new_task_ids - tasks_in_trace),
            "orphan_acceptance_cases": sorted(new_ac_ids - acs_in_trace),
            "orphan_requirements": sorted(new_req_ids - {r["requirement"] for r in trace_additive}),
        },
        "dag_cycle": False,
    }
    (ev / "additive-append-audit.json").write_text(
        json.dumps(append_audit, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    build()
