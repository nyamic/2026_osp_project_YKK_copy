document.addEventListener("DOMContentLoaded", function () {

    // ===== 이미지 슬라이더 =====
    const box = document.querySelector(".product-detail-image");
    const mainImage = document.getElementById("productMainImage");
    const prevButton = document.querySelector(".image-prev");
    const nextButton = document.querySelector(".image-next");

    if (box && mainImage && prevButton && nextButton) {

        // HTML이 넘겨준 이미지 목록 읽기
        const base = box.dataset.base || "";
        let names = [];
        try {
            names = JSON.parse(box.dataset.images || "[]");
        } catch (e) {
            names = [];
        }
        const images = names.map(name => base + name);

        if (images.length <= 1) {
            // 사진이 1장이면 화살표 숨기기
            prevButton.style.display = "none";
            nextButton.style.display = "none";
        } else {
            let currentIndex = 0;

            function updateImage() {
                mainImage.src = images[currentIndex];
            }

            prevButton.addEventListener("click", function () {
                currentIndex = (currentIndex - 1 + images.length) % images.length;
                updateImage();
            });

            nextButton.addEventListener("click", function () {
                currentIndex = (currentIndex + 1) % images.length;
                updateImage();
            });
        }
    }

    // ===== 나눔받기 버튼: 서버에 신청 저장 =====
    const shareButton = document.getElementById("shareBtn");

    if (shareButton) {
        shareButton.addEventListener("click", async function () {
            if (!confirm("이 물품의 나눔을 신청할까요?")) return;

            shareButton.disabled = true;
            try {
                const res = await fetch(shareButton.dataset.applyUrl, { method: "POST" });
                const data = await res.json().catch(() => ({}));

                if (res.ok) {
                    alert("나눔 신청이 완료되었습니다!");
                    location.reload(); // 남은 수량과 버튼 상태 갱신
                    return;
                }
                if (res.status === 401) {
                    if (confirm("로그인 후 이용할 수 있는 기능입니다.\n로그인하시겠습니까?")) {
                        const back = encodeURIComponent(location.pathname + location.search);
                        location.href = `/login?redirect=${back}`;
                    }
                } else if (res.status === 403) {
                    alert("본인이 등록한 나눔은 신청할 수 없습니다.");
                } else if (data.result === "already") {
                    alert("이미 신청한 나눔입니다.");
                    location.reload();
                    return;
                } else if (data.result === "closed") {
                    alert("수량이 모두 소진되어 나눔이 마감되었습니다.");
                    location.reload();
                    return;
                } else {
                    alert("신청 중 문제가 생겼습니다. 잠시 후 다시 시도해 주세요.");
                }
            } catch (e) {
                alert("네트워크 오류가 발생했습니다.");
            }
            shareButton.disabled = false;
        });
    }

    // ===== 뒤로가기 버튼 =====
    const backButton = document.querySelector(".product-detail-actions .btn--secondary");

    if (backButton) {
        backButton.addEventListener("click", function () {
            history.back();
        });
    }

});