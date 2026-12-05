// Shared Two-Factor Authentication (Authenticator App / Email 2FA) Settings Controller

let _totpRole = null;
let _totpUserId = null;

function initTotpSettings(role, userId) {
    _totpRole = role;
    _totpUserId = parseInt(userId, 10);
    if (!_totpRole || !_totpUserId) return;
    loadTotpStatus();
}

function showTotpAlert(msg, type = 'success') {
    const box = document.getElementById('totp-alert');
    if (!box) return;
    box.className = `alert alert-${type}`;
    box.textContent = msg;
    box.classList.remove('hidden');
}

async function loadTotpStatus() {
    const badge = document.getElementById('totp-status-badge');
    const enableBtn = document.getElementById('btn-totp-setup');
    const disableBtn = document.getElementById('btn-totp-disable');

    try {
        const res = await signedFetch(`/api/2fa/status?role=${encodeURIComponent(_totpRole)}&user_id=${_totpUserId}`);
        if (!res.ok) return;
        const data = await res.json();

        if (data.totp_enabled) {
            badge.className = 'badge badge-completed';
            badge.textContent = 'Authenticator App Active';
            enableBtn.textContent = '↻ Reset Authenticator QR';
            disableBtn.classList.remove('hidden');
        } else {
            badge.className = 'badge badge-inprogress';
            badge.textContent = 'Using Email 2FA (Authenticator Off)';
            enableBtn.textContent = '📱 Setup Authenticator App (QR)';
            disableBtn.classList.add('hidden');
        }
    } catch (err) {
        console.error('Failed to load 2FA status:', err);
    }
}

async function startTotpSetup() {
    const setupBox = document.getElementById('totp-setup-panel');
    const btn = document.getElementById('btn-totp-setup');
    btn.disabled = true;

    try {
        const res = await signedFetch('/api/2fa/totp/setup', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ role: _totpRole, user_id: _totpUserId })
        });
        const data = await res.json();
        if (!res.ok) {
            showTotpAlert(data.detail || 'Could not initiate Authenticator setup.', 'danger');
            return;
        }

        document.getElementById('totp-qr-img').src = data.qr_image;
        document.getElementById('totp-manual-secret').textContent = data.secret;
        document.getElementById('totp-confirm-code').value = '';
        setupBox.classList.remove('hidden');
        showTotpAlert(data.message, 'success');
    } catch (err) {
        showTotpAlert('Network error starting Authenticator setup.', 'danger');
    } finally {
        btn.disabled = false;
    }
}

async function confirmTotpSetup(e) {
    e.preventDefault();
    const code = document.getElementById('totp-confirm-code').value.trim();
    const btn = document.getElementById('btn-totp-confirm');
    btn.disabled = true;

    try {
        const res = await signedFetch('/api/2fa/totp/confirm', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ role: _totpRole, user_id: _totpUserId, totp_code: code })
        });
        const data = await res.json();
        if (!res.ok) {
            showTotpAlert(data.detail || 'Invalid 6-digit code.', 'danger');
            return;
        }

        document.getElementById('totp-setup-panel').classList.add('hidden');
        showTotpAlert(data.message, 'success');
        await loadTotpStatus();
    } catch (err) {
        showTotpAlert('Network error confirming Authenticator setup.', 'danger');
    } finally {
        btn.disabled = false;
    }
}

async function disableTotpSetup() {
    const btn = document.getElementById('btn-totp-disable');
    btn.disabled = true;

    try {
        const res = await signedFetch('/api/2fa/totp/disable', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ role: _totpRole, user_id: _totpUserId })
        });
        const data = await res.json();
        if (!res.ok) {
            showTotpAlert(data.detail || 'Could not disable Authenticator.', 'danger');
            return;
        }

        document.getElementById('totp-setup-panel').classList.add('hidden');
        showTotpAlert(data.message, 'success');
        await loadTotpStatus();
    } catch (err) {
        showTotpAlert('Network error disabling Authenticator.', 'danger');
    } finally {
        btn.disabled = false;
    }
}

