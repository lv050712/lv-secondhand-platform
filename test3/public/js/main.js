const store = { user: { id: 1, name: '张三', campus: '北校区', avatar: 'img/avatar1.svg' } };

function showToast(message, duration) {
    duration = duration || 2000;
    var existing = document.getElementById('toast-container');
    if (existing) existing.remove();
    var container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'fixed bottom-20 left-1/2 transform -translate-x-1/2 z-50 toast-enter';
    container.innerHTML = '<div class="bg-gray-800 text-white px-6 py-3 rounded-full shadow-lg text-sm font-medium">' + message + '</div>';
    document.body.appendChild(container);
    setTimeout(function() {
        container.style.opacity = '0';
        container.style.transform = 'translate(-50%, 20px)';
        container.style.transition = 'all 0.3s ease-in';
        setTimeout(function() { container.remove(); }, 300);
    }, duration);
}

var delay = function(ms) { return new Promise(function(resolve) { setTimeout(resolve, ms); }); };

function goBack() { window.history.back(); }

function getUserInfo() {
    try { return JSON.parse(localStorage.getItem('userInfo')); } catch (e) { return null; }
}

function getLocalImage(category) {
    var map = { '\u6559\u6750': 'img/book.svg', '\u6570\u7801': 'img/digital.svg', '\u751f\u6d3b': 'img/life.svg', '\u7f8e\u5986': 'img/beauty.svg', '\u670d\u9970': 'img/life.svg', '\u5176\u4ed6': 'img/placeholder.svg' };
    return map[category] || 'img/placeholder.svg';
}

function getAvatarUrl(url) {
    if (!url) return 'img/avatar1.svg';
    if (url.startsWith('/') || url.startsWith('img/')) return url;
    if (url.startsWith('http')) return 'img/avatar1.svg';
    return url;
}

function formatBeijingTime(isoStr, fmt) {
    if (!isoStr) return '';
    try {
        var d = new Date(isoStr);
        if (fmt === 'date') return d.toLocaleDateString('zh-CN', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' });
        if (fmt === 'time') return d.toLocaleTimeString('zh-CN', { timeZone: 'Asia/Shanghai', hour: '2-digit', minute: '2-digit' });
        if (fmt === 'short') return d.toLocaleDateString('zh-CN', { timeZone: 'Asia/Shanghai', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' });
        return d.toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' });
    } catch (e) { return isoStr; }
}

function formatRelativeTime(isoStr) {
    if (!isoStr) return '';
    try {
        var d = new Date(isoStr);
        var now = new Date();
        var diff = Math.floor((now - d) / 1000);
        if (diff < 60) return '刚刚';
        if (diff < 3600) return Math.floor(diff / 60) + '分钟前';
        if (diff < 86400) return Math.floor(diff / 3600) + '小时前';
        if (diff < 604800) return Math.floor(diff / 86400) + '天前';
        return formatBeijingTime(isoStr, 'date');
    } catch (e) { return isoStr; }
}

function updateNavbarUser() {
    var userInfo = getUserInfo();
    var nameEl = document.getElementById('nav-username');
    var avatarEl = document.getElementById('nav-avatar');
    var loginBtn = document.getElementById('nav-login-btn');
    var userArea = document.getElementById('nav-user-area');

    if (userInfo) {
        if (nameEl) nameEl.textContent = userInfo.username;
        if (avatarEl) {
            avatarEl.src = getAvatarUrl(userInfo.avatar_url);
            avatarEl.classList.remove('hidden');
        }
        if (loginBtn) loginBtn.classList.add('hidden');
        if (userArea) userArea.classList.remove('hidden');
    } else {
        if (nameEl) nameEl.textContent = '';
        if (avatarEl) avatarEl.classList.add('hidden');
        if (loginBtn) loginBtn.classList.remove('hidden');
        if (userArea) userArea.classList.add('hidden');
    }
}

function getCategoryTag(category) {
    var colors = { '\u6559\u6750': 'bg-orange-100 text-orange-600', '\u6570\u7801': 'bg-blue-100 text-blue-600', '\u751f\u6d3b': 'bg-green-100 text-green-600', '\u7f8e\u5986': 'bg-pink-100 text-pink-600', '\u670d\u9970': 'bg-purple-100 text-purple-600', '\u5176\u4ed6': 'bg-gray-100 text-gray-600' };
    var cls = colors[category] || colors['\u5176\u4ed6'];
    return '<span class="' + cls + ' text-[10px] px-1.5 py-0.5 rounded font-medium">' + category + '</span>';
}

function apiFetch(url, options) {
    options = options || {};
    options.credentials = 'include';
    return fetch(url, options).then(function(resp) {
        if (resp.status === 401) {
            localStorage.removeItem('userInfo');
            localStorage.removeItem('token');
            return resp.json().then(function(data) {
                return { __unauthorized: true, status: 401, data: data };
            }).catch(function() {
                return { __unauthorized: true, status: 401, data: { code: 401, message: '\u8bf7\u5148\u767b\u5f55' } };
            });
        }
        return resp.json().then(function(data) {
            return { __unauthorized: false, status: resp.status, data: data };
        });
    });
}

function showLoginPrompt(containerId) {
    var el = document.getElementById(containerId);
    if (el) {
        el.innerHTML = '<div class="text-center py-16"><i class="bi bi-lock text-5xl text-gray-300 block mb-3"></i><p class="text-sm text-gray-400 mb-3">\u8bf7\u5148\u767b\u5f55\u540e\u67e5\u770b</p><a href="/login.html" class="inline-block bg-primary text-white px-6 py-2 rounded-full text-sm font-medium hover:bg-sky-600 transition-colors">\u53bb\u767b\u5f55</a></div>';
    }
}

document.addEventListener('DOMContentLoaded', updateNavbarUser);
