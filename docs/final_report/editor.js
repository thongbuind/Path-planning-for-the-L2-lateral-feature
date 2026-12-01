(() => {
  const DRAFT_KEY = `final_report_draft_v1:${window.location.pathname}`;
  const AUTOSAVE_DELAY_MS = 700;
  const SYNC_INTERVAL_MS = 2500;
  const docRoot = document.getElementById("document");
  if (!docRoot) return;

  function hashText(str) {
    let h = 2166136261;
    for (let i = 0; i < str.length; i += 1) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return (h >>> 0).toString(16);
  }

  let initialDiskHtml = docRoot.innerHTML;
  let initialDiskHash = hashText(initialDiskHtml);
  let fileHandle = null;
  let isEditing = true;
  let isDirty = false;
  let zoom = 1;
  let draftTimer = null;
  let autosaveTimer = null;
  let paginationTimer = null;
  let paginationPending = false;
  let isComposing = false;
  let editBeforeInput = null;
  let editBeforeComposition = null;
  let paginationViewport = null;
  let lastVisibleCaret = null;

  let serverMode = false;
  let currentEtag = null;
  let isSaving = false;
  let pendingSave = false;
  let conflictDetected = false;

  // Tạo thanh công cụ nổi ở đầu body (sẽ bị loại bỏ khi serialize lưu HTML)
  const toolbar = document.createElement("header");
  toolbar.className = "editor-toolbar no-print";
  toolbar.innerHTML = `
    <div class="editor-toolbar__group">
      <span class="editor-toolbar__title">Final Report · A4 Dọc</span>
      <span id="tb-status" class="editor-toolbar__status" data-state="editing">Đang kiểm tra kết nối...</span>
    </div>
    <div class="editor-toolbar__group">
      <button type="button" class="tb-btn is-active" id="tb-toggle-edit">Sửa trực tiếp</button>
      <button type="button" class="tb-btn" id="tb-preview">Xem trước PDF</button>
      <span class="tb-sep"></span>
      <button type="button" class="tb-btn" id="tb-zoom-out" title="Thu nhỏ">−</button>
      <span class="tb-zoom-label" id="tb-zoom-label">100%</span>
      <button type="button" class="tb-btn" id="tb-zoom-in" title="Phóng to">+</button>
      <span class="tb-sep"></span>
      <button type="button" class="tb-btn" id="tb-revert" title="Khôi phục nội dung file gốc trên đĩa">Khôi phục gốc</button>
      <button type="button" class="tb-btn tb-btn--primary" id="tb-save" title="Lưu thay đổi ra file HTML (Cmd/Ctrl+S)">Lưu HTML</button>
      <button type="button" class="tb-btn" id="tb-print" title="In hoặc lưu thành PDF khổ A4">Xuất PDF</button>
    </div>
  `;
  document.body.prepend(toolbar);

  const statusEl = document.getElementById("tb-status");
  const toggleEditBtn = document.getElementById("tb-toggle-edit");
  const previewBtn = document.getElementById("tb-preview");
  const zoomOutBtn = document.getElementById("tb-zoom-out");
  const zoomInBtn = document.getElementById("tb-zoom-in");
  const zoomLabelEl = document.getElementById("tb-zoom-label");
  const revertBtn = document.getElementById("tb-revert");
  const saveBtn = document.getElementById("tb-save");
  const printBtn = document.getElementById("tb-print");

  function setStatus(state, text) {
    statusEl.dataset.state = state;
    statusEl.textContent = text;
  }

  function formatNowTime() {
    const d = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  }

  function applyEditableState(enable) {
    isEditing = enable;
    document.body.classList.toggle("editing-on", enable);
    toggleEditBtn.classList.toggle("is-active", enable);
    previewBtn.classList.toggle("is-active", !enable);

    docRoot.querySelectorAll("[data-editable]").forEach((el) => {
      if (enable) {
        el.setAttribute("contenteditable", "true");
        el.setAttribute("spellcheck", "false");
      } else {
        el.removeAttribute("contenteditable");
        el.removeAttribute("spellcheck");
      }
    });

    if (!enable) {
      setStatus("preview", "Xem trước bản in");
    } else if (conflictDetected) {
      setStatus("dirty", "Xung đột: file trên đĩa đã đổi");
    } else if (isDirty) {
      setStatus("dirty", serverMode ? "Chưa lưu..." : "Chưa lưu ra file");
    } else if (serverMode) {
      setStatus("saved", "Autosave bật");
    } else {
      setStatus("editing", "Chế độ file:// (chưa autosave)");
    }
  }

  function setZoom(nextZoom) {
    zoom = Math.min(1.3, Math.max(0.7, Math.round(nextZoom * 10) / 10));
    document.documentElement.style.setProperty("--zoom", String(zoom));
    zoomLabelEl.textContent = `${Math.round(zoom * 100)}%`;
  }

  function cleanNodeForExport(rootEl) {
    rootEl.querySelectorAll("[data-editable]").forEach((el) => {
      el.removeAttribute("contenteditable");
      el.removeAttribute("spellcheck");
    });
  }

  function serializeDocumentInnerHtml() {
    const clone = docRoot.cloneNode(true);
    window.reportPagination.logicalHtml(clone);
    cleanNodeForExport(clone);
    return clone.innerHTML;
  }

  function serializeFullHtml() {
    const htmlClone = document.documentElement.cloneNode(true);
    htmlClone.style.removeProperty("--zoom");
    window.reportPagination.logicalHtml(htmlClone.querySelector("#document"));

    const clonedToolbar = htmlClone.querySelector(".editor-toolbar");
    if (clonedToolbar) clonedToolbar.remove();

    const clonedBody = htmlClone.querySelector("body");
    if (clonedBody) {
      clonedBody.classList.remove("editing-on");
      if (!clonedBody.getAttribute("class")) clonedBody.removeAttribute("class");
    }

    cleanNodeForExport(htmlClone);
    return `<!doctype html>\n${htmlClone.outerHTML}\n`;
  }

  function paginate() {
    clearTimeout(paginationTimer);
    paginationTimer = null;
    paginationPending = false;
    const viewport = paginationViewport;
    paginationViewport = null;
    window.reportPagination.paginate(docRoot, viewport);
  }

  function editBlock(target) {
    return target.closest(".page-body > *, .sheet > .page-footer");
  }

  function measureEdit(target) {
    const block = editBlock(target);
    return {
      block,
      height: block?.offsetHeight,
      caretTop: window.reportPagination.visibleCaretTop(docRoot),
    };
  }

  function schedulePagination(target, before) {
    if (isComposing) return;
    const block = editBlock(target);
    const changedLayout = !before || before.block !== block || before.height !== block?.offsetHeight;
    if (changedLayout && window.reportPagination.needsPagination(target)) paginationPending = true;
    if (!paginationPending) return;

    const caretTop = window.reportPagination.visibleCaretTop(docRoot);
    if (caretTop !== null) {
      paginationViewport = null;
    } else if (before?.caretTop != null) {
      paginationViewport = { caretTop: before.caretTop, scrollY: window.scrollY, active: document.activeElement };
    } else if (lastVisibleCaret?.scrollY === window.scrollY &&
        lastVisibleCaret.active === document.activeElement) {
      paginationViewport = lastVisibleCaret;
    }
    clearTimeout(paginationTimer);
    paginationTimer = setTimeout(paginate, 240);
  }

  function saveDraftToStorage() {
    try {
      const payload = {
        savedAt: Date.now(),
        diskHash: initialDiskHash,
        html: serializeDocumentInnerHtml(),
      };
      localStorage.setItem(DRAFT_KEY, JSON.stringify(payload));
    } catch {
      // Bỏ qua nếu trình duyệt chặn localStorage
    }
  }

  function clearDraftFromStorage() {
    try {
      localStorage.removeItem(DRAFT_KEY);
    } catch {
      // Bỏ qua
    }
  }

  function restoreDraftIfAny() {
    try {
      const raw = localStorage.getItem(DRAFT_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw);
      if (!parsed || parsed.diskHash !== initialDiskHash) {
        clearDraftFromStorage();
        return;
      }
      if (typeof parsed.html === "string" && parsed.html !== initialDiskHtml) {
        docRoot.innerHTML = parsed.html;
        isDirty = true;
        setStatus("dirty", "Đã khôi phục nháp (chưa lưu)");
      }
    } catch {
      // Bỏ qua nháp hỏng
    }
  }

  async function saveToServer({ force = false } = {}) {
    if (!serverMode) return;
    if (isSaving) {
      pendingSave = true;
      return;
    }

    isSaving = true;
    pendingSave = false;
    setStatus("dirty", "Đang lưu...");

    try {
      const html = serializeFullHtml();
      const savedContent = serializeDocumentInnerHtml();
      const res = await fetch("/api/report", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          html,
          if_match: currentEtag,
          force,
        }),
      });
      const data = await res.json().catch(() => ({}));

      if (res.ok && data.ok) {
        currentEtag = data.etag;
        initialDiskHtml = savedContent;
        initialDiskHash = hashText(initialDiskHtml);
        isDirty = serializeDocumentInnerHtml() !== savedContent;
        conflictDetected = false;
        if (isDirty) {
          saveDraftToStorage();
          setStatus("dirty", "Chưa lưu...");
        } else {
          clearDraftFromStorage();
          setStatus("saved", `Đã tự lưu lúc ${formatNowTime()}`);
        }
      } else if (res.status === 409) {
        isDirty = true;
        conflictDetected = true;
        setStatus("dirty", "Xung đột: file trên đĩa đã đổi");
      } else {
        isDirty = true;
        saveDraftToStorage();
        setStatus("dirty", data.error ? `Lỗi lưu: ${data.error}` : "Lỗi lưu file");
      }
    } catch {
      isDirty = true;
      saveDraftToStorage();
      setStatus("dirty", "Mất kết nối serve.py — lưu nháp tạm");
    } finally {
      isSaving = false;
      if (pendingSave && !conflictDetected) {
        pendingSave = false;
        saveToServer({ force: false });
      }
    }
  }

  async function checkRemoteSync() {
    if (!serverMode || isDirty || isSaving || conflictDetected) return;
    if (document.visibilityState !== "visible") return;

    try {
      const res = await fetch("/api/health", { cache: "no-store" });
      if (!res.ok) return;
      const health = await res.json();
      if (!health || !health.ok || !health.etag || health.etag === currentEtag) return;

      const repRes = await fetch("/api/report", { cache: "no-store" });
      if (!repRes.ok) return;
      const repData = await repRes.json();
      if (!repData || !repData.ok || typeof repData.html !== "string") return;

      const parsedDoc = new DOMParser().parseFromString(repData.html, "text/html");
      const remoteMain = parsedDoc.getElementById("document");
      if (!remoteMain) return;

      docRoot.innerHTML = remoteMain.innerHTML;
      currentEtag = repData.etag;
      initialDiskHtml = serializeDocumentInnerHtml();
      initialDiskHash = hashText(initialDiskHtml);
      isDirty = false;
      applyEditableState(isEditing);
      paginate();
      setStatus("saved", "Đã đồng bộ từ đĩa");
    } catch {
      // Bỏ qua lỗi mạng tạm thời
    }
  }

  async function saveHtmlToFile() {
    const content = serializeFullHtml();

    if (typeof window.showSaveFilePicker === "function") {
      try {
        if (!fileHandle) {
          fileHandle = await window.showSaveFilePicker({
            suggestedName: "index.html",
            types: [
              {
                description: "HTML Document",
                accept: { "text/html": [".html", ".htm"] },
              },
            ],
          });
        }
        const writable = await fileHandle.createWritable();
        await writable.write(content);
        await writable.close();

        isDirty = false;
        clearDraftFromStorage();
        setStatus("saved", "Đã lưu vào file");
        return;
      } catch (err) {
        if (err && err.name === "AbortError") return;
        fileHandle = null;
      }
    }

    const blob = new Blob([content], { type: "text/html;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "index.html";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);

    isDirty = false;
    clearDraftFromStorage();
    setStatus("saved", "Đã xuất file index.html");
  }

  async function triggerManualSave() {
    if (serverMode) {
      clearTimeout(autosaveTimer);
      if (conflictDetected) {
        const ok = window.confirm(
          "File trên đĩa đã thay đổi từ bên ngoài. Bạn có muốn ghi đè bằng nội dung hiện tại trên trình duyệt không?"
        );
        if (!ok) return;
        await saveToServer({ force: true });
      } else {
        await saveToServer({ force: false });
      }
      return;
    }
    await saveHtmlToFile();
  }

  async function initMode() {
    const isHttp = window.location.protocol === "http:" || window.location.protocol === "https:";
    if (isHttp) {
      try {
        const res = await fetch("/api/health", { cache: "no-store" });
        if (res.ok) {
          const data = await res.json();
          if (data && data.ok) {
            serverMode = true;
            currentEtag = data.etag;
            clearDraftFromStorage();
            saveBtn.textContent = "Lưu ngay";
            applyEditableState(true);
            paginate();
            setInterval(checkRemoteSync, SYNC_INTERVAL_MS);
            return;
          }
        }
      } catch {
        // Fallback về chế độ ngoại tuyến nếu không có serve.py
      }
    }

    restoreDraftIfAny();
    applyEditableState(true);
    paginate();
  }

  // Lắng nghe thay đổi nội dung trực tiếp
  document.addEventListener("selectionchange", () => {
    const caretTop = window.reportPagination.visibleCaretTop(docRoot);
    if (caretTop !== null) {
      lastVisibleCaret = { caretTop, scrollY: window.scrollY, active: document.activeElement };
    }
  });
  docRoot.addEventListener("beforeinput", (event) => {
    if (!isComposing) editBeforeInput = measureEdit(event.target);
  });
  docRoot.addEventListener("compositionstart", (event) => {
    editBeforeComposition = measureEdit(event.target);
    isComposing = true;
    clearTimeout(paginationTimer);
    paginationTimer = null;
  });
  docRoot.addEventListener("compositionend", (event) => {
    isComposing = false;
    schedulePagination(event.target, editBeforeComposition);
    editBeforeComposition = null;
  });
  docRoot.addEventListener("input", (event) => {
    schedulePagination(event.target, editBeforeInput);
    editBeforeInput = null;
    isDirty = true;
    if (serverMode) {
      setStatus("dirty", "Chưa lưu...");
      clearTimeout(autosaveTimer);
      autosaveTimer = setTimeout(() => {
        if (!conflictDetected) {
          saveToServer({ force: false });
        }
      }, AUTOSAVE_DELAY_MS);
    } else {
      setStatus("dirty", "Chưa lưu ra file");
      clearTimeout(draftTimer);
      draftTimer = setTimeout(saveDraftToStorage, 400);
    }
  });

  toggleEditBtn.addEventListener("click", () => applyEditableState(true));
  previewBtn.addEventListener("click", () => {
    paginate();
    applyEditableState(false);
  });
  zoomOutBtn.addEventListener("click", () => setZoom(zoom - 0.1));
  zoomInBtn.addEventListener("click", () => setZoom(zoom + 0.1));
  zoomLabelEl.addEventListener("click", () => setZoom(1));

  revertBtn.addEventListener("click", async () => {
    if (!isDirty && serializeDocumentInnerHtml() === initialDiskHtml) return;
    if (!window.confirm("Khôi phục lại đúng nội dung file gốc trên đĩa? Các chỉnh sửa chưa lưu sẽ mất.")) {
      return;
    }
    clearTimeout(autosaveTimer);
    docRoot.innerHTML = initialDiskHtml;
    isDirty = false;
    conflictDetected = false;
    clearDraftFromStorage();
    applyEditableState(isEditing);
    paginate();
    if (serverMode) {
      await saveToServer({ force: false });
    } else {
      setStatus("editing", "Đã khôi phục bản gốc");
    }
  });

  saveBtn.addEventListener("click", triggerManualSave);

  printBtn.addEventListener("click", () => {
    const prevEditing = isEditing;
    applyEditableState(false);
    setTimeout(() => {
      window.print();
      if (prevEditing) {
        applyEditableState(true);
      }
    }, 60);
  });

  window.addEventListener("beforeprint", paginate);
  document.fonts.ready.then(() => {
    if (!isComposing) paginate();
  });

  window.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") {
      e.preventDefault();
      triggerManualSave();
    }
  });

  window.addEventListener("beforeunload", (e) => {
    if (isDirty) {
      e.preventDefault();
      e.returnValue = "";
    }
  });

  initMode();
})();
