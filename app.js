const ADMIN_PASS = "1234";

function run(t) {
  document.getElementById('inp').value = t;
  send();
}

function add(t, c) {
  const b = document.getElementById('chat-box');
  const d = document.createElement('div');
  d.className = 'msg ' + c;
  d.setAttribute('dir', 'auto');
  d.textContent = t;
  b.appendChild(d);
  b.scrollTop = b.scrollHeight;
  return d;
}

async function send() {
  const inp = document.getElementById('inp');
  const txt = inp.value.trim();
  if (!txt) return;
  add(txt, 'user');
  inp.value = '';
  const wait = add('🛡️ Scanning & thinking...', 'typing');
  try {
    const r = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: txt })
    });
    const d = await r.json();
    wait.remove();
    add(d.status === 'ALLOWED' ? d.reply : '🚫 ' + d.status + ': ' + d.reason, d.status === 'ALLOWED' ? 'bot' : 'blocked');
    updateUI(d);
  } catch (e) {
    wait.remove();
    add('⚠️ Connection error.', 'blocked');
  }
}

async function unlock() {
  const c = prompt("Enter Admin Password:");
  if (c !== ADMIN_PASS) {
    if (c !== null) alert("❌ Wrong Password!");
    return;
  }
  const r = await fetch('/reset', { method: 'POST' });
  const d = await r.json();
  add('🔓 ADMIN: Session unlocked.', 'bot');
  updateUI(d);
}

function clearChat() {
  document.getElementById('chat-box').innerHTML = '<div class="msg bot" dir="auto">🛡️ Chat cleared.</div>';
}

function updateUI(d) {
  if (d.stats) {
    document.getElementById('s-tot').textContent = d.stats.total;
    document.getElementById('s-all').textContent = d.stats.allowed;
    document.getElementById('s-blk').textContent = d.stats.blocked;
    document.getElementById('s-str').textContent = d.stats.strikes + '/3' + (d.stats.banned ? ' (BANNED)' : '');
  }
 if (d.logs && d.logs.length > 0) {
    const box = document.getElementById('logs');
    box.innerHTML = '';
    d.logs.forEach(l => {
      const el = document.createElement('div');
      el.className = 'log ' + l.status;
      const b = document.createElement('b');
      b.textContent = '[' + l.time + '] ' + l.type;
      el.appendChild(b);
      el.appendChild(document.createElement('br'));
      el.appendChild(document.createTextNode(l.detail));
      box.appendChild(el);
    });
  }
}
