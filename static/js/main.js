/* =====================================================================
   PulseFit Smart Gym — Core UI Interactions
   ===================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  // 1. Mobile Sidebar Drawer
  const sidebar = document.getElementById("sidebar");
  const backdrop = document.getElementById("sidebarBackdrop");
  const menuToggle = document.getElementById("menuToggle");

  const closeSidebar = () => {
    sidebar?.classList.remove("open");
    backdrop?.classList.remove("open");
  };

  menuToggle?.addEventListener("click", () => {
    sidebar?.classList.toggle("open");
    backdrop?.classList.toggle("open");
  });
  backdrop?.addEventListener("click", closeSidebar);

  // 2. Dismissible Flash Alerts
  document.querySelectorAll(".flash-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.closest(".flash-alert")?.remove();
    });
  });

  // 2b. Live readable date on Dashboard chip
  const dateEl = document.getElementById("liveDateText");
  if (dateEl) {
    const now = new Date();
    dateEl.textContent = now.toLocaleDateString(undefined, {
      weekday: "short",
      month: "long",
      day: "numeric",
      year: "numeric",
    });
  }

  // 2c. Notification popover toggle
  const notifBtn = document.getElementById("notifBtn");
  const notifPop = document.getElementById("notifPopover");
  if (notifBtn && notifPop) {
    notifBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      notifPop.classList.toggle("open");
    });
    document.addEventListener("click", (e) => {
      if (!notifPop.contains(e.target) && e.target !== notifBtn) {
        notifPop.classList.remove("open");
      }
    });
  }

  // 3. Modals
  const openModal = (id) => {
    const el = document.getElementById(id);
    if (el) {
      el.classList.add("open");
      document.body.style.overflow = "hidden";
    }
  };

  const closeModal = (el) => {
    if (el) {
      el.classList.remove("open");
      document.body.style.overflow = "";
    }
  };

  document.querySelectorAll("[data-open-modal]").forEach((btn) => {
    btn.addEventListener("click", () => openModal(btn.dataset.openModal));
  });

  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.closest(".modal-overlay")));
  });

  document.querySelectorAll(".modal-overlay").forEach((overlay) => {
    overlay.addEventListener("click", (e) => {
      if (e.target === overlay) closeModal(overlay);
    });
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.querySelectorAll(".modal-overlay.open").forEach(closeModal);
    }
  });

  // 4. Confirm Dialog for Destructive Forms
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      if (!window.confirm(form.dataset.confirm)) {
        e.preventDefault();
      }
    });
  });

  // 5. Helper to fill modal form fields from dataset
  const fillForm = (form, dataset, fields) => {
    form.action = dataset.action;
    fields.forEach((field) => {
      const input = form.querySelector(`[name="${field}"]`);
      if (input && dataset[field] !== undefined) {
        input.value = dataset[field];
      }
    });
  };

  // Edit Member Modal
  document.querySelectorAll("[data-edit-member]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const form = document.getElementById("editMemberForm");
      if (!form) return;
      fillForm(form, btn.dataset, [
        "full_name",
        "age",
        "gender",
        "email",
        "phone",
        "address",
        "emergency_contact",
        "joining_date",
        "status",
      ]);
      openModal("editMemberModal");
    });
  });

  // Edit Trainer Modal
  document.querySelectorAll("[data-edit-trainer]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const form = document.getElementById("editTrainerForm");
      if (!form) return;
      fillForm(form, btn.dataset, [
        "full_name",
        "specialization",
        "experience_years",
        "phone",
        "email",
        "certification",
        "hire_date",
        "status",
      ]);
      openModal("editTrainerModal");
    });
  });

  // Edit Membership Plan Modal
  document.querySelectorAll("[data-edit-plan]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const form = document.getElementById("editPlanForm");
      const title = document.getElementById("editPlanTitle");
      if (!form) return;
      if (title) title.textContent = btn.dataset.plan_name || "";
      fillForm(form, btn.dataset, ["price", "description", "features"]);
      openModal("editPlanModal");
    });
  });

  // Renew Membership Modal
  document.querySelectorAll("[data-renew-ms]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const form = document.getElementById("renewForm");
      const label = document.getElementById("renewLabel");
      if (!form) return;
      form.action = btn.dataset.action;
      if (label) label.textContent = btn.dataset.label || "";
      openModal("renewModal");
    });
  });

  // Edit Workout Plan Modal
  document.querySelectorAll("[data-edit-workout]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const form = document.getElementById("editWorkoutForm");
      if (!form) return;
      fillForm(form, btn.dataset, [
        "plan_title",
        "goal",
        "difficulty_level",
        "duration_weeks",
        "trainer_id",
        "description",
      ]);
      openModal("editWorkoutModal");
    });
  });

  // Add Exercise Modal
  document.querySelectorAll("[data-add-exercise]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const form = document.getElementById("addExerciseForm");
      const title = document.getElementById("addExPlanTitle");
      if (!form) return;
      form.action = btn.dataset.action;
      if (title) title.textContent = btn.dataset.planTitle || "";
      openModal("addExerciseModal");
    });
  });

  // Auto-fill payment amount when linking a membership
  const msSelect = document.getElementById("paymentMembershipSelect");
  const amtInput = document.getElementById("paymentAmountInput");
  if (msSelect && amtInput) {
    msSelect.addEventListener("change", () => {
      const opt = msSelect.options[msSelect.selectedIndex];
      const price = opt?.dataset?.price;
      if (price && !amtInput.value) {
        amtInput.value = price;
      }
    });
  }

  // Live BMI Preview Calculator
  const bmiWeight = document.getElementById("bmiWeight");
  const bmiHeight = document.getElementById("bmiHeight");
  const bmiVal = document.getElementById("bmiPreviewValue");
  const bmiLabel = document.getElementById("bmiPreviewLabel");

  const updateBmiPreview = () => {
    if (!bmiWeight || !bmiHeight || !bmiVal || !bmiLabel) return;
    const w = parseFloat(bmiWeight.value);
    const h = parseFloat(bmiHeight.value);
    if (!w || !h || w < 20 || h < 100) {
      bmiVal.textContent = "—";
      bmiLabel.textContent = "Enter values";
      bmiLabel.className = "badge badge-muted";
      return;
    }
    const bmi = w / ((h / 100) * (h / 100));
    bmiVal.textContent = bmi.toFixed(2);
    if (bmi < 18.5) {
      bmiLabel.textContent = "Underweight";
      bmiLabel.className = "badge badge-info";
    } else if (bmi < 25) {
      bmiLabel.textContent = "Normal";
      bmiLabel.className = "badge badge-success";
    } else if (bmi < 30) {
      bmiLabel.textContent = "Overweight";
      bmiLabel.className = "badge badge-warning";
    } else {
      bmiLabel.textContent = "Obese";
      bmiLabel.className = "badge badge-danger";
    }
  };
  bmiWeight?.addEventListener("input", updateBmiPreview);
  bmiHeight?.addEventListener("input", updateBmiPreview);

  // Subtle Oracle DB Health Pill Indicator
  const dot = document.getElementById("oracleStatusDot");
  const text = document.getElementById("oracleStatusText");
  const pill = document.getElementById("oracleStatusPill");
  if (dot && text && pill) {
    fetch("/api/health")
      .then((res) => res.json().then((body) => ({ ok: res.ok, body })))
      .then(({ ok, body }) => {
        if (ok) {
          dot.classList.remove("offline");
          text.textContent = "Oracle Connected";
          pill.title = body.message || "Connected to Oracle Database";
        } else {
          dot.classList.add("offline");
          text.textContent = "Oracle Offline";
          pill.title = body.message || "Cannot connect to Oracle Database";
        }
      })
      .catch(() => {
        dot.classList.add("offline");
        text.textContent = "Oracle Offline";
      });
  }
});
