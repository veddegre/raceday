import { colorForLane, placeLabel, pollState, showCar } from "./shared.js";
import { podiumMarkup } from "./overlay-parts.js";

const root = document.getElementById("overlay");

pollState(render, 200);

function render(state) {
  const heat = state.current_heat;
  const round = state.current_round;

  if (state.overlay_mode === "podium" && (state.standings || []).length) {
    root.innerHTML = podiumMarkup(state);
    return;
  }

  if (!heat) {
    root.innerHTML = `
      <div class="top">
        <div class="badge">
          <div class="kicker">Race Day</div>
          <h1>Waiting for the next heat</h1>
        </div>
      </div>
    `;
    return;
  }

  root.innerHTML = `
    <div class="top">
      <div class="badge">
        <div class="kicker">${escapeHtml(round?.name || "Race Day")}</div>
        <h1>${state.championship ? "Race" : "Heat"} ${heat.number}${round ? ` of ${round.heats.length}` : ""}</h1>
      </div>
      ${heat.status === "complete" || state.tournament_over ? "" : `<div class="live">LIVE</div>`}
    </div>
    <div class="rail">
      ${heat.lanes.map((lane) => {
        const color = colorForLane(state, lane.lane);
        const racer = state.racers.find((row) => row.id === lane.racer_id);
        const championship = state.championship || round?.kind === "championship" || round?.name === "Championship";
        const advances = !championship && lane.place && lane.place <= 3;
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
      }).join("")}
    </div>
    <div class="bottom">
      <div class="kicker">${
        state.tournament_over
          ? "Podium"
          : state.championship || round?.kind === "championship"
            ? "Standings · lowest total"
            : "Moving on"
      }</div>
      <div class="names">
        ${
          state.tournament_over
            ? (state.standings || []).map((row) =>
                `<span>${escapeHtml(row.display_name)} ${placeLabel(row.place, row.tied)}</span>`
              ).join("")
            : state.championship || round?.kind === "championship"
              ? (state.standings || []).map((row) =>
                  `<span>${escapeHtml(row.display_name)}${row.races ? ` ${row.total}` : ""}</span>`
                ).join("")
            : state.advancing.length
              ? state.advancing.map((row) => `<span>${escapeHtml(row.display_name)}</span>`).join("")
              : `<span>Top 3 from each heat</span>`
        }
      </div>
    </div>
  `;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}
