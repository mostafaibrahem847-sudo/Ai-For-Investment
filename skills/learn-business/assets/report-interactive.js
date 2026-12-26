(function () {
  "use strict";

  function each(nodes, callback) {
    Array.prototype.forEach.call(nodes, callback);
  }

  function closestPoint(event) {
    var target = event.target;
    if (!target || !target.closest) {
      return null;
    }
    return target.closest("[data-label]");
  }

  each(document.querySelectorAll(".chart-interactive"), function (figure) {
    var detail = figure.querySelector(".chart-detail");
    var svg = figure.querySelector("svg");
    var unit = figure.getAttribute("data-unit") || "";

    function showPoint(target) {
      if (!detail || !target) {
        return;
      }
      var series = target.getAttribute("data-series-name") || "";
      var label = target.getAttribute("data-label") || "";
      var value = target.getAttribute("data-value") || "";
      var prefix = [];
      if (series) {
        prefix.push(series);
      }
      if (label) {
        prefix.push(label);
      }
      detail.textContent =
        (prefix.length ? prefix.join(" — ") + ": " : "") +
        value +
        (unit ? " " + unit : "");
    }

    if (svg) {
      svg.addEventListener("pointerover", function (event) {
        var target = closestPoint(event);
        if (target && svg.contains(target)) {
          showPoint(target);
        }
      });
      svg.addEventListener("focusin", function (event) {
        var target = closestPoint(event);
        if (target && svg.contains(target)) {
          showPoint(target);
        }
      });
      svg.addEventListener("click", function (event) {
        var target = closestPoint(event);
        if (target && svg.contains(target)) {
          showPoint(target);
        }
      });
    }

    each(figure.querySelectorAll("[data-toggle-series]"), function (button) {
      button.addEventListener("click", function () {
        var index = button.getAttribute("data-toggle-series");
        var next = button.getAttribute("aria-pressed") !== "true";
        button.setAttribute("aria-pressed", next ? "true" : "false");
        each(
          figure.querySelectorAll('[data-series="' + index + '"]'),
          function (mark) {
            mark.style.display = next ? "" : "none";
          }
        );
        if (detail) {
          detail.textContent =
            (next ? "تم إظهار: " : "تم إخفاء: ") + button.textContent.trim();
        }
      });
    });
  });

  each(document.querySelectorAll(".diagram"), function (diagram) {
    var detail = diagram.querySelector(".diagram-detail");
    each(diagram.querySelectorAll(".diagram-node"), function (node) {
      node.addEventListener("click", function () {
        if (!detail) {
          return;
        }
        var label = node.getAttribute("data-node-label") || node.textContent;
        var explanation = node.getAttribute("data-node-detail") || "";
        detail.textContent = explanation ? label + ": " + explanation : label;
      });
    });
  });
})();
