// 상세 페이지의 '삭제하기' 버튼 (작성자 본인에게만 보임)
// <button data-delete-url="..." data-redirect="..."> 형태로 사용
document.querySelectorAll("[data-delete-url]").forEach((button) => {
  button.addEventListener("click", async () => {
    if (!confirm("이 게시글을 삭제할까요?\n삭제하면 되돌릴 수 없습니다.")) return;

    button.disabled = true;
    try {
      const res = await fetch(button.dataset.deleteUrl, { method: "POST" });

      if (res.ok) {
        alert("삭제되었습니다.");
        location.href = button.dataset.redirect || "/";
        return;
      }
      if (res.status === 401) {
        if (confirm("로그인 후 이용할 수 있는 기능입니다.\n로그인하시겠습니까?")) {
          const back = encodeURIComponent(location.pathname + location.search);
          location.href = `/login?redirect=${back}`;
        }
      } else if (res.status === 403) {
        alert("본인이 작성한 글만 삭제할 수 있습니다.");
      } else if (res.status === 404) {
        alert("이미 삭제된 글입니다.");
        location.href = button.dataset.redirect || "/";
        return;
      } else {
        alert("삭제 중 문제가 생겼습니다. 잠시 후 다시 시도해 주세요.");
      }
    } catch (e) {
      alert("네트워크 오류가 발생했습니다.");
    }
    button.disabled = false;
  });
});
