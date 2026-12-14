document.addEventListener("DOMContentLoaded", () => {
  // Smooth meter bar entrance and checklist summary counters
  document.querySelectorAll("[data-progress-width]").forEach((bar) => {
    const target = bar.getAttribute("data-progress-width") || "0";
    requestAnimationFrame(() => {
      bar.style.width = `${target}%`;
    });
  });

  const checklistForm = document.querySelector("[data-checklist-form]");
  if (checklistForm) {
    const counterEl = document.querySelector("[data-checklist-counter]");
    const updateCount = () => {
      const total = checklistForm.querySelectorAll(".checklist-row").length;
      const checked = checklistForm.querySelectorAll('input[type="radio"]:checked').length;
      if (counterEl) {
        counterEl.textContent = `${checked} / ${total} steps evaluated`;
      }
    };
    checklistForm.addEventListener("change", updateCount);
    updateCount();
  }
});
