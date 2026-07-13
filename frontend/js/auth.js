/**
 * Auth module for Fire Detection Dashboard
 * Loads logged-in user info, handles logout, shows registered users list
 */

document.addEventListener('DOMContentLoaded', () => {
    loadCurrentUser();
    loadRegisteredUsers();
    setInterval(loadRegisteredUsers, 15000); // refresh every 15s
});

// ================================================================
//  Load current logged-in user → show in header
// ================================================================
async function loadCurrentUser() {
    try {
        const res = await fetch('/api/auth/me');
        const data = await res.json();

        if (data.logged_in && data.user) {
            const user = data.user;
            const badge = document.getElementById('userBadge');
            const avatar = document.getElementById('userAvatar');
            const nameEl = document.getElementById('userNameDisplay');
            const emailEl = document.getElementById('userEmailDisplay');

            if (badge)  badge.style.display = 'flex';
            if (avatar) avatar.textContent = user.name ? user.name[0].toUpperCase() : '?';
            if (nameEl) nameEl.textContent = user.name || 'User';
            if (emailEl) emailEl.textContent = `${user.email}  ·  ${user.phone}`;
        }
    } catch (e) {
        console.warn('Could not load user info:', e.message);
    }
}

// ================================================================
//  Logout
// ================================================================
async function logoutUser() {
    if (!confirm('Logout from Fire Detection Dashboard?')) return;
    try {
        await fetch('/api/auth/logout', { method: 'POST' });
    } catch (e) { /* ignore */ }
    window.location.href = '/login';
}

// ================================================================
//  Load registered users → show alert recipients panel
// ================================================================
async function loadRegisteredUsers() {
    try {
        const res = await fetch('/api/users');
        if (res.status === 401) return; // not logged in
        const data = await res.json();

        const listEl = document.getElementById('usersList');
        const countEl = document.getElementById('usersCountBadge');
        if (!listEl) return;

        const users = data.users || [];
        if (countEl) {
            countEl.textContent = `${users.length} user${users.length !== 1 ? 's' : ''}`;
        }

        if (users.length === 0) {
            listEl.innerHTML = '<p class="empty-message">No users registered yet</p>';
            return;
        }

        listEl.innerHTML = users.map(u => `
            <div class="user-item" id="user-row-${u.id}">
                <div class="user-item-avatar">${u.name ? u.name[0].toUpperCase() : '?'}</div>
                <div class="user-item-info">
                    <span class="user-item-name">${escapeHtml(u.name)}</span>
                    <span class="user-item-contact">📧 ${escapeHtml(u.email)}</span>
                    <span class="user-item-contact">📱 ${escapeHtml(u.phone)}</span>
                </div>
                <button class="user-item-delete" onclick="removeUser(${u.id}, '${escapeHtml(u.name)}')" title="Remove user">✕</button>
            </div>
        `).join('');
    } catch (e) {
        console.warn('Could not load users:', e.message);
    }
}

// ================================================================
//  Remove a registered user
// ================================================================
async function removeUser(userId, name) {
    if (!confirm(`Remove "${name}" from alert recipients?`)) return;
    try {
        const res = await fetch(`/api/users/${userId}`, { method: 'DELETE' });
        if (res.ok) {
            const row = document.getElementById(`user-row-${userId}`);
            if (row) {
                row.style.opacity = '0';
                row.style.transition = 'opacity 0.3s';
                setTimeout(() => loadRegisteredUsers(), 350);
            }
        }
    } catch (e) {
        alert('Failed to remove user: ' + e.message);
    }
}

// ================================================================
//  Utility
// ================================================================
function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
