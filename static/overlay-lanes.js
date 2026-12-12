import { pollState } from "./shared.js";
import { lanePlate } from "./overlay-parts.js";

const root = document.getElementById("board");

pollState(render, 200);

function render(state) {
  const heat = state.current_heat;
  const round = state.current_round;
  if (!heat) {
    root.innerHTML = `<div class="waiting">Waiting for the next heat</div>`;
    return;
  }
  root.innerHTML = heat.lanes.map((lane) => lanePlate(state, lane, round)).join("");
}
