// Per-server settings for the MPLab UI. On the faculty VM, edit this file, not the JS code.
window.MPLAB_ENV = {
  // Address of Group 2's execution controller, as seen from the browser.
  // Leave it as "/api" if nginx serves the UI and proxies /api on the same host.
  // For local testing you can also just add ?api=http://127.0.0.1:8080/api to the URL.
  apiBase: "/api",

  // Footer text, so we can tell which version is deployed during a demo.
  buildTag: "v0.6 (Week 6)",
};
