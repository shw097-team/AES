(() => {
  "use strict";
  let currentTaskId = "";
  let currentState = null;
  let selectedCandidates = new Set();
  let pollInFlight = false;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  async function api(path, options = {}) {
    const init = { ...options, headers: { "Content-Type": "application/json", ...(options.headers || {}) } };
    if (options.body && typeof options.body !== "string") init.body = JSON.stringify(options.body);
    const res = await fetch(path, init);
    let body;
    try { body = await res.json(); } catch { body = { ok: false, error: { code: "BAD_RESPONSE", message: `HTTP ${res.status}` } }; }
    if (!res.ok || body.ok === false) {
      const err = body.error || {};
      throw new Error(`${err.code || `HTTP_${res.status}`}: ${err.message || "request failed"}`);
    }
    return body;
  }

  function setError(id, message) { $(id).textContent = message || ""; }
  function gradeBucket(status) {
    if (status === "VERIFIED") return "VERIFIED";
    if (status === "INSUFFICIENT") return "INSUFFICIENT";
    if (status === "BLOCKED") return "BLOCKED";
    return "UNVERIFIED";
  }
  function badge(bucket) { return `<span class="badge ${bucket.toLowerCase()}">${esc(bucket)}</span>`; }
  function parseHosts(text) { return String(text || "").split(/[\s,;]+/).map(s => s.trim()).filter(Boolean); }

  async function loadTasks(preferredId = null) {
    try {
      const data = await api("/api/tasks");
      const sel = $("task-select");
      sel.innerHTML = "";
      if (!data.tasks.length) {
        sel.innerHTML = '<option value="">（尚無任務）</option>';
      } else {
        data.tasks.forEach(t => {
          const opt = document.createElement("option");
          opt.value = t.task_id;
          opt.textContent = `${t.task_id.slice(-8)} · ${t.current_state} · ${(t.question || "").slice(0, 36)}`;
          sel.appendChild(opt);
        });
      }
      const choose = preferredId || currentTaskId || (data.tasks[0] && data.tasks[0].task_id) || "";
      if (choose) { sel.value = choose; if (choose !== currentTaskId) await loadTask(choose); }
    } catch (err) { setError("create-error", err.message); }
  }

  async function loadTask(taskId) {
    if (!taskId) return;
    currentTaskId = taskId;
    try {
      currentState = await api(`/api/tasks/${encodeURIComponent(taskId)}`);
      render(currentState);
    } catch (err) { setError("last-error", err.message); }
  }

  function updateStageElements(state) {
    const byKey = Object.fromEntries((state.stages || []).map(s => [s.key, s]));
    document.querySelectorAll("#state-machine li").forEach(li => {
      const key = li.dataset.stage;
      const s = byKey[key] || { status: "pending" };
      li.dataset.status = s.status || "pending";
      li.querySelector(".state-status").textContent = s.status || "pending";
      li.title = (s.error || "");
    });
  }

  function renderCandidates(state) {
    const body = document.querySelector("#candidate-table tbody");
    const cands = (state.discovery && state.discovery.candidates) || [];
    body.innerHTML = "";
    if (!cands.length) {
      body.innerHTML = '<tr><td colspan="6" class="muted">尚無 discovery 候選來源。</td></tr>';
    }
    for (const c of cands) {
      const tr = document.createElement("tr");
      const checked = selectedCandidates.has(c.candidate_id) ? "checked" : "";
      const scopeText = c.within_task_scope ? "在授權範圍內" : "超出初始範圍（需用戶確認）";
      const statusMap = { approved: "APPROVED", pending_user: "PENDING_USER", unapproved: c.within_task_scope ? "READY_FOR_AGENT_APPROVAL" : "NEEDS_USER_APPROVAL" };
      tr.innerHTML = `
        <td><input type="checkbox" class="candidate-checkbox" data-candidate-id="${esc(c.candidate_id)}" ${checked}></td>
        <td><code>${esc(c.candidate_id)}</code></td>
        <td><code>${esc(c.host)}</code></td>
        <td><code>${esc(c.url)}</code></td>
        <td>${esc(scopeText)}</td>
        <td><strong>${esc(statusMap[c.approval_status] || c.approval_status)}</strong></td>`;
      body.appendChild(tr);
    }
    body.querySelectorAll(".candidate-checkbox").forEach(cb => {
      cb.addEventListener("change", () => {
        const id = cb.dataset.candidateId;
        if (cb.checked) selectedCandidates.add(id); else selectedCandidates.delete(id);
        updateButtons(state);
      });
    });
    const pendingWrap = $("pending-approvals");
    const pending = (state.approvals && state.approvals.pending_hosts) || [];
    if (!pending.length) {
      pendingWrap.classList.add("hidden");
      $("pending-list").innerHTML = "";
    } else {
      pendingWrap.classList.remove("hidden");
      $("pending-list").innerHTML = pending.map(p => `
        <div class="pending-row">
          <div><strong><code>${esc(p.host)}</code></strong><br><span class="muted">${esc(p.url || "")} · ${esc(p.reason || "")}</span></div>
          <div class="actions">
            <button type="button" data-pending-approve="${esc(p.pending_id)}">明確批准（User）</button>
            <button type="button" class="secondary" data-pending-reject="${esc(p.pending_id)}">拒絕</button>
          </div>
        </div>`).join("");
      $("pending-list").querySelectorAll("[data-pending-approve]").forEach(btn => btn.addEventListener("click", () => approvePending(btn.dataset.pendingApprove)));
      $("pending-list").querySelectorAll("[data-pending-reject]").forEach(btn => btn.addEventListener("click", () => rejectPending(btn.dataset.pendingReject)));
    }
  }

  function updateButtons(state) {
    const busy = !!state.active_job;
    const briefReady = state.brief && state.brief.status === "READY_FOR_RESEARCH";
    const canDiscover = briefReady && !(state.discovery && state.discovery.ok);
    const hasCandidates = (state.discovery && state.discovery.candidate_count) > 0;
    const hasPending = ((state.approvals && state.approvals.pending_hosts) || []).length > 0;
    const hasApproved = ((state.approvals && state.approvals.approved_urls) || []).length > 0;
    const fetchDone = state.stages && (state.stages.find(s => s.key === "fetch") || {}).done;
    $("btn-discover").disabled = busy || !canDiscover;
    $("btn-agent-approve").disabled = busy || !hasCandidates;
    $("btn-approve-selected").disabled = busy || selectedCandidates.size === 0;
    $("btn-fetch").disabled = busy || !hasApproved || hasPending || fetchDone;
    $("btn-synthesize").disabled = busy || !fetchDone;
    $("btn-template").disabled = busy || !fetchDone;
  }

  function render(state) {
    const q = state.question || "";
    $("task-summary").innerHTML = `
      <strong>${esc(state.task_id)}</strong> · ${esc(state.profile_version || "")} · base CKRS ${esc(state.core_version || "")}<br>
      ${esc(q)}<br>
      <span class="muted">Scope ${esc(state.scope_id)} · authorized hosts: ${esc((state.authorized_hosts || []).join(", ") || "(none)")}</span>`;
    updateStageElements(state);
    const job = state.active_job;
    if (job) {
      $("job-banner").classList.remove("hidden");
      $("job-banner").textContent = `執行中：${job.action} → ${job.state}（${job.started_at || ""}）`;
    } else {
      $("job-banner").classList.add("hidden");
    }
    setError("last-error", state.last_error ? `${state.last_error.code}: ${state.last_error.message}` : "");
    // Brief
    if (state.brief) {
      const b = state.brief;
      $("brief-view").innerHTML = `
        <div><strong>狀態：</strong>${esc(b.status)}（scope ${esc((b.scope || {}).status)}）</div>
        <div><strong>複雜度：</strong>${esc(b.depth)} · markers: ${esc((b.complexity_markers || []).join(", ") || "—")}</div>
        <div><strong>子問題：</strong>${esc((b.subquestions || []).join(" / ") || "—")}</div>
        <div><strong>交付格式：</strong>${esc((b.output || []).join(", "))}</div>`;
    } else {
      $("brief-view").textContent = "尚未建立 CKRS brief。";
    }
    // Discovery / approvals
    renderCandidates(state);
    // Fetches
    const fbody = document.querySelector("#fetch-table tbody");
    const fetches = state.fetches || [];
    fbody.innerHTML = fetches.length ? fetches.map(f => `
      <tr>
        <td><code>${esc(f.fetch_id)}</code></td>
        <td><code>${esc(f.host || "")}</code><br><code>${esc(f.original_url || "")}</code></td>
        <td><strong>${esc(f.status)}</strong>${f.http_status ? ` · HTTP ${esc(f.http_status)}` : ""}${f.reason ? `<br><span class="muted">${esc(f.reason)}</span>` : ""}</td>
        <td>${esc(f.attempts ?? "—")} / ${esc(f.retry_count ?? "—")}${f.approval_required_host ? `<br><span class="muted">approval: ${esc(f.approval_required_host)}</span>` : ""}</td>
        <td><code>${esc(f.snapshot_sha256 || "—")}</code></td>
        <td><code>${esc(f.coverage_label || "—")}</code></td>
      </tr>`).join("") : '<tr><td colspan="6" class="muted">尚未抓取。</td></tr>';
    // Grading
    const grading = state.grading || {};
    if (grading.present && grading.research_status) {
      $("grade-banner").innerHTML = `
        <strong>CKRS research_status：</strong><span class="badge ${grading.research_status === "COMPLETE" ? "verified" : grading.research_status === "BLOCKED" ? "blocked" : "insufficient"}">${esc(grading.research_status)}</span>
        · ${esc(grading.status_reason || "")}
        <br><span class="muted">decision_digest: <code>${esc(grading.decision_digest || "")}</code></span>`;
    } else {
      $("grade-banner").textContent = "尚未完成 CKRS evidence-verify 分級。";
    }
    const gbody = document.querySelector("#grade-table tbody");
    const claims = grading.claims || [];
    gbody.innerHTML = claims.length ? claims.map(c => {
      const bucket = gradeBucket(c.status);
      const challenge = c.challenge || {};
      const refs = (c.support_refs || []).map(r => `<code>${esc(r.locator || "")}</code>`).join("<br>") || "—";
      return `<tr>
        <td><code>${esc(c.claim_id)}</code></td>
        <td>${esc(c.text)}</td>
        <td>${badge(bucket)}</td>
        <td>${esc(c.status)} · ${esc(c.reason)}</td>
        <td>${esc(c.independent_support_count ?? 0)}<br>${refs}</td>
        <td>${esc(challenge.outcome || "—")}</td>
      </tr>`;
    }).join("") : '<tr><td colspan="6" class="muted">尚未有 claims。</td></tr>';
    const covBody = document.querySelector("#coverage-table tbody");
    const fams = grading.families || {};
    covBody.innerHTML = Object.keys(fams).length ? ["knowledge", "memory", "web"].filter(k => fams[k]).map(k => {
      const f = fams[k] || {};
      const chans = f.channels || [];
      const labels = [...new Set(chans.map(c => c.retrieval_label).filter(Boolean))].join(", ");
      const reasons = [...new Set(chans.map(c => c.reason || c.coverage_error).filter(Boolean))].join(", ");
      return `<tr><td>${esc(k)}</td><td><strong>${esc(f.outcome)}</strong></td><td>${String(!!f.attempted)}</td><td>${esc([labels, reasons].filter(Boolean).join(" · ") || "—")}</td></tr>`;
    }).join("") : '<tr><td colspan="4" class="muted">尚未分級。</td></tr>';
    // Gaps & downloads from delivery
    const deliveries = (state.delivery && state.delivery.downloads) || state.downloads || [];
    if (deliveries.length) {
      $("downloads").innerHTML = deliveries.map(d => `<a href="${esc(d.url)}">下載 ${esc(d.name)}</a>`).join("");
    } else {
      $("downloads").innerHTML = "";
    }
    const deliveryPresent = state.delivery && state.delivery.present;
    if (deliveryPresent && state.downloads && state.downloads.length) {
      $("gaps-view").innerHTML = `<h3>交付下載</h3><p class="muted">固定格式：結論 MD、主張分級表、覆蓋帳本 JSON、未解缺口清單與完整 ZIP。</p>`;
    } else {
      $("gaps-view").innerHTML = "";
    }
    updateButtons(state);
  }

  async function createTask(ev) {
    ev.preventDefault();
    setError("create-error", "");
    try {
      const body = {
        question: $("question").value,
        scope_id: $("scope-id").value,
        authorized_hosts: parseHosts($("authorized-hosts").value),
        search_query: $("search-query").value || null,
        retries: Number($("retries").value || 0),
      };
      const st = await api("/api/tasks", { method: "POST", body });
      currentTaskId = st.task_id;
      currentState = st;
      selectedCandidates.clear();
      render(st);
      await loadTasks(st.task_id);
    } catch (err) { setError("create-error", err.message); }
  }

  async function postAction(path, body = {}) {
    if (!currentTaskId) return;
    const st = await api(`/api/tasks/${encodeURIComponent(currentTaskId)}/${path}`, { method: "POST", body });
    currentState = st;
    render(st);
  }

  async function discover() { setError("last-error", ""); setError("create-error", ""); try { await postAction("discover"); } catch (err) { setError("last-error", err.message); } }
  async function approveSelected() {
    const ids = [...selectedCandidates];
    if (!ids.length) return;
    try { await postAction("approve", { candidate_ids: ids, actor: "user" }); selectedCandidates.clear(); render(currentState); }
    catch (err) { setError("last-error", err.message); }
  }
  async function agentApprove() {
    if (!currentState || !currentState.discovery) return;
    const hosts = [...new Set((currentState.discovery.candidates || []).map(c => c.host))];
    try { await postAction("approve", { hosts, actor: "agent" }); }
    catch (err) { setError("last-error", err.message); }
  }
  async function fetchApproved() { try { await postAction("fetch"); } catch (err) { setError("last-error", err.message); } }
  async function approvePending(pendingId) {
    const p = ((currentState.approvals || {}).pending_hosts || []).find(x => x.pending_id === pendingId);
    if (!p) return;
    if (!window.confirm(`主機 ${p.host} 超出初始任務範圍或由 redirect 誘導。確定以 User 身分明確批准？`)) return;
    try { await postAction("approve", { hosts: [p.host], actor: "user", user_confirmed: true }); }
    catch (err) { setError("last-error", err.message); }
  }
  async function rejectPending(pendingId) {
    try { await postAction("reject-pending", { pending_id: pendingId }); }
    catch (err) { setError("last-error", err.message); }
  }
  function fillTemplate() {
    const f = (currentState && currentState.fetches || []).find(x => x.status === "HIT" || x.status === "PARTIAL");
    const fetchId = f ? f.fetch_id : "fetch-001";
    const example = {
      conclusion_md: "（Muse 原生綜合結論；每條結論以 claim_id 對應下方 claims。）",
      claims: [{
        claim_id: "C1",
        text: "主張文字",
        material: true,
        challenge_query: "NO-COUNTEREVIDENCE-TOKEN",
        support: [{ fetch_id: fetchId, line: 8, excerpt: "此處填入該快照檔第 8 行的原文片段", authority: "official", freshness: "current" }],
        contrary: [],
        contrary_disposition: "UNRESOLVED",
        quantitative: false,
      }],
      unresolved_gaps: [],
    };
    $("synthesis-json").value = JSON.stringify(example, null, 2);
    setError("synthesis-error", "已填入範本；請查看任務 snapshots/<fetch_id>/*.md 後改成真實 line 與 excerpt。");
  }
  async function synthesize() {
    setError("synthesis-error", "");
    let synth;
    try { synth = JSON.parse($("synthesis-json").value); }
    catch (err) { setError("synthesis-error", `JSON 格式錯誤：${err.message}`); return; }
    try { await postAction("synthesize", synth); }
    catch (err) { setError("synthesis-error", err.message); }
  }

  async function poll() {
    if (!currentTaskId || pollInFlight) return;
    pollInFlight = true;
    try {
      const st = await api(`/api/tasks/${encodeURIComponent(currentTaskId)}`);
      currentState = st;
      render(st);
    } catch (err) {
      // transient poll error; keep UI usable
    } finally { pollInFlight = false; }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    $("create-form").addEventListener("submit", createTask);
    $("task-select").addEventListener("change", async (e) => {
      selectedCandidates.clear();
      await loadTask(e.target.value);
    });
    $("btn-refresh-task").addEventListener("click", () => loadTasks(currentTaskId));
    $("btn-discover").addEventListener("click", discover);
    $("btn-approve-selected").addEventListener("click", approveSelected);
    $("btn-agent-approve").addEventListener("click", agentApprove);
    $("btn-fetch").addEventListener("click", fetchApproved);
    $("btn-template").addEventListener("click", fillTemplate);
    $("btn-synthesize").addEventListener("click", synthesize);
    try {
      const profile = await api("/api/profile");
      $("chip-profile").textContent = `${profile.runtime.profile_id} ${profile.runtime.profile_version} · CKRS ${profile.runtime.core_version}`;
    } catch (err) { setError("create-error", err.message); }
    await loadTasks();
    setInterval(poll, 1200);
  });
})();
