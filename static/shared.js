export async function getState() {
  const res = await fetch("/api/state");
  if (!res.ok) throw new Error("Could not load race state");
  return res.json();
}

export async function getSession() {
  const res = await fetch("/api/session");
  if (!res.ok) throw new Error("Could not check operator login");
  return res.json();
}

export async function login(password) {
  const res = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ password }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Login failed");
  return data;
}

export async function logout() {
  const res = await fetch("/api/logout", { method: "POST" });
  if (!res.ok) throw new Error("Could not lock the controls");
  return res.json();
}

export async function sendAction(action) {
  const res = await fetch("/api/action", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(action),
  });
  const data = await res.json();
  if (res.status === 401) {
    const err = new Error(data.error || "Operator password required");
    err.status = 401;
    throw err;
  }
  if (!res.ok) throw new Error(data.error || "Action failed");
  return data;
}

export function pollState(onState, ms = 250) {
  let timer = 0;
  const tick = async () => {
    try {
      onState(await getState());
    } catch (err) {
      console.warn(err);
    }
    timer = window.setTimeout(tick, ms);
  };
  tick();
  return () => window.clearTimeout(timer);
}

export function colorForLane(state, lane) {
  return (state.lane_colors || []).find((c) => c.lane === lane) || {
    name: `Lane ${lane}`,
    hex: "#888",
  };
}

export function showCar(entry) {
  return Boolean(entry?.car) && entry.display_name !== entry.name;
}

export function placeLabel(place) {
  if (place === 1) return "1st";
  if (place === 2) return "2nd";
  if (place === 3) return "3rd";
  if (!place) return "";
  return `${place}th`;
}
