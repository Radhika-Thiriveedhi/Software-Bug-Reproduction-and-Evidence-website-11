document.addEventListener("DOMContentLoaded", () => {
  const filterForm = document.querySelector("[data-bug-filter-form]");
  if (!filterForm) return;

  filterForm.querySelectorAll("select").forEach((sel) => {
    sel.addEventListener("change", () => {
      filterForm.submit();
    });
  });
});
