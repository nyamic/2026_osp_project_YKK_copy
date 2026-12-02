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
                    alert("신청이 접수되었습니다. 글쓴이가 승인하면 나눔이 확정됩니다.");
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

    // ===== 작성자 승인 =====
    let approving = false;
    const approvalButtons = document.querySelectorAll("[data-approve-url]");
    approvalButtons.forEach((button) => {
        button.addEventListener("click", async () => {
            if (approving) return;
            if (!confirm(`@${button.dataset.applicantId} 님의 나눔 신청을 승인할까요?`)) return;
            approving = true;
            approvalButtons.forEach((item) => { item.disabled = true; });
            try {
                const res = await fetch(button.dataset.approveUrl, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ applicant_id: button.dataset.applicantId }),
                });
                const data = await res.json().catch(() => ({}));
                if (res.ok) {
                    alert("승인되었습니다. 남은 수량이 반영됩니다.");
                    location.reload();
                } else if (res.status === 401) {
                    alert("다시 로그인해 주세요.");
                    const back = encodeURIComponent(location.pathname + location.search);
                    location.href = `/login?redirect=${back}`;
                } else if (res.status === 403) {
                    alert("글쓴이만 승인할 수 있습니다.");
                } else if (data.result === "already" || data.result === "closed" || res.status === 404) {
                    const messages = {
                        already: "이미 승인된 신청입니다.",
                        closed: "수량이 모두 배정되어 승인할 수 없습니다.",
                    };
                    alert(messages[data.result] || "게시글이나 신청을 찾을 수 없습니다.");
                    location.reload();
                } else {
                    alert("승인 처리에 실패했습니다. 새로고침으로 상태를 확인한 후 다시 시도해 주세요.");
                }
            } catch (error) {
                alert("연결을 확인해 주세요. 새로고침으로 승인 상태를 확인한 후 다시 시도해 주세요.");
            } finally {
                approving = false;
                approvalButtons.forEach((item) => { item.disabled = false; });
            }
        });
    });

    // ===== 뒤로가기 버튼 =====
    const backButton = document.querySelector(".product-detail-actions .btn--secondary");

    if (backButton) {
        backButton.addEventListener("click", function () {
            history.back();
        });
    }

});
