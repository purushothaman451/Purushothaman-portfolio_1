document.addEventListener("DOMContentLoaded", () => {
  initThemeToggle();
  initMobileMenu();
  initFlashDismiss();
  initPasswordToggle();
  initProjectFilters();
  initProjectModal();
  initContactForm();
  initImagePreviews();
  initProjectFormValidation();
  initDeleteConfirmation();
});

// 1. Light / Dark theme switcher saved in localStorage
function initThemeToggle() {
  const root = document.documentElement;
  const savedTheme = localStorage.getItem("portfolio-theme");
  if (savedTheme === "light" || savedTheme === "dark") {
    root.setAttribute("data-theme", savedTheme);
  }

  const toggleBtn = document.querySelector("#theme-toggle");
  if (!toggleBtn) return;

  toggleBtn.addEventListener("click", () => {
    const nextTheme = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", nextTheme);
    localStorage.setItem("portfolio-theme", nextTheme);
  });
}

// 2. Mobile navigation drawer toggle
function initMobileMenu() {
  const toggleBtn = document.querySelector("#nav-toggle");
  const navLinks = document.querySelector("#nav-links");
  if (!toggleBtn || !navLinks) return;

  toggleBtn.addEventListener("click", () => {
    const isOpen = navLinks.classList.toggle("open");
    toggleBtn.setAttribute("aria-expanded", String(isOpen));
  });

  navLinks.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => {
      navLinks.classList.remove("open");
      toggleBtn.setAttribute("aria-expanded", "false");
    });
  });
}

// 3. Dismissible flash notification banners
function initFlashDismiss() {
  document.querySelectorAll(".flash-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alertBox = btn.closest(".flash-alert");
      if (alertBox) alertBox.remove();
    });
  });
}

// 4. Show / hide password button on the login page
function initPasswordToggle() {
  const toggleBtn = document.querySelector("#toggle-password-btn");
  const passwordInput = document.querySelector("#password");
  if (!toggleBtn || !passwordInput) return;

  toggleBtn.addEventListener("click", () => {
    const isHidden = passwordInput.type === "password";
    passwordInput.type = isHidden ? "text" : "password";
    toggleBtn.textContent = isHidden ? "Hide" : "Show";
  });
}

// 5. Filter projects by tech stack tag or search text
function initProjectFilters() {
  const filterButtons = document.querySelectorAll(".filter-btn");
  const searchInput = document.querySelector("#project-search");
  const projectCards = document.querySelectorAll("#projects-grid .project-card");
  const emptyMessage = document.querySelector("#empty-filter-msg");
  const resetBtn = document.querySelector("#reset-filters-btn");

  if (!projectCards.length) return;

  let activeTag = "all";
  let searchText = "";

  function updateVisibleProjects() {
    let visibleCount = 0;

    projectCards.forEach((card) => {
      const tags = (card.dataset.tech || "").split(",").map((t) => t.trim());
      const searchable = card.dataset.search || "";
      const matchesTag = activeTag === "all" || tags.includes(activeTag);
      const matchesSearch = !searchText || searchable.includes(searchText);

      if (matchesTag && matchesSearch) {
        card.classList.remove("hidden");
        visibleCount += 1;
      } else {
        card.classList.add("hidden");
      }
    });

    if (emptyMessage) {
      emptyMessage.classList.toggle("hidden", visibleCount > 0);
    }
  }

  filterButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      filterButtons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeTag = (btn.dataset.filter || "all").toLowerCase();
      updateVisibleProjects();
    });
  });

  if (searchInput) {
    searchInput.addEventListener("input", (event) => {
      searchText = event.target.value.trim().toLowerCase();
      updateVisibleProjects();
    });
  }

  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      activeTag = "all";
      searchText = "";
      if (searchInput) searchInput.value = "";
      filterButtons.forEach((b) => b.classList.toggle("active", b.dataset.filter === "all"));
      updateVisibleProjects();
    });
  }
}

