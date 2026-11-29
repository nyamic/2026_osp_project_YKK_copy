document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".auth-password-toggle").forEach((toggle) => {
    const input = toggle.parentElement.querySelector("input");

    function setVisible(visible) {
      input.type = visible ? "text" : "password";
      toggle.setAttribute("aria-pressed", String(visible));
      toggle.setAttribute("aria-label", visible ? "비밀번호 숨기기" : "비밀번호 보기");
    }

    toggle.addEventListener("click", () => setVisible(input.type === "password"));
    toggle.closest("form")?.addEventListener("reset", () => setVisible(false));
  });
});
