import { pollState } from "./shared.js";
import { demoHeatState, useDemo } from "./overlay-demo.js";
import { escapeHtml, heatTitle, lanePlate, statusBlock } from "./overlay-parts.js";

const root = document.getElementById("board");

pollState((state) => render(useDemo ? demoHeatState() : state), 200);

function render(state) {
  const heat = state.current_heat;
  const round = state.current_round;
  const live = heat && heat.status !== "complete" && !state.tournament_over;
  const status = statusBlock(state, round);

  if (!heat) {
    root.innerHTML = `
      <header class="head">
        <div class="kicker">Race Day</div>
        <h1>Waiting for the next heat</h1>
      </header>
    `;
    return;
  }

  root.innerHTML = `
    <header class="head">
      <div class="head-top">
        <div class="kicker">${escapeHtml(round?.name || "Race Day")}</div>
        ${live ? `<div class="live">LIVE</div>` : ""}
      </div>
      <h1>${escapeHtml(heatTitle(state, heat, round))}</h1>
    </header>
    <div class="lanes">
      ${heat.lanes.map((lane) => lanePlate(state, lane, round)).join("")}
    </div>
    <footer class="foot">
      <div class="status-kicker">${status.kicker}</div>
      <div class="names">${status.names}</div>
    </footer>
  `;
}
