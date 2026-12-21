# Proposal — AES v0.9.0 / AMBP 2026.12.21-r10

## 目標

整合 R2-P8 RCA 與全棧 LOOP，完成 OIRP、AIKD、CEE／evidence、SBB、RCA Specialist、strict gate、CKRS handoff/tree pin、host lanes／CI／dogfood，修補 AMBP、AES、AES-PA-ASES、AES-CKRS 並版本化交付。

## 現行定案

- AES `0.7.0`、AMBP `2026.12.21-r8`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）。
- Plugins：Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`。
- Runtime：`V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`；R2-P8 全部 runtime AC `PASS_TESTED`。
- 本地證據：`TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- 可選待辦：作品授權維持現狀、外部獨立評測、J5／宿主簽章；不阻斷，不改 ruleset。

## 範圍

- 修補 AMBP r8 sources/Blueprint/OpenSpec/acceptance/bundle/lock/profile。
- 完成三 repo runtime、負測、全量回歸、dogfood、版本化封裝、install/readback 與 GitHub push。
- 保留舊 tags／bytes／歷史 evidence；原始上游唯讀；CEE 固定 `DESCRIPTIVE_ONLY`。


## r9 FSC 全棧閉環升級（2026.12.21-r9）

整合《AES全棧工程閉環_升級藍圖》(AES-FSC-2026.12.21-r1) 與《AES 全棧閉環_升級_討論》：DOP 用途驅動治理、RCC 全域需求閉合、TRC 工具鏈落地義務、EDL 實質進化閉環、JIT 全能力路由、CI 修補與 closure preflight；同一 AES 控制面投影，不新增第四 runtime。AMBP r9、AES 0.8.0、tag v0.8.0、升格主用＋可執行施工；舊 r8/tags/bytes 保留。


## r10 全棧落地（2026.12.21-r10 / AES 0.9.0）

真實安裝與鑑定工具鏈（OpenSpec 2.4.1/mise 2026.12.14/REA 7.2.0/zizmor 1.33.1/Node 24.24.0/Python/pytest/Git）、TRC execute_qualification_command、RCC closure strict identity、canonical DAG 修補、loop audit 整合與真實缺陷 EDL；消除現行候選/缺口詞樣；history r9 preserved。
