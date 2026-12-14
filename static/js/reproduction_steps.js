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
    const head = document.createElement("div");
    head.className = "step-builder-head";
    const lbl = document.createElement("strong");
    lbl.setAttribute("data-step-label", "");
    lbl.textContent = "Step";
    const rmBtn = document.createElement("button");
    rmBtn.type = "button";
    rmBtn.className = "btn btn-ghost btn-sm";
    rmBtn.setAttribute("data-remove-step-row", "");
    rmBtn.textContent = "Remove";
    head.append(lbl, rmBtn);

    const makeField = (labelText, name, placeholder, mb) => {
      const grp = document.createElement("div");
      grp.className = "form-group";
      grp.style.marginBottom = mb;
      const label = document.createElement("label");
      label.textContent = labelText;
      const input = document.createElement("input");
      input.type = "text";
      input.name = name;
      input.placeholder = placeholder;
      grp.append(label, input);
      return grp;
    };

    const grid = document.createElement("div");
    grid.className = "form-grid";
    grid.append(
      makeField("Step Expected Result (optional)", "step_expected[]", "What should happen after this step", "0"),
      makeField("Test Data / Input (optional)", "step_data[]", "e.g. promo code SAVE20", "0")
    );
    row.append(head, makeField("Action Instruction", "step_instruction[]", "Describe the exact user action...", "0.55rem"), grid);
    container.appendChild(row);
    attachRowEvents(row);
    renumberRows();
    row.querySelector('input[name="step_instruction[]"]')?.focus();
  });
});
