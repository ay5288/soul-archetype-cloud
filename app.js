const TIMES = [
  "早子時 (00:00-01:00)", "丑時 (01:00-03:00)", "寅時 (03:00-05:00)", "卯時 (05:00-07:00)",
  "辰時 (07:00-09:00)", "巳時 (09:00-11:00)", "午時 (11:00-13:00) [未知預設]", "未時 (13:00-15:00)",
  "申時 (15:00-17:00)", "酉時 (17:00-19:00)", "戌時 (19:00-21:00)", "亥時 (21:00-23:00)", "晚子時 (23:00-24:00)"
];

['timeIndex', 'petTime'].forEach(id => {
  const sel = document.getElementById(id);
  if (!sel) return;
  TIMES.forEach((t, idx) => {
    const opt = document.createElement('option');
    opt.value = idx; opt.text = t;
    if (idx === 6) opt.selected = true;
    sel.appendChild(opt);
  });
});

const BRANCH_POS = {
  '巳': '1-1', '午': '1-2', '未': '1-3', '申': '1-4',
  '辰': '2-1',                           '酉': '2-4',
  '卯': '3-1',                           '戌': '3-4',
  '寅': '4-1', '丑': '4-2', '子': '4-3', '亥': '4-4'
};

let currentReadingText = "";

function switchMode(mode) {
  ['tabHuman', 'tabStyle', 'tabWellness', 'tabPet'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.remove('active');
  });
  const activeMap = { human: 'tabHuman', style: 'tabStyle', wellness: 'tabWellness', pet: 'tabPet' };
  if (activeMap[mode]) document.getElementById(activeMap[mode]).classList.add('active');

  document.getElementById('humanForm').style.display = (mode === 'human' || mode === 'style' || mode === 'wellness') ? 'flex' : 'none';
  document.getElementById('btnHumanRun').style.display = (mode === 'human') ? 'inline-block' : 'none';
  document.getElementById('styleForm').style.display = (mode === 'style') ? 'flex' : 'none';
  document.getElementById('wellnessForm').style.display = (mode === 'wellness') ? 'flex' : 'none';
  document.getElementById('petForm').style.display = (mode === 'pet') ? 'flex' : 'none';
  document.getElementById('humanQuickBtns').style.display = (mode === 'human') ? 'flex' : 'none';

  const titles = {
    human: '🎙️ AI 靈魂原型解碼師',
    style: '👗 AI 命定四季色彩與穿搭造型師',
    wellness: '🌿 AI 命定五行養生飲食與健身顧問',
    pet: '🐾 毛孩靈魂與人寵合盤師'
  };
  document.getElementById('panelTitle').innerText = titles[mode] || titles.human;
}

async function generateHumanChart() {
  const solar_date = document.getElementById('solarDate').value;
  const time_index = parseInt(document.getElementById('timeIndex').value);
  const gender = document.getElementById('gender').value;
  document.getElementById('aiOutput').innerText = "✨ 正在對頻星象並解碼您的東方版 MBTI 靈魂原型，請稍候...";
  const res = await fetch('/api/ziwei_chart', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({solar_date, time_index, gender}) });
  renderBoard(await res.json(), "✦ 單人靈魂星盤 ✦");
  await askTopic("請為我解碼我的『東方版 MBTI 靈魂原型』、隱藏天賦亮點，以及最容易讓我內耗的心理盲點。");
}

async function generateStyleChart() {
  const solar_date = document.getElementById('solarDate').value;
  const time_index = parseInt(document.getElementById('timeIndex').value);
  const gender = document.getElementById('gender').value;
  const skin_tone = document.getElementById('skinTone').value;
  const occasion = document.getElementById('occasion').value;
  document.getElementById('aiOutput').innerText = "🎨 正在結合您的紫微五行氣場與韓國個人色彩系統，為您調配命定穿搭色票...";
  const chartRes = await fetch('/api/ziwei_chart', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({solar_date, time_index, gender}) });
  renderBoard(await chartRes.json(), "👗 命定美學氣場星盤");
  const styleRes = await fetch('/api/ziwei_style', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({solar_date, time_index, gender, skin_tone, occasion}) });
  const data = await styleRes.json();
  currentReadingText = data.reading;
  document.getElementById('aiOutput').innerText = currentReadingText;
  speakText();
}

