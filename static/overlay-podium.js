import { pollState } from "./shared.js";
import { podiumMarkup } from "./overlay-parts.js";

const root = document.getElementById("stage");

pollState(render, 200);

function render(state) {
  if (state.tournament_over && (state.standings || []).length) {
    document.body.classList.add("show");
    root.innerHTML = podiumMarkup(state);
    return;
  }
  document.body.classList.remove("show");
  root.innerHTML = "";
}
