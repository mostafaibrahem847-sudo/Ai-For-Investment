(function () {
  "use strict";

  var body = document.body;
  var passScore = parseInt(body.getAttribute("data-pass-score") || "70", 10);
  var storageKey =
    body.getAttribute("data-storage-key") || "ai4i-learn-business-v1";
  var storageNote = document.getElementById("storage-note");
  var storageAvailable = true;
  var levels = Array.prototype.slice.call(document.querySelectorAll(".level"));

  function each(nodes, callback) {
    Array.prototype.forEach.call(nodes, callback);
  }

  function markStorageUnavailable() {
    storageAvailable = false;
    if (storageNote) {
      storageNote.hidden = false;
      storageNote.textContent =
        "المتصفح مش بيسمح بحفظ التقدم، فالصفحة هتشتغل في الجلسة دي بس وما تقلقش.";
    }
  }

  function defaultState() {
    var unlocked = {};
    if (levels.length) {
      unlocked[levels[0].getAttribute("data-level-id")] = true;
    }
    return { unlocked: unlocked, scores: {}, skipped: [] };
  }

  function loadState() {
    var state = defaultState();
    var raw = null;
    try {
      raw = window.localStorage.getItem(storageKey);
    } catch (err) {
      markStorageUnavailable();
      return state;
    }
    if (!raw) {
      return state;
    }
    try {
      var saved = JSON.parse(raw);
      if (saved && typeof saved === "object") {
        if (saved.unlocked && typeof saved.unlocked === "object") {
          for (var levelId in saved.unlocked) {
            if (Object.prototype.hasOwnProperty.call(saved.unlocked, levelId)) {
              if (saved.unlocked[levelId] === true) {
                state.unlocked[levelId] = true;
              }
            }
          }
        }
        if (saved.scores && typeof saved.scores === "object") {
          state.scores = saved.scores;
        }
        if (Array.isArray(saved.skipped)) {
          state.skipped = saved.skipped;
        }
      }
    } catch (err) {
      return state;
    }
    if (levels.length) {
      state.unlocked[levels[0].getAttribute("data-level-id")] = true;
    }
    return state;
  }

  function saveState() {
    if (!storageAvailable) {
      return;
    }
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(state));
    } catch (err) {
      markStorageUnavailable();
    }
  }

  var state = loadState();

  function scoreQuiz(correctFlags) {
    var total = correctFlags.length;
    var correct = 0;
    each(correctFlags, function (flag) {
      if (flag) {
        correct += 1;
      }
    });
    var percent = total ? Math.round((correct * 100) / total) : 0;
    return {
      correct: correct,
      total: total,
      percent: percent,
      passed: total > 0 && percent >= passScore,
    };
  }

  function levelLessons(level) {
    return Array.prototype.slice.call(level.querySelectorAll(".lesson"));
  }

  function passesAllLessons(level) {
    var lessons = levelLessons(level);
    if (!lessons.length) {
      return false;
    }
    for (var i = 0; i < lessons.length; i += 1) {
      var id = lessons[i].getAttribute("data-lesson-id");
      var saved = state.scores[id];
      if (!saved || saved.passed !== true) {
        return false;
      }
    }
    return true;
  }

  function unlockFromPassedLevels() {
    for (var i = 0; i < levels.length - 1; i += 1) {
      if (passesAllLessons(levels[i])) {
        state.unlocked[levels[i + 1].getAttribute("data-level-id")] = true;
      }
    }
    if (levels.length) {
      state.unlocked[levels[0].getAttribute("data-level-id")] = true;
    }
  }

  function applyLevelState() {
    unlockFromPassedLevels();
    for (var i = 0; i < levels.length; i += 1) {
      var level = levels[i];
      var levelId = level.getAttribute("data-level-id");
      var unlocked = i === 0 || state.unlocked[levelId] === true;
      var levelBody = level.querySelector(".level-body");
      var lock = level.querySelector(".level-lock");
      level.classList.toggle("is-locked", !unlocked);
      if (levelBody) {
        levelBody.hidden = !unlocked;
      }
      if (lock) {
        lock.hidden = unlocked;
      }
    }
  }

  function showSavedResult(lesson) {
    var id = lesson.getAttribute("data-lesson-id");
    var saved = state.scores[id];
    var result = lesson.querySelector(".quiz-result");
    if (!saved || !result) {
      return;
    }
    if (saved.passed === true) {
      lesson.classList.add("is-passed");
    } else {
      lesson.classList.remove("is-passed");
    }
    result.setAttribute(
      "data-status",
      saved.passed === true ? "passed" : "retry"
    );
    result.textContent =
      "أفضل نتيجة محفوظة: " +
      saved.correct +
      " من " +
      saved.total +
      " (" +
      saved.percent +
      "%)" +
      (saved.passed === true
        ? " — عدّيت."
        : " — محتاج " + passScore + "% على الأقل.");
  }

  function applySavedResults() {
    each(document.querySelectorAll(".lesson"), showSavedResult);
  }

  each(document.querySelectorAll(".lesson"), function (lesson) {
    var detail = lesson.querySelector(".diagram-detail");
    each(lesson.querySelectorAll(".diagram-node"), function (node) {
      node.addEventListener("click", function () {
        if (!detail) {
          return;
        }
        var label = node.getAttribute("data-node-label") || node.textContent;
        var explanation = node.getAttribute("data-node-detail") || "";
        detail.textContent = explanation ? label + ": " + explanation : label;
      });
    });

    var form = lesson.querySelector(".lesson-quiz");
    if (!form) {
      return;
    }
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var lessonId = lesson.getAttribute("data-lesson-id");
      var questions = Array.prototype.slice.call(
        form.querySelectorAll(".quiz-question")
      );
      var flags = [];
      var missing = false;
      for (var i = 0; i < questions.length; i += 1) {
        var checked = questions[i].querySelector(
          'input[type="radio"]:checked'
        );
        if (!checked) {
          missing = true;
          break;
        }
        flags.push(checked.getAttribute("data-correct") === "true");
      }
      var result = form.querySelector(".quiz-result");
      if (missing) {
        if (result) {
          result.setAttribute("data-status", "retry");
          result.textContent = "جاوب على كل الأسئلة الأول بعدين اضغط تصحيح.";
        }
        return;
      }
      var scored = scoreQuiz(flags);
      state.scores[lessonId] = scored;
      each(form.querySelectorAll(".quiz-explanation"), function (note) {
        note.hidden = false;
      });
      if (result) {
        result.setAttribute(
          "data-status",
          scored.passed ? "passed" : "retry"
        );
        result.textContent =
          "نتيجتك: " +
          scored.correct +
          " من " +
          scored.total +
          " (" +
          scored.percent +
          "%) — " +
          (scored.passed
            ? "عدّيت! لو خلصت دروس المستوى بنتيجة كافية، المستوى اللي بعده هيفتح."
            : "محتاج " +
              passScore +
              "% على الأقل عشان تفتح المستوى اللي بعده، أو تقدر تتخطاه.");
      }
      lesson.classList.toggle("is-passed", scored.passed);
      applyLevelState();
      saveState();
    });
  });

  each(document.querySelectorAll("[data-skip-level]"), function (button) {
    button.addEventListener("click", function () {
      var level = button.closest(".level");
      if (!level) {
        return;
      }
      var levelId = level.getAttribute("data-level-id");
      state.unlocked[levelId] = true;
      if (state.skipped.indexOf(levelId) < 0) {
        state.skipped.push(levelId);
      }
      applyLevelState();
      saveState();
      var heading = level.querySelector("h2");
      if (heading) {
        heading.setAttribute("tabindex", "-1");
        heading.focus();
      }
    });
  });

  applySavedResults();
  applyLevelState();
  saveState();

  // Exposed for automated checks of the scoring rule.
  window.AI4ILearn = {
    passScore: passScore,
    storageKey: storageKey,
    scoreQuiz: scoreQuiz,
    state: function () {
      return state;
    },
  };
})();
