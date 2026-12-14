document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("[data-bug-form]");
  if (!form) return;

  const titleInput = form.querySelector("#title");
  const descInput = form.querySelector("#description");
  const moduleInput = form.querySelector("#affected_module");
  const projectSelect = form.querySelector("#project_id");
  const expectedInput = form.querySelector("#expected_result");
  const actualInput = form.querySelector("#actual_result");
  const browserInput = form.querySelector("#browser");
  const osInput = form.querySelector("#os");

  const dupDrawer = document.querySelector("[data-duplicate-drawer]");
  const dupList = document.querySelector("[data-duplicate-list]");
  const meterFill = document.querySelector("[data-live-meter]");
  const meterLabel = document.querySelector("[data-live-score]");
  const missingHint = document.querySelector("[data-live-hints]");

  let debounceTimer = null;

  function computeLiveScore() {
    if (!meterFill || !meterLabel) return;

    let score = 0;
    const hints = [];

    const titleVal = (titleInput?.value || "").trim();
    const descVal = (descInput?.value || "").trim();
    const expVal = (expectedInput?.value || "").trim();
    const actVal = (actualInput?.value || "").trim();
    const browserVal = (browserInput?.value || "").trim();
    const osVal = (osInput?.value || "").trim();

    if (titleVal.length >= 10) score += 5;
    else hints.push("Specific title (10+ chars)");

    if (descVal.length >= 25) score += 10;
    else hints.push("Context description (25+ chars)");

    if (expVal.length >= 10) score += 12;
    else hints.push("Expected result");

    if (actVal.length >= 10) score += 13;
    else hints.push("Actual result");

    const stepInputs = Array.from(form.querySelectorAll('textarea[name="step_instruction[]"], input[name="step_instruction[]"]'));
    const filledSteps = stepInputs.filter((el) => el.value.trim().length > 0);
    if (filledSteps.length >= 1) score += 10;
    if (filledSteps.length >= 2) score += 10;
    else hints.push("At least 2 reproduction steps");

    const stepExpected = Array.from(form.querySelectorAll('input[name="step_expected[]"], input[name="step_data[]"]'));
    if (stepExpected.some((el) => el.value.trim().length > 0)) score += 5;

    if (browserVal) score += 7;
    else hints.push("Browser");

    if (osVal) score += 7;
    else hints.push("Operating system");

    const appVer = (form.querySelector("#app_version")?.value || "").trim();
    const deviceVal = (form.querySelector("#device")?.value || "").trim();
    if (appVer || deviceVal) score += 6;

    meterFill.style.width = `${score}%`;
    meterFill.className = `meter-fill ${score >= 70 ? "sage" : score >= 45 ? "amber" : "rust"}`;
    meterLabel.textContent = `${score}% (up to 85% before evidence upload)`;

    if (missingHint) {
      missingHint.textContent = hints.length
        ? `Still recommended: ${hints.join(", ")}`
        : "Core reproduction fields look thorough — attach screenshots/logs after saving.";
    }
  }

  async function checkDuplicates() {
    if (!dupDrawer || !dupList) return;
    const title = (titleInput?.value || "").trim();
    const description = (descInput?.value || "").trim();
    if (title.length < 5 && description.length < 15) {
      dupDrawer.classList.add("hidden");
      return;
    }

    const endpoint = dupDrawer.getAttribute("data-endpoint");
    const csrfToken = form.querySelector('input[name="csrf_token"]')?.value || "";

    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
        },
        body: JSON.stringify({
          title,
          description,
          affected_module: moduleInput?.value || "",
          project_id: projectSelect?.value || "",
        }),
      });
      if (!response.ok) return;
      const data = await response.json();
      const matches = data.matches || [];

      if (!matches.length) {
        dupDrawer.classList.add("hidden");
        dupList.innerHTML = "";
        return;
      }

      dupList.innerHTML = matches
        .map(
          (m) => `
          <div class="duplicate-item">
            <div>
              <a href="${m.url}" target="_blank" rel="noopener">
                <strong class="mono">${m.bug_code}</strong> — ${escapeHtml(m.title)}
              </a>
              <div class="text-soft" style="font-size:0.8rem;">
                ${escapeHtml(m.project_name)} · ${escapeHtml(m.status)} · ${escapeHtml(m.severity)}
                ${m.matched_terms?.length ? ` · Matched: ${escapeHtml(m.matched_terms.join(", "))}` : ""}
              </div>
            </div>
            <span class="badge tone-amber">${m.similarity_percent}% match</span>
          </div>`
        )
        .join("");
      dupDrawer.classList.remove("hidden");
    } catch (_err) {
      // Fail gracefully without blocking report submission
    }
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text || "";
    return div.innerHTML;
  }

  form.addEventListener("input", () => {
    computeLiveScore();
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(checkDuplicates, 380);
  });

  computeLiveScore();
});
