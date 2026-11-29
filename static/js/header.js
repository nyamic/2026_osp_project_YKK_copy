// 터치 기기(마우스 올리기가 없는 화면)에서는 '문구상점', '무료나눔'을 처음 탭하면
// 세부 메뉴를 펼치고, 한 번 더 탭하면 해당 섹션으로 이동한다.
(function () {
  const items = document.querySelectorAll(".nav-item--has-sub");
  if (!items.length) return;
  const noHover = window.matchMedia("(hover: none)");

  function closeAll(except) {
    items.forEach((item) => {
      if (item !== except) item.classList.remove("is-open");
    });
  }

  items.forEach((item) => {
    const link = item.querySelector(":scope > .nav-link");
    link.addEventListener("click", (event) => {
      if (!noHover.matches) return;
      if (!item.classList.contains("is-open")) {
        event.preventDefault();
        closeAll(item);
        item.classList.add("is-open");
      }
    });
  });

  // 메뉴 바깥을 탭하면 닫기
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".nav-item--has-sub")) closeAll(null);
  });
})();
