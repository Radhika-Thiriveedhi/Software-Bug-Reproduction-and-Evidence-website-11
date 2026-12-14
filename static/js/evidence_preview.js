document.addEventListener("DOMContentLoaded", () => {
  const fileInput = document.querySelector("[data-evidence-input]");
  const typeSelect = document.querySelector("[data-evidence-type]");
  const previewBox = document.querySelector("[data-evidence-preview]");

  if (fileInput && previewBox) {
    fileInput.addEventListener("change", () => {
      const file = fileInput.files?.[0];
      previewBox.replaceChildren();
      if (!file) return;
      if (file.size === 0) {
        const err = document.createElement("p");
        err.className = "text-rust";
        err.textContent = "Selected file is empty (0 bytes) and cannot be uploaded.";
        previewBox.appendChild(err);
        return;
      }

      const ext = (file.name.split(".").pop() || "").toLowerCase();
      if (typeSelect) {
        if (["png", "jpg", "jpeg", "gif", "webp"].includes(ext)) {
          typeSelect.value = "screenshot";
        } else if (["mp4", "webm", "mov"].includes(ext)) {
          typeSelect.value = "video";
        } else if (["log", "txt", "json", "har", "csv"].includes(ext)) {
          typeSelect.value = "log";
        } else {
          typeSelect.value = "attachment";
        }
      }

      const info = document.createElement("p");
      info.className = "text-muted";
      info.style.fontSize = "0.86rem";
      info.textContent = `Selected: ${file.name} (${Math.max(1, Math.round(file.size / 1024))} KB)`;
      previewBox.appendChild(info);

      if (file.type.startsWith("image/")) {
        const img = document.createElement("img");
        img.src = URL.createObjectURL(file);
        img.alt = "Selected screenshot preview";
        img.style.maxHeight = "260px";
        img.style.borderRadius = "8px";
        img.style.border = "1px solid var(--border-strong)";
        previewBox.appendChild(img);
      } else if (file.type.startsWith("video/")) {
        const video = document.createElement("video");
        video.src = URL.createObjectURL(file);
        video.controls = true;
        video.style.maxHeight = "240px";
        video.style.maxWidth = "100%";
        previewBox.appendChild(video);
      } else if (["log", "txt", "json", "csv"].includes(ext) && file.size < 250000) {
        const reader = new FileReader();
        reader.onload = () => {
          const pre = document.createElement("pre");
          pre.className = "log-viewer";
          pre.style.padding = "0.75rem 1rem";
          pre.style.maxHeight = "220px";
          pre.textContent = String(reader.result || "").slice(0, 2500);
          previewBox.appendChild(pre);
        };
        reader.readAsText(file);
      }
    });
  }
});
