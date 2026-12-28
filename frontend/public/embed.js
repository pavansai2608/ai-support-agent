/* Adds the chat button to a website:
 *   <script src="https://YOUR-SERVER/embed.js" data-key="pk_..." defer></script>
 */
(function () {
  var script = document.currentScript;
  if (!script || window.supportWidgetLoaded) return;
  var key = script.getAttribute("data-key") || "";
  if (!/^pk_[A-Za-z0-9_-]{10,100}$/.test(key)) {
    console.error("Support chat: data-key must be your widget key (pk_...).");
    return;
  }
  window.supportWidgetLoaded = true;
  var origin = new URL(script.src, window.location.href).origin;
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var button = document.createElement("button");
  button.type = "button";
  button.id = "support-chat-button";
  button.setAttribute("aria-expanded", "false");
  button.setAttribute("aria-controls", "support-chat-frame");
  button.textContent = "Ask us";
  button.style.cssText =
    "position:fixed;right:16px;bottom:16px;z-index:2147483000;min-height:52px;padding:0 24px;" +
    "border:0;border-bottom:4px solid #f2a900;border-radius:6px;background:#0e5a47;color:#fff;" +
    "font:600 17px/1 system-ui,sans-serif;cursor:pointer;box-shadow:0 6px 20px rgba(14,90,71,.3)";

  var frame = document.createElement("iframe");
  frame.id = "support-chat-frame";
  frame.title = "Chat with us";
  frame.hidden = true;

  function place() {
    var small = window.innerWidth < 480;
    frame.style.cssText =
      "position:fixed;z-index:2147483001;border:0;background:#fff;" +
      (small
        ? "inset:0;width:100%;height:100%;"
        : "right:16px;bottom:84px;width:380px;height:min(600px,calc(100vh - 100px));" +
          "box-shadow:0 12px 40px rgba(22,33,29,.25);") +
      (reduced ? "" : "transition:opacity .16s ease-out;");
  }

  function show(open) {
    if (open && !frame.src) frame.src = origin + "/widget?key=" + encodeURIComponent(key);
    place();
    frame.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
    if (open) frame.focus();
    else button.focus();
  }

  button.addEventListener("click", function () {
    show(frame.hidden);
  });
  window.addEventListener("resize", function () {
    if (!frame.hidden) place();
  });
  window.addEventListener("message", function (event) {
    if (event.origin !== origin || event.source !== frame.contentWindow) return;
    if (event.data && event.data.type === "support-widget:close") show(false);
  });
  document.body.append(button, frame);
})();
