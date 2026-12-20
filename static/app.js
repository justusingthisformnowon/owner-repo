const form = document.getElementById("run-form");
const taskInput = document.getElementById("task");
const providerSelect = document.getElementById("provider");
const statusBox = document.getElementById("status");
const resultBox = document.getElementById("result");
const runsList = document.getElementById("runs");

async function api(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Unbekannter Fehler");
  }
  return data;
}

async function loadProviders() {
  const providers = await api("/api/providers");
  providerSelect.innerHTML = "";
  for (const provider of providers) {
    const option = document.createElement("option");
    option.value = provider.name;
    option.textContent = provider.name === "mock"
      ? "Mock (ohne API)"
      : `${provider.name}${provider.configured ? "" : " (nicht konfiguriert)"}`;
    option.disabled = !provider.configured;
    providerSelect.append(option);
  }
}

async function loadRuns() {
  const runs = await api("/api/runs");
  runsList.innerHTML = "";
  for (const run of runs) {
    const item = document.createElement("li");
    item.textContent = `#${run.id} · ${run.provider} · ${run.status}`;
    runsList.append(item);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  statusBox.textContent = "Wird ausgeführt …";
  resultBox.textContent = "";
  try {
    const run = await api("/api/runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task: taskInput.value, provider: providerSelect.value }),
    });
    statusBox.textContent = `Status: ${run.status}`;
    resultBox.textContent = run.result || run.error || "";
    await loadRuns();
  } catch (error) {
    statusBox.textContent = error.message;
  }
});

Promise.all([loadProviders(), loadRuns()]).catch((error) => {
  statusBox.textContent = error.message;
});
