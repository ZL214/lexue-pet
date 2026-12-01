/* 乐学萌宠 · 原型公共逻辑（纯前端演示，数据存 localStorage） */
(function () {
  'use strict';

  var KEY = 'lexue_pet_proto_v1';

  var KP = {
    add100: '100 以内加减',
    mul: '表内乘除',
    length: '长度单位',
    time: '认识时间'
  };
  var KP_INFO = {
    add100: { count: 18, text: '个位不够减时，从十位借 1 当 10 再减。进位加法别忘了把进上来的 1 加上。' },
    mul: { count: 24, text: '先背熟乘法口诀，再用口诀求商：想“几乘几等于被除数”。' },
    length: { count: 12, text: '1 米 = 100 厘米。铅笔长约 18 厘米，课桌高约 70 厘米。' },
    time: { count: 9, text: '时针走一大格是 1 时，分针走一大格是 5 分，分针走一圈是 60 分。' }
  };

  var QUESTIONS = {
    p1: { id: 'p1', type: 'calc', stem: '28 − 9 = ?', answer: '19', hint: '个位 8 不够减 9，从十位借 1 当 10，再减。', kp: 'add100', label: '口算' },
    p2: { id: 'p2', type: 'choice', stem: '一支新铅笔长约 18（　）。', options: ['厘米', '米', '分米'], answer: '厘米', hint: '课桌高约 70 厘米，铅笔比课桌矮得多。', kp: 'length', label: '选择' },
    p3: { id: 'p3', type: 'judge', stem: '1 米 = 100 厘米。', answer: '对', hint: '米和厘米之间的进率是 100。', kp: 'length', label: '判断' },
    p4: { id: 'p4', type: 'vertical', stem: '用竖式计算：45 + 27', answer: '72', hint: '个位 5+7=12，写 2 进 1；十位 4+2+1=7。', kp: 'add100', label: '竖式' },
    p5: { id: 'p5', type: 'calc', stem: '7 × 6 = ?', answer: '42', hint: '口诀：六七四十二。', kp: 'mul', label: '口算' },
    p6: { id: 'p6', type: 'choice', stem: '时针走一大格是（　）。', options: ['1 分', '5 分', '1 时'], answer: '1 时', hint: '时针走一大格是 1 时，分针走一大格是 5 分。', kp: 'time', label: '选择' },
    r1: { id: 'r1', type: 'calc', stem: '8 × 7 = ?', answer: '56', hint: '口诀：七八五十六。', kp: 'mul', label: '复习' },
    r2: { id: 'r2', type: 'calc', stem: '32 − 17 = ?', answer: '15', hint: '个位 2 不够减 7，向十位借 1 当 10。', kp: 'add100', label: '复习' }
  };

  var TASK = {
    practice: ['p1', 'p2', 'p3', 'p4', 'p5', 'p6'],
    review: ['r1', 'r2']
  };

  var BADGES = [
    { id: 'b1', name: '初学小芽', sub: '完成第一个任务' },
    { id: 'b2', name: '口算小能手', sub: '今日首答全对' },
    { id: 'b3', name: '提问小达人', sub: '完成一次辅导' }
  ];

  function pad(n) { return n < 10 ? '0' + n : '' + n; }
  function keyOf(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function nowLabel() {
    var d = new Date();
    return (d.getMonth() + 1) + '月' + d.getDate() + '日 ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
  }
  function todayLabel() {
    var d = new Date();
    var wd = '日一二三四五六'[d.getDay()];
    return '今天 · ' + (d.getMonth() + 1) + '月' + d.getDate() + '日 周' + wd;
  }

  function seed() {
    return {
      dayKey: keyOf(new Date()),
      consent: { agreed: false, at: '', version: 'v1.0' },
      child: { name: '乐乐', grade: '二年级' },
      config: { practice: 6, review: 2, points: ['add100', 'mul', 'length', 'time'] },
      answers: {},
      task: {},
      rewards: { basicClaimed: false, extraClaimed: false, badges: ['b1', 'b3'], taskCompletedOnce: true },
      points: 120,
      dayPoints: 0,
      ledger: [
        { delta: -10, note: '喂养团团 · 一颗糖', at: '11月25日 20:43' },
        { delta: 20, note: '首答正确率额外奖励', at: '11月25日 20:41' },
        { delta: 30, note: '完成昨日任务 · 基础奖励', at: '11月25日 20:41' },
        { delta: 10, note: '首答正确率额外奖励', at: '11月24日 20:12' },
        { delta: 30, note: '完成前日任务 · 基础奖励', at: '11月24日 20:12' },
        { delta: 10, note: '完成首次辅导', at: '11月23日 19:44' },
        { delta: 10, note: '徽章「初学小芽」奖励', at: '11月23日 19:30' },
        { delta: 20, note: '徽章「提问小达人」奖励', at: '11月23日 19:31' }
      ],
      tutoring: {
        count: 0,
        total: 1,
        sessions: [
          { id: 't-seed', at: '11月25日 20:12', question: '28 − 9', ask: '语音提问', key: '先读题、找数量关系' }
        ]
      },
      wrong: [
        { id: 'r1', qid: 'r1', status: 'learning', at: '11月24日' },
        { id: 'r2', qid: 'r2', status: 'learning', at: '11月25日' }
      ],
      pet: { name: '团团', growth: 46, skin: 'plain' },
      feedback: [
        {
          id: 'fb-seed', at: '11月25日 21:03', target: '题目',
          content: '「时针走一大格」这题的解析有点难懂，希望再简单一些。',
          status: '已处理', reply: '解析已改写为更口语的版本，感谢反馈。'
        }
      ],
      history: { practiceTotal: 12, firstCorrect: 9, finalCorrect: 11, byKp: { add100: 0.78, mul: 0.65, length: 0.9, time: 0.6 } },
      admin: {
        config: { baseReward: 30, extraA: 20, extraB: 10, dailyPoints: 100, dailyTutoring: 5, growthStage1: 50, growthStage2: 120 },
        questions: [
          { id: 'aq1', stem: '28 − 9 = ?', kp: '100 以内加减', type: '口算', status: '已上架', updated: '11月25日 18:20' },
          { id: 'aq2', stem: '一支新铅笔长约 18（　）。', kp: '长度单位', type: '选择', status: '已上架', updated: '11月25日 18:12' },
          { id: 'aq3', stem: '1 米 = 100 厘米。', kp: '长度单位', type: '判断', status: '已上架', updated: '11月24日 16:40' },
          { id: 'aq4', stem: '用竖式计算：45 + 27', kp: '100 以内加减', type: '竖式', status: '待审核', updated: '11月26日 09:10' },
          { id: 'aq5', stem: '7 × 6 = ?', kp: '表内乘除', type: '口算', status: '已上架', updated: '11月24日 15:02' },
          { id: 'aq6', stem: '时针走一大格是 1 时。', kp: '认识时间', type: '判断', status: '已下架', updated: '11月23日 11:36' }
        ],
        materials: [
          { id: 'm1', kp: '100 以内加减', title: '退位减法：借 1 当 10', status: '已审核' },
          { id: 'm2', kp: '表内乘除', title: '一句口诀，两道乘除', status: '已审核' },
          { id: 'm3', kp: '长度单位', title: '身边的厘米与米', status: '待审核' },
          { id: 'm4', kp: '认识时间', title: '时针、分针怎么走', status: '已审核' }
        ],
        logs: [
          { at: '11月26日 09:41', type: 'VLM', child: '乐乐', status: '成功', ms: 3120 },
          { at: '11月26日 09:40', type: 'LLM', child: '乐乐', status: '成功', ms: 2210 },
          { at: '11月26日 09:33', type: 'ASR', child: '乐乐', status: '成功', ms: 980 },
          { at: '11月25日 20:12', type: 'LLM', child: '乐乐', status: '降级', ms: 1560 },
          { at: '11月25日 20:12', type: 'TTS', child: '乐乐', status: '成功', ms: 640 },
          { at: '11月25日 19:58', type: 'OCR', child: '乐乐', status: '成功', ms: 1240 }
        ]
      }
    };
  }

  var memoryStore = null;
  var storageOK = true;

  function save(state) {
    try {
      localStorage.setItem(KEY, JSON.stringify(state));
      memoryStore = state;
    } catch (e) {
      storageOK = false;
      memoryStore = state;
    }
  }

  function load() {
    var raw = null;
    try { raw = localStorage.getItem(KEY); } catch (e) { storageOK = false; }
    var state = null;
    if (raw) {
      try { state = JSON.parse(raw); } catch (e) { state = null; }
    }
    if (!state) state = seed();

    // 跨天：重置每日数据
    var k = keyOf(new Date());
    if (state.dayKey !== k) {
      state.dayKey = k;
      state.answers = {};
      state.task = {};
      state.rewards.basicClaimed = false;
      state.rewards.extraClaimed = false;
      state.dayPoints = 0;
      state.tutoring.count = 0;
      save(state);
    }
    return state;
  }

  function reset() {
    try { localStorage.removeItem(KEY); } catch (e) { }
    memoryStore = null;
    location.reload();
  }

  /* ---------- 提示与弹层 ---------- */
  var toastTimer = null;
  function toast(msg, type) {
    var el = document.getElementById('toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'toast';
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.className = 'show' + (type ? ' ' + type : '');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.className = ''; }, 2400);
  }

  function modal(html, opts) {
    opts = opts || {};
    var root = document.getElementById('modal-root');
    if (!root) {
      root = document.createElement('div');
      root.id = 'modal-root';
      document.body.appendChild(root);
    }
    var overlay = document.createElement('div');
    overlay.className = 'modal' + (opts.sheet ? ' sheet' : '');
    overlay.innerHTML = '<div class="modal-card">' + html + '</div>';
    root.appendChild(overlay);
    var closed = false;
    function close() {
      if (closed) return;
      closed = true;
      overlay.remove();
      if (opts.onClose) opts.onClose();
    }
    overlay.addEventListener('click', function (e) {
      if (e.target === overlay && opts.dismissible !== false) close();
      var c = e.target.closest('[data-close]');
      if (c) close();
    });
    var actions = overlay.querySelectorAll('[data-modal-close]');
    for (var i = 0; i < actions.length; i++) actions[i].addEventListener('click', close);
    return { el: overlay, close: close };
  }

  /* ---------- 语音朗读 ---------- */
  function speak(btn, text) {
    if (!('speechSynthesis' in window)) {
      toast('当前浏览器不支持语音播放');
      return;
    }
    try {
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(text);
      u.lang = 'zh-CN';
      u.rate = 0.95;
      if (btn) {
        btn.classList.add('speaking');
        u.onend = u.onerror = function () { btn.classList.remove('speaking'); };
      }
      window.speechSynthesis.speak(u);
    } catch (e) {
      toast('浏览器无法播放语音');
    }
  }

  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-voice]');
    if (b) speak(b, b.getAttribute('data-voice'));
  });

  /* ---------- 派生计算 ---------- */
  function statsOf(s) {
    var pIds = TASK.practice.slice(0, s.config.practice);
    var rIds = TASK.review.slice(0, s.config.review);
    var doneP = pIds.filter(function (q) { return !!s.answers[q]; }).length;
    var doneR = rIds.filter(function (q) { return !!s.answers[q]; }).length;
    var firstIds = pIds.filter(function (q) { return s.answers[q] && typeof s.answers[q].firstCorrect === 'boolean'; });
    var firstCorrect = firstIds.filter(function (q) { return s.answers[q].firstCorrect; }).length;
    var allIds = pIds.concat(rIds);
    var finalIds = allIds.filter(function (q) { return !!s.answers[q]; });
    var finalCorrect = finalIds.filter(function (q) { return s.answers[q].finalCorrect; }).length;
    var total = pIds.length + rIds.length;
    var done = doneP + doneR;
    return {
      pIds: pIds, rIds: rIds, allIds: allIds,
      doneP: doneP, doneR: doneR, done: done, total: total,
      allDone: done >= total && total > 0,
      firstTotal: firstIds.length,
      firstCorrect: firstCorrect,
      firstRate: firstIds.length ? firstCorrect / firstIds.length : 0,
      finalTotal: finalIds.length,
      finalCorrect: finalCorrect,
      finalRate: finalIds.length ? finalCorrect / finalIds.length : 0
    };
  }

  function extraTier(s, st) {
    if (!st.firstTotal) return 0;
    if (st.firstRate >= 0.9) return s.admin.config.extraA;
    if (st.firstRate >= 0.7) return s.admin.config.extraB;
    return 0;
  }

  function petStage(s) {
    var c = s.admin.config;
    var g = s.pet.growth;
    if (g >= c.growthStage2) return { stage: 3, name: '成熟期', next: null, prev: c.growthStage2 };
    if (g >= c.growthStage1) return { stage: 2, name: '成长期', next: c.growthStage2, prev: c.growthStage1 };
    return { stage: 1, name: '幼崽期', next: c.growthStage1, prev: 0 };
  }

  function earn(s, amount, note) {
    var cap = s.admin.config.dailyPoints;
    var left = Math.max(0, cap - s.dayPoints);
    var actual = Math.min(amount, left);
    if (actual <= 0) { toast('今日积分已达上限（' + cap + '）'); return 0; }
    s.points += actual;
    s.dayPoints += actual;
    s.ledger.unshift({ delta: actual, note: note, at: nowLabel() });
    save(s);
    return actual;
  }

  function spend(s, amount, note) {
    if (s.points < amount) return false;
    s.points -= amount;
    s.ledger.unshift({ delta: -amount, note: note, at: nowLabel() });
    save(s);
    return true;
  }

  function escapeHtml(str) {
    return String(str == null ? '' : str).replace(/[&<>"']/g, function (m) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m];
    });
  }

  var state = load();

  window.LX = {
    KEY: KEY, KP: KP, KP_INFO: KP_INFO, QUESTIONS: QUESTIONS, TASK: TASK, BADGES: BADGES,
    state: state,
    save: function () { save(LX.state); },
    reset: reset,
    toast: toast,
    modal: modal,
    speak: speak,
    statsOf: statsOf,
    extraTier: extraTier,
    petStage: petStage,
    earn: function (amount, note) { return earn(LX.state, amount, note); },
    spend: function (amount, note) { return spend(LX.state, amount, note); },
    escapeHtml: escapeHtml,
    todayLabel: todayLabel,
    nowLabel: nowLabel,
    storageOK: storageOK
  };
})();
