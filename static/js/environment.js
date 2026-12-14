document.addEventListener("DOMContentLoaded", () => {
  const detectBtn = document.querySelector("[data-detect-env]");
  if (!detectBtn) return;

  detectBtn.addEventListener("click", () => {
    const ua = navigator.userAgent;
    let browser = "Desktop Browser";
    let version = "";

    if (ua.includes("Edg/")) {
      browser = "Microsoft Edge";
      version = (ua.match(/Edg\/([\d.]+)/) || [])[1] || "";
    } else if (ua.includes("Firefox/")) {
      browser = "Mozilla Firefox";
      version = (ua.match(/Firefox\/([\d.]+)/) || [])[1] || "";
    } else if (ua.includes("Chrome/")) {
      browser = "Google Chrome";
      version = (ua.match(/Chrome\/([\d.]+)/) || [])[1] || "";
    } else if (ua.includes("Safari/") && !ua.includes("Chrome")) {
      browser = "Safari";
      version = (ua.match(/Version\/([\d.]+)/) || [])[1] || "";
    }

    let os = "Unknown OS";
    if (ua.includes("Windows NT 10.0")) os = "Windows 10/11";
    else if (ua.includes("Mac OS X")) os = "macOS";
    else if (ua.includes("Android")) os = "Android";
    else if (ua.includes("iPhone") || ua.includes("iPad")) os = "iOS";
    else if (ua.includes("Linux")) os = "Linux";

    const isMobile = /Mobi|Android|iPhone|iPad/i.test(ua);
    const device = isMobile ? "Mobile / Tablet" : "Desktop";
    const resolution = `${window.screen.width}x${window.screen.height}`;

    const setVal = (selector, val) => {
      const el = document.querySelector(selector);
      if (el && val) {
        el.value = val;
        el.dispatchEvent(new Event("input", { bubbles: true }));
      }
    };

    setVal("#browser", browser);
    setVal("#browser_version", version.split(".").slice(0, 2).join("."));
    setVal("#os", os);
    setVal("#device", device);
    setVal("#screen_resolution", resolution);
  });
});