// 6. Project detail preview modal
function initProjectModal() {
  const modal = document.querySelector("#project-modal");
  const closeBtn = document.querySelector("#modal-close-btn");
  if (!modal) return;

  function closeModal() {
    modal.classList.add("hidden");
    document.body.style.overflow = "";
  }

  function openModal(card) {
    const titleEl = document.querySelector("#modal-project-title");
    const subtitleEl = document.querySelector("#modal-project-subtitle");
    const imageEl = document.querySelector("#modal-project-image");
    const tagsEl = document.querySelector("#modal-project-tags");
    const bulletsEl = document.querySelector("#modal-project-bullets");
    const linksEl = document.querySelector("#modal-project-links");

    titleEl.textContent = card.dataset.title || "";
    imageEl.src = card.dataset.image || "";
    imageEl.alt = (card.dataset.title || "Project") + " preview";

    if (card.dataset.subtitle) {
      subtitleEl.textContent = card.dataset.subtitle;
      subtitleEl.classList.remove("hidden");
    } else {
      subtitleEl.classList.add("hidden");
    }

    tagsEl.innerHTML = "";
    const tags = safeJsonParse(card.dataset.tags, []);
    tags.forEach((tag) => {
      const badge = document.createElement("span");
      badge.className = "tech-badge tech-badge-sm";
      badge.textContent = tag;
      tagsEl.appendChild(badge);
    });

    bulletsEl.innerHTML = "";
    const bullets = safeJsonParse(card.dataset.bullets, []);
    bullets.forEach((text) => {
      const item = document.createElement("li");
      item.textContent = text;
      bulletsEl.appendChild(item);
    });

    linksEl.innerHTML = "";
    if (card.dataset.live) {
      linksEl.appendChild(createLinkButton(card.dataset.live, "Open Live Demo", "btn btn-primary btn-sm"));
    }
    if (card.dataset.github) {
      linksEl.appendChild(createLinkButton(card.dataset.github, "View GitHub Repo", "btn btn-secondary btn-sm"));
    }

    modal.classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  document.querySelectorAll(".js-open-project-modal").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      const card = trigger.closest(".project-card");
      if (card) openModal(card);
    });
  });

  if (closeBtn) closeBtn.addEventListener("click", closeModal);
  modal.addEventListener("click", (event) => {
    if (event.target === modal) closeModal();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeModal();
  });
}

// 7. Contact form validation and JSON submit
function initContactForm() {
  const form = document.querySelector("#contact-form");
  if (!form) return;

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const name = document.querySelector("#contact-name").value.trim();
    const email = document.querySelector("#contact-email").value.trim();
    const subject = document.querySelector("#contact-subject").value.trim();
    const message = document.querySelector("#contact-message").value.trim();

    const errName = document.querySelector("#error-contact-name");
    const errEmail = document.querySelector("#error-contact-email");
    const errMessage = document.querySelector("#error-contact-message");
    const feedback = document.querySelector("#contact-feedback");
    const submitBtn = document.querySelector("#contact-submit-btn");

    errName.textContent = "";
    errEmail.textContent = "";
    errMessage.textContent = "";
    feedback.className = "form-feedback hidden";

    let isValid = true;
    if (name.length < 2) {
      errName.textContent = "Please enter at least 2 characters.";
      isValid = false;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      errEmail.textContent = "Please enter a valid email address.";
      isValid = false;
    }
    if (message.length < 10) {
      errMessage.textContent = "Please write a message of at least 10 characters.";
      isValid = false;
    }
    if (!isValid) return;

    const csrfToken = form.querySelector('input[name="csrf_token"]').value;
    submitBtn.disabled = true;
    submitBtn.textContent = "Sending...";

    try {
      const res = await fetch(form.action, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
        },
        body: JSON.stringify({ name, email, subject, message }),
      });

      const data = await res.json();
      if (res.ok && data.ok) {
        feedback.textContent = data.message || "Message sent successfully!";
        feedback.className = "form-feedback ok";
        form.reset();
      } else {
        feedback.textContent = data.error || "Unable to send message. Please try again.";
        feedback.className = "form-feedback err";
      }
    } catch (_err) {
      feedback.textContent = "Network error occurred. Please try again.";
      feedback.className = "form-feedback err";
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Send Message";
    }
  });
}

