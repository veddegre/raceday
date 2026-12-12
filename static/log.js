import { placeLabel, pollState } from "./shared.js";

const app = document.getElementById("app");
let state = null;
let filter = "";
let view = "timeline";
let lastKey = "";

pollState((next) => {
  state = next;
  render();
});

function render() {
  const key = JSON.stringify(state?.log || []) + "|" + filter + "|" + view;
  if (key === lastKey) return;
  lastKey = key;

  if (!state) {
    app.innerHTML = `<div class="topbar"><div class="brand"><strong>Results log</strong><span>Connecting…</span></div></div>`;
    return;
  }

  const query = filter.trim().toLowerCase();
  const results = (state.log || []).filter((row) => row.kind === "result");
  const visible = results.filter((row) => {
    if (!query) return true;
    return [row.display_name, row.name, row.car, row.round_name, String(row.place)]
      .join(" ")
      .toLowerCase()
      .includes(query);
  });

  app.innerHTML = `
    <header class="topbar">
      <div class="brand">
        <strong>Results log</strong>
        <span>${results.filter((row) => !row.voided).length} official placements saved</span>
      </div>
      <div class="top-actions">
        <a class="btn" href="/">Operator</a>
        <a class="btn" href="/overlay/lanes">Lanes</a>
        <a class="btn" href="/overlay/bug">Heat</a>
        <a class="btn" href="/overlay/podium">Podium</a>
      </div>
    </header>
    <div class="log-page">
      <div class="log-tools">
        <input id="filter" placeholder="Filter by driver, car, or place" value="${escapeAttr(filter)}" />
        <button class="btn ${view === "timeline" ? "on" : ""}" data-view="timeline">Timeline</button>
        <button class="btn ${view === "cars" ? "on" : ""}" data-view="cars">By car</button>
      </div>
      ${view === "timeline" ? renderTimeline(visible) : renderCars(query)}
    </div>
  `;

  document.getElementById("filter")?.addEventListener("input", (event) => {
    filter = event.target.value;
    lastKey = "";
    render();
  });
  app.querySelectorAll("[data-view]").forEach((button) => {
    button.addEventListener("click", () => {
      view = button.dataset.view;
      lastKey = "";
      render();
    });
  });
}

function renderTimeline(rows) {
  if (!rows.length) {
    return `<p class="hint">Lock a heat to record placements. Replays keep the old line and mark it voided.</p>`;
  }
  const newest = [...rows].reverse();
  return `
    <table class="log-table">
      <thead>
        <tr>
          <th>When</th>
          <th>Round</th>
          <th>Heat</th>
          <th>Lane</th>
          <th>Car</th>
          <th>Place</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        ${newest.map((row) => `
          <tr class="${row.voided ? "voided" : ""}">
            <td>${escapeHtml(row.at || "")}</td>
            <td>${escapeHtml(row.round_name)}</td>
            <td>${row.championship ? "Race" : "Heat"} ${row.heat_number}</td>
            <td>${row.lane} ${escapeHtml(row.lane_name || "")}</td>
            <td>${escapeHtml(row.display_name)}</td>
            <td>${placeLabel(row.place)}</td>
            <td>${row.voided ? "Replayed" : ""}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
}

function renderCars(query) {
  const cars = (state.car_histories || []).filter((car) => {
    if (!query) return true;
    return [car.display_name, car.name, car.car].join(" ").toLowerCase().includes(query);
  });
  if (!cars.length) {
    return `<p class="hint">No car history yet.</p>`;
  }
  return cars.map((car) => `
    <section class="car-block">
      <h3>${escapeHtml(car.display_name)}</h3>
      <div class="meta">${car.starts} official start${car.starts === 1 ? "" : "s"}${car.best ? ` · best ${placeLabel(car.best)}` : ""}</div>
      <table class="log-table">
        <tbody>
          ${[...car.results].reverse().map((row) => `
            <tr class="${row.voided ? "voided" : ""}">
              <td>${escapeHtml(row.round_name)} ${row.championship ? "Race" : "Heat"} ${row.heat_number}</td>
              <td>Lane ${row.lane} ${escapeHtml(row.lane_name || "")}</td>
              <td>${placeLabel(row.place)}</td>
              <td>${row.voided ? "Replayed" : escapeHtml(row.at || "")}</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </section>
  `).join("");
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function escapeAttr(value) {
  return escapeHtml(value).replaceAll("'", "&#39;");
}
