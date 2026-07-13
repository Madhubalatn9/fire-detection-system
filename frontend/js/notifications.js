/**
 * Notification Settings Panel — Fire Detection System
 * Manages email/SMS alert configuration via /api/notifications/* endpoints
 */

// ================================================================
//  Load status on page ready & poll every 10 seconds
// ================================================================

document.addEventListener('DOMContentLoaded', () => {
    loadNotificationStatus();
    loadRecipientPreviews();
    setInterval(loadNotificationStatus, 10000);
    setInterval(loadRecipientPreviews, 15000);

    // SMS provider toggle
    const providerSelect = document.getElementById('smsProviderSelect');
    if (providerSelect) {
        providerSelect.addEventListener('change', () => {
            toggleSmsProviderFields(providerSelect.value);
        });
    }
});

// ================================================================
//  Load current status from backend & populate UI
// ================================================================

async function loadNotificationStatus() {
    try {
        const res = await fetch('/api/notifications/status');
        if (!res.ok) return;
        const data = await res.json();
        applyStatusToUI(data);
    } catch (e) {
        // backend not running yet — silently ignore
    }
}

function applyStatusToUI(data) {
    // Checkboxes
    setCheck('emailEnabledChk', data.email_enabled);

    // Cooldown / alert level
    setVal('cooldownInput', data.cooldown_minutes);
    const lvlSelect = document.getElementById('alertLevelSelect');
    if (lvlSelect && data.alert_on_levels) {
        lvlSelect.value = data.alert_on_levels.join(',');
    }

    // SMTP status bar
    const smtpIcon   = document.getElementById('notifSmtpIcon');
    const smtpStatus = document.getElementById('notifSmtpStatus');
    const smtpBar    = document.getElementById('notifSmtpBar');
    if (smtpStatus && smtpIcon && smtpBar) {
        if (data.smtp_configured) {
            smtpIcon.textContent = '✅';
            smtpStatus.textContent = 'Configured (' + data.smtp_sender + ')';
            smtpBar.style.borderColor = 'rgba(0,200,80,0.3)';
            smtpBar.style.background  = 'rgba(0,200,80,0.05)';
        } else {
            smtpIcon.textContent = '⚠️';
            smtpStatus.textContent = 'Not configured — edit .env file and set NOTIFY_SMTP_USER and NOTIFY_SMTP_PASSWORD';
            smtpBar.style.borderColor = 'rgba(255,170,0,0.4)';
            smtpBar.style.background  = 'rgba(255,170,0,0.06)';
        }
    }

    // Status badge
    const badge = document.getElementById('notifStatusBadge');
    if (badge) {
        const active = data.email_enabled || data.sms_enabled;
        badge.textContent = active ? 'ON' : 'OFF';
        badge.className = 'notif-status-badge ' + (active ? 'notif-on' : 'notif-off');
    }

    // Last sent / cooldown
    const lastSentEl = document.getElementById('notifLastSent');
    if (lastSentEl) lastSentEl.textContent = data.last_sent || 'Never';

    const cooldownEl = document.getElementById('notifCooldown');
    if (cooldownEl) {
        const secs = data.cooldown_remaining_seconds || 0;
        cooldownEl.textContent = secs > 0 ? formatCooldown(secs) : 'Ready ✅';
        cooldownEl.style.color = secs > 0 ? '#ffaa00' : '#66ff66';
    }

    // Recipient previews
    renderNotifLog(data.recent_log || []);
}

// ================================================================
//  Save settings to backend
// ================================================================

