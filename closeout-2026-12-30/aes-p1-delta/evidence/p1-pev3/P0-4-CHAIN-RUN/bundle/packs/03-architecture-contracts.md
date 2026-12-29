# PACK03 · 架構、契約與宿主（PA-ASES-NATIVE-CONSTRUCTION）

## 組件

- **pa_ases.compiler**：DISCOVERY/COMPILE/REVISE
- **pa_ases.bundle**：bundle 契約與原子匯入
- **pa_ases.execution**：DAG、checkpoint、idempotent 效果
- **pa_ases.assure**：readiness、exact-set、獨立重判
- **pa_ases.poc0**：SQLite 文件庫、繁中 UI、備份還原
- **pa_ases.deliver**：私人發行、安裝、讀回、回復

## 契約

- `bundle`：schema/digest/path/exact inventory 後才切 current
- `task`：每個 checkpoint 綁 input digest 與 attempt
- `receipt`：逐案 raw + exact set + subject tree digest

## 宿主角色

- Codex：施工與本地驗收（VERIFIED_LOCAL）
- Work：部署面（LIMITED）
- Chat：部署面（LIMITED）
