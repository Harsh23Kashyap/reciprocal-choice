(() => {
  const $ = (id) => document.getElementById(id),
    storage = "reciprocal-choice-presentation";
  let scale = 1,
    oldTitle,
    oldStyles,
    editing = false,
    tab = "content";
  const title = document.querySelector("[data-editable]"),
    style = $("app-style");
  function applyScale() {
    document.documentElement.style.setProperty("--font-scale", scale);
    document.documentElement.dataset.largeText = String(scale >= 1.5);
    $("font-label").textContent = Math.round(scale * 100) + "%";
    try {
      localStorage.setItem(storage, String(scale));
    } catch {}
  }
  try {
    scale = Number(localStorage.getItem(storage) || 1);
    if (!Number.isFinite(scale)) scale = 1;
    scale = Math.min(2, Math.max(0.8, scale));
  } catch {}
  applyScale();
  $("smaller").onclick = () => {
    scale = Math.max(0.8, +(scale - 0.1).toFixed(1));
    applyScale();
  };
  $("larger").onclick = () => {
    scale = Math.min(2, +(scale + 0.1).toFixed(1));
    applyScale();
  };
  for (const mode of ["phone", "tablet", "desktop"])
    $(mode).onclick = () => {
      document.body.dataset.preview = mode;
      document.body.style.maxWidth =
        mode === "phone" ? "390px" : mode === "tablet" ? "820px" : "";
      document.body.style.margin = mode === "desktop" ? "" : "0 auto";
      for (const other of ["phone", "tablet", "desktop"])
        $(other).setAttribute("aria-pressed", String(other === mode));
    };
  function begin() {
    if (editing) return;
    editing = true;
    oldTitle = title.innerHTML;
    oldStyles = style.textContent;
    title.contentEditable = "true";
    $("ui-edit-bar").hidden = false;
    $("edit-btn").setAttribute("aria-pressed", "true");
  }
  function finish(cancel) {
    if (cancel) {
      title.innerHTML = oldTitle;
      style.textContent = oldStyles;
    }
    title.contentEditable = "false";
    editing = false;
    $("ui-edit-bar").hidden = true;
    $("edit-btn").setAttribute("aria-pressed", "false");
    $("edit-btn").focus();
  }
  $("edit-btn").onclick = begin;
  $("save-edit").onclick = () => finish(false);
  $("cancel-edit").onclick = () => finish(true);
  function sourceTab(value) {
    tab = value;
    $("editor-area").readOnly = tab === "content";
    $("editor-area").value =
      tab === "content" ? $("ui-content").outerHTML : style.textContent;
    $("content-tab").setAttribute("aria-pressed", String(tab === "content"));
    $("style-tab").setAttribute("aria-pressed", String(tab === "styles"));
  }
  $("source-edit").onclick = () => {
    sourceTab("content");
    $("ui-editor-modal").showModal();
  };
  $("content-tab").onclick = () => sourceTab("content");
  $("style-tab").onclick = () => sourceTab("styles");
  $("apply-source").onclick = () => {
    if (tab === "styles") style.textContent = $("editor-area").value;
    $("ui-editor-modal").close();
  };
  $("close-source").onclick = () => $("ui-editor-modal").close();
  $("ui-editor-modal").addEventListener("close", () =>
    $("source-edit").focus(),
  );
  document.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "e") {
      event.preventDefault();
      begin();
    }
  });
  let drag;
  $("grip").onpointerdown = (event) => {
    const box = $("ui-toolbar").getBoundingClientRect();
    drag = [event.clientX - box.left, event.clientY - box.top];
    $("grip").setPointerCapture(event.pointerId);
    event.preventDefault();
  };
  $("grip").onpointermove = (event) => {
    if (!drag) return;
    const toolbar = $("ui-toolbar");
    toolbar.style.left =
      Math.max(
        0,
        Math.min(innerWidth - toolbar.offsetWidth, event.clientX - drag[0]),
      ) + "px";
    toolbar.style.top =
      Math.max(
        0,
        Math.min(innerHeight - toolbar.offsetHeight, event.clientY - drag[1]),
      ) + "px";
    toolbar.style.right = "auto";
    toolbar.style.bottom = "auto";
  };
  $("grip").onpointerup = $("grip").onpointercancel = () => {
    drag = undefined;
  };
})();
