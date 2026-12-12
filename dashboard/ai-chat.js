(() => {
  const byId = id => document.getElementById(id);
  const launcher = byId("ajent-ai-launcher");
  const panel = byId("ajent-ai-panel");
  if (!launcher || !panel) return;

  const messages = byId("ajent-ai-messages");
  const form = byId("ajent-ai-form");
  const input = byId("ajent-ai-input");
  const status = byId("ajent-ai-status");
  const send = form.querySelector("button");

  const cookie = name => document.cookie.split("; ")
    .find(value => value.startsWith(name + "="))
    ?.split("=").slice(1).join("=") || "";

  const add = (text, role) => {
    const node = document.createElement("div");
    node.className = "ajent-ai-message " + role;
    node.textContent = text;
    messages.appendChild(node);
    messages.scrollTop = messages.scrollHeight;
  };

  launcher.addEventListener("click", () => {
    panel.hidden = false;
    input.focus();
  });
  byId("ajent-ai-close").addEventListener("click", () => {
    panel.hidden = true;
  });

  fetch("/api/ai/health")
    .then(response => response.json())
    .then(data => {
      status.textContent = data.llm_configured
        ? "Llama 3.3 connected · Command mode · Controlled autonomy"
        : "AI provider not configured · Add Llama API settings";
    })
    .catch(() => {
      status.textContent = "AI service status unavailable";
    });

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message) return;

    add(message, "user");
    input.value = "";
    send.disabled = true;
    status.textContent = "Planner is routing your request…";

    try {
      const response = await fetch("/api/ai/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": decodeURIComponent(cookie("csrf_token"))
        },
        body: JSON.stringify({ message })
      });
      const data = await response.json();

      if (response.status === 401) {
        add("Please sign in to use the AI assistant.", "assistant");
        status.textContent = "Sign-in required";
        return;
      }
      if (!response.ok || !data.success) {
        throw new Error(data.error || "Request failed");
      }

      add(data.answer, "assistant");
      const plan = data.plan || {};
      const routeLabel = "Routed to " + (data.agent || "orchestrator") + " agent";
      if (plan.requires_confirmation) {
        add(
          routeLabel + ". This was an advisory planning response only; " +
          "no live job search, notification, or other action was started.",
          "assistant"
        );
      }
      status.textContent = data.llm_configured
        ? "Llama 3.3 · " + routeLabel
        : "Fallback mode · configure Llama provider · " + routeLabel;
    } catch (error) {
      add("I couldn't complete that request: " + error.message, "assistant");
      status.textContent = "Request failed";
    } finally {
      send.disabled = false;
      input.focus();
    }
  });
})();
