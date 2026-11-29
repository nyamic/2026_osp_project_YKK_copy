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

    // ===== 나눔받기 버튼 =====
    const shareButton = document.querySelector(".product-detail-actions .btn--primary");

    if (shareButton) {
        shareButton.addEventListener("click", function () {
            alert("나눔 신청이 완료되었습니다!");

            shareButton.textContent = "나눔완료";
            shareButton.style.backgroundColor = "#d9d9d9";
            shareButton.style.borderColor = "#d9d9d9";
            shareButton.style.color = "#888888";
            shareButton.style.cursor = "default";
            shareButton.disabled = true;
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