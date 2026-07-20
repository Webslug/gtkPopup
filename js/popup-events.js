/* Trusted local HTML-to-GTK event bridge for popup templates. */
(function () {
  "use strict";

  function postGtkEvent(eventName) {
    const handler = window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.gtkPopup;
    if (handler) {
      handler.postMessage(eventName);
    }
  }

  window.PopupEvents = { postGtkEvent };

  document.addEventListener("DOMContentLoaded", function () {
    const closeButton = document.getElementById("close-button");
    if (closeButton) {
      closeButton.addEventListener("click", function () {
        postGtkEvent("close");
      });
    }
    document.querySelectorAll("[data-popup-theme]").forEach(function (button) {
      button.addEventListener("click", function () {
        postGtkEvent("theme:" + button.dataset.popupTheme);
      });
    });
  });
}());
