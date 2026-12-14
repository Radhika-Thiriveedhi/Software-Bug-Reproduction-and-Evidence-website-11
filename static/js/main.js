document.addEventListener("DOMContentLoaded", () => {
  // Mobile sidebar drawer toggle
  const menuBtn = document.querySelector("[data-menu-toggle]");
  const sidebar = document.querySelector("[data-sidebar]");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
    });
    document.addEventListener("click", (evt) => {
      if (
        sidebar.classList.contains("open") &&
        !sidebar.contains(evt.target) &&
        !menuBtn.contains(evt.target)
      ) {
        sidebar.classList.remove("open");
      }
    });
  }

  // Notification dropdown toggle
  const notifBtn = document.querySelector("[data-notif-toggle]");
  const notifMenu = document.querySelector("[data-notif-menu]");
  if (notifBtn && notifMenu) {
    notifBtn.addEventListener("click", (evt) => {
      evt.stopPropagation();
      notifMenu.classList.toggle("open");
    });
    document.addEventListener("click", (evt) => {
      if (!notifMenu.contains(evt.target) && !notifBtn.contains(evt.target)) {
        notifMenu.classList.remove("open");
      }
    });
  }

  // Dismiss flash alerts
  document.querySelectorAll("[data-dismiss-alert]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alertBox = btn.closest(".alert");
      if (alertBox) {
        alertBox.remove();
      }
    });
  });

  // Confirmation dialogs on destructive forms
  document.querySelectorAll("[data-confirm]").forEach((formOrBtn) => {
    formOrBtn.addEventListener("submit", (evt) => {
      const message = formOrBtn.getAttribute("data-confirm");
      if (message && !window.confirm(message)) {
        evt.preventDefault();
      }
    });
  });

  // Quick demo credential fill on login page
  document.querySelectorAll("[data-demo-email]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const emailField = document.querySelector("#email");
      const passField = document.querySelector("#password");
      if (emailField && passField) {
        emailField.value = btn.getAttribute("data-demo-email") || "";
        passField.value = btn.getAttribute("data-demo-password") || "";
        emailField.focus();
      }
    });
  });
});
