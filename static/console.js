import { colorForLane, getSession, login, logout, placeLabel, pollState, sendAction, showCar } from "./shared.js";

const app = document.getElementById("app");
let state = null;
let error = "";
let nameDraft = "";
let carDraft = "";
let passwordDraft = "";
let unlocked = false;
let lastKey = "";

getSession()
  .then((session) => {
    unlocked = Boolean(session.ok);
    render();
  })
  .catch(() => {
    unlocked = false;
    render();
  });

pollState((next) => {
  state = next;
  render();
});

async function act(action) {
  error = "";
  try {
    state = await sendAction(action);
  } catch (err) {
    error = err.message;
    if (err.status === 401) unlocked = false;
  }
  render();
}

function renderLogin() {
  const key = `login|${error}|${passwordDraft}|${unlocked}`;
  if (key === lastKey && document.getElementById("password-input")) return;
  lastKey = key;
  const active = document.activeElement;
  const keepPassword = active && active.id === "password-input";
  const caret = keepPassword ? active.selectionStart : null;

  app.innerHTML = `
    <div class="login-wrap">
      <header class="login-bar">
        <strong>Race Day</strong>
        <span>Scoring</span>
      </header>
      <form class="login-card" id="login-form">
        <h1>Score the race</h1>
        <p class="hint">Enter the operator password. The TV overlays stay open.</p>
        <label for="password-input">Password</label>
        <input id="password-input" type="password" autocomplete="current-password" value="${escapeAttr(passwordDraft)}" />
        ${error ? `<p class="error">${escapeHtml(error)}</p>` : ""}
        <button class="btn btn-primary" type="submit">Unlock controls</button>
      </form>
    </div>
  `;

  const input = document.getElementById("password-input");
  input?.addEventListener("input", () => {
    passwordDraft = input.value;
  });
  document.getElementById("login-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    error = "";
    try {
      await login(input.value);
      unlocked = true;
      passwordDraft = "";
      lastKey = "";
      render();
    } catch (err) {
      error = err.message;
      lastKey = "";
      render();
    }
  });
  if (keepPassword) {
    input?.focus();
    if (caret != null) input.setSelectionRange(caret, caret);
  } else {
    input?.focus();
  }
}

function render() {
  if (!unlocked) {
    renderLogin();
    return;
  }
  const key = JSON.stringify(state) + "|" + error + "|open";
  if (key === lastKey) return;
  lastKey = key;
  const active = document.activeElement;
  const keepField = active && (active.id === "name-input" || active.id === "car-input");
  const caret = keepField ? active.selectionStart : null;
  const focusedId = keepField ? active.id : null;

  if (!state) {
    app.innerHTML = `<div class="topbar"><div class="brand"><strong>Race Day</strong><span>Connecting…</span></div></div>`;
    return;
  }

  const round = state.current_round;
  const heat = state.current_heat;
  const cars = state.cars_entered ?? state.racers.length;
  const carsLine = `${cars} car${cars === 1 ? "" : "s"} entered`;
  const status = !state.rounds.length
    ? carsLine
    : state.tournament_over
      ? `Final results · ${carsLine}`
      : `${round?.name || ""} · ${heat?.kind === "tiebreak" ? "Tie-break" : `${state.championship ? "Race" : "Heat"} ${heat?.number || "—"}`} · ${carsLine}`;

  app.innerHTML = `
    <header class="topbar">
      <div class="brand">
        <strong>Race Day</strong>
        <span>${status}</span>
      </div>
      <div class="top-actions">
        <button class="btn btn-primary" ${state.can_start ? "" : "disabled"} data-act="start">Create heats</button>
        <button class="btn btn-ok" ${state.can_next_round ? "" : "disabled"} data-act="next-round">Next round</button>
        <button class="btn ${state.overlay_mode === "podium" ? "btn-primary" : ""}" ${state.can_show_podium ? "" : "disabled"} data-act="overlay">
          ${state.overlay_mode === "podium" ? "Show race overlay" : "Show full-screen podium"}
        </button>
        <a class="btn" href="/score">Finish line</a>
        <a class="btn" href="/overlay/lanes">Lanes</a>
        <a class="btn" href="/overlay/podium">Podium</a>
        <a class="btn" href="/log">Results log</a>
        <button class="btn btn-danger" data-act="reset">Reset</button>
        <button class="btn" data-act="lock">Lock controls</button>
      </div>
    </header>
    <main class="layout">
      <section class="panel">
        ${renderPot()}
        <h2>Roster</h2>
        <p class="cars-entered"><strong>${cars}</strong> ${cars === 1 ? "car" : "cars"} entered</p>
        <form class="roster-form" id="add-form">
          <input id="name-input" maxlength="24" placeholder="Driver" value="${escapeAttr(nameDraft)}" ${state.rounds.length ? "disabled" : ""} />
          <div class="row">
            <input id="car-input" maxlength="24" placeholder="Car (optional)" value="${escapeAttr(carDraft)}" ${state.rounds.length ? "disabled" : ""} />
            <button class="btn btn-primary" ${state.rounds.length ? "disabled" : ""}>Add</button>
          </div>
        </form>
        <p class="hint">${state.rounds.length ? "Roster is locked while heats are running." : "Same person can enter more than one car. Leave car blank to number them. Top 3 cars move on."}</p>
        <ul class="roster">
          ${rosterGroups(state.racers).map((group) => `
            <li class="roster-group">
              <strong>${escapeHtml(group.name)}</strong>
              <ul>
                ${group.cars.map((racer) => `
                  <li>
                    <span>${escapeHtml(racer.car || "Car")}</span>
                    ${state.rounds.length ? "" : `<button class="btn btn-small btn-danger" data-remove="${racer.id}">Remove</button>`}
                  </li>
                `).join("")}
              </ul>
            </li>
          `).join("")}
        </ul>
        <p class="error">${escapeHtml(error)}</p>
      </section>
      <section class="panel">
        ${renderHeat(heat)}
      </section>
      <section class="panel">
        ${renderSidebar()}
      </section>
    </main>
  `;

  bind();
  if (focusedId) {
    const input = document.getElementById(focusedId);
    input?.focus();
    if (caret != null) input.setSelectionRange(caret, caret);
  }
}

