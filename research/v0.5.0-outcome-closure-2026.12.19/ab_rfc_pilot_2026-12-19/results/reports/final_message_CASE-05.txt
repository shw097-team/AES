以下僅依據目前工作目錄中的 `rfc6749.md`（RFC 6749，§4.1.2、§4.1.2.1）回答；行號均為該檔實際行號。未使用 CKRS 外掛或相關工具鏈。

### (1) 成功回應中 `code` 的必要性、到期與最長壽命

- **前提與傳送方式**：資源所有者授予存取請求時，授權伺服器簽發授權碼，並依 Appendix B 以 `application/x-www-form-urlencoded` 格式，將參數加至 redirection URI 的 query component 交付給 client（`rfc6749.md` §4.1.2，第 1468–1472 行）。
- **必要性：`REQUIRED`**：`code` 是由授權伺服器產生的授權碼（第 1474–1475 行）。
- **到期義務：`MUST`**：授權碼 **MUST expire shortly after it is issued**，以降低洩漏風險（第 1476–1477 行）。原文要求「簽發後不久到期」，但未在此句指定固定的分鐘數。
- **最長壽命：10 分鐘只是 `RECOMMENDED`**：`A maximum authorization code lifetime of 10 minutes is RECOMMENDED`（第 1477–1479 行）。因此，10 分鐘上限是建議值，不是 `MUST`。

### (2) 授權碼被使用超過一次時，授權伺服器的義務與兜底義務

- client 端義務為：`The client MUST NOT use the authorization code more than once`（`rfc6749.md` §4.1.2，第 1479、1489 行）。
- 若授權碼被使用超過一次：
  - 授權伺服器 **`MUST deny the request`**：必須拒絕該請求（第 1489–1490 行）。
  - 授權伺服器 **`SHOULD revoke (when possible) all tokens previously issued based on that authorization code`**：應在可能時撤銷先前基於該授權碼簽發的所有 tokens（第 1490–1492 行）。此處是 `SHOULD`，並保留 `when possible` 條件，不是無條件 `MUST`。
- 此外，原文規定授權碼與 client identifier 及 redirection URI 綁定（第 1492–1493 行）。

### (3) 成功回應中 `state` 的條件性必要與值要求

- **條件性 `REQUIRED`**：只有當 client 的授權請求中出現 `state` 參數時，回應中的 `state` 才為 `REQUIRED`：`REQUIRED if the "state" parameter was present in the client authorization request`（`rfc6749.md` §4.1.2，第 1495–1497 行）。
- **值要求**：其值必須是 **`The exact value received from the client`**，即從 client 收到的完全相同值（第 1497–1498 行）。
- 因此，若原授權請求未帶 `state`，本條並未使回應中的 `state` 成為 `REQUIRED`。

### (4) redirection URI 或 client_id 缺失、無效、不符時的處理與重導限制

原文規定，若請求因下列原因失敗：

1. redirection URI **缺失、無效或不符**（missing, invalid, or mismatching）；或
2. client identifier **缺失或無效**（missing or invalid），

則授權伺服器：

- **`SHOULD inform the resource owner of the error`**：應告知資源所有者錯誤（`rfc6749.md` §4.1.2.1，第 1515–1518 行）；此為 `SHOULD`，不是 `MUST`。
- **`MUST NOT automatically redirect the user-agent to the invalid redirection URI`**：不得自動將 user-agent 重導至該無效的 redirection URI（第 1518–1519 行）；此為 `MUST NOT`。

### (5) 資源所有者拒絕或其他失敗時，錯誤回應的傳送方式及 `error` 格式

**傳送方式與適用條件**

- 當資源所有者拒絕存取請求，或請求因「**missing or invalid redirection URI 以外**」的原因失敗時，授權伺服器會將下列參數加至 redirection URI 的 query component，並依 Appendix B 使用 `application/x-www-form-urlencoded` 格式來通知 client（`rfc6749.md` §4.1.2.1，第 1521–1525 行）。
- 此段原文使用直述句 **`informs the client`**，沒有以 `MUST`、`SHOULD` 等大寫規範詞標示傳送義務。
- 換言之，因 redirection URI 缺失或無效而失敗的情形，不在本段所列的「other than a missing or invalid redirection URI」範圍內；該情形依前述 §4.1.2.1 第 1515–1519 行處理。

**`error` 的格式要求**

- **`REQUIRED`**，且必須是下列列表中的**單一 ASCII `[USASCII]` error code**（`rfc6749.md` §4.1.2.1，第 1527–1529 行）：
  - `invalid_request`：缺少必要參數、參數值無效、參數重複，或請求格式錯誤（第 1531–1534 行）。
  - `unauthorized_client`：client 無權以此方法請求授權碼（第 1546–1548 行）。
  - `access_denied`：資源所有者或授權伺服器拒絕請求（第 1550–1552 行）。
  - `unsupported_response_type`：授權伺服器不支援以此方法取得授權碼（第 1554–1556 行）。
  - `invalid_scope`：請求的 scope 無效、未知或格式錯誤（第 1558–1559 行）。
  - `server_error`：發生阻礙滿足請求的預期外狀況（第 1561–1564 行）；原文並說明，係因 HTTP 500 無法透過 HTTP redirect 傳回 client（第 1564–1566 行）。
  - `temporarily_unavailable`：因暫時過載或維護而目前無法處理請求（第 1568–1571 行）；原文並說明，係因 HTTP 503 無法透過 HTTP redirect 傳回 client（第 1571–1573 行）。
- **字元限制：`MUST NOT`**：`error` 參數值不得包含集合 `%x20-21 / %x23-5B / %x5D-7E` 之外的字元（第 1575–1576 行）。
- 另於錯誤回應中，若 client 的授權請求曾帶 `state`，`state` 為 `REQUIRED`，且必須是從 client 收到的完全相同值（第 1603–1606 行）。