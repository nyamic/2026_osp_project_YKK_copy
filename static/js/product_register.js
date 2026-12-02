// 상품 사진: 여러 장 선택 가능 (첫 장이 대표 사진)
// - 파일을 다시 고르면 기존 선택에 이어서 추가
// - 미리보기에서 이전/다음으로 넘겨 보기
const imageInput = document.getElementById("product-image");
const imagePreview = document.getElementById("product-image-preview");
const imageCount = document.getElementById("product-image-count");
const countBox = document.querySelector(".product-register-page .image-count");
const navBox = document.querySelector(".product-register-page .image-navigation");
const prevButton = document.getElementById("product-image-prev");
const nextButton = document.getElementById("product-image-next");
const addressSelect = document.getElementById("product-address");
const customAddressInput = document.getElementById("custom-address");

let selectedFiles = [];
let currentIndex = 0;

function updatePreview() {
  if (selectedFiles.length === 0) {
    imagePreview.removeAttribute("src");
    imagePreview.style.display = "none";
    countBox.hidden = true;
    navBox.hidden = true;
    return;
  }

  imagePreview.src = URL.createObjectURL(selectedFiles[currentIndex]);
  imagePreview.style.display = "block";

  imageCount.textContent = `${currentIndex + 1} / ${selectedFiles.length}`;
  countBox.hidden = false;
  navBox.hidden = selectedFiles.length <= 1;
}

imageInput.addEventListener("change", function () {
  const newFiles = Array.from(this.files);
  const validFiles = newFiles.filter((file) => file.type.startsWith("image/"));

  if (validFiles.length !== newFiles.length) {
    // form_validation.js가 이 문구를 사진 상자 안에 표시
    imageInput.dataset.rejectMessage = "이미지 파일만 선택해 주세요.";
  }

  // 새로 고른 파일을 기존 선택 뒤에 추가 (input에도 전체 목록을 다시 넣어 함께 전송)
  const previousLength = selectedFiles.length;
  selectedFiles = [...selectedFiles, ...validFiles];

  const dataTransfer = new DataTransfer();
  selectedFiles.forEach((file) => dataTransfer.items.add(file));
  imageInput.files = dataTransfer.files;

  if (validFiles.length > 0) currentIndex = previousLength;
  updatePreview();
});

prevButton.addEventListener("click", function () {
  if (selectedFiles.length === 0) return;
  currentIndex = (currentIndex - 1 + selectedFiles.length) % selectedFiles.length;
  updatePreview();
});

nextButton.addEventListener("click", function () {
  if (selectedFiles.length === 0) return;
  currentIndex = (currentIndex + 1) % selectedFiles.length;
  updatePreview();
});

addressSelect.addEventListener("change", function () {
    if (this.value === "직접 입력") {
        customAddressInput.style.display = "block";
        customAddressInput.required = true;
    } else {
        customAddressInput.style.display = "none";
        customAddressInput.required = false;
        customAddressInput.value = "";
    }
});