function renderHeat(heat) {
  if (!heat) {
    return `
      <div class="heat-title"><h1>No heat yet</h1></div>
      <p class="hint">Add at least two cars, then create heats. In OBS, add <code>/overlay/lanes</code> as one Browser Source on the left. Do not put graphics over the cameras.</p>
    `;
  }

  const round = state.current_round;
  const locked = heat.status === "complete";
  const championship = state.championship;
  const places = state.place_choices || [1, 2, 3];
  const tiebreak = heat.kind === "tiebreak";
  const unit = tiebreak ? "Tie-break" : championship ? "Race" : "Heat";
  const scheduled = (round.heats || []).filter((row) => row.kind !== "tiebreak").length || round.heats.length;

  return `
    <div class="heat-title">
      <h1>${escapeHtml(round.name)} · ${tiebreak ? "Tie-break" : `${unit} ${heat.number} of ${scheduled}`}</h1>
      <span class="hint">${
        locked
          ? "Locked"
          : tiebreak
            ? "These cars are tied on points. Rank every car. The extra places break the tie."
            : championship
            ? "Each car runs every lane. Rank every car. Lowest place total wins."
            : "Tap 1st / 2nd / 3rd as cars finish"
      }</span>
    </div>
    <div class="lanes">
      ${heat.lanes.map((lane) => {
        const color = colorForLane(state, lane.lane);
        const racer = state.racers.find((r) => r.id === lane.racer_id);
        const empty = !racer;
        return `
          <div class="lane ${empty ? "empty" : ""}">
            <div class="swatch" style="background:${color.hex}">
              <span>${lane.lane}</span>
              <span class="lane-id">${escapeHtml(color.name)}</span>
            </div>
            <div>
              <div class="lane-name">${empty ? "Open" : escapeHtml(racer.name)}</div>
              ${!empty && showCar(racer) ? `<div class="lane-car">${escapeHtml(racer.car)}</div>` : ""}
            </div>
            <div class="places">
              ${places.map((place) => `
                <button
                  class="btn btn-place ${lane.place === place ? `active-${place}` : ""}"
                  data-place="${place}"
                  data-racer="${lane.racer_id || ""}"
                  ${empty || locked ? "disabled" : ""}
                >${placeLabel(place)}</button>
              `).join("")}
            </div>
          </div>
        `;
      }).join("")}
    </div>
    <div class="heat-actions">
      <button class="btn btn-ok" data-act="complete" ${state.can_complete_heat && !locked ? "" : "disabled"}>
        ${heat.kind === "tiebreak" ? "Lock tie-break" : championship ? "Lock race · rotate lanes" : "Lock heat · top 3 move on"}
      </button>
      <button class="btn" data-act="replay-heat" ${state.can_replay_heat ? "" : "disabled"}>
        Replay this ${championship ? "race" : "heat"}
      </button>
      <button class="btn" data-act="replay-round" ${state.can_replay_round ? "" : "disabled"}>
        Replay this round
      </button>
    </div>
  `;
}

