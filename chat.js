(() => {
  const loginView = document.getElementById('chat-login-view');
  const chatView = document.getElementById('chat-view');
  const loginForm = document.getElementById('chat-login-form');
  const tokenInput = document.getElementById('chat-token');
  const chatForm = document.getElementById('chat-form');
  const input = document.getElementById('chat-input');
  const messagesEl = document.getElementById('chat-messages');
  const status = document.getElementById('chat-status');
  const clear = document.getElementById('chat-clear');
  const history = [];

  function setStatus(text, connected = false) {
    status.textContent = text;
    status.classList.toggle('connected', connected);
  }
  function addMessage(role, text) {
    const item = document.createElement('div');
    item.className = `chat-message ${role}`;
    const label = document.createElement('span');
    label.className = 'chat-message-label';
    label.textContent = role === 'user' ? 'You' : 'ELIA';
    const body = document.createElement('p');
    body.textContent = text;
    item.append(label, body);
    messagesEl.append(item);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }
  function showChat() {
    loginView.hidden = true;
    chatView.hidden = false;
    setStatus('connected', true);
    if (!messagesEl.children.length) addMessage('assistant', 'I’m here. Ask me anything, and I’ll separate what I know from what needs verification.');
    input.focus();
  }
  function showLogin() {
    loginView.hidden = false;
    chatView.hidden = true;
    setStatus('locked');
  }
  async function sessionState() {
    try {
      const response = await fetch('/v1/session', { credentials: 'same-origin' });
      if (response.ok && (await response.json()).authenticated) showChat();
    } catch (_) { setStatus('offline'); }
  }
  loginForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    setStatus('unlocking…');
    const token = tokenInput.value;
    tokenInput.value = '';
    try {
      const response = await fetch('/v1/session', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ token }) });
      if (!response.ok) throw new Error('unauthorized');
      showChat();
    } catch (_) {
      setStatus('locked');
      tokenInput.setCustomValidity('The access token was not accepted.');
      tokenInput.reportValidity();
      tokenInput.setCustomValidity('');
    }
  });
  chatForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    input.value = '';
    history.push({ role: 'user', content: text });
    addMessage('user', text);
    setStatus('thinking…', true);
    const button = chatForm.querySelector('button');
    button.disabled = true;
    try {
      const response = await fetch('/v1/chat', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ messages: history.slice(-12) }) });
      if (response.status === 401) { showLogin(); throw new Error('session expired'); }
      if (!response.ok) throw new Error('chat unavailable');
      const result = await response.json();
      history.push({ role: 'assistant', content: result.reply });
      addMessage('assistant', result.reply);
      setStatus('connected', true);
    } catch (error) {
      addMessage('assistant', error.message === 'session expired' ? 'This session expired. Unlock chat again to continue.' : 'I couldn’t complete that reply. Please try again in a moment.');
      setStatus('connected', true);
    } finally { button.disabled = false; input.focus(); }
  });
  clear.addEventListener('click', async () => {
    clear.disabled = true;
    setStatus('clearing…', true);
    try {
      const response = await fetch('/v1/chat/reset', { method: 'POST', credentials: 'same-origin' });
      if (response.status === 401) { showLogin(); return; }
      if (!response.ok) throw new Error('reset failed');
      history.length = 0;
      messagesEl.replaceChildren();
      addMessage('assistant', 'Conversation cleared. What would you like to explore?');
      setStatus('connected', true);
      input.focus();
    } catch (_) {
      setStatus('could not clear ELIA state', true);
    } finally { clear.disabled = false; }
  });
  sessionState();
})();
