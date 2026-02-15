(function () {
  function el(tag, attrs, children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "class") node.className = v;
        else if (k.startsWith("data-")) node.setAttribute(k, v);
        else if (k === "type") node.type = v;
        else node[k] = v;
      }
    }
    if (children) {
      for (const child of children) node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
    }
    return node;
  }

  function statusClass(status) {
    if (status === "FREE") return "free";
    if (status === "OCCUPIED") return "occupied";
    return "oos";
  }

  function nextStatus(status) {
    if (status === "FREE") return "OCCUPIED";
    if (status === "OCCUPIED") return "OUT_OF_SERVICE";
    return "FREE";
  }

  async function fetchJson(url, opts) {
    const resp = await fetch(url, opts || {});
    const data = await resp.json();
    return { resp, data };
  }

  function buildGrid(mapEl, rows, cols) {
    mapEl.style.gridTemplateColumns = `repeat(${cols}, minmax(74px, 1fr))`;
    const total = rows * cols;
    for (let i = 0; i < total; i++) {
      const btn = el("button", { class: "spot", type: "button" }, [
        el("div", { class: "spot-head" }, [
          el("div", { class: "spot-id" }, ["..."]),
          el("div", { class: "spot-badge" }, ["..."]),
        ]),
        el("div", { class: "spot-sub" }, ["加载中"]),
      ]);
      mapEl.appendChild(btn);
    }
  }

  function indexOf(rows, cols, r, c) {
    return r * cols + c;
  }

  function applySpotToCell(cell, spot, highlightId) {
    const zoneClass = spot.zone ? ` zone-${String(spot.zone).toLowerCase()}` : "";
    cell.className = `spot ${statusClass(spot.status)}${zoneClass}${spot.id === highlightId ? " highlight" : ""}`;
    const head = cell.children[0];
    const idEl = head && head.children ? head.children[0] : null;
    const badgeEl = head && head.children ? head.children[1] : null;
    const subEl = cell.children[1];

    const status = String(spot.status || "");
    const zone = String(spot.zone || "");
    const plate = spot.plate ? String(spot.plate) : "";

    const badgeText = status === "FREE" ? "空闲" : status === "OCCUPIED" ? "占用" : "停用";
    let subText = "";
    if (status === "OCCUPIED") subText = plate || "已占用";

    if (idEl) idEl.textContent = spot.id;
    if (badgeEl) badgeEl.textContent = badgeText;
    if (subEl) subEl.textContent = subText;

    const titleParts = [];
    if (zone) titleParts.push(`${zone}区`);
    titleParts.push(spot.id);
    titleParts.push(badgeText);
    if (status === "OCCUPIED" && plate) titleParts.push(plate);
    cell.title = titleParts.join(" · ");
    cell.dataset.spotId = spot.id;
    cell.dataset.status = status;
    cell.dataset.plate = plate;
  }

  async function refresh(mapEl) {
    const highlightId = mapEl.dataset.highlight || "";
    const { data } = await fetchJson(window.PARKING.apiBase);
    if (!data.ok) return;
    const meta = data.data.meta || {};
    const spots = data.data.spots || [];
    const grid = (meta.grid || {});
    const rows = parseInt(mapEl.dataset.rows || grid.rows || "10", 10);
    const cols = parseInt(mapEl.dataset.cols || grid.cols || "10", 10);

    const updatedAtEl = document.getElementById("updatedAt");
    if (updatedAtEl && meta.updated_at) updatedAtEl.textContent = meta.updated_at;

    for (const spot of spots) {
      const idx = indexOf(rows, cols, spot.r, spot.c);
      const cell = mapEl.children[idx];
      if (!cell) continue;
      applySpotToCell(cell, spot, highlightId);
    }
  }

  async function onAdminClick(ev) {
    const target = ev.target.closest(".spot");
    if (!target || !target.dataset.spotId) return;

    const spotId = target.dataset.spotId;
    const currentStatus = target.dataset.status || "FREE";
    const newStatus = nextStatus(currentStatus);

    let plate = target.dataset.plate || "";
    if (newStatus === "OCCUPIED") {
      const input = window.prompt("占用时可绑定车牌（可留空表示未知占用）：", plate);
      if (input === null) return;
      plate = input.trim();
    } else {
      plate = "";
    }

    const payload = { spot_id: spotId, status: newStatus, plate: plate ? plate : null };
    const { data } = await fetchJson(window.PARKING.apiSet, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!data.ok) {
      window.alert(data.error ? data.error.message : "更新失败");
      return;
    }
    await refresh(document.getElementById("map"));
  }

  function initMap() {
    const mapEl = document.getElementById("map");
    if (!mapEl) return;
    const rows = parseInt(mapEl.dataset.rows || "10", 10);
    const cols = parseInt(mapEl.dataset.cols || "10", 10);
    buildGrid(mapEl, rows, cols);

    if (window.PARKING.mode === "admin") {
      mapEl.addEventListener("click", onAdminClick);
    }

    refresh(mapEl);
    const pollSeconds = parseInt(mapEl.dataset.poll || "2", 10);
    setInterval(() => refresh(mapEl), Math.max(1, pollSeconds) * 1000);
  }

  window.PARKING = window.PARKING || {};
  window.PARKING.initMap = initMap;
})();
