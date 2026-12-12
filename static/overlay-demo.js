const COLORS = [
  { lane: 1, name: "Blue", hex: "#4C9AFF" },
  { lane: 2, name: "Red", hex: "#FF5A5A" },
  { lane: 3, name: "Yellow", hex: "#F5C518" },
  { lane: 4, name: "Green", hex: "#3DDC97" },
  { lane: 5, name: "Orange", hex: "#FF8A3D" },
  { lane: 6, name: "Purple", hex: "#C084FC" },
];

const NAMES = [
  ["Alex", "Torch"],
  ["Sam", "Bolt"],
  ["Jordan", "Comet"],
  ["Riley", "Hex"],
  ["Casey", "Nitro"],
  ["Morgan", "Spark"],
];

export const useDemo = new URLSearchParams(location.search).has("demo");

export function demoHeatState() {
  const racers = NAMES.map(([name, car], index) => ({
    id: `demo-${index + 1}`,
    name,
    car,
    display_name: `${name} · ${car}`,
  }));
  return {
    championship: false,
    tournament_over: false,
    overlay_mode: "race",
    lane_colors: COLORS,
    racers,
    advancing: racers.slice(0, 3),
    current_round: {
      name: "Quarterfinals",
      heats: [
        {
          status: "complete",
          lanes: racers.slice(0, 3).map((racer, index) => ({
            lane: index + 1,
            racer_id: racer.id,
            place: index + 1,
          })),
        },
        {},
        {},
        {},
      ],
    },
    current_heat: {
      number: 2,
      status: "live",
      lanes: racers.map((racer, index) => ({
        lane: index + 1,
        racer_id: racer.id,
        place: index < 3 ? index + 1 : null,
      })),
    },
  };
}

export function demoPodiumState() {
  const standings = [
    ["Alex · Torch", 1, 8],
    ["Sam · Bolt", 2, 11],
    ["Jordan · Comet", 3, 14],
    ["Riley · Hex", 4, 18],
    ["Casey · Nitro", 5, 22],
    ["Morgan · Spark", 6, 26],
  ].map(([display_name, place, total]) => ({
    display_name,
    place,
    total,
    races: 6,
    revealed: true,
    tied: false,
    fresh: place === 1,
  }));
  return {
    tournament_over: true,
    overlay_mode: "podium",
    championship: true,
    standings,
  };
}
