document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector(".auth-form");
  const idInput = document.getElementById("user-id");
  const checkButton = document.querySelector(".auth-check-button");
  const idMessage = document.getElementById("id-message");
  const password = document.getElementById("user-password");
  const passwordConfirm = document.getElementById("password-confirm");
  const passwordMessage = document.getElementById("password-message");
  const passwordStrengthMessage = document.getElementById("password-strength-message");
  const emailLocal = document.getElementById("email-local");
  const emailDomain = document.getElementById("email-domain");
  const emailDomainSelect = document.getElementById("email-domain-select");
  const email = document.getElementById("email");
  const phonePrefix = document.getElementById("phone-prefix");
  const phoneMiddle = document.getElementById("phone-middle");
  const phoneLast = document.getElementById("phone-last");
  const phone = document.getElementById("phone");

  function showMessage(element, text, type) {
    element.textContent = text;
    element.classList.toggle("auth-message--error", type === "error");
    element.classList.toggle("auth-message--success", type === "success");
  }

  const ID_PATTERN = /^[a-z0-9]{4,20}$/;
  let checkedId = null;

  checkButton.addEventListener("click", async () => {
    const id = idInput.value.trim();
    checkedId = null;
    if (!id) {
      showMessage(idMessage, "아이디를 입력해 주세요.", "error");
      idInput.focus();
      return;
    }
    if (!ID_PATTERN.test(id)) {
      showMessage(idMessage, "아이디는 영문 소문자와 숫자 4~20자로 입력해 주세요.", "error");
      idInput.focus();
      return;
    }

    try {
      const response = await fetch(`/check_id?id=${encodeURIComponent(id)}`);
      if (!response.ok) throw new Error(response.status);
      const data = await response.json();
      if (data.available) {
        checkedId = id;
        showMessage(idMessage, "사용 가능한 아이디입니다.", "success");
      } else {
        showMessage(idMessage, "이미 사용 중인 아이디입니다.", "error");
      }
    } catch {
      showMessage(idMessage, "중복확인에 실패했습니다. 잠시 후 다시 시도해 주세요.", "error");
    }
  });

  idInput.addEventListener("input", () => {
    checkedId = null;
    showMessage(idMessage, "", null);
  });

  document.querySelectorAll(".auth-password-toggle").forEach((toggle) => {
    const input = toggle.parentElement.querySelector("input");
    toggle.addEventListener("click", () => {
      const visible = input.type === "password";
      input.type = visible ? "text" : "password";
      toggle.setAttribute("aria-pressed", String(visible));
      toggle.setAttribute("aria-label", visible ? "비밀번호 숨기기" : "비밀번호 보기");
    });
  });

  function isSequential(text) {
    const lower = text.toLowerCase();
    const step = lower.charCodeAt(1) - lower.charCodeAt(0);
    if (Math.abs(step) !== 1) return false;
    for (let i = 2; i < lower.length; i++) {
      if (lower.charCodeAt(i) - lower.charCodeAt(i - 1) !== step) return false;
    }
    return true;
  }

  function passwordProblem(value, id) {
    if (value.length < 8) return "비밀번호는 8자 이상으로 입력해 주세요.";
    if (/^(.{1,4})\1+$/.test(value)) return "같은 문자나 패턴만 반복된 비밀번호는 사용할 수 없습니다.";
    if (isSequential(value)) return "연속된 문자로만 된 비밀번호는 사용할 수 없습니다.";
    const kinds = [/[A-Za-z]/, /[0-9]/, /[^A-Za-z0-9]/].filter((re) => re.test(value)).length;
    if (kinds < 2) return "영문, 숫자, 특수문자 중 2가지 이상을 함께 사용해 주세요.";
    if (id.length >= 3 && value.toLowerCase().includes(id.toLowerCase())) {
      return "비밀번호에 아이디를 포함할 수 없습니다.";
    }
    return null;
  }

  function passwordIsSafe() {
    if (!password.value) {
      showMessage(passwordStrengthMessage, "", null);
      return false;
    }
    const problem = passwordProblem(password.value, idInput.value.trim());
    if (problem) {
      showMessage(passwordStrengthMessage, problem, "error");
      return false;
    }
    showMessage(passwordStrengthMessage, "안전한 비밀번호입니다.", "success");
    return true;
  }

  password.addEventListener("input", passwordIsSafe);
  idInput.addEventListener("input", () => {
    if (password.value) passwordIsSafe();
  });

  function passwordsMatch() {
    if (!passwordConfirm.value) {
      showMessage(passwordMessage, "", null);
      return false;
    }
    if (password.value === passwordConfirm.value) {
      showMessage(passwordMessage, "비밀번호가 일치합니다.", "success");
      return true;
    }
    showMessage(passwordMessage, "비밀번호가 일치하지 않습니다.", "error");
    return false;
  }

  password.addEventListener("input", passwordsMatch);
  passwordConfirm.addEventListener("input", passwordsMatch);

  [emailLocal, emailDomain].forEach((input) => {
    input.addEventListener("input", () => {
      const trimmed = input.value.replace(/\s/g, "");
      if (trimmed !== input.value) input.value = trimmed;
    });
  });

  emailDomainSelect.addEventListener("change", () => {
    const domain = emailDomainSelect.value;
    emailDomain.value = domain;
    emailDomain.readOnly = domain !== "";
    if (!domain) emailDomain.focus();
  });

  [phoneMiddle, phoneLast].forEach((input) => {
    input.addEventListener("input", () => {
      input.value = input.value.replace(/\D/g, "").slice(0, 4);
    });
  });

  phoneMiddle.addEventListener("input", () => {
    if (phoneMiddle.value.length === 4) phoneLast.focus();
  });

  form.addEventListener("submit", (event) => {
    if (checkedId === null || checkedId !== idInput.value.trim()) {
      event.preventDefault();
      showMessage(idMessage, "아이디 중복확인을 해 주세요.", "error");
      idInput.focus();
      return;
    }

    if (!passwordIsSafe()) {
      event.preventDefault();
      password.focus();
      return;
    }

    if (!passwordsMatch()) {
      event.preventDefault();
      showMessage(passwordMessage, "비밀번호가 일치하지 않습니다.", "error");
      passwordConfirm.focus();
      return;
    }

    email.value = `${emailLocal.value.trim()}@${emailDomain.value.trim()}`;
    phone.value = `${phonePrefix.value}-${phoneMiddle.value}-${phoneLast.value}`;
  });

  form.addEventListener("reset", () => {
    showMessage(idMessage, "", null);
    showMessage(passwordMessage, "", null);
    showMessage(passwordStrengthMessage, "", null);
    checkedId = null;
    document.querySelectorAll(".auth-password-toggle").forEach((toggle) => {
      toggle.parentElement.querySelector("input").type = "password";
      toggle.setAttribute("aria-pressed", "false");
      toggle.setAttribute("aria-label", "비밀번호 보기");
    });
    setTimeout(() => {
      emailDomain.readOnly = emailDomainSelect.value !== "";
    });
  });
});
