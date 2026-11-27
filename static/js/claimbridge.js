// ClaimBridge client-side helpers

window.ClaimBridge = {
  getToken: function() {
    return localStorage.getItem('cb_access');
  },
  setToken: function(access, refresh) {
    localStorage.setItem('cb_access', access);
    localStorage.setItem('cb_refresh', refresh);
  },
  clearToken: function() {
    localStorage.removeItem('cb_access');
    localStorage.removeItem('cb_refresh');
  },
  apiHeaders: function(json = true) {
    const h = {'Authorization': 'Bearer ' + this.getToken()};
    if (json) h['Content-Type'] = 'application/json';
    return h;
  },
  api: async function(path, options = {}) {
    options.headers = {...this.apiHeaders(), ...(options.headers || {})};
    const r = await fetch(path, options);
    if (r.status === 401) {
      // Try refresh
      const refreshed = await this.refreshToken();
      if (refreshed) {
        options.headers = {...this.apiHeaders(), ...(options.headers || {})};
        return fetch(path, options);
      }
      this.clearToken();
      window.location.href = '/accounts/login/';
      throw new Error('Authentication expired');
    }
    return r;
  },
  refreshToken: async function() {
    const refresh = localStorage.getItem('cb_refresh');
    if (!refresh) return false;
    try {
      const r = await fetch('/api/auth/refresh', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({refresh})
      });
      if (!r.ok) return false;
      const d = await r.json();
      this.setToken(d.access, d.refresh);
      return true;
    } catch { return false; }
  },
  formatINR: function(amount) {
    return '₹' + Number(amount || 0).toLocaleString('en-IN');
  },
  formatDate: function(dateStr) {
    if (!dateStr) return '—';
    return new Date(dateStr).toLocaleDateString('en-IN');
  },
  formatDateTime: function(dateStr) {
    if (!dateStr) return '—';
    return new Date(dateStr).toLocaleString('en-IN');
  },
  // HTMX helper
  htmxGet: function(target, url) {
    if (window.htmx) {
      htmx.ajax('GET', url, {target: target});
    } else {
      fetch(url, {headers: this.apiHeaders(false)}).then(r => r.text()).then(html => {
        document.querySelector(target).innerHTML = html;
      });
    }
  }
};

// Redirect to login if no token on protected pages
// Exception: /portal/onboard/ — accessible without auth (user is creating their account)
(function() {
  const protectedPaths = ['/portal/', '/cms/'];
  const publicSubPaths = ['/portal/onboard'];
  const current = window.location.pathname;
  if (publicSubPaths.some(p => current.startsWith(p))) return;
  if (protectedPaths.some(p => current.startsWith(p)) && !current.includes('/login')) {
    if (!ClaimBridge.getToken()) {
      window.location.href = '/accounts/login/';
    }
  }
})();
