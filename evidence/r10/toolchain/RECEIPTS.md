# r10 Toolchain Qualification Receipts

| tool | version | state | executable | license | rollback |
|---|---|---|---|---|---|
| openspec | 2.4.1 | ACTIVE | `C:\Projects\Agent_Workspace\AES_Workspace\tools\node-v24.24.0-win-x64\node.exe` | MIT | npm install -g @fission-ai/openspec@2.0.0 |
| mise | 2026.12.14 | ACTIVE | `C:\Projects\Agent_Workspace\AES_Workspace\tools\mise\bin\mise.exe` | MIT | remove tools/mise (previous state NOT_INSTALLED) |
| rea | 7.2.0 | ACTIVE | `C:\Projects\Agent_Workspace\AES_Workspace\tools\node-v24.24.0-win-x64\node.exe` | MIT | npm uninstall -g rea-agents (previous state NOT_INSTALLED) |
| zizmor | 1.33.1 | ACTIVE | `C:\Users\user\AppData\Local\Programs\Python\Python311\Scripts\zizmor.exe` | MIT | python -m pip uninstall -y zizmor |
| node | 24.24.0 | ACTIVE | `C:\Projects\Agent_Workspace\AES_Workspace\tools\node-v24.24.0-win-x64\node.exe` | MIT | remove tools/node-v24.24.0-win-x64; user PATH cleanup |
| python | 3.11.9 | ACTIVE | `C:\Users\user\AppData\Local\Programs\Python\Python311\python.exe` | PSF | existing system runtime (no change) |
| pytest | 9.1.1 | ACTIVE | `C:\Users\user\AppData\Local\Programs\Python\Python311\python.exe` | MIT | python -m pip uninstall pytest |
| git | 2.53.0 | ACTIVE | `C:\Program Files\Git\cmd\git.EXE` | GPL-2.0-only | existing system runtime (no change) |

All probes are local process executions; claim ceiling TEST_ENV_ONLY; host_authenticity_verified=false.