function renderPot() {
  const pot = state.pot || {};
  const shares = pot.shares || [];
  const cars = pot.cars_entered ?? state.cars_entered ?? 0;
  return `
    <h2>Pot</h2>
    <div class="pot">
      <div class="pot-total">
        <span>${cars} × $${escapeHtml(pot.entry_fee_text || "1")}</span>
        <strong>$${escapeHtml(pot.pot_text || "0")}</strong>
      </div>
      <ul class="pot-shares">
        ${shares.map((share) => `
          <li>
            <span>${placeLabel(share.place)} · ${share.percent}%</span>
            <b>$${escapeHtml(share.amount_text)}</b>
            <em>${share.winner ? escapeHtml(share.winner) : "—"}</em>
          </li>
        `).join("")}
      </ul>
    </div>
  `;
}

function renderSidebar() {
  const round = state.current_round;
  const heats = round
    ? `<h2>${escapeHtml(round.name)}</h2>
       <ul class="heat-list">
         ${round.heats.map((heat) => `
           <li>
             <button class="${heat.id === state.current_heat_id ? "current" : ""} ${heat.status === "complete" ? "done" : ""}" data-heat="${heat.id}">
               ${heat.kind === "tiebreak" ? "Tie-break" : state.championship ? "Race" : "Heat"} ${heat.number} · ${heat.status}
             </button>
           </li>
         `).join("")}
       </ul>`
    : `<h2>Heats</h2><p class="hint">Heats appear after you create them.</p>`;

  const moving = state.championship
    ? `<h2>${state.tournament_over ? "Podium" : "Standings"}</h2>
       <p class="hint">${state.tournament_over
         ? "Reveal from last to first. The TV stays blank until you press Reveal next."
         : "Rank every car 1st–6th. Lowest place total after all six lanes wins. Tied cars run again."}</p>
       ${state.tournament_over ? renderRevealDesk() : ""}
       <ul class="moving-on">
         ${(state.standings || []).map((row) => `
           <li class="chip ${row.revealed ? "" : "dim"} ${row.fresh ? "fresh" : ""}">
             <span>${escapeHtml(row.display_name)}</span>
             <b>${state.tournament_over ? placeLabel(row.place, row.tied) : row.races ? `${row.total} pts` : "—"}</b>
           </li>
         `).join("")}
       </ul>`
    : state.tournament_over
    ? `<h2>Podium</h2>
       <ul class="moving-on">
         ${state.podium.map((row) => `<li class="chip"><span>${escapeHtml(row.display_name)}</span><b>${placeLabel(row.place, row.tied)}</b></li>`).join("")}
       </ul>`
    : `<h2>Moving on</h2>
       <ul class="moving-on">
         ${state.advancing.length
           ? state.advancing.map((row) => `<li class="chip"><span>${escapeHtml(row.display_name)}</span><b>In</b></li>`).join("")
           : `<li class="hint">Top 3 from each locked heat show up here.</li>`}
       </ul>
       ${state.can_next_round ? `<p class="banner">${state.advancing.length} cars are moving on. Start the next round when you are ready.</p>` : ""}`;

  const recent = `
    <h2>Recent results</h2>
    <ul class="moving-on">
      ${(state.recent_log || []).length
        ? state.recent_log.map((row) => `
            <li class="chip">
              <span>${escapeHtml(row.display_name)} · ${row.championship ? "Race" : "Heat"} ${row.heat_number}</span>
              <b>${placeLabel(row.place)}</b>
            </li>
          `).join("")
        : `<li class="hint">Locked heats write every car’s place here and on the <a href="/log">results log</a>.</li>`}
    </ul>
  `;

  return heats + moving + recent;
}

