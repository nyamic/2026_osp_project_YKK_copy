/*
 * 등록 폼 입력 검사
 * - alert 팝업 대신, 문제가 있는 입력칸 아래에 빨간 안내 문구를 띄운다.
 * - 대상: <form data-validate> 안의 required 칸과 data-rule 칸
 *     data-rule="price"    : 0 이상의 정수
 *     data-rule="quantity" : 1 이상의 정수
 *     type="file"          : PNG, JPG, JPEG, GIF, WEBP만 허용
 * - 안내 문구는 칸 이름(label)을 읽어서 자동으로 만든다. (예: "가격을 입력해 주세요.")
 *   직접 정하고 싶으면 data-label="이미지" 처럼 칸 이름을 지정하면 된다.
 * - 서버 쪽 검사는 그대로 남아 있으므로, 여기서는 사용자가 빨리 고칠 수 있게 돕는 역할만 한다.
 */
(function () {
  const ALLOWED_EXTENSIONS = ["png", "jpg", "jpeg", "gif", "webp"];

  // 받침 유무에 따라 을/를 고르기
  function objectParticle(word) {
    const last = word.trim().slice(-1);
    const code = last.charCodeAt(0) - 0xac00;
    if (code < 0 || code > 11171) return "을(를)";
    return code % 28 === 0 ? "를" : "을";
  }

  function labelOf(field) {
    if (field.dataset.label) return field.dataset.label;
    const group = field.closest(".form-group");
    const groupLabel = group && group.querySelector(":scope > label");
    if (groupLabel) return groupLabel.textContent.trim();
    const forLabel = field.id && document.querySelector(`label[for="${field.id}"]`);
    return forLabel ? forLabel.textContent.trim() : "이 항목";
  }

  // 안내 문구를 붙일 기준 요소 (칸 자체, 또는 칸을 감싼 상자)
  function anchorOf(field) {
    const marked = field.closest("[data-error-anchor]");
    if (marked) return marked;
    if (field.type === "radio") return field.parentElement;
    return field;
  }

  function isEmpty(field) {
    if (field.type === "radio") {
      return !field.form.querySelector(`input[name="${field.name}"]:checked`);
    }
    if (field.type === "file") return field.files.length === 0;
    // type="number"에 숫자가 아닌 글자를 넣으면 value가 ""가 되므로 badInput은 빈칸이 아님
    if (field.validity && field.validity.badInput) return false;
    return field.value.trim() === "";
  }

  // 문제가 있으면 안내 문구를, 없으면 null을 돌려준다
  function problemOf(field) {
    const label = labelOf(field);

    if (field.required && isEmpty(field)) {
      const choose = field.tagName === "SELECT" || field.type === "radio" || field.type === "file";
      return `${label}${objectParticle(label)} ${choose ? "선택해" : "입력해"} 주세요.`;
    }

    const rule = field.dataset.rule;
    if (rule === "price" || rule === "quantity") {
      if (isEmpty(field) && !field.required) return null;
      const min = rule === "price" ? 0 : 1;
      const ok = !field.validity.badInput && /^\d+$/.test(field.value.trim()) && Number(field.value) >= min;
      if (!ok) {
        return rule === "price"
          ? "0 이상의 숫자만 입력해 주세요."
          : "1 이상의 숫자만 입력해 주세요.";
      }
    }

    if (field.type === "file") {
      const bad = Array.from(field.files).some((file) => {
        const ext = file.name.includes(".") ? file.name.split(".").pop().toLowerCase() : "";
        return !ALLOWED_EXTENSIONS.includes(ext);
      });
      if (bad) return "PNG, JPG, JPEG, GIF, WEBP 이미지만 올릴 수 있어요.";
    }

    return null;
  }

  // 이미지 상자는 바깥이 잘려 보이지 않으므로 상자 안쪽 아래에 표시
  function isInside(anchor) {
    return anchor.classList.contains("image-upload");
  }

  function placeError(anchor, error) {
    if (isInside(anchor)) return; // CSS(.field-error--inside)로 위치 지정
    error.style.left = `${anchor.offsetLeft}px`;
    error.style.top = `${anchor.offsetTop + anchor.offsetHeight + 4}px`;
  }

  function showError(field, message) {
    const anchor = anchorOf(field);
    const parent = isInside(anchor) ? anchor : anchor.parentElement;
    if (getComputedStyle(parent).position === "static") {
      parent.style.position = "relative";
    }

    let error = anchor._fieldError;
    if (!error) {
      error = document.createElement("p");
      error.className = isInside(anchor) ? "field-error field-error--inside" : "field-error";
      error.id = `${field.id || field.name}-error`;
      error.setAttribute("role", "alert");
      parent.appendChild(error);
      anchor._fieldError = error;
    }
    error.textContent = message;
    placeError(anchor, error);

    anchor.classList.add("is-invalid");
    field.setAttribute("aria-invalid", "true");
    field.setAttribute("aria-describedby", error.id);
  }

  function clearError(field) {
    const anchor = anchorOf(field);
    if (anchor._fieldError) {
      anchor._fieldError.remove();
      anchor._fieldError = null;
    }
    anchor.classList.remove("is-invalid");
    field.removeAttribute("aria-invalid");
    field.removeAttribute("aria-describedby");
  }

  function fieldsOf(form) {
    const seenRadio = new Set();
    return Array.from(form.querySelectorAll("[required], [data-rule], input[type=file]")).filter((field) => {
      if (field.readOnly || field.disabled) return false;
      if (field.type !== "radio") return true;
      if (seenRadio.has(field.name)) return false;
      seenRadio.add(field.name);
      return true;
    });
  }

  // 같은 이름의 라디오 묶음이면 대표(첫 번째) 칸으로 바꿔 준다
  function representative(form, field) {
    if (field.type === "radio") return form.querySelector(`input[name="${field.name}"]`);
    return field;
  }

  function setup(form) {
    form.noValidate = true; // 브라우저 기본 말풍선 대신 이 스크립트로 안내

    form.addEventListener("submit", (event) => {
      let first = null;

      fieldsOf(form).forEach((field) => {
        const problem = problemOf(field);
        if (problem) {
          showError(field, problem);
          if (!first) first = field;
        } else {
          clearError(field);
        }
      });

      if (first) {
        event.preventDefault();
        anchorOf(first).scrollIntoView({ behavior: "smooth", block: "center" });
        first.focus({ preventScroll: true });
      }
    });

    // 고치기 시작하면 안내 문구 지우기, 파일은 고르는 즉시 형식 검사
    ["input", "change"].forEach((type) => {
      form.addEventListener(type, (event) => {
        const field = event.target;
        if (!field.matches || !field.matches("input, select, textarea")) return;
        const target = representative(form, field);
        if (target.dataset.rejectMessage) {
          const message = target.dataset.rejectMessage;
          delete target.dataset.rejectMessage;
          return showError(target, message);
        }
        if (target.type === "file" && type === "change") {
          const problem = problemOf(target);
          if (problem && target.files.length) return showError(target, problem);
        }
        clearError(target);
      });
    });

    // 화면 크기가 바뀌면 안내 문구 위치 다시 맞추기
    window.addEventListener("resize", () => {
      form.querySelectorAll(".is-invalid").forEach((anchor) => {
        if (anchor._fieldError) placeError(anchor, anchor._fieldError);
      });
    });
  }

  // 다른 스크립트에서도 쓸 수 있게 공개 (예: 무료나눔 이미지 선택)
  window.formValidation = { showError, clearError };

  document.querySelectorAll("form[data-validate]").forEach(setup);
})();
