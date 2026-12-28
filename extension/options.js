// EoSim Browser Extension — Settings Page Script

chrome.storage.local.get(['apiBase','apiKey','lang','notifications'], (data) => {
  if (data.apiBase) document.getElementById('apiBase').value = data.apiBase;
  if (data.apiKey) document.getElementById('apiKey').value = data.apiKey;
  if (data.lang) document.getElementById('lang').value = data.lang;
  document.getElementById('notifs').checked = data.notifications !== false;
});

function save() {
  chrome.storage.local.set({
    apiBase: document.getElementById('apiBase').value,
    apiKey: document.getElementById('apiKey').value,
    lang: document.getElementById('lang').value,
    notifications: document.getElementById('notifs').checked,
  }, () => {
    const msg = document.getElementById('savedMsg');
    msg.style.display = 'inline';
    setTimeout(() => msg.style.display = 'none', 2000);
  });
}

document.getElementById('saveBtn').addEventListener('click', save);