function renderRevealDesk() {
  const next = state.podium_next;
  const latest = state.podium_latest;
  return `
    <div class="reveal-desk">
      <div class="reveal-cue">
        <div class="kicker">${next ? "Next on TV" : "Reveal complete"}</div>
        <div class="cue-place">${next ? placeLabel(next.place, next.tied) : latest ? placeLabel(latest.place, latest.tied) : ""}</div>
        <div class="cue-name">${escapeHtml(next ? next.display_name : latest ? latest.display_name : "")}</div>
        ${next?.car ? `<div class="cue-car">${escapeHtml(next.car)}</div>` : ""}
        <p class="hint">${next ? "Say this, then reveal." : "Everyone is on the podium."}</p>
      </div>
      <div class="heat-actions">
        <button class="btn btn-primary" data-act="reveal-next" ${state.can_reveal_next ? "" : "disabled"}>Reveal next</button>
        <button class="btn" data-act="reveal-back" ${state.can_reveal_back ? "" : "disabled"}>Step back</button>
        <button class="btn" data-act="reveal-all">Show all</button>
        <button class="btn" data-act="reveal-reset">Reset reveal</button>
      </div>
    </div>
  `;
}

function bind() {
  const form = document.getElementById("add-form");
  const nameInput = document.getElementById("name-input");
  const carInput = document.getElementById("car-input");
  nameInput?.addEventListener("input", () => {
    nameDraft = nameInput.value;
  });
  carInput?.addEventListener("input", () => {
    carDraft = carInput.value;
  });
  form?.addEventListener("submit", (event) => {
    event.preventDefault();
    const name = nameInput.value;
    const car = carInput.value;
    carDraft = "";
    act({ type: "add_racer", name, car });
  });

  app.querySelector('[data-act="start"]')?.addEventListener("click", () => act({ type: "start_tournament" }));
  app.querySelector('[data-act="next-round"]')?.addEventListener("click", () => act({ type: "next_round" }));
  app.querySelector('[data-act="overlay"]')?.addEventListener("click", () => {
    act({ type: "set_overlay", mode: state.overlay_mode === "podium" ? "race" : "podium" });
  });
  app.querySelector('[data-act="reveal-next"]')?.addEventListener("click", () => act({ type: "reveal_podium", step: "next" }));
  app.querySelector('[data-act="reveal-back"]')?.addEventListener("click", () => act({ type: "reveal_podium", step: "back" }));
  app.querySelector('[data-act="reveal-all"]')?.addEventListener("click", () => act({ type: "reveal_podium", step: "all" }));
  app.querySelector('[data-act="reveal-reset"]')?.addEventListener("click", () => act({ type: "reveal_podium", step: "reset" }));
  app.querySelector('[data-act="complete"]')?.addEventListener("click", () => {
    if (state.current_heat) act({ type: "complete_heat", heat_id: state.current_heat.id });
  });
  app.querySelector('[data-act="replay-heat"]')?.addEventListener("click", () => {
    const unit = state.championship ? "race" : "heat";
    if (state.current_heat && confirm(`Clear results and rerun this ${unit}?`)) {
      act({ type: "replay_heat", heat_id: state.current_heat.id });
    }
  });
  app.querySelector('[data-act="replay-round"]')?.addEventListener("click", () => {
    if (confirm("Clear every heat in this round and start it over?")) {
      act({ type: "replay_round" });
    }
  });
  app.querySelector('[data-act="reset"]')?.addEventListener("click", () => {
    if (confirm("Clear the roster and all heats?")) act({ type: "reset" });
  });
  app.querySelector('[data-act="lock"]')?.addEventListener("click", async () => {
    try {
      await logout();
    } catch (err) {
      error = err.message;
    }
    unlocked = false;
    lastKey = "";
    render();
  });

  app.querySelectorAll("[data-remove]").forEach((button) => {
    button.addEventListener("click", () => act({ type: "remove_racer", id: button.dataset.remove }));
  });
  app.querySelectorAll("[data-heat]").forEach((button) => {
    button.addEventListener("click", () => act({ type: "set_heat", id: button.dataset.heat }));
  });
  app.querySelectorAll("[data-place]").forEach((button) => {
    button.addEventListener("click", () => {
      const racerId = button.dataset.racer;
      if (!racerId || !state.current_heat) return;
      const place = Number(button.dataset.place);
      const lane = state.current_heat.lanes.find((row) => row.racer_id === racerId);
      act({
        type: "set_place",
        heat_id: state.current_heat.id,
        racer_id: racerId,
        place: lane?.place === place ? null : place,
      });
    });
  });
}

function rosterGroups(racers) {
  const groups = [];
  const index = new Map();
  for (const racer of racers) {
    const key = racer.name.toLowerCase();
    if (!index.has(key)) {
      const group = { name: racer.name, cars: [] };
      index.set(key, group);
      groups.push(group);
    }
    index.get(key).cars.push(racer);
  }
  return groups;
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
