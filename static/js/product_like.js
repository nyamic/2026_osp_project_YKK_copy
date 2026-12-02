document.addEventListener("DOMContentLoaded", function () {

    const LIKE_BUTTON_SELECTOR =
        "#productResults .like-button, #wishlistResults .like-button";

    // 하트 아이콘과 상태 표시
    function showLikeState(button, liked) {
        const icon = button.querySelector(".like-icon");

        button.dataset.liked = String(liked);

        icon.src = liked
            ? "/static/images/heart_filled.svg"
            : "/static/images/heart_empty.svg";
    }

    // 상품 카드의 하트 상태 초기화
    window.initializeProductLikes = function () {
        const buttons = document.querySelectorAll(LIKE_BUTTON_SELECTOR);

        buttons.forEach(async button => {
            if (button.dataset.initialized === "true") {
                return;
            }

            button.dataset.initialized = "true";

            // 위시리스트 페이지의 상품은 모두 찜한 상태
            if (button.closest("#wishlistResults")) {
                showLikeState(button, true);
                return;
            }

            button.disabled = true;

            const productName = button.dataset.productName;
            const url = `/item_like/${encodeURIComponent(productName)}`;

            try {
                const response = await fetch(url);

                if (response.status === 401) {
                    showLikeState(button, false);
                    button.disabled = false;
                    return;
                }

                if (!response.ok) {
                    throw new Error("찜 상태를 불러오지 못했습니다.");
                }

                const data = await response.json();

                showLikeState(button, data.liked);
                button.disabled = false;

            } catch (error) {
                console.error(error);
                button.disabled = true;
            }
        });
    };

    // 하트 클릭 이벤트
    document.addEventListener("click", async function (event) {
        const button = event.target.closest(LIKE_BUTTON_SELECTOR);

        if (!button || button.disabled) {
            return;
        }

        event.preventDefault();
        event.stopPropagation();

        const productName = button.dataset.productName;
        const nextState = button.dataset.liked !== "true";

        const url = `/item_like/${encodeURIComponent(productName)}`;

        button.disabled = true;

        try {
            const response = await fetch(url, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    liked: nextState
                })
            });

            if (response.status === 401) {
                if (confirm("로그인 후 이용할 수 있는 기능입니다.\n로그인하시겠습니까?")) {
                    // 로그인 후 지금 보던 페이지로 돌아오기
                    const back = encodeURIComponent(location.pathname + location.search);
                    location.href = `/login?redirect=${back}`;
                }
                return;
            }

            if (!response.ok) {
                throw new Error("찜 상태 변경에 실패했습니다.");
            }

            if (button.closest("#wishlistResults")) {
                // 위시리스트: 카드는 그대로 두고 하트만 바꿈
                showLikeState(button, nextState);
            } else if (window.loadProductResults) {
                // 상품 목록: 현재 필터와 정렬을 유지하면서 목록 갱신
                await window.loadProductResults(
                    window.currentProductUrl || "/products"
                );
            }

        } catch (error) {
            console.error(error);
            alert(error.message);

        } finally {
            button.disabled = false;
        }
    });

    // 최초 상품 목록의 하트 상태 확인
    window.initializeProductLikes();
});