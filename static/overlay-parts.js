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
  if (heat.kind === "tiebreak") return "Tie-break";
  const kind = state.championship ? "Race" : "Heat";
  const scheduled = (round?.heats || []).filter((row) => row.kind !== "tiebreak").length || round?.heats.length;
  const total = scheduled ? ` of ${scheduled}` : "";
  return `${kind} ${heat.number}${total}`;
}

function tickerHtml(items) {
  const inner = items.map((name) => `<span>${escapeHtml(name)}</span>`).join("");
  const seconds = Math.max(14, items.length * 1.6);
  return `<div class="ticker"><div class="ticker-track" style="animation-duration:${seconds}s"><div class="ticker-copy">${inner}</div><div class="ticker-copy" aria-hidden="true">${inner}</div></div></div>`;
}

export function statusBlock(state, round) {
  const championship = championshipRound(state, round);
  if (state.tournament_over) {
    return {
      kicker: "Podium",
      names: (state.standings || []).map((row) =>
        `<span>${escapeHtml(row.display_name)} ${placeLabel(row.place, row.tied)}</span>`
      ).join(""),
    };
  }
  if (championship) {
    return {
      kicker: "Standings · lowest total",
      names: (state.standings || []).map((row) =>
        `<span>${escapeHtml(row.display_name)}${row.races ? ` ${row.total}` : ""}</span>`
      ).join(""),
    };
  }
  const all = state.advancing || [];
  if (!all.length) {
    return { kicker: "Moving on", names: `<span>Top 3 from each heat</span>` };
  }
  return {
    kicker: `Moving on · ${all.length}`,
    names: tickerHtml(all.map((row) => row.display_name || row.name)),
  };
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
      <div class="podium-rank">${placeLabel(row.place, row.tied)}</div>
      <div class="podium-who">${shown ? escapeHtml(row.display_name) : ""}</div>
      ${shown && row.races ? `<div class="podium-score">${row.total} pts</div>` : ""}
    </div>
  `;
}

export function podiumMarkup(state) {
  const rows = state.standings || [];
  const at = (place) => rows.filter((row) => row.place === place);
  const firsts = at(1);
  const seconds = at(2);
  const thirds = at(3);
  const rest = rows.filter((row) => row.place > 3);
  const waiting = !rows.some((row) => row.revealed);
  const classic = firsts.length === 1 && seconds.length <= 1 && thirds.length <= 1;
  const stage = classic
    ? `${podiumStep(seconds[0], "silver")}${podiumStep(firsts[0], "gold")}${podiumStep(thirds[0], "bronze")}`
    : `${firsts.map((row) => podiumStep(row, "gold")).join("")}${seconds.map((row) => podiumStep(row, "silver")).join("")}${thirds.map((row) => podiumStep(row, "bronze")).join("")}`;
  return `
    <div class="podium-screen">
      <header class="podium-head">
        <div class="podium-kicker">Championship</div>
        <h1>${waiting ? "Results" : "Final"}</h1>
      </header>
      <div class="podium-stage${classic ? "" : " is-tied"}">
        ${stage}
      </div>
      ${rest.length ? `
        <ol class="podium-rest">
          ${rest.map((row) => `
            <li class="podium-rest-row ${row.revealed ? "" : "is-hidden"} ${row.fresh ? "is-fresh" : ""}">
              <span class="podium-rest-place">${placeLabel(row.place, row.tied)}</span>
              <span class="podium-rest-name">${row.revealed ? escapeHtml(row.display_name) : ""}</span>
              ${row.revealed && row.races ? `<span class="podium-rest-score">${row.total} pts</span>` : ""}
            </li>
          `).join("")}
        </ol>
      ` : ""}
    </div>
  `;
}
