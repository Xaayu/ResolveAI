const $ = (selector) => document.querySelector(selector);

async function checkAuthStatus() {
  try {
    const status = await apiRequest("/auth/status");
    if (!status.configured) {
      const banner = $("#auth-status");
      banner.hidden = false;
      banner.textContent =
        "JWT authentication is not configured. Set AUTH_JWT_SECRET, AUTH_JWT_ISSUER, and AUTH_JWT_AUDIENCE, then restart the server.";
    }
  } catch (_error) {
    // The API request error is handled only when authentication is used.
  }
}

checkAuthStatus();

function customerHeaders(idempotencyKey) {
  return {
    "Authorization": `Bearer ${$("#customer-token").value.trim()}`,
    "Content-Type": "application/json",
    "Idempotency-Key": idempotencyKey || crypto.randomUUID(),
  };
}

function reviewerHeaders() {
  return {
    "Authorization": `Bearer ${$("#support-token").value.trim()}`,
    "Content-Type": "application/json",
  };
}

function showCustomerResult(value) {
  $("#customer-result").textContent =
    typeof value === "string" ? value : JSON.stringify(value, null, 2);
}

async function apiRequest(url, options) {
  const response = await fetch(url, options);
  const body = await response.json().catch(() => ({ detail: "Invalid response" }));
  if (!response.ok) {
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return body;
}

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
    tab.classList.add("active");
    $("#customer-panel").hidden = tab.dataset.tab !== "customer";
    $("#support-panel").hidden = tab.dataset.tab !== "support";
  });
});

$("#ticket-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const customerId = $("#customer-id").value.trim();
  const ticketId = form.get("ticket_id").trim();
  const orderId = form.get("order_id").trim();
  try {
    const result = await apiRequest("/tickets", {
      method: "POST",
      headers: customerHeaders(),
      body: JSON.stringify({
        ticket_id: ticketId,
        customer_id: customerId,
        message: form.get("message").trim(),
        order_id: orderId || null,
        channel: "web",
      }),
    });
    showCustomerResult(result);
  } catch (error) {
    showCustomerResult(error.message);
  }
});

$("#action-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  try {
    const result = await apiRequest("/actions", {
      method: "POST",
      headers: customerHeaders(),
      body: JSON.stringify({
        order_id: form.get("order_id").trim(),
        action_type: form.get("action_type"),
      }),
    });
    showCustomerResult(result);
  } catch (error) {
    showCustomerResult(error.message);
  }
});

async function decideReview(reviewId, decision) {
  await apiRequest(`/reviews/${reviewId}/decision`, {
    method: "POST",
    headers: reviewerHeaders(),
    body: JSON.stringify({ decision, note: "Decision submitted from web console." }),
  });
  await loadSupportQueues();
}

async function decideAction(actionId, decision) {
  await apiRequest(`/actions/${actionId}/decision`, {
    method: "POST",
    headers: reviewerHeaders(),
    body: JSON.stringify({
      decision: decision === "approve" ? "approve" : "reject",
      note: "Decision submitted from web console.",
    }),
  });
  await loadSupportQueues();
}

async function loadSupportQueues() {
  const [reviews, actions] = await Promise.all([
    apiRequest("/reviews?status=pending", { headers: reviewerHeaders() }),
    apiRequest("/actions?status=pending_approval", { headers: reviewerHeaders() }),
  ]);

  $("#review-list").innerHTML = reviews.length
    ? reviews.map((item) => `
      <article class="queue-item">
        <strong>${item.ticket_id}</strong>
        <p>${escapeHtml(item.message)}</p>
        <small>${item.category} · ${item.escalation_reason || "No reason provided"}</small>
        <div class="queue-actions">
          <button type="button" onclick="window.resolveReview(${item.review_id})">Resolve</button>
          <button type="button" class="secondary" onclick="window.dismissReview(${item.review_id})">Dismiss</button>
        </div>
      </article>`).join("")
    : "<p>No pending reviews.</p>";

  $("#action-list").innerHTML = actions.length
    ? actions.map((item) => `
      <article class="queue-item">
        <strong>${item.action_type} · ${item.order_id}</strong>
        <p>Customer ${item.customer_id}</p>
        <div class="queue-actions">
          <button type="button" onclick="window.approveAction(${item.action_id})">Approve</button>
          <button type="button" class="secondary" onclick="window.rejectAction(${item.action_id})">Reject</button>
        </div>
      </article>`).join("")
    : "<p>No pending actions.</p>";
}

function escapeHtml(value) {
  const element = document.createElement("div");
  element.textContent = value;
  return element.innerHTML;
}

window.resolveReview = (id) => decideReview(id, "resolved").catch(showSupportError);
window.dismissReview = (id) => decideReview(id, "dismissed").catch(showSupportError);
window.approveAction = (id) => decideAction(id, "approve").catch(showSupportError);
window.rejectAction = (id) => decideAction(id, "reject").catch(showSupportError);

function showSupportError(error) {
  alert(error.message);
}

$("#load-support").addEventListener("click", () => {
  loadSupportQueues().catch(showSupportError);
});
