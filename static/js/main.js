(function () {
  "use strict";

  const root = document.documentElement;
  const THEME_KEY = "portfolio-theme";

  /* ------------------------------------------------------------------------
     Theme Switcher (Persisted in localStorage)
     ------------------------------------------------------------------------ */
  const savedTheme = localStorage.getItem(THEME_KEY);
  if (savedTheme === "light" || savedTheme === "dark") {
    root.setAttribute("data-theme", savedTheme);
  }

  const themeToggleBtn = document.getElementById("theme-toggle");
  if (themeToggleBtn) {
    themeToggleBtn.addEventListener("click", () => {
      const nextTheme = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", nextTheme);
      localStorage.setItem(THEME_KEY, nextTheme);
    });
  }

  /* ------------------------------------------------------------------------
     Mobile Navigation Drawer
     ------------------------------------------------------------------------ */
  const navToggleBtn = document.getElementById("nav-toggle");
  const navLinks = document.getElementById("nav-links");

  if (navToggleBtn && navLinks) {
    navToggleBtn.addEventListener("click", () => {
      const isOpen = navLinks.classList.toggle("open");
      navToggleBtn.setAttribute("aria-expanded", String(isOpen));
    });

    navLinks.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        navLinks.classList.remove("open");
        navToggleBtn.setAttribute("aria-expanded", "false");
      });
    });
  }

  /* ------------------------------------------------------------------------
     Flash Alert Dismissal
     ------------------------------------------------------------------------ */
  document.querySelectorAll(".flash-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alertBox = btn.closest(".flash-alert");
      if (alertBox) {
        alertBox.remove();
      }
    });
  });

  /* ------------------------------------------------------------------------
     Password Visibility Toggle (Admin Login)
     ------------------------------------------------------------------------ */
  const togglePwdBtn = document.getElementById("toggle-password-btn");
  const passwordInput = document.getElementById("password");
  if (togglePwdBtn && passwordInput) {
    togglePwdBtn.addEventListener("click", () => {
      const isHidden = passwordInput.type === "password";
      passwordInput.type = isHidden ? "text" : "password";
      togglePwdBtn.textContent = isHidden ? "Hide" : "Show";
    });
  }

  /* ------------------------------------------------------------------------
     Project Filtering & Live Search (Public Portfolio)
     ------------------------------------------------------------------------ */
  const filterButtons = document.querySelectorAll(".filter-btn");
  const projectSearch = document.getElementById("project-search");
  const projectCards = document.querySelectorAll("#projects-grid .project-card");
  const emptyFilterMsg = document.getElementById("empty-filter-msg");
  const resetFiltersBtn = document.getElementById("reset-filters-btn");

  let activeTechFilter = "all";
  let searchQuery = "";

  function applyProjectFilters() {
    if (!projectCards.length) return;
    let visibleCount = 0;

    projectCards.forEach((card) => {
      const techList = (card.dataset.tech || "").split(",").map((t) => t.trim());
      const searchable = card.dataset.search || "";

      const matchesTag = activeTechFilter === "all" || techList.includes(activeTechFilter);
      const matchesSearch = !searchQuery || searchable.includes(searchQuery);

      if (matchesTag && matchesSearch) {
        card.classList.remove("hidden");
        visibleCount += 1;
      } else {
        card.classList.add("hidden");
      }
    });

    if (emptyFilterMsg) {
      emptyFilterMsg.classList.toggle("hidden", visibleCount > 0);
    }
  }

  filterButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      filterButtons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeTechFilter = (btn.dataset.filter || "all").toLowerCase();
      applyProjectFilters();
    });
  });

  if (projectSearch) {
    projectSearch.addEventListener("input", (event) => {
      searchQuery = event.target.value.trim().toLowerCase();
      applyProjectFilters();
    });
  }

  if (resetFiltersBtn) {
    resetFiltersBtn.addEventListener("click", () => {
      activeTechFilter = "all";
      searchQuery = "";
      if (projectSearch) projectSearch.value = "";
      filterButtons.forEach((b) => b.classList.toggle("active", b.dataset.filter === "all"));
      applyProjectFilters();
    });
  }

  /* ------------------------------------------------------------------------
     Project Preview Modal (Public Portfolio)
     ------------------------------------------------------------------------ */
  const projectModal = document.getElementById("project-modal");
  const modalCloseBtn = document.getElementById("modal-close-btn");

  function closeProjectModal() {
    if (!projectModal) return;
    projectModal.classList.add("hidden");
    document.body.style.overflow = "";
  }

  function openProjectModal(card) {
    if (!projectModal || !card) return;
    const titleEl = document.getElementById("modal-project-title");
    const subtitleEl = document.getElementById("modal-project-subtitle");
    const imageEl = document.getElementById("modal-project-image");
    const tagsEl = document.getElementById("modal-project-tags");
    const bulletsEl = document.getElementById("modal-project-bullets");
    const linksEl = document.getElementById("modal-project-links");

    titleEl.textContent = card.dataset.title || "";
    imageEl.src = card.dataset.image || "";
    imageEl.alt = (card.dataset.title || "Project") + " preview";

    const subtitle = card.dataset.subtitle || "";
    if (subtitle) {
      subtitleEl.textContent = subtitle;
      subtitleEl.classList.remove("hidden");
    } else {
      subtitleEl.classList.add("hidden");
    }

    tagsEl.innerHTML = "";
    try {
      const tags = JSON.parse(card.dataset.tags || "[]");
      tags.forEach((tag) => {
        const span = document.createElement("span");
        span.className = "tech-badge tech-badge-sm";
        span.textContent = tag;
        tagsEl.appendChild(span);
      });
    } catch (_err) {
      // Ignore malformed dataset JSON
    }

    bulletsEl.innerHTML = "";
    try {
      const bullets = JSON.parse(card.dataset.bullets || "[]");
      bullets.forEach((line) => {
        const li = document.createElement("li");
        li.textContent = line;
        bulletsEl.appendChild(li);
      });
    } catch (_err) {
      // Ignore malformed dataset JSON
    }

    linksEl.innerHTML = "";
    if (card.dataset.live) {
      const liveAnchor = document.createElement("a");
      liveAnchor.href = card.dataset.live;
      liveAnchor.target = "_blank";
      liveAnchor.rel = "noopener noreferrer";
      liveAnchor.className = "btn btn-primary btn-sm";
      liveAnchor.textContent = "Open Live Demo";
      linksEl.appendChild(liveAnchor);
    }
    if (card.dataset.github) {
      const ghAnchor = document.createElement("a");
      ghAnchor.href = card.dataset.github;
      ghAnchor.target = "_blank";
      ghAnchor.rel = "noopener noreferrer";
      ghAnchor.className = "btn btn-secondary btn-sm";
      ghAnchor.textContent = "View GitHub Repo";
      linksEl.appendChild(ghAnchor);
    }

    projectModal.classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  document.querySelectorAll(".js-open-project-modal").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      const card = trigger.closest(".project-card");
      openProjectModal(card);
    });
  });

  if (modalCloseBtn) {
    modalCloseBtn.addEventListener("click", closeProjectModal);
  }
  if (projectModal) {
    projectModal.addEventListener("click", (event) => {
      if (event.target === projectModal) closeProjectModal();
    });
  }

  /* ------------------------------------------------------------------------
     Contact Form Validation & Async Submission
     ------------------------------------------------------------------------ */
  const contactForm = document.getElementById("contact-form");
  if (contactForm) {
    contactForm.addEventListener("submit", async (event) => {
      event.preventDefault();

      const nameInput = document.getElementById("contact-name");
      const emailInput = document.getElementById("contact-email");
      const subjectInput = document.getElementById("contact-subject");
      const messageInput = document.getElementById("contact-message");
      const feedbackEl = document.getElementById("contact-feedback");
      const submitBtn = document.getElementById("contact-submit-btn");

      const errName = document.getElementById("error-contact-name");
      const errEmail = document.getElementById("error-contact-email");
      const errMessage = document.getElementById("error-contact-message");

      errName.textContent = "";
      errEmail.textContent = "";
      errMessage.textContent = "";
      feedbackEl.className = "form-feedback hidden";

      let valid = true;
      const nameVal = nameInput.value.trim();
      const emailVal = emailInput.value.trim();
      const messageVal = messageInput.value.trim();

      if (nameVal.length < 2) {
        errName.textContent = "Please enter at least 2 characters.";
        valid = false;
      }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailVal)) {
        errEmail.textContent = "Please enter a valid email address.";
        valid = false;
      }
      if (messageVal.length < 10) {
        errMessage.textContent = "Please write a message of at least 10 characters.";
        valid = false;
      }

      if (!valid) return;

      const csrfToken = contactForm.querySelector('input[name="csrf_token"]')?.value || "";
      submitBtn.disabled = true;
      submitBtn.textContent = "Sending...";

      try {
        const response = await fetch(contactForm.action, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrfToken,
            "X-Requested-With": "XMLHttpRequest",
          },
          body: JSON.stringify({
            name: nameVal,
            email: emailVal,
            subject: subjectInput.value.trim(),
            message: messageVal,
          }),
        });

        const data = await response.json();
        if (response.ok && data.ok) {
          feedbackEl.textContent = data.message || "Message sent successfully!";
          feedbackEl.className = "form-feedback ok";
          contactForm.reset();
        } else {
          feedbackEl.textContent = data.error || "Unable to send message. Please try again.";
          feedbackEl.className = "form-feedback err";
        }
      } catch (_err) {
        feedbackEl.textContent = "Network error occurred. Please try again.";
        feedbackEl.className = "form-feedback err";
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Send Message";
      }
    });
  }

  /* ------------------------------------------------------------------------
     Admin: Live Image Preview & File Validation
     ------------------------------------------------------------------------ */
  const MAX_BYTES = 5 * 1024 * 1024;
  const ALLOWED_MIME = new Set(["image/png", "image/jpeg", "image/webp"]);

  document.querySelectorAll(".js-image-preview-input").forEach((input) => {
    input.addEventListener("change", () => {
      const targetId = input.dataset.previewTarget;
      const previewImg = targetId ? document.getElementById(targetId) : null;
      const previewWrap = document.getElementById(targetId + "-wrap");

      const file = input.files && input.files[0];
      if (!file) {
        if (previewWrap) previewWrap.classList.add("hidden");
        return;
      }

      if (!ALLOWED_MIME.has(file.type)) {
        alert("Unsupported file format. Please select a PNG, JPG, JPEG, or WEBP image.");
        input.value = "";
        if (previewWrap) previewWrap.classList.add("hidden");
        return;
      }

      if (file.size > MAX_BYTES) {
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

  /* ------------------------------------------------------------------------
     Admin: Client-side Project Form Validation
     ------------------------------------------------------------------------ */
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

      const urlPattern = /^https?:\/\/.+/i;
      if (liveUrl && liveUrl.value.trim() && !urlPattern.test(liveUrl.value.trim())) {
        event.preventDefault();
        alert("Live Demo URL must start with http:// or https://");
        liveUrl.focus();
        return;
      }
      if (githubUrl && githubUrl.value.trim() && !urlPattern.test(githubUrl.value.trim())) {
        event.preventDefault();
        alert("GitHub URL must start with http:// or https://");
        githubUrl.focus();
      }
    });
  });

  /* ------------------------------------------------------------------------
     Admin: Delete Confirmation Modal
     ------------------------------------------------------------------------ */
  const deleteModal = document.getElementById("delete-confirm-modal");
  const deleteCancelBtn = document.getElementById("delete-cancel-btn");
  const deleteConfirmBtn = document.getElementById("delete-confirm-btn");
  const deleteMessageEl = document.getElementById("delete-modal-message");
  let pendingDeleteForm = null;

  function closeDeleteModal() {
    if (!deleteModal) return;
    deleteModal.classList.add("hidden");
    pendingDeleteForm = null;
  }

  document.querySelectorAll(".js-delete-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!deleteModal) {
        if (!confirm("Delete this project permanently?")) {
          event.preventDefault();
        }
        return;
      }
      event.preventDefault();
      pendingDeleteForm = form;
      const projectTitle = form.dataset.projectTitle || "this project";
      if (deleteMessageEl) {
        deleteMessageEl.textContent = `Are you sure you want to delete "${projectTitle}"? Its uploaded thumbnail will also be removed.`;
      }
      deleteModal.classList.remove("hidden");
    });
  });

  if (deleteCancelBtn) {
    deleteCancelBtn.addEventListener("click", closeDeleteModal);
  }
  if (deleteConfirmBtn) {
    deleteConfirmBtn.addEventListener("click", () => {
      if (pendingDeleteForm) {
        pendingDeleteForm.submit();
      }
    });
  }
  if (deleteModal) {
    deleteModal.addEventListener("click", (event) => {
      if (event.target === deleteModal) closeDeleteModal();
    });
  }

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeProjectModal();
      closeDeleteModal();
    }
  });
})();
