// Renderer script. No Node/Electron APIs are available here directly —
// only whatever preload.js chose to expose on window.jc. This file never
// makes a network call itself; it only asks the main process to.

const statusDot = document.getElementById("status-dot");
const statusText = document.getElementById("status-text");
const loginForm = document.getElementById("login-form");
const loginResult = document.getElementById("login-result");
const sessionCard = document.getElementById("session-card");
const sessionDetails = document.getElementById("session-details");

// In-memory only for this Phase 0 shell — no token persistence yet.
// Where (and how securely) a session survives an app restart is a
// decision for a later phase, alongside the license/device-binding work.
let currentToken = null;

async function checkBackendHealth() {
  const result = await window.jc.checkHealth();
  if (result.ok) {
    statusDot.className = "dot dot-ok";
    statusText.textContent = `Connected (uptime ${Math.round(result.body.uptime || 0)}s)`;
  } else {
    statusDot.className = "dot dot-error";
    statusText.textContent = result.error
      ? `Unreachable — ${result.error}`
      : `Backend returned ${result.status}`;
  }
}

function renderSession(loginBody) {
  const { user } = loginBody;
  sessionDetails.innerHTML = "";
  const rows = [
    ["Email", user.email],
    ["Role", user.role],
    ["Permissions", (user.permissions || []).join(", ") || "(none)"],
  ];
  for (const [label, value] of rows) {
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = value;
    sessionDetails.append(dt, dd);
  }
  sessionCard.hidden = false;
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;

  loginResult.textContent = "Signing in…";
  loginResult.className = "";

  const result = await window.jc.login(email, password);

  if (result.ok && result.body && result.body.user && result.body.user.token) {
    currentToken = result.body.user.token;
    loginResult.textContent = "Signed in.";
    loginResult.className = "success";
    renderSession(result.body);

    // Prove the rest of the Phase 0 API surface works too, not just login.
    const runtimeConfig = await window.jc.getRuntimeConfig(currentToken);
    if (runtimeConfig.ok) {
      const dt = document.createElement("dt");
      dt.textContent = "Runtime capabilities";
      const dd = document.createElement("dd");
      dd.textContent = JSON.stringify(runtimeConfig.body.capabilities || {});
      sessionDetails.append(dt, dd);
    }
  } else {
    loginResult.textContent = (result.body && result.body.message) || result.error || "Login failed.";
    loginResult.className = "error";
    sessionCard.hidden = true;
    currentToken = null;
  }
});

checkBackendHealth();
