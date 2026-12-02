// 로그인 여부 확인 (방식 확정되면 이 함수만 수정)
function isLoggedIn() {
  return document.getElementById("buyBtn").dataset.loggedIn === "true";
}

async function handleBuy() {
  const btn = document.getElementById("buyBtn");

  if (!isLoggedIn()) {
    if (confirm("로그인 후 이용할 수 있는 기능입니다.\n로그인하시겠습니까?")) {
      const back = encodeURIComponent(location.pathname + location.search);
      location.href = `/login?redirect=${back}`;
    }
    return;
  }

  if (!confirm("이 상품을 구매하시겠습니까?")) return;

  try {
    const res = await fetch(`/buy_item/${encodeURIComponent(btn.dataset.name)}`, {
      method: "POST",
      credentials: "include",
    });
    if (res.ok) {
      alert("구매가 완료되었습니다!");
      btn.textContent = "구매완료";
      btn.disabled = true;
    } else if (res.status === 409) {
      alert("이미 판매된 상품입니다.");
      location.reload();
    } else if (res.status === 403) {
      alert("본인이 등록한 상품은 구매할 수 없습니다.");
    } else if (res.status === 401) {
      alert("로그인이 만료되었습니다. 다시 로그인해 주세요.");
    } else {
      alert("구매 처리 중 문제가 생겼습니다.");
    }
  } catch (e) {
    alert("네트워크 오류가 발생했습니다.");
  }
}

function goBack() {
  if (document.referrer || window.history.length > 1) {
    history.back();
  } else {
    location.href = "/products"; // TODO: 상품 목록 페이지 주소 확인
  }
}

// 내가 올린 상품이면 구매 버튼 대신 삭제 버튼이 있으므로, 있을 때만 연결
document.getElementById("buyBtn")?.addEventListener("click", handleBuy);
document.getElementById("backBtn").addEventListener("click", goBack);
// 상품 사진 넘겨 보기 (등록할 때 올린 사진 목록 사용)
(function () {
  const box = document.querySelector(".product-detail-image");
  const mainImage = document.getElementById("productMainImage");
  const imageCount = document.getElementById("imageCount");
  const prevButton = document.querySelector(".image-prev");
  const nextButton = document.querySelector(".image-next");
  if (!box || !mainImage || !prevButton || !nextButton) return;

  let names = [];
  try {
    names = JSON.parse(box.dataset.images || "[]");
  } catch (e) {
    names = [];
  }
  const images = names.map((name) => (box.dataset.base || "") + name);
  if (images.length <= 1) return; // 한 장이면 버튼과 숫자는 템플릿에서 숨김

  let currentIndex = 0;
  function show() {
    mainImage.src = images[currentIndex];
    if (imageCount) imageCount.textContent = `${currentIndex + 1}/${images.length}`;
  }

  prevButton.addEventListener("click", () => {
    currentIndex = (currentIndex - 1 + images.length) % images.length;
    show();
  });
  nextButton.addEventListener("click", () => {
    currentIndex = (currentIndex + 1) % images.length;
    show();
  });
})();