async function generateWellnessChart() {
  const solar_date = document.getElementById('solarDate').value;
  const time_index = parseInt(document.getElementById('timeIndex').value);
  const gender = document.getElementById('gender').value;
  const health_goal = document.getElementById('healthGoal').value;
  const activity_level = document.getElementById('activityLevel').value;
  document.getElementById('aiOutput').innerText = "🌿 正在結合您的紫微疾厄宮、五行體質與現代運動營養學，為您客製養生食療與運動處方...";
  const chartRes = await fetch('/api/ziwei_chart', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({solar_date, time_index, gender}) });
  renderBoard(await chartRes.json(), "🌿 五行身心能量星盤");
  const wellRes = await fetch('/api/ziwei_wellness', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({solar_date, time_index, gender, health_goal, activity_level}) });
  const data = await wellRes.json();
  currentReadingText = data.reading;
  document.getElementById('aiOutput').innerText = currentReadingText;
  speakText();
}

async function generatePetChart() {
  const pet_name = document.getElementById('petName').value || "可愛毛孩";
  const pet_date = document.getElementById('petDate').value;
  const pet_time = parseInt(document.getElementById('petTime').value);
  const pet_gender = document.getElementById('petGender').value;
  const include_owner = document.getElementById('includeOwner').checked;
  const owner_date = document.getElementById('solarDate').value;
  const owner_time = parseInt(document.getElementById('timeIndex').value);
  const owner_gender = document.getElementById('gender').value;
  document.getElementById('aiOutput').innerText = `🐾 正在為【${pet_name}】排盤並感應你們的前世今生靈魂緣分...`;
  const chartRes = await fetch('/api/ziwei_chart', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({solar_date: pet_date, time_index: pet_time, gender: pet_gender}) });
  renderBoard(await chartRes.json(), `🐾 ${pet_name} 專屬星盤`);
  const petRes = await fetch('/api/ziwei_pet', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({pet_name, pet_date, pet_time, pet_gender, include_owner, owner_date, owner_time, owner_gender}) });
  const data = await petRes.json();
  currentReadingText = data.reading;
  document.getElementById('aiOutput').innerText = currentReadingText;
  speakText();
}

function renderBoard(data, titleLabel) {
  const grid = document.getElementById('boardGrid');
  const info = data.center_info;
  grid.innerHTML = `<div class="center-box"><div class="center-title">${titleLabel}</div><div class="center-detail">陽曆：${info.solar_date}（${info.time}）<br>農曆：${info.lunar_date}<br>格局：${info.gender}命｜${info.five_elements}<br>命主：${info.soul}｜身主：${info.body}</div></div>`;
  data.palaces.forEach(p => {
    const posStr = BRANCH_POS[p.earthly_branch];
    if (!posStr) return;
    const pos = posStr.split('-');
    const majorsHtml = p.major_stars.map(s => `<span class="major-star">${s.name}${s.brightness ? `(${s.brightness})` : ''}${s.mutagen ? `<span class="mutagen">化${s.mutagen}</span>` : ''}</span>`).join('');
    const minorsHtml = p.minor_stars.map(s => `<span class="minor-star">${s.name}${s.mutagen ? `<span class="mutagen">化${s.mutagen}</span>` : ''}</span>`).join('');
    const div = document.createElement('div');
    div.className = 'palace'; div.style.gridRow = pos[0]; div.style.gridColumn = pos[1];
    div.innerHTML = `<div class="palace-header"><span class="palace-name">${p.name}${p.is_body_palace ? '<span class="body-tag">身宮</span>' : ''}</span></div><div class="stars-area">${majorsHtml}<br>${minorsHtml}</div><div class="branch-tag">${p.heavenly_stem}${p.earthly_branch}</div>`;
    grid.appendChild(div);
  });
}

async function askTopic(question) {
  const solar_date = document.getElementById('solarDate').value;
  const time_index = parseInt(document.getElementById('timeIndex').value);
  const gender = document.getElementById('gender').value;
  document.getElementById('aiOutput').innerText = "🔮 AI 靈魂原型解碼師正在深度推演中...";
  const res = await fetch('/api/ziwei_read', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({solar_date, time_index, gender, question}) });
  const data = await res.json();
  currentReadingText = data.reading;
  document.getElementById('aiOutput').innerText = currentReadingText;
  speakText();
}

function speakText() {
  if (!currentReadingText || !('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const cleanText = currentReadingText.replace(/[#*【】✨🔮💼💰💕🚀🧬🌙🌱🐾🍖✦👗🎨🚫🌿🥗🧘‍♀️🍵]/g, '');
  const utter = new SpeechSynthesisUtterance(cleanText);
  utter.lang = 'zh-TW'; utter.rate = 0.96;
  window.speechSynthesis.speak(utter);
}

function stopSpeak() { if ('speechSynthesis' in window) window.speechSynthesis.cancel(); }
