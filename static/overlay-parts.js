import { colorForLane, placeLabel, showCar } from "./shared.js";

export function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

export function championshipRound(state, round) {
  return Boolean(
    state.championship
    || round?.kind === "championship"
    || round?.name === "Championship"
  );
}

export function heatTitle(state, heat, round) {
  if (!heat) return "Waiting for the next heat";
  const kind = state.championship ? "Race" : "Heat";
  const total = round ? ` of ${round.heats.length}` : "";
  return `${kind} ${heat.number}${total}`;
}

export function statusBlock(state, round) {
  const championship = championshipRound(state, round);
  const kicker = state.tournament_over
    ? "Podium"
    : championship
      ? "Standings · lowest total"
      : "Moving on";
  const names = state.tournament_over
    ? (state.standings || []).map((row) =>
        `<span>${escapeHtml(row.display_name)} ${placeLabel(row.place)}</span>`
      ).join("")
    : championship
      ? (state.standings || []).map((row) =>
          `<span>${escapeHtml(row.display_name)}${row.races ? ` ${row.total}` : ""}</span>`
        ).join("")
      : (state.advancing || []).length
        ? state.advancing.map((row) => `<span>${escapeHtml(row.display_name)}</span>`).join("")
        : `<span>Top 3 from each heat</span>`;
  return { kicker, names };
}

export function lanePlate(state, lane, round) {
  const color = colorForLane(state, lane.lane);
  const racer = state.racers.find((row) => row.id === lane.racer_id);
  const advances = !championshipRound(state, round) && lane.place && lane.place <= 3;
  return `
    <div class="plate ${racer ? "" : "open"}">
      <div class="lane-block" style="background:${color.hex}">
        <span class="lane-num">${lane.lane}</span>
        <span class="lane-color">${escapeHtml(color.name)}</span>
      </div>
      <div class="who">
        <div class="name">${racer ? escapeHtml(racer.name) : "Open"}</div>
        ${racer && showCar(racer) ? `<div class="car">${escapeHtml(racer.car)}</div>` : ""}
      </div>
      <div class="result">
        <div class="place">${placeLabel(lane.place)}</div>
        ${advances ? `<div class="advances">Advances</div>` : ""}
      </div>
    </div>
  `;
}

function podiumStep(row, tone) {
  if (!row) return `<div class="podium-step is-empty"></div>`;
  const shown = row.revealed;
  return `
    <div class="podium-step tone-${shown ? tone : "wait"} place-${row.place} ${shown ? "" : "is-hidden"} ${row.fresh ? "is-fresh" : ""}">
      <div class="podium-rank">${placeLabel(row.place)}</div>
      <div class="podium-who">${shown ? escapeHtml(row.display_name) : ""}</div>
      ${shown && row.races ? `<div class="podium-score">${row.total} pts</div>` : ""}
    </div>
  `;
}

export function podiumMarkup(state) {
  const rows = state.standings || [];
  const byPlace = (place) => rows.find((row) => row.place === place);
  const rest = rows.filter((row) => row.place > 3);
  const waiting = !rows.some((row) => row.revealed);
  return `
    <div class="podium-screen">
      <header class="podium-head">
        <div class="podium-kicker">Championship</div>
        <h1>${waiting ? "Results" : "Final"}</h1>
      </header>
      <div class="podium-stage">
        ${podiumStep(byPlace(2), "silver")}
        ${podiumStep(byPlace(1), "gold")}
        ${podiumStep(byPlace(3), "bronze")}
      </div>
      ${rest.length ? `
        <ol class="podium-rest">
          ${rest.map((row) => `
            <li class="podium-rest-row ${row.revealed ? "" : "is-hidden"} ${row.fresh ? "is-fresh" : ""}">
              <span class="podium-rest-place">${placeLabel(row.place)}</span>
              <span class="podium-rest-name">${row.revealed ? escapeHtml(row.display_name) : ""}</span>
              ${row.revealed && row.races ? `<span class="podium-rest-score">${row.total} pts</span>` : ""}
            </li>
          `).join("")}
        </ol>
      ` : ""}
    </div>
  `;
}
