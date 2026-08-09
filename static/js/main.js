// Global JavaScript for Online Quiz Maker

document.addEventListener('DOMContentLoaded', () => {
  // Session Re-entry Guard:
  // If the server has a cookie from a previous session, but this browser tab/visit has no active session flag
  // (e.g. user closed tab/browser, navigated away and came back), clear the server session and reload to logged-out state.
  const isServerLoggedIn = document.body.getAttribute('data-logged-in') === 'true';
  const hasClientSession = sessionStorage.getItem('quiz_auth_active') === '1';

  if (isServerLoggedIn && !hasClientSession) {
    fetch('/api/clear-session', { method: 'POST' }).then(() => {
      window.location.reload();
    });
    return;
  }

  if (!isServerLoggedIn) {
    sessionStorage.removeItem('quiz_auth_active');
  }

  // Theme Toggle
  const themeToggleBtn = document.getElementById('themeToggleBtn');
  const currentTheme = localStorage.getItem('theme') || 'dark';

  if (currentTheme === 'light') {
    document.documentElement.setAttribute('data-theme', 'light');
    if (themeToggleBtn) themeToggleBtn.innerHTML = '🌙';
  } else {
    document.documentElement.removeAttribute('data-theme');
    if (themeToggleBtn) themeToggleBtn.innerHTML = '☀️';
  }

  if (themeToggleBtn) {
    themeToggleBtn.addEventListener('click', () => {
      const isLight = document.documentElement.getAttribute('data-theme') === 'light';
      if (isLight) {
        document.documentElement.removeAttribute('data-theme');
        localStorage.setItem('theme', 'dark');
        themeToggleBtn.innerHTML = '☀️';
      } else {
        document.documentElement.setAttribute('data-theme', 'light');
        localStorage.setItem('theme', 'light');
        themeToggleBtn.innerHTML = '🌙';
      }
    });
  }

  // Mobile Menu Toggle
  const mobileMenuBtn = document.getElementById('mobileMenuBtn');
  const navLinks = document.getElementById('navLinks');
  if (mobileMenuBtn && navLinks) {
    mobileMenuBtn.addEventListener('click', () => {
      navLinks.classList.toggle('active');
    });
  }

  // Auto-close alerts after 5 seconds
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(alert => {
    setTimeout(() => {
      alert.style.opacity = '0';
      alert.style.transition = 'opacity 0.5s ease';
      setTimeout(() => alert.remove(), 500);
    }, 5000);
  });

  // Password Visibility Toggle
  const toggleBtns = document.querySelectorAll('.password-toggle-btn');
  toggleBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const targetId = btn.getAttribute('data-target');
      const input = document.getElementById(targetId);
      if (!input) return;

      const icon = btn.querySelector('i');
      if (input.type === 'password') {
        input.type = 'text';
        if (icon) {
          icon.classList.remove('fa-eye');
          icon.classList.add('fa-eye-slash');
        }
        btn.setAttribute('aria-label', 'Hide password');
        btn.setAttribute('title', 'Hide password');
      } else {
        input.type = 'password';
        if (icon) {
          icon.classList.remove('fa-eye-slash');
          icon.classList.add('fa-eye');
        }
        btn.setAttribute('aria-label', 'Show password');
        btn.setAttribute('title', 'Show password');
      }
    });
  });
});

function togglePasswordVisibility(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const icon = btn.querySelector('i');
  if (input.type === 'password') {
    input.type = 'text';
    if (icon) {
      icon.classList.remove('fa-eye');
      icon.classList.add('fa-eye-slash');
    }
  } else {
    input.type = 'password';
    if (icon) {
      icon.classList.remove('fa-eye-slash');
      icon.classList.add('fa-eye');
    }
  }
}

// Force reload on browser history traversal (back/forward) to prevent stale cached auth states
window.addEventListener('pageshow', (event) => {
  if (event.persisted) {
    window.location.reload();
  }
});

// Auth Required Modal Popup Handlers
function openAuthModal(targetUrl, customMessage) {
  const modal = document.getElementById('authRequiredModal');
  const loginBtn = document.getElementById('authModalLoginBtn');
  const descEl = document.getElementById('authModalMessage');

  if (modal) {
    if (customMessage && descEl) {
      descEl.innerText = customMessage;
    }
    if (loginBtn && targetUrl) {
      loginBtn.href = `/login?next=${encodeURIComponent(targetUrl)}`;
    }
    modal.style.display = 'flex';
  }
}

function closeAuthModal() {
  const modal = document.getElementById('authRequiredModal');
  if (modal) {
    modal.style.display = 'none';
  }
}

// Global click listener for auth triggers (data-auth-target)
document.addEventListener('click', (e) => {
  const trigger = e.target.closest('.auth-trigger');
  if (trigger) {
    e.preventDefault();
    const targetUrl = trigger.getAttribute('data-auth-target') || '/login';
    const msg = trigger.getAttribute('data-auth-msg') || 'Please log in into your account first.';
    openAuthModal(targetUrl, msg);
    return;
  }

  const modal = document.getElementById('authRequiredModal');
  if (modal && e.target === modal) {
    closeAuthModal();
  }
});

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    closeAuthModal();
  }
});