async function saveNotificationSettings() {
    const btn = document.getElementById('saveNotifBtn');
    btn.disabled = true;
    btn.textContent = 'Saving…';

    const carrierSuffix = document.getElementById('gatewayCarrierSelect')?.value || '@sms.true.th';

    // Only send email-related settings — SMS removed
    const payload = {
        email_enabled:    document.getElementById('emailEnabledChk')?.checked || false,
        sms_enabled:      false,
        cooldown_minutes: parseFloat(document.getElementById('cooldownInput')?.value) || 5,
        alert_on_levels:  (document.getElementById('alertLevelSelect')?.value || 'CRITICAL').split(','),
    };

    try {
        const res = await fetch('/api/notifications/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        const data = await res.json();

        if (res.ok && data.status === 'settings_updated') {
            showNotifToast('✅ Settings saved successfully!', 'success');
            applyStatusToUI(data.current);
        } else {
            showNotifToast('❌ ' + (data.error || 'Save failed'), 'error');
        }
    } catch (e) {
        showNotifToast('❌ Network error: ' + e.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '💾 Save Settings';
    }
}

// ================================================================
//  Send test alert
// ================================================================

async function sendTestAlert() {
    const btn = document.getElementById('testNotifBtn');
    btn.disabled = true;
    btn.textContent = '⏳ Sending…';

    // Save current settings first
    await saveNotificationSettings();

    try {
        const res = await fetch('/api/notifications/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({}),  // recipients auto-taken from registered users
        });
        const data = await res.json();

        if (res.ok) {
            const r = data.result || {};
            const emailOk  = r.email_sent ? '📧✅' : '📧❌';
            const smsOk    = r.sms_sent   ? '📱✅' : '📱❌';
            const errors   = (r.errors || []).join(' | ');
            const msg = `Test sent! ${emailOk} Email  ${smsOk} SMS${errors ? '\n⚠ ' + errors : ''}`;
            showNotifToast(msg, r.errors?.length ? 'warn' : 'success');
            loadNotificationStatus();
        } else {
            showNotifToast('❌ ' + (data.error || 'Test failed'), 'error');
        }
    } catch (e) {
        showNotifToast('❌ Network error: ' + e.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '🧪 Send Test Alert';
    }
}

// ================================================================
//  Toggle Twilio / Gateway fields
// ================================================================

function toggleSmsProviderFields(provider) {
    const twilioDiv  = document.getElementById('twilioFields');
    const gatewayDiv = document.getElementById('gatewayFields');
    if (!twilioDiv || !gatewayDiv) return;
    if (provider === 'twilio') {
        twilioDiv.style.display  = 'block';
        gatewayDiv.style.display = 'none';
    } else {
        twilioDiv.style.display  = 'none';
        gatewayDiv.style.display = 'block';
    }
}

function updateGatewayHint() {
    const sel = document.getElementById('gatewayCarrierSelect');
    const hint = document.getElementById('gatewayHintText');
    if (!sel || !hint) return;
    const map = {
        '@sms.true.th':      'TrueMove H: phone number + @sms.true.th',
        '@mms.ais.th':       'AIS: phone number + @mms.ais.th',
        '@sms.dtac.co.th':   'DTAC: phone number + @sms.dtac.co.th',
    };
    hint.textContent = (map[sel.value] || '') + ' — uses Gmail above, no extra account!';
}

// ================================================================
//  Load registered users into recipient preview sections
// ================================================================

async function loadRecipientPreviews() {
    try {
        const res = await fetch('/api/auth/me');
        if (!res.ok) return;
        const data = await res.json();
        
        const emailEl = document.getElementById('notifEmailRecipients');
        if (emailEl) {
            if (!data.logged_in || !data.user) {
                emailEl.innerHTML = '<span class="notif-no-recipients">Please login to see recipient</span>';
            } else {
                const u = data.user;
                emailEl.innerHTML = `
                    <div class="notif-recipient-chip current-active">
                        📧 ${escHtml(u.email)} 
                        <span>(Dynamic: ${escHtml(u.name)})</span>
                    </div>
                `;
            }
        }
    } catch (e) { /* silently ignore */ }
}

function escHtml(s) {
    return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

// ================================================================
//  Render log
// ================================================================

function renderNotifLog(log) {
    const logEl = document.getElementById('notifLog');
    if (!logEl) return;

    if (!log || log.length === 0) {
        logEl.innerHTML = '<span class="notif-log-empty">No notifications sent yet</span>';
        return;
    }

    logEl.innerHTML = [...log].reverse().map(entry => {
        const emailIcon = entry.email_sent ? '📧✅' : '📧❌';
        const smsIcon   = entry.sms_sent   ? '📱✅' : '📱❌';
        const errStr    = (entry.errors || []).join(' | ');
        const levelClass = entry.alert_level === 'CRITICAL' ? 'notif-log-critical' : 'notif-log-warning';
        return `
        <div class="notif-log-item ${levelClass}">
          <span class="notif-log-time">${entry.timestamp}</span>
          <span class="notif-log-level">${entry.alert_level}</span>
          <span class="notif-log-icons">${emailIcon} ${smsIcon}</span>
          ${errStr ? `<span class="notif-log-err">${errStr}</span>` : ''}
        </div>`;
    }).join('');
}

// ================================================================
//  Helper utilities
// ================================================================

function setCheck(id, val) {
    const el = document.getElementById(id);
    if (el) el.checked = !!val;
}

function setVal(id, val) {
    const el = document.getElementById(id);
    if (el && document.activeElement !== el && val !== undefined && val !== null) {
        el.value = val;
    }
}

function formatCooldown(secs) {
    const m = Math.floor(secs / 60);
    const s = secs % 60;
    return m > 0 ? `${m}m ${s}s` : `${s}s`;
}

function showNotifToast(msg, type = 'success') {
    const toast = document.getElementById('notifToast');
    if (!toast) return;

    toast.textContent = msg;
    toast.className = 'notif-toast notif-toast-' + type;
    toast.style.display = 'block';

    clearTimeout(toast._hideTimer);
    toast._hideTimer = setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => { toast.style.display = 'none'; toast.style.opacity = '1'; }, 400);
    }, 4000);
}
