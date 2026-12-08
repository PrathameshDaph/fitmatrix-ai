(function () {
  const cards = document.querySelectorAll('.runner-card');
  if (!cards.length) return;

  function fmtSeconds(sec) {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return String(m).padStart(2, '0') + ':' + String(s).padStart(2, '0');
  }

  cards.forEach((card) => {
    const planId = card.dataset.planId;
    let status = card.dataset.status || 'planned';
    let elapsed = parseInt(card.dataset.elapsed || '0', 10) || 0;
    const timerEl = card.querySelector('[data-role="timer"]');
    const pctEl = card.querySelector('[data-role="pct"]');
    const barEl = card.querySelector('[data-role="progress-bar"]');
    const badgeEl = card.querySelector('[data-role="status-badge"]');
    const rpeInput = card.querySelector('[data-role="rpe-input"]');

    const startBtn = card.querySelector('[data-plan-action="start"]');
    const pauseBtn = card.querySelector('[data-plan-action="pause"]');
    const resumeBtn = card.querySelector('[data-plan-action="resume"]');
    const finishBtn = card.querySelector('[data-plan-action="finish"]');
    const resetBtn = card.querySelector('[data-plan-action="reset"]');

    if (timerEl) timerEl.textContent = fmtSeconds(elapsed);

    setInterval(() => {
      if (status === 'in_progress') {
        elapsed += 1;
        if (timerEl) timerEl.textContent = fmtSeconds(elapsed);
      }
    }, 1000);

    function syncControls(state) {
      status = state.status;
      const done = new Set(state.completed_ids || []);
      const skipped = new Set(state.skipped_ids || []);

      if (startBtn) {
        startBtn.disabled = status === 'in_progress';
        startBtn.textContent = status === 'in_progress' ? '▶ Running' : (status === 'completed' ? '▶ Restart' : '▶ Start workout');
      }
      if (pauseBtn) pauseBtn.disabled = status !== 'in_progress';
      if (resumeBtn) resumeBtn.disabled = status !== 'paused';
      if (finishBtn) finishBtn.disabled = status === 'completed';
      if (resetBtn) resetBtn.disabled = status === 'planned' && (state.progress_pct || 0) === 0;

      card.querySelectorAll('.runner-step').forEach((stepEl, idx) => {
        const eid = parseInt(stepEl.dataset.exId, 10);
        const compBtn = stepEl.querySelector('[data-ex-action="complete_exercise"]');
        const skipBtn = stepEl.querySelector('[data-ex-action="skip_exercise"]');

        stepEl.classList.remove('is-done', 'is-skipped', 'is-active');
        if (done.has(eid)) {
          stepEl.classList.add('is-done');
          if (compBtn) { compBtn.disabled = true; compBtn.textContent = '✓ Completed'; }
          if (skipBtn) { skipBtn.disabled = true; skipBtn.textContent = '↷ Skip'; }
        } else if (skipped.has(eid)) {
          stepEl.classList.add('is-skipped');
          if (compBtn) { compBtn.disabled = false; compBtn.textContent = '✓ Complete'; }
          if (skipBtn) { skipBtn.disabled = true; skipBtn.textContent = '↷ Skipped'; }
        } else {
          if (idx === state.current_index && status === 'in_progress') stepEl.classList.add('is-active');
          if (compBtn) { compBtn.disabled = false; compBtn.textContent = '✓ Complete'; }
          if (skipBtn) { skipBtn.disabled = false; skipBtn.textContent = '↷ Skip'; }
        }
      });
    }

    function applyState(state) {
      elapsed = state.elapsed_seconds != null ? state.elapsed_seconds : elapsed;
      if (timerEl) timerEl.textContent = fmtSeconds(elapsed);
      if (pctEl) pctEl.textContent = state.progress_pct + '%';
      if (barEl) barEl.style.width = state.progress_pct + '%';
      if (badgeEl) {
        badgeEl.textContent = state.status.replace('_', ' ');
        badgeEl.className = 'status-pill ' + state.status;
      }
      syncControls(state);
    }

    // Initialize button states from initial server-rendered DOM
    const initDone = [];
    const initSkip = [];
    card.querySelectorAll('.runner-step').forEach((stepEl) => {
      const eid = parseInt(stepEl.dataset.exId, 10);
      if (stepEl.classList.contains('is-done')) initDone.push(eid);
      if (stepEl.classList.contains('is-skipped')) initSkip.push(eid);
    });
    syncControls({
      status,
      progress_pct: parseInt((pctEl && pctEl.textContent) || '0', 10) || 0,
      current_index: 0,
      completed_ids: initDone,
      skipped_ids: initSkip,
    });

    async function sendAction(action, extra = {}, triggerBtn = null) {
      if (triggerBtn) triggerBtn.disabled = true;
      try {
        const state = await window.FitMatrix.postJson(`/workouts/plan/${planId}/action`, {
          action,
          elapsed_seconds: elapsed,
          rpe: rpeInput ? parseInt(rpeInput.value || '5', 10) : 5,
          ...extra,
        });
        applyState(state);
        window.FitMatrix.toast(`Workout ${action.replace('_', ' ')} (${state.progress_pct}% complete).`);
      } catch (err) {
        window.FitMatrix.toast(err.message, 'error');
        if (triggerBtn) triggerBtn.disabled = false;
      }
    }

    card.querySelectorAll('[data-plan-action]').forEach((btn) => {
      btn.addEventListener('click', () => sendAction(btn.dataset.planAction, {}, btn));
    });
    card.querySelectorAll('[data-ex-action]').forEach((btn) => {
      btn.addEventListener('click', () => sendAction(btn.dataset.exAction, { exercise_id: parseInt(btn.dataset.exId, 10) }, btn));
    });

    // Guided rest timer (60s beginner / 90s experienced)
    const restClock = card.querySelector('[data-role="rest-clock"]');
    const restStartBtn = card.querySelector('[data-rest-seconds]');
    const restSkipBtn = card.querySelector('[data-rest-skip]');
    let restRemaining = 0;
    let restInterval = null;
    if (restClock && restStartBtn) {
      const renderRest = () => { restClock.textContent = fmtSeconds(restRemaining); };
      restStartBtn.addEventListener('click', () => {
        restRemaining = parseInt(restStartBtn.dataset.restSeconds || '60', 10) || 60;
        renderRest();
        if (restInterval) clearInterval(restInterval);
        restInterval = setInterval(() => {
          restRemaining = Math.max(0, restRemaining - 1);
          renderRest();
          if (restRemaining === 0) {
            clearInterval(restInterval);
            restInterval = null;
            window.FitMatrix.toast('Rest complete — ready for your next set!');
          }
        }, 1000);
      });
      if (restSkipBtn) {
        restSkipBtn.addEventListener('click', () => {
          restRemaining = 0;
          if (restInterval) clearInterval(restInterval);
          restInterval = null;
          renderRest();
        });
      }
    }
  });
})();
