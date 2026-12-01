/* 乐学萌宠 · 学生端交互原型 */
(function () {
  'use strict';

  var S = LX.state;
  var Q = LX.QUESTIONS;
  var T = LX.TASK;

  var $ = function (id) { return document.getElementById(id); };
  var screens = {
    home: 'screen-home', practice: 'screen-practice', result: 'screen-result',
    photo: 'screen-photo', confirm: 'screen-confirm', voice: 'screen-voice',
    tutor: 'screen-tutor', wrongbook: 'screen-wrongbook', pet: 'screen-pet', me: 'screen-me'
  };
  var titles = {
    home: '乐学萌宠', practice: '今日练习', result: '完成结算', photo: '拍照提问',
    confirm: '确认题目', voice: '补充疑问', tutor: '团团辅导', wrongbook: '错题本',
    pet: '我的萌宠', me: '我的'
  };
  var tabbed = { home: 1, wrongbook: 1, pet: 1, me: 1 };
  var current = 'home';
  var stack = [];
  var phoneScreen = $('phoneScreen');

  function go(name, opts) {
    opts = opts || {};
    if (!screens[name]) return;
    var prev = current;
    if (prev !== name && !opts.isBack && prev !== 'home' || (prev === 'home' && !tabbed[name] && prev !== name && !opts.isBack)) {
      stack.push(prev);
    }
    current = name;
    var list = document.querySelectorAll('.screen');
    for (var i = 0; i < list.length; i++) list[i].classList.remove('active');
    $(screens[name]).classList.add('active');
    $('mpTitle').textContent = titles[name];
    $('mpBack').classList.toggle('show', !tabbed[name]);
    phoneScreen.classList.toggle('no-tabs', !tabbed[name]);
    var activeTab = document.querySelector('.tab.active');
    if (activeTab) activeTab.classList.remove('active');
    var tabEl = document.querySelector('.tab[data-tab="' + name + '"]');
    if (tabEl) tabEl.classList.add('active');
    if (name === 'home') renderHome();
    if (name === 'wrongbook') renderWrongbook();
    if (name === 'pet') renderPet();
    if (name === 'me') renderMe();
    window.scrollTo(0, 0);
    var body = $(screens[name]).querySelector('.s-body');
    if (body) body.scrollTop = 0;
  }

  $('mpBack').addEventListener('click', function () {
    var back = stack.pop();
    if (!back || back === current) back = 'home';
    if (current === 'practice' || current === 'result') back = 'home';
    go(back, { isBack: true });
  });

  var tabs = document.querySelectorAll('.tab');
  for (var i = 0; i < tabs.length; i++) {
    tabs[i].addEventListener('click', function () { go(this.getAttribute('data-tab')); });
  }

  /* ================= 首页 ================= */
  function renderHome() {
    var st = LX.statsOf(S);
    $('dateLine').textContent = LX.todayLabel();
    $('pointsPill').textContent = S.points;
    $('ringNum').textContent = st.done + '/' + st.total;
    $('taskRing').style.setProperty('--p', st.total ? Math.round(st.done / st.total * 100) : 0);
    if (st.allDone) {
      $('ringTitle').textContent = '今天全部完成啦';
      $('ringSub').textContent = S.rewards.basicClaimed && S.rewards.extraClaimed
        ? '奖励已领取，去陪陪团团吧'
        : '奖励在等你领取，别忘记';
      $('petBubbleMain').textContent = '今天好棒！我们明天也一起吧。';
      $('homeFoot').textContent = '奖励按“完成全部任务项”发放；重复领取不会重复发放。';
    } else if (st.done === 0) {
      $('ringTitle').textContent = '先把练习做完吧';
      $('ringSub').textContent = '预计 15 分钟（仅参考，不计入学习统计）';
      $('petBubbleMain').textContent = '今天想先做哪一件呀？';
      $('homeFoot').textContent = '完成全部任务才能领取基础奖励，答错也没关系。';
    } else {
      $('ringTitle').textContent = '已经完成 ' + st.done + ' 题';
      $('ringSub').textContent = '还剩 ' + (st.total - st.done) + ' 题，按自己的节奏来';
      $('petBubbleMain').textContent = '做完一起喂糖，好不好？';
      $('homeFoot').textContent = '完成全部任务才能领取基础奖励，答错也没关系。';
    }

    $('practiceSub').textContent = '口算 · 选择 · 判断 · 竖式 · 今日 ' + S.config.practice + ' 题';
    $('reviewSub').textContent = S.config.review > 0 ? '今日 ' + S.config.review + ' 题 · 答对一次就掌握' : '今天没有复习任务';

    var gp = $('goPractice');
    if (st.allDone) {
      gp.textContent = (S.rewards.basicClaimed && S.rewards.extraClaimed) ? '已领取' : '领奖励';
      gp.disabled = false;
      gp.className = 'btn btn-sm btn-red tl-action';
    } else if (st.doneP >= st.pIds.length && st.pIds.length) {
      gp.textContent = '已完成';
      gp.disabled = true;
      gp.className = 'btn btn-sm btn-ghost tl-action';
    } else {
      gp.textContent = st.doneP > 0 ? '继续' : '开始';
      gp.disabled = false;
      gp.className = 'btn btn-sm tl-action';
    }
    var gr = $('goReview');
    if (!S.config.review) {
      gr.textContent = '休息';
      gr.disabled = true;
    } else if (st.doneR >= st.rIds.length) {
      gr.textContent = '已完成';
      gr.disabled = true;
    } else {
      gr.textContent = st.doneR > 0 ? '继续' : '去复习';
      gr.disabled = false;
    }

    var strip = $('kpStrip');
    strip.innerHTML = '';
    Object.keys(LX.KP_INFO).forEach(function (kp) {
      var info = LX.KP_INFO[kp];
      var btn = document.createElement('button');
      btn.className = 'kp-card';
      btn.innerHTML =
        '<div class="kp-count">' + info.count + ' 道题</div>' +
        '<div class="kp-name">' + LX.KP[kp] + '</div>' +
        '<div class="kp-open">看小卡片 <svg class="ic ic-sm"><use href="#i-chev"/></svg></div>';
      btn.addEventListener('click', function () { openKpSheet(kp); });
      strip.appendChild(btn);
    });
  }

  function openKpSheet(kp) {
    var info = LX.KP_INFO[kp];
    LX.modal(
      '<div class="kicker">知识小卡片</div>' +
      '<h3>' + LX.KP[kp] + '</h3>' +
      '<p class="modal-text">' + info.text + '</p>' +
      '<p class="small muted" style="margin-top:10px">看完可以直接去练几道题，材料浏览不计入有效学习。</p>' +
      '<div class="modal-actions">' +
      '<button class="btn btn-ghost" data-close>先看看</button>' +
      '<button class="btn" id="kpPractice">去练一练</button>' +
      '</div>', { sheet: true });
    document.getElementById('kpPractice').addEventListener('click', function () {
      document.querySelector('.modal') && document.querySelector('.modal').remove();
      startPractice('practice');
    });
  }

  $('goPractice').addEventListener('click', function () {
    var st = LX.statsOf(S);
    if (st.allDone) { showResult(); return; }
    startPractice('practice');
  });
  $('goReview').addEventListener('click', function () {
    if (!S.config.review) { LX.toast('今天没有复习任务'); return; }
    startPractice('review');
  });
  $('goPhoto').addEventListener('click', function () { resetPhoto(); go('photo'); });
  $('goPet').addEventListener('click', function () { go('pet'); });

  /* ================= 练习 ================= */
  var session = null;
  var selected = null;

  function startPractice(mode, startQid) {
    var st = LX.statsOf(S);
    var ids = mode === 'review' ? st.rIds.slice() : st.pIds.slice();
    if (!ids.length) { LX.toast('今天没有这项任务'); return; }
    if (startQid && ids.indexOf(startQid) >= 0) {
      ids = [startQid].concat(ids.filter(function (x) { return x !== startQid; }));
    }
    session = { mode: mode, queue: ids, index: 0 };
    go('practice');
    renderQuestion();
  }

  function renderQuestion() {
    var q = Q[session.queue[session.index]];
    selected = null;
    $('practiceModeChip').textContent = session.mode === 'review' ? '错题复习' : '基础练习';
    $('practiceModeChip').className = 'chip ' + (session.mode === 'review' ? 'chip-sticky' : 'chip-red');
    $('practiceCount').textContent = '第 ' + (session.index + 1) + ' / ' + session.queue.length + ' 题';
    var dots = '';
    for (var i = 0; i < session.queue.length; i++) {
      var qid = session.queue[i];
      var doneQ = !!S.answers[qid];
      dots += '<i class="' + (doneQ ? 'done' : (i === session.index ? 'now' : '')) + '"></i>';
    }
    $('practiceDots').innerHTML = dots;

    var html = '<div class="q-tag"><span class="chip">' + q.label + '</span><span class="chip chip-outline">' + LX.KP[q.kp] + '</span></div>';
    html += '<div class="q-stem">' + q.stem + '</div>';
    if (q.type === 'calc') {
      html += '<div class="answer-line"><input class="answer-input" id="answerInput" inputmode="numeric" autocomplete="off" placeholder="填答案"><button class="btn btn-ghost btn-sm" id="clearInput">清空</button></div>';
    } else if (q.type === 'choice') {
      html += '<div class="opt-list" id="optList">';
      q.options.forEach(function (op, idx) {
        html += '<button class="opt" data-opt="' + op + '"><span class="opt-key">' + 'ABC'[idx] + '</span>' + op + '</button>';
      });
      html += '</div>';
    } else if (q.type === 'judge') {
      html += '<div class="judge-row"><button class="judge-btn" data-judge="对">对</button><button class="judge-btn" data-judge="错">错</button></div>';
    } else if (q.type === 'vertical') {
      html += '<div class="vwrap"><div class="vbox"><div style="text-align:right">45</div><div style="text-align:right">+ 27</div><div class="vline"></div><div class="vans"><input id="answerInput" inputmode="numeric" autocomplete="off" placeholder="?"></div></div></div>';
    }
    $('questionCard').innerHTML = html;
    $('feedbackStage').innerHTML = '';
    $('practiceActions').innerHTML = '<button class="btn btn-red btn-block" id="submitBtn">提交答案</button>';

    var input = $('answerInput');
    if (input) {
      input.addEventListener('keydown', function (e) { if (e.key === 'Enter') submitAnswer(); });
      setTimeout(function () { try { input.focus(); } catch (e) { } }, 60);
    }
    var clear = $('clearInput');
    if (clear) clear.addEventListener('click', function () { input.value = ''; input.focus(); });
    var opts = document.querySelectorAll('#optList .opt');
    for (var j = 0; j < opts.length; j++) {
      opts[j].addEventListener('click', function () {
        selected = this.getAttribute('data-opt');
        var all = document.querySelectorAll('#optList .opt');
        for (var k = 0; k < all.length; k++) all[k].classList.remove('sel');
        this.classList.add('sel');
      });
    }
    var judges = document.querySelectorAll('.judge-btn');
    for (var m = 0; m < judges.length; m++) {
      judges[m].addEventListener('click', function () {
        selected = this.getAttribute('data-judge');
        var all = document.querySelectorAll('.judge-btn');
        for (var k = 0; k < all.length; k++) all[k].classList.remove('sel');
        this.classList.add('sel');
      });
    }
    $('submitBtn').addEventListener('click', submitAnswer);
  }

  function readAnswer() {
    var q = Q[session.queue[session.index]];
    if (q.type === 'choice' || q.type === 'judge') return selected || '';
    var input = $('answerInput');
    return input ? input.value.trim() : '';
  }

  function submitAnswer() {
    var q = Q[session.queue[session.index]];
    var val = readAnswer();
    if (!val) { LX.toast('先写下你的答案吧'); return; }
    var correct = val === q.answer;
    var rec = S.answers[q.id] || { attempts: [] };
    rec.firstAnswer = rec.firstAnswer || val;
    if (typeof rec.firstCorrect !== 'boolean') rec.firstCorrect = correct;
    rec.finalCorrect = correct;
    rec.kp = q.kp;
    rec.attempts.push({ v: val, ok: correct, at: LX.nowLabel() });
    S.answers[q.id] = rec;

    if (!correct) {
      var exists = S.wrong.some(function (w) { return w.qid === q.id; });
      if (!exists) S.wrong.unshift({ id: q.id, qid: q.id, status: 'learning', at: '今天' });
    }
    if (correct && session.mode === 'review') {
      S.wrong.forEach(function (w) { if (w.qid === q.id) w.status = 'mastered'; });
    }
    LX.save();

    var dot = document.querySelectorAll('#practiceDots i')[session.index];
    if (dot) { dot.classList.remove('now'); dot.classList.add('done'); }

    // 展示判分结果
    var stage = $('feedbackStage');
    var isLast = session.index >= session.queue.length - 1;
    stage.innerHTML =
      '<div class="feedback ' + (correct ? 'ok' : 'bad') + '">' +
      '<div class="fb-top"><span class="stamp ' + (correct ? 'stamp-green' : '') + '">' + (correct ? '答对了' : '再想想') + '</span>' +
      '<span class="fb-title">' + (correct ? '很好，继续保持' : '这题先记进错题本') + '</span></div>' +
      '<div class="fb-text">正确答案：<b>' + q.answer + '</b>　<br>' + q.hint + '</div>' +
      (correct && session.mode === 'review' ? '<div class="fb-text" style="color:var(--mint-deep);font-weight:600">这道错题已标记为「已掌握」，不再重复推荐。</div>' : '') +
      '</div>';
    $('practiceActions').innerHTML = '<button class="btn ' + (isLast ? 'btn-mint' : 'btn') + ' btn-block" id="nextBtn">' + (isLast ? '查看本次结果' : '下一题') + '</button>';
    $('nextBtn').addEventListener('click', function () {
      if (isLast) { showResult(); return; }
      session.index++;
      renderQuestion();
    });

    // 锁定作答区
    var input = $('answerInput');
    if (input) input.disabled = true;
    var opts = document.querySelectorAll('#optList .opt');
    for (var i = 0; i < opts.length; i++) {
      opts[i].disabled = true;
      if (opts[i].getAttribute('data-opt') === q.answer) opts[i].classList.add('ok');
      else if (opts[i].classList.contains('sel')) opts[i].classList.add('bad');
    }
    var judges = document.querySelectorAll('.judge-btn');
    for (var j = 0; j < judges.length; j++) {
      judges[j].disabled = true;
      if (judges[j].getAttribute('data-judge') === q.answer) judges[j].classList.add('ok');
      else if (judges[j].classList.contains('sel')) judges[j].classList.add('bad');
    }
    if (correct && session.mode === 'review') LX.toast('已掌握，不再推荐');
    if (!correct) LX.toast('已加入错题本');
  }

  /* ================= 结算 ================= */
  function showResult() {
    var st = LX.statsOf(S);
    var extra = LX.extraTier(S, st);
    var extraNote = st.firstTotal === 0 ? '还没有首答记录' :
      (st.firstRate >= 0.9 ? '首答正确率 ≥ 90%' : (st.firstRate >= 0.7 ? '首答正确率 70%–89%' : '首答正确率 < 70%，下次再努力'));
    if (st.allDone) S.rewards.taskCompletedOnce = true;
    LX.save();

    var html = '<div class="result-hero">' +
      '<span class="stamp stamp-lg ' + (st.allDone ? 'stamp-green' : '') + '">' + (st.allDone ? '任务完成' : '继续加油') + '</span>' +
      '<h1 class="h1">' + (st.allDone ? '今天的任务全部完成' : '本次完成 ' + st.done + ' / ' + st.total + ' 题') + '</h1>' +
      '<p>' + (st.allDone ? '先领奖励，再去喂团团一颗糖。' : '还有任务没完成，奖励先存着。') + '</p>' +
      '</div>';

    html += '<div class="reward-list">';
    html += '<div class="reward-row"><span class="rw-ic"><svg class="ic"><use href="#i-star"/></svg></span><div class="grow"><div class="rw-title">基础奖励</div><div class="rw-sub">完成全部任务项发放</div></div><span class="rw-val">+' + S.admin.config.baseReward + '</span>' +
      (S.rewards.basicClaimed ? '<span class="chip chip-mint">已领取</span>' : '<button class="btn btn-sm btn-red" id="claimBasic"' + (st.allDone ? '' : ' disabled') + '>领取</button>') + '</div>';

    html += '<div class="reward-row"><span class="rw-ic" style="background:var(--mint-soft);color:var(--mint-deep)"><svg class="ic"><use href="#i-check"/></svg></span><div class="grow"><div class="rw-title">额外奖励</div><div class="rw-sub">' + extraNote + '</div></div><span class="rw-val" style="color:var(--mint-deep)">+' + extra + '</span>' +
      (S.rewards.extraClaimed ? '<span class="chip chip-mint">已领取</span>' : (extra > 0 ? '<button class="btn btn-sm btn-mint" id="claimExtra"' + (st.allDone ? '' : ' disabled') + '>领取</button>' : '<span class="chip chip-outline">本档无奖励</span>')) + '</div>';
    html += '</div>';

    html += '<p class="foot-note">首答正确率 ' + Math.round(st.firstRate * 100) + '%（仅计算已作答的练习题）；重复领取不会重复发放，每日积分上限 ' + S.admin.config.dailyPoints + '。</p>';

    html += '<div style="display:flex;gap:10px;margin-top:16px">' +
      '<button class="btn btn-ghost" id="backHomeBtn" style="flex:1">返回首页</button>' +
      '<button class="btn btn-red" id="feedPetBtn" style="flex:1">去喂团团</button>' +
      '</div>';
    $('resultBody').innerHTML = html;
    go('result');

    var cb = $('claimBasic');
    if (cb) cb.addEventListener('click', function () {
      if (!LX.statsOf(S).allDone) { LX.toast('先完成全部任务哦'); return; }
      if (S.rewards.basicClaimed) { LX.toast('已经领取过啦，不会重复发放'); return; }
      var got = LX.earn(S.admin.config.baseReward, '完成今日任务 · 基础奖励');
      if (got === 0) { LX.toast('今日积分已达上限，明天再来'); return; }
      S.rewards.basicClaimed = true;
      LX.save();
      LX.toast('基础奖励 +' + got + ' 积分', 'success');
      showResult();
    });
    var ce = $('claimExtra');
    if (ce) ce.addEventListener('click', function () {
      var st2 = LX.statsOf(S);
      var extra2 = LX.extraTier(S, st2);
      if (!st2.allDone) { LX.toast('先完成全部任务哦'); return; }
      if (S.rewards.extraClaimed) { LX.toast('已经领取过啦，不会重复发放'); return; }
      if (extra2 <= 0) { LX.toast('本档没有额外奖励'); return; }
      var got = LX.earn(extra2, '首答正确率额外奖励');
      if (got === 0) { LX.toast('今日积分已达上限，明天再来'); return; }
      S.rewards.extraClaimed = true;
      LX.save();
      LX.toast('额外奖励 +' + got + ' 积分', 'success');
      showResult();
    });
    $('backHomeBtn').addEventListener('click', function () { go('home'); });
    $('feedPetBtn').addEventListener('click', function () { go('pet'); });
  }

  /* ================= 拍照与确认 ================= */
  function resetPhoto() {
    $('scanOverlay').classList.add('hide');
    $('editStem').classList.add('hide');
    $('fieldStem').classList.remove('hide');
    $('editToggle').innerHTML = '<svg class="ic ic-sm"><use href="#i-edit"/></svg>修改文字';
    editingStem = false;
  }

  var editingStem = false;
  $('shutterBtn').addEventListener('click', function () {
    var ov = $('scanOverlay');
    ov.classList.remove('hide');
    setTimeout(function () {
      ov.classList.add('hide');
      go('confirm');
    }, 1500);
  });
  $('multiShot').addEventListener('click', function () {
    LX.modal(
      '<h3>照片里有多道题</h3>' +
      '<p class="modal-text">为了一道一道讲清楚，请只拍一道题。把其他题目移出画面，或重新拍摄。</p>' +
      '<div class="modal-actions"><button class="btn btn-ghost" data-close>先不拍</button><button class="btn btn-red" data-close>重新拍摄</button></div>'
    );
  });
  $('retakeBtn').addEventListener('click', function () { resetPhoto(); go('photo'); });
  $('editToggle').addEventListener('click', function () {
    editingStem = !editingStem;
    var ta = $('editStem');
    if (editingStem) {
      ta.value = $('fieldStem').textContent;
      ta.classList.remove('hide');
      $('fieldStem').classList.add('hide');
      this.innerHTML = '<svg class="ic ic-sm"><use href="#i-check"/></svg>保存修改';
    } else {
      var txt = ta.value.trim();
      if (txt) {
        $('fieldStem').textContent = txt;
        $('listenStemBtn').setAttribute('data-voice', txt);
      }
      ta.classList.add('hide');
      $('fieldStem').classList.remove('hide');
      this.innerHTML = '<svg class="ic ic-sm"><use href="#i-edit"/></svg>修改文字';
      LX.toast('已更新识别文本');
    }
  });
  $('confirmGo').addEventListener('click', function () {
    resetVoice();
    go('voice');
  });

  /* ================= 语音提问 ================= */
  var recTimer = null;
  var recSeconds = 0;
  var isRec = false;
  var editingTranscript = false;
  var askText = '这道题为什么要向十位借一呀？';

  function resetVoice() {
    isRec = false;
    recSeconds = 0;
    clearInterval(recTimer);
    $('micWrap').classList.remove('rec');
    $('recTimer').textContent = '按住开始 · 00:00';
    $('transcript').classList.add('hide');
    $('textAskWrap').classList.add('hide');
    $('transcriptEdit').classList.add('hide');
    $('transcriptText').classList.remove('hide');
    editingTranscript = false;
    $('editTranscriptBtn').textContent = '不对，改一改';
    $('voiceTitle').textContent = '按住话筒，说说你的问题';
    $('voiceSub').textContent = '最多 30 秒，比如“为什么要向十位借一呀？”';
  }

  function startRec() {
    if (isRec) return;
    isRec = true;
    recSeconds = 0;
    $('micWrap').classList.add('rec');
    $('voiceTitle').textContent = '正在听你说…';
    $('voiceSub').textContent = '说完松手，团团会把听到的读给你确认';
    updateTimer();
    recTimer = setInterval(function () {
      recSeconds++;
      updateTimer();
      if (recSeconds >= 30) stopRec();
    }, 1000);
  }
  function updateTimer() {
    $('recTimer').textContent = (isRec ? '录音中 · ' : '按住开始 · ') + '00:' + (recSeconds < 10 ? '0' : '') + recSeconds;
  }
  function stopRec() {
    if (!isRec) return;
    isRec = false;
    clearInterval(recTimer);
    $('micWrap').classList.remove('rec');
    $('voiceTitle').textContent = '听到了，确认一下';
    $('voiceSub').textContent = '核对转写内容，确认后再交给团团';
    $('recTimer').textContent = '录音结束 · 00:' + (recSeconds < 10 ? '0' : '') + recSeconds;
    setTimeout(function () {
      $('transcript').classList.remove('hide');
      $('transcriptText').textContent = askText;
      $('listenTranscript').setAttribute('data-voice', askText);
      LX.toast('转写完成，请确认文本');
    }, 500);
  }

  var micBtn = $('micBtn');
  micBtn.addEventListener('pointerdown', function (e) { e.preventDefault(); startRec(); });
  micBtn.addEventListener('pointerup', function () { stopRec(); });
  micBtn.addEventListener('pointerleave', function () { if (isRec) stopRec(); });
  micBtn.addEventListener('click', function () { if (!isRec && $('transcript').classList.contains('hide')) { startRec(); } });

  $('redoBtn').addEventListener('click', function () {
    askText = '这道题为什么要向十位借一呀？';
    resetVoice();
    LX.toast('可以重新录一遍');
  });

  $('editTranscriptBtn').addEventListener('click', function () {
    editingTranscript = !editingTranscript;
    var ta = $('transcriptEdit');
    if (editingTranscript) {
      ta.value = $('transcriptText').textContent;
      ta.classList.remove('hide');
      $('transcriptText').classList.add('hide');
      this.textContent = '保存修改';
    } else {
      askText = ta.value.trim() || askText;
      $('transcriptText').textContent = askText;
      $('listenTranscript').setAttribute('data-voice', askText);
      ta.classList.add('hide');
      $('transcriptText').classList.remove('hide');
      this.textContent = '不对，改一改';
      LX.toast('已更新转写文本');
    }
  });

  $('agreeBtn').addEventListener('click', function () {
    var st = LX.state.tutoring;
    if (st.count >= S.admin.config.dailyTutoring) {
      LX.modal(
        '<h3>今天的辅导次数用完啦</h3>' +
        '<p class="modal-text">每天最多辅导 ' + S.admin.config.dailyTutoring + ' 次，这样团团也能休息一下。明天再来问吧。</p>' +
        '<div class="modal-actions"><button class="btn" data-close>知道了</button></div>'
      );
      return;
    }
    S.tutoring.count++;
    S.tutoring.total++;
    S.tutoring.sessions.unshift({ id: 't' + Date.now(), at: LX.nowLabel(), question: '28 − 9', ask: '语音提问', key: '先读题、找数量关系' });
    LX.save();
    go('tutor');
    startTutor($('transcriptText').textContent);
  });

  $('switchTextAsk').addEventListener('click', function () {
    var w = $('textAskWrap');
    w.classList.toggle('hide');
    if (!w.classList.contains('hide')) $('textAsk').focus();
  });
  $('textAskGo').addEventListener('click', function () {
    var txt = $('textAsk').value.trim();
    if (!txt) { LX.toast('先写一句你的问题'); return; }
    var st = LX.state.tutoring;
    if (st.count >= S.admin.config.dailyTutoring) { LX.toast('今天的辅导次数用完啦，明天再来'); return; }
    S.tutoring.count++;
    S.tutoring.total++;
    S.tutoring.sessions.unshift({ id: 't' + Date.now(), at: LX.nowLabel(), question: '28 − 9', ask: '文字提问', key: '先读题、找数量关系' });
    LX.save();
    go('tutor');
    startTutor(txt);
  });

  /* ================= 辅导 ================= */
  var tutorSteps = [
    { t: '先读题', x: '题目说“有 28 颗糖，给了弟弟 9 颗”，问“还剩多少颗”。想一想：哪个数量在变少？' },
    { t: '找关系', x: '剩下的 = 原来的 − 给出去的。所以要从 28 里去掉 9。' },
    { t: '列式提示', x: '试着写成 28 − 9。个位 8 不够减 9，想一想，可以怎么办？（先不急着算答案）' }
  ];
  var followups = [
    { q: '换个说法', a: '可以这样想：你有 28 元零花钱，花掉 9 元，还剩多少元？同样是“原来的减去用掉的”。' },
    { q: '举个例子', a: '先看小一点的例子：18 − 9。个位 8 不够减，向十位借 1 当 10，变成 10 − 9 = 1，再加上 8。想一想，18 − 9 等于多少？' },
    { q: '还是不懂', a: '把 28 拆成 20 和 8。8 减 9 不够，就从 20 里借 10，先算 18 − 9。算完这一步，再自己想最后的答案。' }
  ];
  var followLeft = 3;

  function startTutor(text) {
    var chat = $('chat');
    chat.innerHTML = '';
    followLeft = 3;
    $('tutorLeft').textContent = '剩余追问 3 次';
    $('degradeBtn').disabled = false;
    $('degradeBtn').textContent = '模拟模型不可用（演示降级）';
    addStudentMsg(text);
    var typing = addTyping();
    var delay = 700;
    var acc = 0;
    tutorSteps.forEach(function (step, idx) {
      acc += delay + idx * 250;
      setTimeout(function () {
        if (typing && typing.parentNode) typing.remove();
        addTutorStep(step, idx + 1);
        var ty = idx < tutorSteps.length - 1 ? addTyping() : null;
        typing = ty;
        if (idx === tutorSteps.length - 1) renderFollowups();
      }, acc);
    });
  }

  function addStudentMsg(text) {
    var div = document.createElement('div');
    div.className = 'msg student';
    div.innerHTML = '<div class="m-body">' + LX.escapeHtml(text) + '</div>';
    $('chat').appendChild(div);
    scrollChat();
  }
  function addTyping() {
    var div = document.createElement('div');
    div.className = 'msg tutor';
    div.innerHTML = '<div class="m-who"><span class="mini-pet"><span class="p-eyes"><i></i><i></i></span><span class="p-mouth"></span></span><b>团团</b><span>正在想</span></div><div class="m-body"><span class="tutor-typing"><i></i><i></i><i></i></span></div>';
    $('chat').appendChild(div);
    scrollChat();
    return div;
  }
  function addTutorStep(step, no) {
    var div = document.createElement('div');
    div.className = 'msg tutor';
    div.innerHTML =
      '<div class="m-who"><span class="mini-pet"><span class="p-eyes"><i></i><i></i></span><span class="p-mouth"></span></span><b>团团</b><span>分步提示</span></div>' +
      '<div class="m-body"><div class="step-card">' +
      '<span class="step-no">' + no + '</span><span class="step-t">' + step.t + '</span>' +
      '<div class="step-x">' + step.x + '</div>' +
      '<button class="listen-btn" data-voice="' + LX.escapeHtml(step.t + '。' + step.x) + '"><svg class="ic ic-sm"><use href="#i-speaker"/></svg>听语音</button>' +
      '</div></div>';
    $('chat').appendChild(div);
    scrollChat();
  }
  function renderFollowups() {
    var div = document.createElement('div');
    div.className = 'msg tutor';
    div.innerHTML = '<div class="m-body">听完了吗？有哪里不清楚，还可以问我。' +
      '<div class="followups" id="followups"></div></div>';
    $('chat').appendChild(div);
    var box = div.querySelector('#followups');
    followups.forEach(function (f) {
      var b = document.createElement('button');
      b.className = 'fu-chip';
      b.textContent = f.q;
      b.addEventListener('click', function () { askFollowup(f, b); });
      box.appendChild(b);
    });
    scrollChat();
  }
  function askFollowup(f, btn) {
    if (followLeft <= 0) { LX.toast('今天的追问次数用完啦'); return; }
    followLeft--;
    $('tutorLeft').textContent = '剩余追问 ' + followLeft + ' 次';
    addStudentMsg(f.q);
    setTimeout(function () {
      var div = document.createElement('div');
      div.className = 'msg tutor';
      div.innerHTML = '<div class="m-who"><span class="mini-pet"><span class="p-eyes"><i></i><i></i></span><span class="p-mouth"></span></span><b>团团</b><span>回应</span></div>' +
        '<div class="m-body">' + f.a + '</div>';
      $('chat').appendChild(div);
      scrollChat();
      if (followLeft <= 0) {
        var chips = document.querySelectorAll('.fu-chip');
        for (var i = 0; i < chips.length; i++) chips[i].disabled = true;
        $('tutorLeft').textContent = '追问已用完';
        LX.toast('今天的追问次数用完啦，先自己做一做');
      }
    }, 600);
  }
  function scrollChat() {
    var body = document.querySelector('#screen-tutor .s-body');
    if (body) body.scrollTop = body.scrollHeight;
  }

  $('degradeBtn').addEventListener('click', function () {
    this.disabled = true;
    this.textContent = '已切换到降级解析';
    var div = document.createElement('div');
    div.className = 'msg tutor';
    div.innerHTML = '<div class="degraded-note">当前基础模型暂不可用，已启用题库解析。下面的解析来自审核过的题库，仍可继续作答。</div>' +
      '<div class="m-body" style="margin-top:8px"><div class="step-card"><span class="step-t">题库解析</span>' +
      '<div class="step-x">个位 8 不够减 9，从十位借 1 当 10，先算 10 − 9 = 1，再和个位剩下的 8 合起来。试着把最后的结果写出来，再去提交答案。</div></div></div>';
    $('chat').appendChild(div);
    scrollChat();
    LX.toast('已演示降级：辅导降级不影响作答与领奖');
  });

  $('goPracticeBtn').addEventListener('click', function () {
    LX.toast('去练习这道题吧');
    startPractice('practice', 'p1');
  });
  $('endTutorBtn').addEventListener('click', function () {
    LX.toast('辅导记录已保存，家长端可查看摘要');
    go('home');
  });

  /* ================= 错题本 ================= */
  var wrongFilter = 'learning';
  $('wrongTabs').addEventListener('click', function (e) {
    var btn = e.target.closest('.wt');
    if (!btn) return;
    wrongFilter = btn.getAttribute('data-filter');
    var all = this.querySelectorAll('.wt');
    for (var i = 0; i < all.length; i++) all[i].classList.remove('active');
    btn.classList.add('active');
    renderWrongbook();
  });

  var fallbackAnswers = { r1: '54', r2: '25' };
  function renderWrongbook() {
    var list = S.wrong.filter(function (w) {
      return wrongFilter === 'all' ? true : w.status === wrongFilter;
    });
    var box = $('wrongList');
    if (!list.length) {
      box.innerHTML = '<div class="empty-state">这里还没有' + (wrongFilter === 'mastered' ? '已掌握' : '待复习') + '的错题。<br>做几道练习试试吧。</div>';
      return;
    }
    box.innerHTML = '';
    list.forEach(function (w) {
      var q = Q[w.qid];
      if (!q) return;
      var rec = S.answers[w.qid];
      var my = (rec && rec.firstAnswer) || fallbackAnswers[w.qid] || '—';
      var card = document.createElement('div');
      card.className = 'card wrong-card' + (w.status === 'mastered' ? ' mastered' : '');
      card.innerHTML =
        '<div class="wc-head"><span class="chip ' + (w.status === 'mastered' ? 'chip-mint' : 'chip-red') + '">' + (w.status === 'mastered' ? '已掌握' : '未掌握') + '</span>' +
        '<span class="chip chip-outline">' + LX.KP[q.kp] + '</span>' +
        (w.status === 'mastered' ? '<span class="stamp stamp-green" style="margin-left:auto;font-size:10px">已掌握</span>' : '') + '</div>' +
        '<div class="row" style="align-items:flex-start"><div class="wc-thumb">题目<br>照片</div><div class="grow"><div class="wc-q">' + q.stem + '</div>' +
        '<div class="wc-meta"><span>我的答案 <b class="bad">' + my + '</b></span><span>正确答案 <b class="good">' + q.answer + '</b></span><span>收录 ' + w.at + '</span></div></div></div>' +
        '<div class="wc-foot"><span class="wc-tag chip">判分依据：标准答案数值比对</span>' +
        (w.status === 'learning' ? '<button class="btn btn-sm btn-red">去复习</button>' : '<button class="btn btn-sm btn-ghost" disabled>已掌握</button>') + '</div>';
      var btn = card.querySelector('button.btn-sm');
      if (w.status === 'learning' && btn) {
        btn.addEventListener('click', function () { startPractice('review', w.qid); });
      }
      box.appendChild(card);
    });
  }

  /* ================= 宠物 ================= */
  function renderPet() {
    var stage = LX.petStage(S);
    $('petStageLabel').textContent = stage.name;
    var stageEl = $('petStageEl');
    stageEl.className = 'pet-stage stage-' + stage.stage;
    var svg = stageEl.querySelector('.pet-svg');
    svg.setAttribute('class', 'pet-svg' + (S.pet.skin === 'scarf' ? ' skin-scarf' : ''));
    $('petName').textContent = S.pet.name;
    $('growthVal').textContent = S.pet.growth;
    $('petPoints').textContent = S.points;
    var max = S.admin.config.growthStage2;
    $('growthBar').style.width = Math.min(100, Math.round(S.pet.growth / max * 100)) + '%';
    if (stage.next) {
      $('growthHint').textContent = '再获得 ' + Math.max(0, stage.next - S.pet.growth) + ' 成长值，就要进入' + (stage.stage === 1 ? '成长期' : '成熟期') + '啦。';
    } else {
      $('growthHint').textContent = '团团已经到成熟期啦，还是会每天陪着你。';
    }
    var skins = $('skinRow').querySelectorAll('.skin-opt');
    for (var i = 0; i < skins.length; i++) {
      skins[i].classList.toggle('sel', skins[i].getAttribute('data-skin') === S.pet.skin);
    }
    renderBadges();
  }

  function renderBadges() {
    var st = LX.statsOf(S);
    var grid = $('badgeGrid');
    grid.innerHTML = '';
    var claimedCount = 0;
    LX.BADGES.forEach(function (b) {
      var claimed = S.rewards.badges.indexOf(b.id) >= 0;
      if (claimed) claimedCount++;
      var eligible = false;
      if (b.id === 'b1') eligible = !!S.rewards.taskCompletedOnce;
      if (b.id === 'b2') eligible = st.firstTotal >= 3 && st.firstRate === 1;
      if (b.id === 'b3') eligible = S.tutoring.total > 0;
      var card = document.createElement('div');
      card.className = 'badge-card' + (claimed ? ' claimed' : (eligible ? '' : ' locked'));
      card.innerHTML =
        '<div class="b-ico">' + (claimed ? '已领' : '徽') + '</div>' +
        '<div class="b-name">' + b.name + '</div>' +
        '<div class="b-sub">' + b.sub + '</div>' +
        (claimed ? '<button class="btn btn-xs btn-ghost b-btn" disabled>已领取</button>' :
          '<button class="btn btn-xs ' + (eligible ? 'btn-red' : 'btn-ghost') + ' b-btn"' + (eligible ? '' : ' disabled') + '>' + (eligible ? '领取 +10' : '未达成') + '</button>');
      var btn = card.querySelector('.b-btn');
      if (eligible && !claimed && btn) {
        btn.addEventListener('click', function () {
          if (S.rewards.badges.indexOf(b.id) >= 0) { LX.toast('已经领取过啦'); return; }
          var got = LX.earn(10, '徽章「' + b.name + '」奖励');
          if (got === 0) { return; }
          S.rewards.badges.push(b.id);
          LX.save();
          LX.toast('徽章已领取，+' + got + ' 积分', 'success');
          renderPet();
        });
      }
      grid.appendChild(card);
    });
    $('badgeCount').textContent = claimedCount + ' / ' + LX.BADGES.length;
  }

  function popHearts() {
    var box = $('hearts');
    var n = 6;
    for (var i = 0; i < n; i++) {
      (function (idx) {
        setTimeout(function () {
          var h = document.createElement('i');
          h.style.left = (38 + Math.random() * 24) + '%';
          h.style.setProperty('--dx', (Math.random() * 60 - 30) + 'px');
          h.style.transform = 'scale(' + (0.6 + Math.random() * 0.6) + ')';
          box.appendChild(h);
          setTimeout(function () { h.remove(); }, 1200);
        }, idx * 90);
      })(i);
    }
  }

  $('feedBtn').addEventListener('click', function () {
    if (S.points < 10) { LX.toast('积分不够啦，先完成任务吧'); return; }
    if (!LX.spend(10, '喂养团团 · 一颗糖')) return;
    var before = LX.petStage(S).stage;
    S.pet.growth += 12;
    LX.save();
    popHearts();
    var after = LX.petStage(S);
    renderPet();
    if (after.stage > before) {
      LX.modal(
        '<h3>团团长大啦</h3>' +
        '<p class="modal-text">成长值到 ' + S.pet.growth + '，团团进入了「' + after.name + '」。记得明天也来看它。</p>' +
        '<div class="modal-actions"><button class="btn btn-red" data-close>太好了</button></div>'
      );
    } else {
      LX.toast('团团吃得很开心，成长值 +12', 'success');
    }
  });
  $('touchBtn').addEventListener('click', function () {
    S.pet.growth += 2;
    LX.save();
    popHearts();
    renderPet();
    LX.toast('团团蹭了蹭你的手，成长值 +2');
  });
  $('skinRow').addEventListener('click', function (e) {
    var btn = e.target.closest('.skin-opt');
    if (!btn) return;
    S.pet.skin = btn.getAttribute('data-skin');
    LX.save();
    renderPet();
    LX.toast(S.pet.skin === 'scarf' ? '团团戴上了小围巾' : '团团换回了原来的样子');
  });

  /* ================= 我的 ================= */
  function renderMe() {
    var st = LX.statsOf(S);
    $('meName').textContent = S.child.name;
    $('mePoints').textContent = S.points;
    $('meDone').textContent = st.done + '/' + st.total;
    $('meStamp').textContent = st.allDone ? '今日完成' : '今日加油';
    var list = $('ledgerList');
    list.innerHTML = '';
    S.ledger.slice(0, 6).forEach(function (item) {
      var row = document.createElement('div');
      row.className = 'ledger-row';
      row.innerHTML = '<div class="lg-note">' + LX.escapeHtml(item.note) + '<span class="lg-time">' + item.at + '</span></div>' +
        '<span class="lg-val ' + (item.delta >= 0 ? 'plus' : 'minus') + '">' + (item.delta >= 0 ? '+' : '') + item.delta + '</span>';
      list.appendChild(row);
    });
  }

  $('parentEntry').addEventListener('click', function () { location.href = 'parent.html'; });
  $('privacyEntry').addEventListener('click', function () {
    LX.modal(
      '<h3>隐私说明（演示版）</h3>' +
      '<p class="modal-text">题目图片与语音只用于本次学习演示；识别文本、确认文本和辅导记录会关联保存；演示期结束后可统一删除。家长可以随时在家长中心查看说明。</p>' +
      '<div class="modal-actions"><button class="btn" data-close>知道了</button></div>'
    );
  });
  $('aboutEntry').addEventListener('click', function () {
    LX.modal(
      '<h3>关于这个原型</h3>' +
      '<p class="modal-text">这是「乐学萌宠」的需求原型，用来演示交互流程，不含真实服务端。数据保存在本机浏览器，可在原型首页重置。</p>' +
      '<div class="modal-actions"><button class="btn" data-close>好的</button></div>'
    );
  });

  /* ================= 初始化 ================= */
  renderHome();
  renderMe();
  if (!LX.storageOK) LX.toast('浏览器限制了本地存储，刷新后数据可能丢失', 'error');
})();
