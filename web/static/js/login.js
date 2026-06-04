/* ─── PARTICLE CANVAS ─── */
(function () {
  const canvas = document.getElementById("login-particles");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  let w, h, particles;

  const NEON_CYAN = "34, 211, 238";
  const NEON_PURPLE = "167, 139, 250";
  const NEON_GREEN = "52, 211, 153";

  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
  }

  class Particle {
    constructor() {
      this.reset();
    }
    reset() {
      this.x = Math.random() * w;
      this.y = Math.random() * h;
      this.vx = (Math.random() - 0.5) * 0.35;
      this.vy = (Math.random() - 0.5) * 0.35;
      this.r = Math.random() * 1.8 + 0.4;
      const colors = [NEON_CYAN, NEON_PURPLE, NEON_GREEN];
      this.color = colors[Math.floor(Math.random() * colors.length)];
      this.alpha = Math.random() * 0.4 + 0.1;
      this.alphaDir = Math.random() > 0.5 ? 1 : -1;
      this.alphaSpeed = Math.random() * 0.008 + 0.002;
    }
    update() {
      this.x += this.vx;
      this.y += this.vy;
      this.alpha += this.alphaSpeed * this.alphaDir;
      if (this.alpha <= 0.05 || this.alpha >= 0.5) {
        this.alphaDir *= -1;
      }
      if (this.x < 0 || this.x > w || this.y < 0 || this.y > h) {
        this.reset();
      }
    }
    draw() {
      ctx.beginPath();
      ctx.arc(this.x, this.y, this.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${this.color},${this.alpha})`;
      ctx.fill();
    }
  }

  /* Draw connecting lines between close particles */
  function drawLines() {
    const maxDist = 130;
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const dx = particles[i].x - particles[j].x;
        const dy = particles[i].y - particles[j].y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < maxDist) {
          const alpha = (1 - dist / maxDist) * 0.12;
          ctx.beginPath();
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.strokeStyle = `rgba(${NEON_CYAN},${alpha})`;
          ctx.lineWidth = 0.5;
          ctx.stroke();
        }
      }
    }
  }

  let animId;
  function loop() {
    ctx.clearRect(0, 0, w, h);
    particles.forEach((p) => {
      p.update();
      p.draw();
    });
    drawLines();
    animId = requestAnimationFrame(loop);
  }

  function init() {
    resize();
    const count = Math.min(Math.floor((w * h) / 14000), 80);
    particles = Array.from({ length: count }, () => new Particle());
    loop();
  }

  window.addEventListener("resize", () => {
    cancelAnimationFrame(animId);
    init();
  });

  init();
})();

/* ─── STAGGERED REVEAL FROM CSS DELAY ─── */
(function () {
  document.querySelectorAll(".anim-item").forEach((el) => {
    const delay = parseInt(el.dataset.delay || "0", 10);
    el.style.animationDelay = delay + "ms";
  });
  document.querySelectorAll(".feat-item").forEach((el, i) => {
    const baseDelay = parseInt(el.closest("ul")?.dataset.delay || "200", 10);
    const itemDelay = parseInt(el.dataset.delay || "0", 10);
    el.style.animationDelay = baseDelay + itemDelay + "ms";
  });
})();

/* ─── TYPING EFFECT FOR TAGLINE ─── */
(function () {
  const taglineText = document.querySelector(".tagline-text");
  if (!taglineText) return;

  const fullText =
    "Khai phá dữ liệu học sinh, dự đoán overall_score bằng machine learning và quản lý nhật ký học tập trên một dashboard thống nhất.";
  const speed = 35; // ms per character
  let charIndex = 0;

  function typeChar() {
    if (charIndex <= fullText.length) {
      taglineText.textContent = fullText.slice(0, charIndex);
      charIndex++;
      setTimeout(typeChar, speed);
    }
  }

  // Start typing after hero brand animation (~800ms)
  setTimeout(typeChar, 900);
})();

/* ─── COUNTER ANIMATION FOR STATS ─── */
(function () {
  const counters = document.querySelectorAll(".login-stat-value[data-count]");
  let started = false;

  function animateCounter(el) {
    const target = parseInt(el.dataset.count, 10);
    const suffix = el.dataset.suffix || "";
    const duration = 1400;
    const start = performance.now();

    function tick(now) {
      const elapsed = now - start;
      const progress = Math.min(elapsed / duration, 1);
      // Ease out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = Math.round(eased * target);

      el.textContent = current + suffix;
      el.classList.add("counting");

      if (progress < 1) {
        requestAnimationFrame(tick);
      } else {
        el.textContent = target + suffix;
        el.classList.remove("counting");
      }
    }

    requestAnimationFrame(tick);
  }

  function startCounters() {
    if (started) return;
    started = true;
    counters.forEach((el, i) => {
      setTimeout(() => animateCounter(el), 1200 + i * 180);
    });
  }

  // Start when page entrance completes
  setTimeout(startCounters, 400);
})();

/* ─── FLOATING LABEL INIT ─── */
(function () {
  document.querySelectorAll(".login-field").forEach((field) => {
    const input = field.querySelector("input");
    if (!input) return;

    // Pre-fill if value exists (e.g. browser autofill)
    if (input.value) {
      input.classList.add("has-value");
    }

    input.addEventListener("input", () => {
      field.classList.toggle("has-error", false);
      field.classList.remove("has-error");
    });
  });
})();

/* ─── TOAST WITH SLIDE-IN ANIMATION ─── */
function showLoginToast(message, type = "error") {
  const el = document.getElementById("login-toast");
  if (!el) return;
  el.textContent = message;
  el.className = `toast ${type}`;

  // Remove show class, force reflow, then add
  el.classList.remove("show");
  void el.offsetWidth;
  el.classList.add("show");

  // Auto-hide after 4s
  setTimeout(() => {
    el.classList.remove("show");
  }, 4000);
}

/* ─── INPUT VALIDATION ─── */
function validateForm(username, password) {
  let valid = true;

  const userField = document.querySelector('.login-field [name="username"]')?.closest(".login-field");
  const passField = document.querySelector('.login-field [name="password"]')?.closest(".login-field");
  const userError = userField?.querySelector(".field-error");
  const passError = passField?.querySelector(".field-error");

  if (!username.trim()) {
    if (userField) {
      userField.classList.add("has-error");
      userField.classList.remove("is-valid");
    }
    if (userError) userError.textContent = "Vui lòng nhập tên đăng nhập.";
    valid = false;
  } else {
    if (userField) {
      userField.classList.remove("has-error");
      userField.classList.add("is-valid");
    }
    if (userError) userError.textContent = "";
  }

  if (!password) {
    if (passField) {
      passField.classList.add("has-error");
      passField.classList.remove("is-valid");
    }
    if (passError) passError.textContent = "Vui lòng nhập mật khẩu.";
    valid = false;
  } else {
    if (passField) {
      passField.classList.remove("has-error");
      passField.classList.add("is-valid");
    }
    if (passError) passError.textContent = "";
  }

  return valid;
}

/* ─── CLEAR VALIDATION ERRORS ─── */
function clearValidation() {
  document.querySelectorAll(".login-field").forEach((field) => {
    field.classList.remove("has-error", "is-valid");
    const err = field.querySelector(".field-error");
    if (err) err.textContent = "";
  });
}

/* ─── BUTTON LOADING STATE ─── */
function setLoading(loading) {
  const btn = document.getElementById("login-submit");
  if (!btn) return;
  const label = btn.querySelector(".btn-label");
  const spinner = btn.querySelector(".btn-spinner");

  btn.disabled = loading;
  btn.classList.remove("success");
  label.classList.toggle("hidden", loading);
  spinner.classList.toggle("hidden", !loading);
}

/* ─── BUTTON SUCCESS STATE ─── */
function showButtonSuccess() {
  const btn = document.getElementById("login-submit");
  if (!btn) return;
  const label = btn.querySelector(".btn-label");
  const spinner = btn.querySelector(".btn-spinner");
  const success = btn.querySelector(".btn-success");

  btn.disabled = true;
  label.classList.add("hidden");
  spinner.classList.add("hidden");
  if (success) success.classList.remove("hidden");
  btn.classList.add("success");
}

/* ─── PASSWORD TOGGLE ─── */
document.getElementById("toggle-password")?.addEventListener("click", () => {
  const input = document.getElementById("login-password");
  const open = document.querySelector(".eye-open");
  const closed = document.querySelector(".eye-closed");
  if (!input) return;
  const show = input.type === "password";
  input.type = show ? "text" : "password";
  open?.classList.toggle("hidden", show);
  closed?.classList.toggle("hidden", !show);
});

/* ─── DEMO ACCOUNT FILL ─── */
document.querySelectorAll(".demo-account").forEach((btn) => {
  btn.addEventListener("click", () => {
    const form = document.getElementById("login-form");
    const username = form?.querySelector('[name="username"]');
    const password = form?.querySelector('[name="password"]');
    if (username) username.value = btn.dataset.username || "";
    if (password) password.value = btn.dataset.password || "";

    // Clear any validation errors
    clearValidation();

    // Focus username field
    username?.focus();
  });
});

/* ─── INPUT CLEAR ERROR ON FOCUS ─── */
document.querySelectorAll(".login-field input").forEach((input) => {
  input.addEventListener("focus", () => {
    const field = input.closest(".login-field");
    if (field) {
      field.classList.remove("has-error");
      const err = field.querySelector(".field-error");
      if (err) err.textContent = "";
    }
  });
});

/* ─── FORM SUBMIT ─── */
document.getElementById("login-form")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const fd = new FormData(form);
  const username = String(fd.get("username") || "").trim();
  const password = String(fd.get("password") || "");

  // Validate
  if (!validateForm(username, password)) {
    // Shake the form card
    const card = document.querySelector(".login-card");
    if (card) {
      card.classList.remove("shake");
      void card.offsetWidth;
      card.classList.add("shake");
      setTimeout(() => card.classList.remove("shake"), 600);
    }
    return;
  }

  setLoading(true);
  document.getElementById("login-toast")?.classList.remove("show");

  try {
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username,
        password,
        remember: fd.get("remember") === "on",
        next: fd.get("next") || "/",
      }),
    });
    const data = await res.json().catch(() => ({}));

    if (!res.ok) {
      throw new Error(data.error || "Đăng nhập thất bại.");
    }

    // Success animation
    showButtonSuccess();
    showLoginToast("Đăng nhập thành công! Đang chuyển hướng...", "success");

    // Redirect after short delay to show success state
    setTimeout(() => {
      window.location.href = data.redirect || "/";
    }, 900);
  } catch (err) {
    showLoginToast(err.message || "Không thể đăng nhập. Thử lại.");
    setLoading(false);
  }
});
