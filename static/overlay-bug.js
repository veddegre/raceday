import { pollState } from "./shared.js";
import { demoHeatState, useDemo } from "./overlay-demo.js";
import { escapeHtml, heatTitle, statusBlock } from "./overlay-parts.js";

const root = document.getElementById("bug");
let lastMarkup = "";

pollState((state) => render(useDemo ? demoHeatState() : state), 200);

function render(state) {
  const heat = state.current_heat;
  const round = state.current_round;
  const live = heat && heat.status !== "complete" && !state.tournament_over;
  const status = heat ? statusBlock(state, round) : null;

  const markup = `
    <div class="bug-top">
      <div class="kicker">${escapeHtml(round?.name || "Race Day")}</div>
      ${live ? `<div class="live">LIVE</div>` : ""}
    </div>
    <h1>${escapeHtml(heatTitle(state, heat, round))}</h1>
    ${status ? `
      <div class="status">
        <div class="status-kicker">${status.kicker}</div>
        <div class="names">${status.names}</div>
      </div>
    ` : ""}
  `;
  if (markup === lastMarkup) return;
  lastMarkup = markup;
  root.innerHTML = markup;
}
