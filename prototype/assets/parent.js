/* 乐学萌宠 · 家长端交互原型 */
(function () {
  'use strict';

  var S = LX.state;
  var $ = function (id) { return document.getElementById(id); };
  var screens = {
    consent: 'screen-consent', pin: 'screen-pin', overview: 'screen-overview',
    plan: 'screen-plan', feedback: 'screen-feedback', settings: 'screen-settings'
  };
  var tabbed = { overview: 1, plan: 1, feedback: 1, settings: 1 };
  var current = 'pin';

  function go(name) {
    if (!screens[name]) return;
    current = name;
    var list = document.querySelectorAll('.screen');
    for (var i = 0; i < list.length; i++) list[i].classList.remove('active');
    $(screens[name]).classList.add('active');
    var phone = $('phoneScreen');
    phone.classList.toggle('no-tabs', !tabbed[name]);
    $('mpBack').classList.toggle('show', !tabbed[name]);
    var allTabs = document.querySelectorAll('.tab');
    for (var j = 0; j < allTabs.length; j++) allTabs[j].classList.remove('active');
    var t = document.querySelector('.tab[data-tab="' + name + '"]');
    if (t) t.classList.add('active');
    if (name === 'overview') renderOverview();
    if (name === 'plan') renderPlan();
    if (name === 'feedback') renderFeedback();
    if (name === 'settings') renderSettings();
    var body = $(screens[name]).querySelector('.s-body');
    if (body) body.scrollTop = 0;
  }

  $('mpBack').addEventListener('click', function () { location.href = 'student.html'; });

  var tabs = document.querySelectorAll('.tab');
  for (var i = 0; i < tabs.length; i++) {
    tabs[i].addEventListener('click', function () {
      if (!unlocked) { go('pin'); return; }
      go(this.getAttribute('data-tab'));
    });
  }

  var unlocked = false;
  try { unlocked = sessionStorage.getItem('lx_parent_unlocked') === '1'; } catch (e) { }

  /* ================= 同意 ================= */
  $('consentCheck').addEventListener('change', function () {
    $('consentAgree').disabled = !this.checked;
  });
  $('consentAgree').addEventListener('click', function () {
    S.consent = { agreed: true, at: LX.nowLabel(), version: 'v1.0' };
    LX.save();
    LX.toast('已记录监护人同意', 'success');
    go('pin');
  });

  /* ================= PIN ================= */
  var pin = '';
  function renderPinDots() {
    var dots = $('pinDots').querySelectorAll('i');
    for (var i = 0; i < dots.length; i++) dots[i].classList.toggle('on', i < pin.length);
  }
  function checkPin() {
    if (pin.length < 4) return;
    if (pin === '1234') {
      unlocked = true;
      try { sessionStorage.setItem('lx_parent_unlocked', '1'); } catch (e) { }
      pin = '';
      renderPinDots();
      go('overview');
    } else {
      var dots = $('pinDots');
      dots.classList.add('wrong');
      LX.toast('PIN 不正确，请再试一次', 'error');
      setTimeout(function () {
        dots.classList.remove('wrong');
        pin = '';
        renderPinDots();
      }, 520);
    }
  }
  $('keypad').addEventListener('click', function (e) {
    var key = e.target.closest('.key');
    if (!key) return;
    var v = key.getAttribute('data-key');
    if (v === 'clear') pin = '';
    else if (v === 'del') pin = pin.slice(0, -1);
    else if (pin.length < 4) pin += v;
    renderPinDots();
    if (pin.length === 4) setTimeout(checkPin, 160);
  });
  $('toStudentFromPin').addEventListener('click', function () { location.href = 'student.html'; });

  /* ================= 概览 ================= */
  function renderOverview() {
    var st = LX.statsOf(S);
    var H = S.history;
    $('ovChild').textContent = S.child.name + ' · 二年级 · 数学';
    $('ovDate').textContent = '今天';
    $('ovTaskSub').textContent = '练习 ' + S.config.practice + ' 题 · 复习 ' + S.config.review + ' 题';
    $('ovRingNum').textContent = st.done + '/' + st.total;
    $('ovRing').style.setProperty('--p', st.total ? Math.round(st.done / st.total * 100) : 0);
    $('ovRing').style.setProperty('--size', '64px');
    $('ovBar').style.width = (st.total ? Math.round(st.done / st.total * 100) : 0) + '%';

    var firstTotal = H.practiceTotal + st.firstTotal;
    var firstCorrect = H.firstCorrect + st.firstCorrect;
    var finalTotal = H.practiceTotal + st.finalTotal;
    var finalCorrect = H.finalCorrect + st.finalCorrect;
    $('ovFirst').innerHTML = (firstTotal ? Math.round(firstCorrect / firstTotal * 100) : 0) + '<small>%</small>';
    $('ovFinal').innerHTML = (finalTotal ? Math.round(finalCorrect / finalTotal * 100) : 0) + '<small>%</small>';
    $('ovDone').innerHTML = st.done + '<small>/' + st.total + ' 题</small>';
    $('ovDoneTrend').textContent = st.done === 0 ? '还没开始' : (st.allDone ? '全部完成' : '进行中');
    $('ovTutor').innerHTML = S.tutoring.count + '<small>次</small>';

    var kpBox = $('ovKp');
    kpBox.innerHTML = '';
    Object.keys(S.history.byKp).forEach(function (kp) {
      var v = S.history.byKp[kp];
      var row = document.createElement('div');
      row.className = 'kp-row';
      row.innerHTML = '<div class="kp-top"><span>' + LX.KP[kp] + '</span><b>' + Math.round(v * 100) + '%</b></div>' +
        '<div class="bar"><i style="width:' + Math.round(v * 100) + '%"></i></div>';
      kpBox.appendChild(row);
    });

    var wrongBox = $('ovWrong');
    wrongBox.innerHTML = '';
    if (!S.wrong.length) {
      wrongBox.innerHTML = '<div class="empty-state" style="padding:20px 0">还没有错题记录。</div>';
    } else {
      S.wrong.slice(0, 3).forEach(function (w) {
        var q = LX.QUESTIONS[w.qid];
        if (!q) return;
        var row = document.createElement('div');
        row.className = 'summary-row';
        row.innerHTML = '<div class="sr-time">' + w.at + '</div><div class="grow"><div class="sr-title">' + q.stem + '</div>' +
          '<div class="sr-sub">' + LX.KP[q.kp] + ' · 标准答案 ' + q.answer + '</div></div>' +
          '<span class="chip ' + (w.status === 'mastered' ? 'chip-mint' : 'chip-red') + '">' + (w.status === 'mastered' ? '已掌握' : '未掌握') + '</span>';
        wrongBox.appendChild(row);
      });
    }

    var sessionBox = $('ovSessions');
    sessionBox.innerHTML = '';
    if (!S.tutoring.sessions.length) {
      sessionBox.innerHTML = '<div class="empty-state" style="padding:20px 0">还没有辅导记录。</div>';
    } else {
      S.tutoring.sessions.slice(0, 3).forEach(function (s) {
        var row = document.createElement('div');
        row.className = 'summary-row';
        row.innerHTML = '<div class="sr-time">' + s.at + '</div><div class="grow"><div class="sr-title">' + s.question + '</div>' +
          '<div class="sr-sub">' + s.ask + ' · 要点：' + s.key + '</div></div></div>';
        sessionBox.appendChild(row);
      });
    }
  }

  $('goFeedbackFromOv').addEventListener('click', function () { go('feedback'); });

  /* ================= 计划 ================= */
  function renderPlan() {
    $('stPractice').textContent = S.config.practice;
    $('stReview').textContent = S.config.review;
    var checks = $('planKps').querySelectorAll('input');
    for (var i = 0; i < checks.length; i++) {
      checks[i].checked = S.config.points.indexOf(checks[i].value) >= 0;
    }
    var st = LX.statsOf(S);
    var started = st.done > 0;
    $('rebuildToday').disabled = started;
    $('rebuildHint').textContent = started
      ? '今日任务已开始（' + st.done + '/' + st.total + '），重配请在明天生效的任务里调整。'
      : '今日任务还没开始，可以重配。';
  }

  var steppers = document.querySelectorAll('.stepper');
  for (var k = 0; k < steppers.length; k++) {
    steppers[k].addEventListener('click', function (e) {
      var btn = e.target.closest('[data-step]');
      if (!btn) return;
      var target = this.getAttribute('data-target');
      var delta = parseInt(btn.getAttribute('data-step'), 10);
      var el = target === 'practice' ? $('stPractice') : $('stReview');
      var val = parseInt(el.textContent, 10) + delta;
      var min = target === 'practice' ? 2 : 0;
      var max = target === 'practice' ? 6 : 2;
      if (val < min || val > max) return;
      el.textContent = val;
    });
  }

  $('savePlan').addEventListener('click', function () {
    var checks = $('planKps').querySelectorAll('input');
    var points = [];
    for (var i = 0; i < checks.length; i++) if (checks[i].checked) points.push(checks[i].value);
    if (!points.length) { LX.toast('至少保留一个知识点'); return; }
    S.config.practice = parseInt($('stPractice').textContent, 10);
    S.config.review = parseInt($('stReview').textContent, 10);
    S.config.points = points;
    LX.save();
    LX.toast('已保存（演示环境立即生效，正式版次日生效）', 'success');
    renderPlan();
  });

  $('rebuildToday').addEventListener('click', function () {
    LX.modal(
      '<h3>重配今日任务？</h3>' +
      '<p class="modal-text">会清空今天的作答进度和未领取的奖励，错题本与已获得的积分不受影响。</p>' +
      '<div class="modal-actions"><button class="btn btn-ghost" data-close>算了</button><button class="btn btn-red" id="rebuildOk">确定重配</button></div>'
    );
    document.getElementById('rebuildOk').addEventListener('click', function () {
      LX.TASK.practice.concat(LX.TASK.review).forEach(function (qid) { delete S.answers[qid]; });
      S.task = {};
      S.rewards.basicClaimed = false;
      S.rewards.extraClaimed = false;
      LX.save();
      var m = document.querySelector('.modal');
      if (m) m.remove();
      LX.toast('今日任务已重配', 'success');
      renderPlan();
    });
  });

  /* ================= 反馈 ================= */
  function renderFeedback() {
    var list = $('fbList');
    list.innerHTML = '';
    $('fbCount').textContent = S.feedback.length ? S.feedback.length + ' 条' : '';
    if (!S.feedback.length) {
      list.innerHTML = '<div class="empty-state" style="padding:20px 0">还没有提交过反馈。</div>';
      return;
    }
    S.feedback.forEach(function (fb) {
      var item = document.createElement('div');
      item.className = 'fb-item';
      item.innerHTML =
        '<div class="fb-head"><span class="chip">' + LX.escapeHtml(fb.target) + '</span>' +
        '<span class="chip ' + (fb.status === '已处理' ? 'chip-mint' : 'chip-sticky') + '">' + fb.status + '</span>' +
        '<span class="small muted" style="margin-left:auto">' + fb.at + '</span></div>' +
        '<div class="fb-core">' + LX.escapeHtml(fb.content) + '</div>' +
        (fb.reply ? '<div class="fb-reply">管理员回复：' + LX.escapeHtml(fb.reply) + '</div>' : '');
      list.appendChild(item);
    });
  }

  $('fbSubmit').addEventListener('click', function () {
    var content = $('fbText').value.trim();
    var target = $('fbTarget').value;
    if (!content) { LX.toast('先写一下具体问题'); return; }
    S.feedback.unshift({
      id: 'fb' + Date.now(),
      at: LX.nowLabel(),
      target: target,
      content: content,
      status: '待处理',
      reply: ''
    });
    LX.save();
    $('fbText').value = '';
    LX.toast('已提交，管理员处理后会回显', 'success');
    renderFeedback();
  });

  /* ================= 设置 ================= */
  function renderSettings() {
    $('setName').value = S.child.name;
    $('consentState').textContent = S.consent.agreed ? '已同意 · ' + S.consent.version + ' · ' + S.consent.at : '未同意';
  }

  $('saveName').addEventListener('click', function () {
    var name = $('setName').value.trim();
    if (!name) { LX.toast('昵称不能为空'); return; }
    S.child.name = name;
    LX.save();
    LX.toast('昵称已保存', 'success');
    renderSettings();
  });

  $('viewConsent').addEventListener('click', function () {
    LX.modal(
      '<h3>监护人同意</h3>' +
      '<p class="modal-text">' + (S.consent.agreed
        ? '已同意版本 ' + S.consent.version + '<br>同意时间：' + S.consent.at
        : '尚未同意。') + '</p>' +
      '<p class="modal-text" style="margin-top:8px">正式版本在首次进入时展示完整同意书，并保存版本与时间，用于合规留痕。</p>' +
      '<div class="modal-actions"><button class="btn" data-close>知道了</button></div>'
    );
  });
  $('viewPrivacy').addEventListener('click', function () {
    LX.modal(
      '<h3>隐私说明</h3>' +
      '<p class="modal-text">题目图片、语音与辅导记录仅用于学习演示；可以在演示结束后统一删除；不会用于广告，也不对外宣称提高成绩。</p>' +
      '<div class="modal-actions"><button class="btn" data-close>知道了</button></div>'
    );
  });

  $('toStudent').addEventListener('click', function () { location.href = 'student.html'; });
  $('resetDemo').addEventListener('click', function () {
    LX.modal(
      '<h3>重置演示数据？</h3>' +
      '<p class="modal-text">积分、错题、宠物、任务进度、反馈都会清空，恢复到初始演示状态。</p>' +
      '<div class="modal-actions"><button class="btn btn-ghost" data-close>取消</button><button class="btn btn-red" id="resetOk">确定重置</button></div>'
    );
    document.getElementById('resetOk').addEventListener('click', function () { LX.reset(); });
  });

  /* 从后台处理反馈后回到本页时，自动同步最新数据（输入中不打断） */
  var snapshot = '';
  try { snapshot = localStorage.getItem(LX.KEY) || ''; } catch (e) { }
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) return;
    var tag = document.activeElement && document.activeElement.tagName;
    if (tag === 'TEXTAREA' || tag === 'INPUT') return;
    try {
      var raw = localStorage.getItem(LX.KEY) || '';
      if (raw && raw !== snapshot) location.reload();
    } catch (e) { }
  });

  /* ================= 初始化 ================= */
  if (!S.consent.agreed) {
    go('consent');
  } else if (unlocked) {
    go('overview');
  } else {
    go('pin');
  }
  renderPinDots();
})();
