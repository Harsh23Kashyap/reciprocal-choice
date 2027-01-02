(() => {
  const $ = (id) => document.getElementById(id);
  const names = {
    reciprocal: "Reciprocal agreement",
    forward_margin: "Forward margin",
    reverse_margin: "Reverse margin",
    forward_lm_margin: "Raw LM margin",
  };
  const methods = {
    lm: "Log probability",
    avg: "Per-token average",
    pmi: "Colon PMI",
    dcpmi: "Domain PMI",
    unconditional: "Domain only",
  };
  let data,
    selected,
    selector = "reciprocal",
    direction = "forward",
    method = "dcpmi",
    coverage = 50,
    split = "test",
    step = 0,
    timer,
    undo;
  const sourceText = new Map(),
    storedSources = new Map(),
    reduced = matchMedia("(prefers-reduced-motion: reduce)");
  function hash(bytes) {
    return crypto.subtle
      .digest("SHA-256", bytes)
      .then((b) =>
        Array.from(new Uint8Array(b), (x) =>
          x.toString(16).padStart(2, "0"),
        ).join(""),
      );
  }
  function pred(values) {
    return values[0] >= values[1] ? 0 : 1;
  }
  function rank(rows, sel) {
    const [sf, sr] = [
      data.unlabeled_dev_scales.forward,
      data.unlabeled_dev_scales.reverse,
    ];
    const priority = (x) => {
      const f = x.forward.dcpmi[0] - x.forward.dcpmi[1],
        r = x.reverse.lm[0] - x.reverse.lm[1];
      if (sel === "reciprocal")
        return [Number(x.agree), Math.min(Math.abs(f) / sf, Math.abs(r) / sr)];
      return [
        Math.abs(
          sel === "forward_margin"
            ? f
            : sel === "reverse_margin"
              ? r
              : x.forward.lm[0] - x.forward.lm[1],
        ),
      ];
    };
    return rows.slice().sort((a, b) => {
      const aa = priority(a),
        bb = priority(b);
      for (let i = 0; i < aa.length; i++)
        if (aa[i] !== bb[i]) return bb[i] - aa[i];
      return a.id - b.id;
    });
  }
  function items() {
    return data.rows.filter((x) => x.split === split);
  }
  function queue() {
    return rank(items(), selector).slice(0, coverage * 5);
  }
  function press(attribute, value) {
    document
      .querySelectorAll(`[${attribute}]`)
      .forEach((el) =>
        el.setAttribute(
          "aria-pressed",
          String(el.getAttribute(attribute) === value),
        ),
      );
  }
  function textFor(row) {
    return sourceText.get(row.id) || data.excerpts[String(row.id)];
  }
  function number(v) {
    return Number(v).toFixed(4);
  }
  function noteKey() {
    return `reciprocal-choice-note-${selected}`;
  }
  function loadNote() {
    try {
      $("note").value = localStorage.getItem(noteKey()) || "";
      $("note-status").textContent = "";
    } catch {
      $("note-status").textContent =
        "Local storage is unavailable; you can still export a note.";
    }
    $("undo-note").hidden = true;
  }
  function stop() {
    clearInterval(timer);
    timer = undefined;
    $("play").textContent = "Play the reading";
    $("flow").classList.remove("is-playing");
  }
  function explain() {
    const stages = [
      "Choose one causal question.",
      "Score both alternatives in this direction.",
      "Subtract a domain prior for domain PMI.",
      "Compare views, then decide what needs review.",
    ];
    $("step-status").textContent = `${step}/3 · ${stages[step]}`;
    $("reset").disabled = step === 0;
    $("step").disabled = step === 3;
    $("flow").classList.remove("is-playing");
    if (step > 0 && !reduced.matches) {
      void $("flow").offsetWidth;
      $("flow").classList.add("is-playing");
    }
  }
  function renderPicker() {
    const query = $("case-search").value.trim().toLowerCase();
    const rows = items().filter((x) => String(x.id).includes(query));
    $("case-id").replaceChildren(
      ...rows.map((x) => {
        const o = document.createElement("option");
        o.value = x.id;
        o.textContent = `${x.id} · ${x.relation}`;
        o.selected = x.id === selected;
        return o;
      }),
    );
    $("search-status").textContent = rows.length
      ? `${rows.length} of 500 ${split} questions`
      : "No matching ID. Clear the search to restore the list.";
  }
  function renderQueue() {
    const q = queue(),
      correct = q.filter((x) => x.correct).length;
    $("coverage-label").textContent = coverage + "%";
    $("queue-numbers").replaceChildren(
      ...[
        [q.length, "accepted"],
        [500 - q.length, "left for review"],
        [q.length - correct, "accepted errors"],
        [((100 * correct) / q.length).toFixed(1) + "%", "accepted accuracy"],
      ].map(([n, label]) => {
        const box = document.createElement("div"),
          strong = document.createElement("strong"),
          span = document.createElement("span");
        strong.textContent = n;
        span.textContent = label;
        box.append(strong, span);
        return box;
      }),
    );
    press("data-selector", selector);
    press("data-split", split);
    $("split-note").textContent =
      split === "test"
        ? "Held-out test. The registered primary comparison is at 50% coverage."
        : "Development source check. These questions set unlabeled margin scales; this view is not the held-out primary result.";
    charts();
  }
  function renderCase() {
    const row = data.rows.find((x) => x.id === selected),
      text = textFor(row),
      values = row[direction][method],
      winner = pred(values);
    $("case-title").textContent = `Question ${row.id}`;
    $("case-state").textContent = queue().some((x) => x.id === selected)
      ? "Accepted by this queue"
      : "Left for review";
    $("question-text").textContent = text
      ? text.premise
      : `COPA held-out item ${row.id} · asks for ${row.relation}`;
    $("text-status").textContent = text
      ? "Attributed COPA benchmark text; saved model scores below."
      : "Scores are bundled for every held-out question. Original text loads only when requested.";
    $("source-load").hidden = Boolean(text);
    $("answer-options").replaceChildren(
      ...[0, 1].map((i) => {
        const li = document.createElement("li");
        li.textContent = text
          ? text.choices[i]
          : `Option ${i + 1} — original text not loaded`;
        return li;
      }),
    );
    $("flow-left-label").textContent =
      direction === "forward" ? "Given premise" : "Given candidate answer";
    $("flow-right-label").textContent =
      direction === "forward"
        ? "Score candidate answer"
        : "Score original premise";
    $("flow-left").textContent = text
      ? direction === "forward"
        ? text.premise
        : text.choices[winner]
      : direction === "forward"
        ? `Premise ${row.id}`
        : `Option ${winner + 1}`;
    $("flow-right").textContent = text
      ? direction === "forward"
        ? text.choices[winner]
        : text.premise
      : direction === "forward"
        ? `Option ${winner + 1}`
        : `Premise ${row.id}`;
    $("score-explanation").textContent =
      method === "dcpmi"
        ? "Domain PMI = conditional log probability − relation-domain log probability"
        : method === "pmi"
          ? "Colon PMI = conditional log probability − colon-source log probability"
          : method === "avg"
            ? "Per-token average = conditional log probability ÷ scored tokens"
            : method === "unconditional"
              ? "Domain only ignores the actual question; it is a sanity check."
              : "Log probability = the sum over the scored target tokens.";
    $("score-rows").replaceChildren(
      ...[0, 1].map((i) => {
        const tr = document.createElement("tr");
        tr.className = i === winner ? "winner" : "";
        for (const value of [
          `Option ${i + 1}${i === winner ? " · selected" : ""}`,
          number(row[direction].lm[i]),
          number(row[direction].unconditional[i]),
          number(values[i]),
        ]) {
          const td = document.createElement("td");
          td.textContent = value;
          tr.append(td);
        }
        return tr;
      }),
    );
    const same = row.agree
      ? "Forward domain PMI and reverse log probability agree."
      : "Forward domain PMI and reverse log probability disagree.";
    $("case-verdict").textContent =
      `${methods[method]} in this direction selects option ${winner + 1}; the benchmark label is option ${row.label + 1}. ${same} The review queue always evaluates the forward domain-PMI answer.`;
    press("data-direction", direction);
    press("data-method", method);
    explain();
  }
  function svg(inner, label, height = 300) {
    return `<svg viewBox="0 0 520 ${height}" role="img" aria-label="${label}">${inner}</svg>`;
  }
  function charts() {
    const colors = ["var(--blue)", "var(--muted)"],
      sels = [selector, "forward_margin"];
    const coverageX = value => 68 + value * 4.2;
    let inner = "";
    for (const y of [0.4, 0.6, 0.8, 1])
      inner += `<path d="M68 ${262 - (y - 0.3) * 300}H488" stroke="var(--line)"/><text x="60" y="${267 - (y - 0.3) * 300}" text-anchor="end">${Math.round(y * 100)}%</text>`;
    sels.forEach((sel, i) => {
      const curve = data.curves[split][sel],
        points = curve
          .map(
            (x) =>
              `${coverageX(x.coverage)},${262 - (x.precision - 0.3) * 300}`,
          )
          .join(" ");
      inner += `<polyline points="${points}" fill="none" stroke="${colors[i]}" stroke-width="${i ? 2 : 3}" ${i ? 'stroke-dasharray="5 4"' : ""}/>`;
    });
    inner += `<path d="M${coverageX(coverage)} 20V262" stroke="var(--blue)" stroke-dasharray="2 4"/>`;
    for (const c of [10, 50, 100])
      inner += `<text x="${coverageX(c)}" y="292" text-anchor="middle">${c}%</text>`;
    $("curve").innerHTML =
      svg(
        inner,
        `${names[selector]} and ordinary forward-margin accepted accuracy at ten fixed coverage levels`,
      ) +
      `<p class="chart-note">Solid: ${names[selector]}. Dashed: ordinary forward margin. Horizontal: accepted coverage.</p>`;
    const all = items(),
      agree = all.filter((x) => x.agree),
      disagree = all.filter((x) => !x.agree);
    inner = "";
    const agreementKey = [agree, disagree].map((group, index) => {
      const correct = group.filter((row) => row.correct).length;
      const y = 12 + index * 60;
      inner += `<rect x="10" y="${y}" width="${group.length * 0.9}" height="36" fill="var(--muted)"/><rect x="10" y="${y}" width="${correct * 0.9}" height="36" fill="var(--blue)"/>`;
      const label = index ? "Bottom: disagree" : "Top: agree";
      return `<div><dt>${label}</dt><dd>${correct} correct and ${group.length - correct} errors out of ${group.length}</dd></div>`;
    }).join("");
    $("agreement-chart").innerHTML = svg(
      inner,
      "Held-out question counts by agreement, with correct forward answers in blue and errors in gray",
      120,
    ) + `<dl class="agreement-key">${agreementKey}</dl>`;
  }
  function review() {
    const row = data.rows.find((x) => x.id === selected);
    return {
      study: "Reciprocal Choice",
      freeze: "64865ce",
      model: data.model,
      item: row.id,
      split: row.split,
      source: textFor(row) || {
        notice: "Original text was not loaded; consult pinned dataset mirror.",
      },
      direction,
      method,
      selected_option: pred(row[direction][method]) + 1,
      gold_option: row.label + 1,
      saved_scores: row[direction],
      queue: {
        selector,
        coverage,
        accepted: queue().some((x) => x.id === selected),
        prediction: "fixed forward domain PMI",
      },
      note: $("note").value,
      limits:
        "Saved-score diagnostic. Agreement does not certify correctness. Not live inference.",
    };
  }
  function escape(s) {
    return String(s).replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
  }
  function download(kind) {
    const r = review(),
      j = JSON.stringify(r, null, 2);
    let content = j,
      type = "application/json";
    if (kind === "txt") {
      content = `Reciprocal Choice\nQuestion ${r.item}\n${r.direction} / ${methods[r.method]}\n\n${j}\n`;
      type = "text/plain";
    }
    if (kind === "html") {
      content = `<!doctype html><meta charset="utf-8"><title>Question ${r.item} review</title><h1>Reciprocal Choice</h1><pre style="white-space:pre-wrap">${escape(j)}</pre>`;
      type = "text/html";
    }
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([content], { type }));
    link.download = `reciprocal-choice-${selected}-${direction}-${method}.${kind}`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    $("note-status").textContent =
      `Exported ${kind.toUpperCase()} for question ${selected}.`;
  }
  async function sourceLoad() {
    const row = data.rows.find((x) => x.id === selected),
      id = row.id,
      meta = data.source[split],
      sourceSplit = split;
    $("source-load").disabled = true;
    $("source-load-status").textContent =
      "Loading pinned source and checking its hash…";
    try {
      if (!storedSources.has(sourceSplit)) {
        const response = await fetch(meta.url, { cache: "no-store" });
        if (!response.ok) throw Error("Source HTTP " + response.status);
        const bytes = await response.arrayBuffer();
        if ((await hash(bytes)) !== meta.sha256)
          throw Error("Source checksum mismatch; text not displayed.");
        const xml = new DOMParser().parseFromString(
          new TextDecoder().decode(bytes),
          "application/xml",
        );
        if (xml.querySelector("parsererror"))
          throw Error("Source XML is unreadable.");
        for (const item of xml.querySelectorAll("item"))
          sourceText.set(Number(item.getAttribute("id")), {
            premise: item.querySelector("p").textContent,
            choices: [
              item.querySelector("a1").textContent,
              item.querySelector("a2").textContent,
            ],
          });
        storedSources.set(sourceSplit, true);
      }
      if (!sourceText.has(id))
        throw Error("Question missing from verified source.");
      $("source-load-status").textContent = "Pinned source checksum verified.";
      renderCase();
    } catch (e) {
      $("source-load-status").textContent =
        `${e.message} Saved scores remain available; try again.`;
    } finally {
      $("source-load").disabled = false;
    }
  }
  function focusReviewDesk() {
    if ($("desk").hidden) return;
    const heading = $("review-title");
    heading.focus({ preventScroll: true });
    heading.scrollIntoView({ block: "start" });
  }

  document.addEventListener("click", (event) => {
    if (!event.target.closest('a[href="#review-title"]')) return;
    event.preventDefault();
    history.replaceState(null, "", "#review-title");
    focusReviewDesk();
  });
  window.addEventListener("hashchange", () => {
    if (location.hash === "#review-title") focusReviewDesk();
  });

  async function init() {
    $("load-error").hidden = true;
    $("load-status").setAttribute("aria-busy", "true");
    $("load-status").textContent = "Checking saved evidence…";
    $("desk").hidden = true;
    try {
      const response = await fetch("study.json", { cache: "no-store" });
      if (!response.ok) throw Error("Evidence HTTP " + response.status);
      const bytes = await response.arrayBuffer();
      if (
        (await hash(bytes)) !==
        document.querySelector("meta[name=study-sha256]").content
      )
        throw Error("Saved evidence checksum mismatch.");
      data = JSON.parse(new TextDecoder().decode(bytes));
      if (data.rows.length !== 1000 || !data.complete)
        throw Error("Incomplete study payload.");
      selected = data.example_ids[0];
      for (const [id, t] of Object.entries(data.excerpts))
        sourceText.set(Number(id), t);
      const p = data.primary,
        diff = p.precision_difference * 100;
      $("primary-number").textContent =
        `${diff > 0 ? "+" : ""}${diff.toFixed(1)} pp`;
      $("primary-text").textContent =
        `Accepted accuracy difference: reciprocal minus ordinary forward margin. 95% question-bootstrap interval ${(100 * p.bootstrap95[0]).toFixed(1)} to ${(100 * p.bootstrap95[1]).toFixed(1)} points.`;
      const best = Object.entries(data.curves.test)
        .map(([name, c]) => [name, c[4]])
        .sort((a, b) => b[1].precision - a[1].precision)[0];
      $("primary-detail").textContent =
        `At 50% test coverage, reciprocal accepted ${data.curves.test.reciprocal[4].correct}/250 correct and ordinary forward margin ${data.curves.test.forward_margin[4].correct}/250. The best retained selector at this workload is ${names[best[0]]}: ${best[1].correct}/250. These figures compare selection of questions, not different answer predictors.`;
      const counts = data.full_correct_counts.dev.forward;
      $("reproduction").textContent =
        `On the 500-question development set: log probability ${counts.lm}/500, per-token average ${counts.avg}/500, domain PMI ${counts.dcpmi}/500. The paper’s GPT-2-small reference counts are 305, 316 and 314 respectively. Differences are retained, not tuned away.`;
      $("load-status").textContent =
        "1,000 saved questions / 9,984 unique calls / checksum verified";
      $("desk").hidden = false;
      renderPicker();
      renderQueue();
      renderCase();
      loadNote();
      const active = document.activeElement;
      if (location.hash === "#review-title" &&
          (active === document.body || active.matches('a[href="#review-title"]'))) {
        focusReviewDesk();
      }
    } catch (e) {
      $("load-status").textContent = "Evidence unavailable";
      $("load-error").hidden = false;
      $("load-error-text").textContent =
        `${e.message} No study controls are shown until verified evidence loads.`;
    } finally {
      $("load-status").setAttribute("aria-busy", "false");
    }
  }
  document.querySelectorAll("[data-split]").forEach(
    (el) =>
      (el.onclick = () => {
        split = el.dataset.split;
        selected = data.rows.find((x) => x.split === split).id;
        $("case-search").value = "";
        stop();
        step = 0;
        renderPicker();
        renderQueue();
        renderCase();
        loadNote();
      }),
  );
  document.querySelectorAll("[data-selector]").forEach(
    (el) =>
      (el.onclick = () => {
        selector = el.dataset.selector;
        renderQueue();
        renderCase();
      }),
  );
  document.querySelectorAll("[data-direction]").forEach(
    (el) =>
      (el.onclick = () => {
        stop();
        step = 0;
        direction = el.dataset.direction;
        renderCase();
      }),
  );
  document.querySelectorAll("[data-method]").forEach(
    (el) =>
      (el.onclick = () => {
        method = el.dataset.method;
        renderCase();
      }),
  );
  $("budget").oninput = () => {
    coverage = Number($("budget").value);
    renderQueue();
    renderCase();
  };
  $("case-search").oninput = renderPicker;
  $("case-id").onchange = () => {
    selected = Number($("case-id").value);
    stop();
    step = 0;
    renderCase();
    loadNote();
  };
  $("save-note").onclick = () => {
    try {
      localStorage.setItem(noteKey(), $("note").value);
      $("note-status").textContent = "Note saved on this browser.";
    } catch {
      $("note-status").textContent =
        "Storage unavailable. Export to keep your note.";
    }
  };
  $("clear-note").onclick = () => {
    undo = $("note").value;
    try {
      localStorage.removeItem(noteKey());
    } catch {}
    $("note").value = "";
    $("undo-note").hidden = false;
    $("note-status").textContent = "Note cleared; Undo is available.";
  };
  $("undo-note").onclick = () => {
    $("note").value = undo;
    try {
      localStorage.setItem(noteKey(), undo);
    } catch {}
    $("undo-note").hidden = true;
    $("note-status").textContent = "Note restored.";
  };
  document
    .querySelectorAll("[data-export]")
    .forEach((el) => (el.onclick = () => download(el.dataset.export)));
  $("source-load").onclick = sourceLoad;
  $("theme").onclick = () => {
    document.documentElement.dataset.theme =
      document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  };
  $("play").onclick = () => {
    if (timer) {
      stop();
      return;
    }
    if (reduced.matches) {
      step = 3;
      explain();
      return;
    }
    step = 0;
    explain();
    $("play").textContent = "Pause reading";
    timer = setInterval(() => {
      step++;
      explain();
      if (step === 3) stop();
    }, 850);
  };
  $("step").onclick = () => {
    stop();
    step = Math.min(3, step + 1);
    explain();
  };
  $("reset").onclick = () => {
    stop();
    step = 0;
    explain();
  };
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
  });
  reduced.addEventListener("change", () => {
    if (reduced.matches) stop();
  });
  new IntersectionObserver((entries) => {
    if (!entries[0].isIntersecting) stop();
  }).observe($("flow"));
  $("retry").onclick = init;
  init();
})();
