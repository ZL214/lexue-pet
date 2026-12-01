/* 乐学萌宠 · 管理后台交互原型 */
(function () {
  'use strict';

  var S = LX.state;
  var $ = function (id) { return document.getElementById(id); };

  var views = {
    overview: { title: '概览', sub: '今天的运行情况一目了然' },
    bank: { title: '题库管理', sub: '题目审核、上下架与版本留痕' },
    knowledge: { title: '知识点与资料', sub: '学习材料供辅导检索使用' },
    petrule: { title: '宠物与成长', sub: '成长阶段与素材配置' },
    rewards: { title: '积分与奖励', sub: '关键数值全部可配，只影响未来数据' },
    feedback: { title: '家长反馈', sub: '处理意见会回显给家长' },
    logs: { title: '运行日志', sub: '模型调用与降级记录' }
  };

  function switchView(name) {
    if (!views[name]) return;
    var navBtns = document.querySelectorAll('#aNav button');
    for (var i = 0; i < navBtns.length; i++) navBtns[i].classList.toggle('active', navBtns[i].getAttribute('data-view') === name);
    var sections = document.querySelectorAll('.a-section');
    for (var j = 0; j < sections.length; j++) sections[j].classList.remove('active');
    var sec = $('sec-' + name);
    if (sec) sec.classList.add('active');
    $('aTitle').textContent = views[name].title;
    $('aSub').textContent = views[name].sub;
    if (name === 'overview') renderOverview();
    if (name === 'bank') renderBank();
    if (name === 'knowledge') renderKnowledge();
    if (name === 'petrule') renderPetRule();
    if (name === 'rewards') renderRewards();
    if (name === 'feedback') renderFeedback();
    if (name === 'logs') renderLogs();
    window.scrollTo(0, 0);
  }

  $('aNav').addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-view]');
    if (btn) switchView(btn.getAttribute('data-view'));
  });

  /* ================= 概览 ================= */
  function renderOverview() {
    var pending = S.feedback.filter(function (f) { return f.status === '待处理'; }).length;
    var degraded = S.admin.logs.filter(function (l) { return l.status === '降级'; }).length;
    $('stDone').innerHTML = '12<small>份</small>';
    $('stTutor').innerHTML = (5 + S.tutoring.count) + '<small>次</small>';
    $('stDegrade').innerHTML = degraded + '<small>次</small>';
    $('stFeedback').innerHTML = pending + '<small>条</small>';

    var values = [18, 24, 16, 28, 22, 30, 26];
    var chart = $('chartBars');
    chart.innerHTML = '';
    var max = Math.max.apply(null, values);
    for (var i = 0; i < values.length; i++) {
      var d = new Date();
      d.setDate(d.getDate() - (6 - i));
      var label = (d.getMonth() + 1) + '/' + d.getDate();
      var col = document.createElement('div');
      col.className = 'chart-col';
      col.innerHTML = '<em>' + values[i] + '</em><i style="height:' + Math.round(values[i] / max * 112) + 'px"></i><span>' + label + '</span>';
      chart.appendChild(col);
    }

    var modelBox = $('ovModel');
    modelBox.innerHTML = '';
    S.admin.logs.slice(0, 3).forEach(function (l) {
      var row = document.createElement('div');
      row.className = 'a-list-row';
      row.innerHTML = '<div class="al-time">' + l.at + '</div><div class="al-main"><b>' + l.type + '</b> · ' + l.child +
        ' · ' + l.ms + 'ms</div><span class="log-tag ' + (l.status === '降级' ? 'bad' : '') + '">' + l.status + '</span>';
      modelBox.appendChild(row);
    });

    var fbBox = $('ovFeedback');
    fbBox.innerHTML = '';
    if (!S.feedback.length) {
      fbBox.innerHTML = '<div class="a-empty">还没有家长反馈。</div>';
    } else {
      S.feedback.slice(0, 3).forEach(function (fb) {
        var row = document.createElement('div');
        row.className = 'a-list-row';
        row.innerHTML = '<div class="al-time">' + fb.at + '</div><div class="al-main"><b>' + LX.escapeHtml(fb.target) + '</b> · ' +
          LX.escapeHtml(fb.content) + '</div><span class="chip ' + (fb.status === '已处理' ? 'chip-mint' : 'chip-sticky') + '">' + fb.status + '</span>';
        fbBox.appendChild(row);
      });
    }
  }
  $('goFeedbackLink').addEventListener('click', function (e) { e.preventDefault(); switchView('feedback'); });

  /* ================= 题库 ================= */
  function bankRows() {
    var q = ($('bankSearch').value || '').trim();
    var status = $('bankStatus').value;
    return S.admin.questions.filter(function (item) {
      if (status !== '全部' && item.status !== status) return false;
      if (q && (item.stem.indexOf(q) < 0 && item.kp.indexOf(q) < 0)) return false;
      return true;
    });
  }

  function statusChip(status) {
    var cls = status === '已上架' ? 'chip-mint' : (status === '待审核' ? 'chip-sticky' : 'chip-outline');
    return '<span class="chip ' + cls + '">' + status + '</span>';
  }

  function renderBank() {
    var rows = bankRows();
    $('bankCount').textContent = rows.length;
    var body = $('bankBody');
    body.innerHTML = '';
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="6"><div class="a-empty">没有符合条件的题目。</div></td></tr>';
      return;
    }
    rows.forEach(function (item) {
      var tr = document.createElement('tr');
      var actions = '';
      if (item.status === '待审核') {
        actions = '<button class="btn btn-xs btn-mint" data-act="approve">通过</button><button class="btn btn-xs btn-ghost" data-act="off">下架</button>';
      } else if (item.status === '已上架') {
        actions = '<button class="btn btn-xs btn-ghost" data-act="off">下架</button>';
      } else {
        actions = '<button class="btn btn-xs btn-ghost" data-act="on">重新上架</button>';
      }
      tr.innerHTML = '<td class="t-stem">' + LX.escapeHtml(item.stem) + '</td>' +
        '<td>' + item.kp + '</td><td>' + item.type + '</td><td>' + statusChip(item.status) + '</td>' +
        '<td class="muted-cell hide-sm num">' + item.updated + '</td>' +
        '<td><div class="actions-cell">' + actions + '</div></td>';
      var btns = tr.querySelectorAll('[data-act]');
      for (var i = 0; i < btns.length; i++) {
        btns[i].addEventListener('click', function () {
          var act = this.getAttribute('data-act');
          applyQuestionAction(item.id, act);
        });
      }
      body.appendChild(tr);
    });
  }

  function applyQuestionAction(id, act) {
    var item = S.admin.questions.find(function (x) { return x.id === id; });
    if (!item) return;
    if (act === 'approve') item.status = '已上架';
    if (act === 'off') item.status = '已下架';
    if (act === 'on') item.status = '已上架';
    item.updated = LX.nowLabel();
    LX.save();
    LX.toast(act === 'approve' ? '已通过审核并上架' : (act === 'on' ? '已重新上架' : '已下架'), 'success');
    renderBank();
  }

  $('bankSearch').addEventListener('input', renderBank);
  $('bankStatus').addEventListener('change', renderBank);

  $('addQuestion').addEventListener('click', function () {
    LX.modal(
      '<h3>新增题目</h3>' +
      '<div class="form-grid" style="grid-template-columns:1fr;gap:10px">' +
      '<div class="form-field"><label>题干</label><textarea id="nqStem" placeholder="例如：56 − 28 = ?"></textarea></div>' +
      '<div class="form-field"><label>知识点</label><select id="nqKp"><option>100 以内加减</option><option>表内乘除</option><option>长度单位</option><option>认识时间</option></select></div>' +
      '<div class="form-field"><label>题型</label><select id="nqType"><option>口算</option><option>选择</option><option>判断</option><option>竖式</option><option>应用题（仅辅导）</option></select></div>' +
      '<div class="form-field"><label>标准答案</label><input id="nqAnswer" placeholder="例如：28"></div>' +
      '<div class="form-field"><label>解析</label><textarea id="nqHint" placeholder="适龄、口语化的解析"></textarea></div>' +
      '</div>' +
      '<div class="modal-actions"><button class="btn btn-ghost" data-close>取消</button><button class="btn btn-red" id="nqSave">保存为待审核</button></div>'
    );
    document.getElementById('nqSave').addEventListener('click', function () {
      var stem = document.getElementById('nqStem').value.trim();
      var answer = document.getElementById('nqAnswer').value.trim();
      if (!stem || !answer) { LX.toast('题干和标准答案不能为空'); return; }
      S.admin.questions.unshift({
        id: 'aq' + Date.now(),
        stem: stem,
        kp: document.getElementById('nqKp').value,
        type: document.getElementById('nqType').value,
        status: '待审核',
        updated: LX.nowLabel()
      });
      LX.save();
      var m = document.querySelector('.modal');
      if (m) m.remove();
      LX.toast('已保存，等待审核', 'success');
      renderBank();
    });
  });

  /* ================= 知识点与资料 ================= */
  function renderKnowledge() {
    var grid = $('kpMini');
    grid.innerHTML = '';
    Object.keys(LX.KP_INFO).forEach(function (kp) {
      var item = document.createElement('div');
      item.className = 'kp-mini';
      var count = S.admin.questions.filter(function (q) { return q.kp === LX.KP[kp]; }).length;
      item.innerHTML = '<div class="km-name">' + LX.KP[kp] + '</div><div class="km-count">题库 ' + (LX.KP_INFO[kp].count) + ' 题 · 在架 ' + Math.max(count, 0) + ' 题</div>';
      grid.appendChild(item);
    });

    var body = $('matBody');
    body.innerHTML = '';
    S.admin.materials.forEach(function (m) {
      var tr = document.createElement('tr');
      var chip = m.status === '已审核' ? 'chip-mint' : (m.status === '待审核' ? 'chip-sticky' : 'chip-outline');
      var action = m.status === '已审核'
        ? '<button class="btn btn-xs btn-ghost" data-mat="off">停用</button>'
        : '<button class="btn btn-xs btn-mint" data-mat="on">审核通过</button>';
      tr.innerHTML = '<td>' + m.title + '</td><td>' + m.kp + '</td><td><span class="chip ' + chip + '">' + m.status + '</span></td>' +
        '<td><div class="actions-cell">' + action + '</div></td>';
      tr.querySelector('[data-mat]').addEventListener('click', function () {
        m.status = m.status === '已审核' ? '已停用' : '已审核';
        LX.save();
        LX.toast(m.status === '已审核' ? '资料已审核，可用于辅导检索' : '资料已停用', 'success');
        renderKnowledge();
      });
      body.appendChild(tr);
    });
  }

  /* ================= 宠物与成长 ================= */
  function renderPetRule() {
    $('prStage1').value = S.admin.config.growthStage1;
    $('prStage2').value = S.admin.config.growthStage2;
  }
  $('savePetRule').addEventListener('click', function () {
    var s1 = parseInt($('prStage1').value, 10);
    var s2 = parseInt($('prStage2').value, 10);
    if (!s1 || !s2 || s1 <= 0 || s2 <= s1) { LX.toast('成熟期阈值要大于成长期阈值'); return; }
    S.admin.config.growthStage1 = s1;
    S.admin.config.growthStage2 = s2;
    LX.save();
    LX.toast('成长规则已保存', 'success');
  });

  /* ================= 积分与奖励 ================= */
  function renderRewards() {
    var c = S.admin.config;
    $('rwBase').value = c.baseReward;
    $('rwExtraA').value = c.extraA;
    $('rwExtraB').value = c.extraB;
    $('rwCap').value = c.dailyPoints;
    $('rwTutor').value = c.dailyTutoring;

    var box = $('rewardList');
    box.innerHTML = '';
    var rows = S.ledger.slice(0, 5);
    if (!rows.length) {
      box.innerHTML = '<div class="a-empty">还没有积分流水。</div>';
      return;
    }
    rows.forEach(function (item) {
      var row = document.createElement('div');
      row.className = 'a-list-row';
      row.innerHTML = '<div class="al-time">' + item.at + '</div><div class="al-main">' + LX.escapeHtml(item.note) + '</div>' +
        '<span class="num" style="color:' + (item.delta >= 0 ? 'var(--mint-deep)' : 'var(--red-deep)') + '">' + (item.delta >= 0 ? '+' : '') + item.delta + '</span>';
      box.appendChild(row);
    });
  }
  $('saveRewards').addEventListener('click', function () {
    var base = parseInt($('rwBase').value, 10);
    var a = parseInt($('rwExtraA').value, 10);
    var b = parseInt($('rwExtraB').value, 10);
    var cap = parseInt($('rwCap').value, 10);
    var tutor = parseInt($('rwTutor').value, 10);
    if ([base, a, b, cap, tutor].some(function (v) { return isNaN(v) || v < 0; })) { LX.toast('请填写不小于 0 的数字'); return; }
    S.admin.config.baseReward = base;
    S.admin.config.extraA = a;
    S.admin.config.extraB = b;
    S.admin.config.dailyPoints = cap;
    S.admin.config.dailyTutoring = tutor;
    LX.save();
    LX.toast('奖励配置已保存（演示环境学生端立即生效）', 'success');
    renderRewards();
  });

  /* ================= 反馈 ================= */
  function renderFeedback() {
    var filter = $('fbFilter').value;
    var pending = S.feedback.filter(function (f) { return f.status === '待处理'; }).length;
    $('fbPendingChip').textContent = '待处理 ' + pending;
    var rows = S.feedback.filter(function (f) { return filter === '全部' || f.status === filter; });
    var body = $('fbBody');
    body.innerHTML = '';
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="5"><div class="a-empty">没有符合条件的反馈。</div></td></tr>';
      return;
    }
    rows.forEach(function (fb) {
      var tr = document.createElement('tr');
      var chip = fb.status === '已处理' ? 'chip-mint' : 'chip-sticky';
      tr.innerHTML = '<td class="num muted-cell">' + fb.at + '</td><td>' + LX.escapeHtml(fb.target) + '</td>' +
        '<td class="t-stem">' + LX.escapeHtml(fb.content) + (fb.reply ? '<div class="muted-cell" style="margin-top:3px">回复：' + LX.escapeHtml(fb.reply) + '</div>' : '') + '</td>' +
        '<td><span class="chip ' + chip + '">' + fb.status + '</span></td>' +
        '<td><div class="actions-cell">' + (fb.status === '待处理' ? '<button class="btn btn-xs btn-red" data-fb="' + fb.id + '">处理</button>' : '<button class="btn btn-xs btn-ghost" disabled>已处理</button>') + '</div></td>';
      var btn = tr.querySelector('[data-fb]');
      if (btn) {
        btn.addEventListener('click', function () { openProcess(fb); });
      }
      body.appendChild(tr);
    });
  }
  $('fbFilter').addEventListener('change', renderFeedback);

  function openProcess(fb) {
    LX.modal(
      '<h3>处理反馈</h3>' +
      '<p class="modal-text" style="margin-bottom:8px">' + LX.escapeHtml(fb.content) + '</p>' +
      '<div class="form-field"><label>处理意见（会回显给家长）</label><textarea id="fbReply" placeholder="例如：解析已改写，感谢反馈。"></textarea></div>' +
      '<div class="modal-actions"><button class="btn btn-ghost" data-close>取消</button><button class="btn btn-red" id="fbReplySave">保存处理结果</button></div>'
    );
    document.getElementById('fbReplySave').addEventListener('click', function () {
      var reply = document.getElementById('fbReply').value.trim();
      if (!reply) { LX.toast('写一句处理意见吧'); return; }
      fb.status = '已处理';
      fb.reply = reply;
      LX.save();
      var m = document.querySelector('.modal');
      if (m) m.remove();
      LX.toast('已处理，家长端会显示回复', 'success');
      renderFeedback();
    });
  }

  /* ================= 日志 ================= */
  function renderLogs() {
    var type = $('logType').value;
    var status = $('logStatus').value;
    var rows = S.admin.logs.filter(function (l) {
      return (type === '全部' || l.type === type) && (status === '全部' || l.status === status);
    });
    var body = $('logBody');
    body.innerHTML = '';
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="5"><div class="a-empty">没有符合条件的日志。</div></td></tr>';
      return;
    }
    rows.forEach(function (l) {
      var tr = document.createElement('tr');
      tr.innerHTML = '<td class="num muted-cell">' + l.at + '</td><td><span class="chip">' + l.type + '</span></td><td>' + l.child + '</td>' +
        '<td><span class="log-tag ' + (l.status === '降级' ? 'bad' : '') + '">' + l.status + '</span></td><td class="num">' + l.ms + ' ms</td>';
      body.appendChild(tr);
    });
  }
  $('logType').addEventListener('change', renderLogs);
  $('logStatus').addEventListener('change', renderLogs);

  /* ================= 其他 ================= */
  $('adminReset').addEventListener('click', function () {
    LX.modal(
      '<h3>重置演示数据？</h3>' +
      '<p class="modal-text">所有端（学生、家长、后台）的数据都会恢复到初始演示状态。</p>' +
      '<div class="modal-actions"><button class="btn btn-ghost" data-close>取消</button><button class="btn btn-red" id="adminResetOk">确定重置</button></div>'
    );
    document.getElementById('adminResetOk').addEventListener('click', function () { LX.reset(); });
  });

  renderOverview();
})();