// 8. Admin live image preview and file checks (PNG, JPG, WEBP <= 5 MB)
function initImagePreviews() {
  const maxBytes = 5 * 1024 * 1024;
  const allowedTypes = ["image/png", "image/jpeg", "image/webp"];

  document.querySelectorAll(".js-image-preview-input").forEach((input) => {
    input.addEventListener("change", () => {
      const targetId = input.dataset.previewTarget;
      const previewImg = targetId ? document.getElementById(targetId) : null;
      const previewWrap = targetId ? document.getElementById(targetId + "-wrap") : null;
      const file = input.files[0];

      if (!file) {
        if (previewWrap) previewWrap.classList.add("hidden");
        return;
      }

      if (!allowedTypes.includes(file.type)) {
        alert("Unsupported file format. Please select a PNG, JPG, JPEG, or WEBP image.");
        input.value = "";
        if (previewWrap) previewWrap.classList.add("hidden");
        return;
      }

      if (file.size > maxBytes) {
        alert("Image file size exceeds the 5 MB limit.");
        input.value = "";
        if (previewWrap) previewWrap.classList.add("hidden");
        return;
      }

      if (previewImg) {
        const reader = new FileReader();
        reader.onload = (e) => {
          previewImg.src = e.target.result;
          if (previewWrap) previewWrap.classList.remove("hidden");
        };
        reader.readAsDataURL(file);
      }
    });
  });
}

// 9. Admin project form required fields & URL validation
function initProjectFormValidation() {
  document.querySelectorAll(".js-validate-project-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
      const title = form.querySelector('input[name="title"]');
      const tech = form.querySelector('input[name="tech_stack"]');
      const desc = form.querySelector('textarea[name="description"]');
      const liveUrl = form.querySelector('input[name="live_url"]');
      const githubUrl = form.querySelector('input[name="github_url"]');

      if (!title.value.trim() || !tech.value.trim() || !desc.value.trim()) {
        event.preventDefault();
        alert("Title, Tech Stack, and Description are required.");
        return;
      }

      const urlRegex = /^https?:\/\/.+/i;
      if (liveUrl && liveUrl.value.trim() && !urlRegex.test(liveUrl.value.trim())) {
        event.preventDefault();
        alert("Live Demo URL must start with http:// or https://");
        liveUrl.focus();
        return;
      }
      if (githubUrl && githubUrl.value.trim() && !urlRegex.test(githubUrl.value.trim())) {
        event.preventDefault();
        alert("GitHub URL must start with http:// or https://");
        githubUrl.focus();
      }
    });
  });
}

// 10. Admin delete confirmation modal
function initDeleteConfirmation() {
  const modal = document.querySelector("#delete-confirm-modal");
  const cancelBtn = document.querySelector("#delete-cancel-btn");
  const confirmBtn = document.querySelector("#delete-confirm-btn");
  const messageEl = document.querySelector("#delete-modal-message");
  let formToSubmit = null;

  function closeDeleteModal() {
    if (!modal) return;
    modal.classList.add("hidden");
    formToSubmit = null;
  }

  document.querySelectorAll(".js-delete-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!modal) {
        if (!confirm("Delete this project permanently?")) event.preventDefault();
        return;
      }
      event.preventDefault();
      formToSubmit = form;
      const title = form.dataset.projectTitle || "this project";
      if (messageEl) {
        messageEl.textContent = `Are you sure you want to delete "${title}"? Its uploaded thumbnail will also be removed.`;
      }
      modal.classList.remove("hidden");
    });
  });

  if (cancelBtn) cancelBtn.addEventListener("click", closeDeleteModal);
  if (confirmBtn) {
    confirmBtn.addEventListener("click", () => {
      if (formToSubmit) formToSubmit.submit();
    });
  }
  if (modal) {
    modal.addEventListener("click", (event) => {
      if (event.target === modal) closeDeleteModal();
    });
  }
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeDeleteModal();
  });
}

// Small helpers
function safeJsonParse(raw, fallback) {
  try {
    return JSON.parse(raw || "[]");
  } catch (_err) {
    return fallback;
  }
}

function createLinkButton(href, label, className) {
  const anchor = document.createElement("a");
  anchor.href = href;
  anchor.target = "_blank";
  anchor.rel = "noopener noreferrer";
  anchor.className = className;
  anchor.textContent = label;
  return anchor;
}
