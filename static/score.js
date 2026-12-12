import { colorForLane, getSession, login, placeLabel, pollState, sendAction, showCar } from "./shared.js";

const app = document.getElementById("app");
let state = null;
let error = "";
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
}, 200);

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

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function heatHeading(round, heat) {
  if (heat.kind === "tiebreak") return "Tie-break";
  const unit = state.championship ? "Race" : "Heat";
  const scheduled = (round.heats || []).filter((row) => row.kind !== "tiebreak").length || round.heats.length;
  return `${unit} ${heat.number} of ${scheduled}`;
}

function renderLogin() {
  const err = document.getElementById("login-error");
  if (document.getElementById("login-form")) {
    if (err) err.textContent = error;
    return;
  }
  lastKey = "login";
  app.innerHTML = `
    <header class="bar"><strong>Finish line</strong><span>Race Day</span></header>
    <form class="login" id="login-form" autocomplete="off">
      <h1>Score this race</h1>
      <p>Same password as the operator desk. Tap places as cars finish, then lock.</p>
      <label for="password-input">Password</label>
      <input id="password-input" name="raceday-operator" type="password" autocomplete="off" />
      <p class="error" id="login-error">${escapeHtml(error)}</p>
      <button class="go" type="submit">Unlock</button>
    </form>
  `;
  const input = document.getElementById("password-input");
  document.getElementById("login-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    error = "";
    try {
      await login(input.value);
      unlocked = true;
      lastKey = "";
      render();
    } catch (err) {
      error = err.message;
      const box = document.getElementById("login-error");
      if (box) box.textContent = error;
    }
  });
  input?.focus();
}

function renderWait(title, detail) {
  app.innerHTML = `
    <header class="bar"><strong>Finish line</strong><span>Race Day</span></header>
    <div class="wait">
      <h1 style="margin:0;font-size:28px;letter-spacing:-0.04em">${escapeHtml(title)}</h1>
      <p>${escapeHtml(detail)}</p>
      ${error ? `<p class="error">${escapeHtml(error)}</p>` : ""}
    </div>
  `;
}

function render() {
  if (!unlocked) {
    renderLogin();
    return;
  }
  const key = JSON.stringify(state) + "|" + error;
  if (key === lastKey) return;
  lastKey = key;

  if (!state) {
    renderWait("Connecting…", "Loading the current heat.");
    return;
  }

  if (state.tournament_over) {
    renderWait("Championship is done", "Podium reveal is on the operator page.");
    return;
  }

  const heat = state.current_heat;
  const round = state.current_round;
  if (!heat) {
    const detail = state.can_start
      ? "The operator still needs to create heats."
      : state.can_next_round
        ? "This round is locked. Start the next round when the line is ready."
        : "Waiting for the next heat.";
    app.innerHTML = `
      <header class="bar"><strong>Finish line</strong><span>${escapeHtml(round?.name || "Race Day")}</span></header>
      <div class="wait">
        <h1 style="margin:0;font-size:28px;letter-spacing:-0.04em">No heat yet</h1>
        <p>${escapeHtml(detail)}</p>
        ${error ? `<p class="error">${escapeHtml(error)}</p>` : ""}
      </div>
      ${state.can_next_round ? `
        <div class="dock">
          <button class="go" data-act="next">Start next round</button>
        </div>
      ` : ""}
    `;
    app.querySelector("[data-act=next]")?.addEventListener("click", () => act({ type: "next_round" }));
    return;
  }

  const locked = heat.status === "complete";
  const places = state.place_choices || [1, 2, 3];
  const filled = heat.lanes.filter((lane) => lane.racer_id).length;
  const marked = heat.lanes.filter((lane) => lane.place).length;
  const lockLabel = heat.kind === "tiebreak"
    ? "Lock tie-break"
    : state.championship
      ? "Lock race"
      : "Lock heat";

  app.innerHTML = `
    <header class="bar">
      <strong>${escapeHtml(round?.name || "Race Day")}</strong>
      <span>${marked}/${filled} placed</span>
    </header>
    <div class="head">
      <h1>${escapeHtml(heatHeading(round, heat))}</h1>
      <p class="hint">${
        locked
          ? "Locked. Next heat loads on its own."
          : heat.kind === "tiebreak"
            ? "Tied on points. This runoff only breaks the tie."
            : "Tap places as cars finish."
      }</p>
    </div>
    <div class="lanes">
      ${(heat.kind === "tiebreak" ? heat.lanes.filter((lane) => lane.racer_id) : heat.lanes).map((lane) => {
        const color = colorForLane(state, lane.lane);
        const racer = state.racers.find((row) => row.id === lane.racer_id);
        const empty = !racer;
        return `
          <div class="lane ${empty ? "open" : ""}">
            <div class="swatch" style="background:${color.hex}">
              <b>${lane.lane}</b>
              <span>${escapeHtml(color.name)}</span>
            </div>
            <div class="who">
              <div class="name">${empty ? "Open" : escapeHtml(racer.name)}</div>
              ${racer && showCar(racer) ? `<div class="car">${escapeHtml(racer.car)}</div>` : ""}
            </div>
            <div class="places ${places.length > 3 ? "wide" : ""}">
              ${places.map((place) => `
                <button
                  class="place ${lane.place === place ? `on-${place}` : ""}"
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
    ${error ? `<p class="error" style="padding:0 16px">${escapeHtml(error)}</p>` : ""}
    <div class="dock">
      <button class="go" data-act="lock" ${state.can_complete_heat && !locked ? "" : "disabled"}>${lockLabel}</button>
      <button class="btn" data-act="undo" ${state.can_replay_heat ? "" : "disabled"}>Clear this race</button>
      ${state.can_next_round ? `<button class="go" data-act="next">Start next round</button>` : ""}
    </div>
  `;

  app.querySelectorAll("[data-place]").forEach((button) => {
    button.addEventListener("click", () => {
      const racerId = button.getAttribute("data-racer");
      const place = Number(button.getAttribute("data-place"));
      if (!racerId) return;
      act({ type: "set_place", heat_id: heat.id, racer_id: racerId, place });
    });
  });
  app.querySelector("[data-act=lock]")?.addEventListener("click", () => act({ type: "complete_heat", heat_id: heat.id }));
  app.querySelector("[data-act=undo]")?.addEventListener("click", () => act({ type: "replay_heat", heat_id: heat.id }));
  app.querySelector("[data-act=next]")?.addEventListener("click", () => act({ type: "next_round" }));
}
