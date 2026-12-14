document.addEventListener("DOMContentLoaded", () => {
  const container = document.querySelector("[data-step-builder]");
  const addBtn = document.querySelector("[data-add-step-row]");
  if (!container || !addBtn) return;

  function renumberRows() {
    const rows = container.querySelectorAll("[data-step-row]");
    rows.forEach((row, idx) => {
      const badge = row.querySelector("[data-step-label]");
      if (badge) {
        badge.textContent = `Step #${idx + 1}`;
      }
      const removeBtn = row.querySelector("[data-remove-step-row]");
      if (removeBtn) {
        removeBtn.disabled = rows.length <= 1;
      }
    });
  }

  function attachRowEvents(row) {
    const removeBtn = row.querySelector("[data-remove-step-row]");
    if (removeBtn) {
      removeBtn.addEventListener("click", () => {
        if (container.querySelectorAll("[data-step-row]").length > 1) {
          row.remove();
          renumberRows();
          container.dispatchEvent(new Event("input", { bubbles: true }));
        }
      });
    }
  }

  container.querySelectorAll("[data-step-row]").forEach(attachRowEvents);
  renumberRows();

  addBtn.addEventListener("click", () => {
    const row = document.createElement("div");
    row.className = "step-builder-row";
    row.setAttribute("data-step-row", "");
    row.innerHTML = `
      <div class="step-builder-head">
        <strong data-step-label>Step</strong>
        <button type="button" class="btn btn-ghost btn-sm" data-remove-step-row>Remove</button>
      </div>
      <div class="form-group" style="margin-bottom:0.55rem;">
        <label>Action Instruction</label>
        <input type="text" name="step_instruction[]" placeholder="Describe the exact user action...">
      </div>
      <div class="form-grid">
        <div class="form-group" style="margin-bottom:0;">
          <label>Step Expected Result (optional)</label>
          <input type="text" name="step_expected[]" placeholder="What should happen after this step">
        </div>
        <div class="form-group" style="margin-bottom:0;">
          <label>Test Data / Input (optional)</label>
          <input type="text" name="step_data[]" placeholder="e.g. promo code SAVE20">
        </div>
      </div>
    `;
    container.appendChild(row);
    attachRowEvents(row);
    renumberRows();
    row.querySelector('input[name="step_instruction[]"]')?.focus();
  });
});
