import os
import json
import re
import uuid
from datetime import date, datetime

from flask import Flask, jsonify, render_template, request, session, abort, redirect, url_for
from requests.exceptions import RequestException

from database import DBhandler

app = Flask(__name__)

# 상품 상태: DB 값 → 화면 표시 이름 (상품 등록·상세 필터와 같은 이름)
PRODUCT_STATUS_LABELS = {
    "new": "새 상품",
    "like-new": "거의 새 것",
    "used": "사용감 있음",
}
app.jinja_env.globals["PRODUCT_STATUS_LABELS"] = PRODUCT_STATUS_LABELS
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

try:
    DB = DBhandler()
except FileNotFoundError:
    DB = None

DB_DISABLED_MESSAGE = """
    <script>
        alert("DB가 연결되지 않아 사용할 수 없는 기능입니다.");
        history.back();
    </script>
"""
LOGIN_REQUIRED_MESSAGE = """
    <script>
        if (confirm("로그인 후 이용할 수 있는 기능입니다.\\n로그인하시겠습니까?")) {
            location.href = "/login?redirect=" + encodeURIComponent(location.pathname + location.search);
        } else if (history.length > 1) {
            history.back();
        } else {
            location.href = "/";
        }
    </script>
"""

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )
def save_image(image_file):
    """업로드 이미지를 겹치지 않는 이름(uuid)으로 저장하고 파일명을 돌려준다."""
    ext = image_file.filename.rsplit(".", 1)[1].lower()
    img_name = f"{uuid.uuid4().hex}.{ext}"
    os.makedirs("static/images", exist_ok=True)
    image_file.save(os.path.join("static/images", img_name))
    return img_name

def parse_price(value, default=None):
    """가격 필터 값을 0 이상의 정수로 바꾼다. 숫자가 아니면 default."""
    try:
        price = int(value)
    except (TypeError, ValueError):
        return default
    return price if price >= 0 else default

def make_date_text(created_at):
    s = str(created_at)
    if len(s) != 8 or not s.isdigit():
        return ""
    try:
        d = datetime.strptime(s, "%Y%m%d").date()
    except ValueError:
        return ""
    days = (datetime.now().date() - d).days
    if days <= 0:
        ago = "오늘"
    elif days < 30:
        ago = f"{days}일 전"
    elif days < 365:
        ago = f"{days // 30}달 전"
    else:
        ago = f"{days // 365}년 전"
    return f"{d.year}.{d.month:02d}.{d.day:02d} · {ago}"

@app.route('/')
@app.route("/main")
def main_page():
    products = []
    list_error = None

    if DB is None:
        list_error = "DB 설정이 없어 상품 목록을 불러올 수 없습니다."
    else:
        try:
            products = DB.get_products()
        except RequestException:
            app.logger.exception("홈 상품 목록 조회 실패")
            list_error = "상품 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요."

    # 판매 중인 상품을 먼저, 그 안에서 최신 등록순으로 6개
    products.sort(key=lambda p: (not p.get("sold"), p.get("created_at", 0)), reverse=True)

    return render_template("main.html", products=products[:6], list_error=list_error)
    
@app.route("/view_detail/<name>")
def view_item_detail(name):
    logged_in = session.get("id") is not None

    if DB is None:
        data = {"seller_id": "test", "address": "서울특별시 서대문구 이화여대길 52",
                "price": 5000, "status": "새 상품", "img_path": "product1.jpg"}
        return render_template("product_detail.html", name=name, data=data, img_path="product1.jpg",
                               images=["product1.jpg"], logged_in=logged_in, sold=True)

    data = DB.get_item_byname(str(name))
    if data is None:
        abort(404)
    img_path = data.get("img_path")
    # 예전 상품은 img_path 한 장만 있으므로 그것을 목록으로 사용
    images = [i for i in (data.get("images") or []) if i] or ([img_path] if img_path else [])
    is_owner = logged_in and session.get("id") == data.get("seller_id")
    return render_template("product_detail.html", name=name, data=data, img_path=img_path,
                           images=images, logged_in=logged_in, sold=bool(data.get("sold")),
                           is_owner=is_owner)

@app.route("/submit_item_post", methods=["POST"])
def regist_product():
        if DB is None:
            return DB_DISABLED_MESSAGE
        user_id = session.get("id")
        if user_id is None:
            return LOGIN_REQUIRED_MESSAGE, 401
        data = request.form
        # 사진은 여러 장 올릴 수 있음 (첫 장이 대표 사진)
        image_files = [f for f in request.files.getlist("productImage") if f and f.filename]

        # 필수 항목 검사
        required_fields = [
            "productName",
            "productPrice",
            "category",
            "productStatus",
            "address",
            "productDescription"
        ]

        for field in required_fields:
            if not data.get(field):
                return """
                <script>
                    alert("모든 항목을 입력해주세요.");
                    history.back();
                </script>
                """

        # 이미지 검사
        if not image_files:
            return """
            <script>
                alert("상품 이미지를 등록해주세요.");
                history.back();
            </script>
            """
        if not all(allowed_file(f.filename) for f in image_files):
            return """
            <script>
                alert("지원하지 않는 이미지 형식입니다.\\nPNG, JPG, JPEG, GIF, WEBP 파일만 업로드할 수 있습니다.");
                history.back();
            </script>
            """

        product_name = data["productName"].strip()
        if not product_name or re.search(r"[.$#\[\]/]", product_name):
            return """
            <script>
                alert("상품명에는 . $ # [ ] / 문자를 사용할 수 없습니다.");
                history.back();
            </script>
            """

        # 거래 장소 처리
        address = data["address"]

        if address == "직접 입력":
            address = data.get("customAddress", "").strip()

            if not address:
                return """
                <script>
                    alert("거래 장소를 입력해주세요.");
                    history.back();
                </script>
                """

        # 가격 검사
        try:
            price = int(data["productPrice"])
            if price < 0:
                raise ValueError
        except ValueError:
            return """
            <script>
                alert("올바른 가격을 입력해주세요.");
                history.back();
            </script>
            """

        # 이미지 저장 (같은 이름 파일 덮어쓰기 방지)
        img_names = [save_image(f) for f in image_files]

        item_data = {
            "seller_id": user_id,
            "price": price,
            "address": address,
            "status": data["productStatus"],
            "category": data["category"],
            "description": data["productDescription"]
        }
        # DB 등록
        if not DB.insert_item(product_name, item_data, img_names):
            for img_name in img_names:
                try:
                    os.remove(os.path.join("static/images", img_name))
                except OSError:
                    pass
            return """
            <script>
                alert("이미 같은 이름의 상품이 있습니다. 다른 상품명을 입력해주세요.");
                history.back();
            </script>
            """

        return redirect(url_for("product_list"))

def safe_redirect_target(target):
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("main_page")

@app.route("/login", methods=["GET", "POST"])
def login():
    redirect_to = request.values.get("redirect", "")
    if request.method == "GET":
        if session.get("id"):
            return redirect(safe_redirect_target(redirect_to))
        return render_template("login.html", redirect_to=redirect_to)

    if DB is None:
        return DB_DISABLED_MESSAGE

    user_id = request.form.get("id", "").strip()
    pw = request.form.get("pw", "")

    def login_failed(message, status):
        return render_template("login.html", error=message, login_id=user_id,
                               redirect_to=redirect_to), status

    if not user_id or not pw:
        return login_failed("아이디와 비밀번호를 입력해 주세요.", 400)
    try:
        found = DB.find_user(user_id, pw)
    except RequestException:
        app.logger.exception("로그인 조회 실패")
        return login_failed("로그인 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.", 503)
    if not found:
        return login_failed("아이디 또는 비밀번호가 올바르지 않습니다.", 401)

    session.clear()
    session["id"] = user_id
    return redirect(safe_redirect_target(redirect_to))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main_page"))

@app.route("/signup")
def signup():
    return render_template("signup.html")

def alert_back(message):
    return f"<script>alert({json.dumps(message, ensure_ascii=False)}); history.back();</script>"

ID_PATTERN = r"[a-z0-9]{4,20}"

def is_sequential(text):
    codes = [ord(c) for c in text.lower()]
    step = codes[1] - codes[0]
    return abs(step) == 1 and all(b - a == step for a, b in zip(codes, codes[1:]))

def password_problem(pw, user_id):
    if len(pw) < 8:
        return "비밀번호는 8자 이상으로 입력해 주세요."
    if re.fullmatch(r"(.{1,4})\1+", pw):
        return "같은 문자나 패턴만 반복된 비밀번호는 사용할 수 없습니다."
    if is_sequential(pw):
        return "연속된 문자로만 된 비밀번호는 사용할 수 없습니다."
    kinds = sum(bool(re.search(p, pw)) for p in (r"[A-Za-z]", r"[0-9]", r"[^A-Za-z0-9]"))
    if kinds < 2:
        return "영문, 숫자, 특수문자 중 2가지 이상을 함께 사용해 주세요."
    if len(user_id) >= 3 and user_id.lower() in pw.lower():
        return "비밀번호에 아이디를 포함할 수 없습니다."
    return None

@app.route("/check_id")
def check_id():
    if DB is None:
        return jsonify({"error": "DB unavailable"}), 503
    user_id = request.args.get("id", "").strip()
    if not re.fullmatch(ID_PATTERN, user_id):
        return jsonify({"error": "Invalid ID format"}), 400
    return jsonify({"available": DB.user_duplicate_check(user_id)})

@app.route("/signup_post", methods=['POST'])
def register_user():
    if DB is None:
        return DB_DISABLED_MESSAGE
    data = request.form
    if not all(data.get(key, "").strip() for key in ("id", "pw", "email", "phone")):
        return alert_back("모든 항목을 입력해 주세요.")
    if not re.fullmatch(ID_PATTERN, data["id"].strip()):
        return alert_back("아이디는 영문 소문자와 숫자 4~20자로 입력해 주세요.")
    problem = password_problem(data["pw"], data["id"].strip())
    if problem:
        return alert_back(problem)
    if data["pw"] != data.get("password_confirm"):
        return alert_back("비밀번호가 일치하지 않습니다.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", data["email"].strip()):
        return alert_back("올바른 이메일 주소를 입력해 주세요.")
    if not re.fullmatch(r"\d{2,3}-\d{3,4}-\d{4}", data["phone"].strip()):
        return alert_back("올바른 전화번호를 입력해 주세요.")
    conflict = DB.insert_user(data, data["pw"])
    if conflict:
        label = {"id": "아이디", "email": "이메일", "phone": "전화번호"}[conflict]
        return alert_back(f"이미 사용 중인 {label}입니다.")
    return (
        '<script>alert("회원가입이 완료되었습니다. 로그인해 주세요."); '
        f'location.href = "{url_for("login")}";</script>'
    )

@app.route("/products")
def product_list():
    products = []
    list_error = None
    location_options = ["ECC", "학관", "아산공학관", "중앙도서관", "한우리집"]
    selected_locations = []

    if DB is None:
        list_error = "DB 설정이 없어 상품 목록을 불러올 수 없습니다."
    else:
        try:
            products = DB.get_products()
            heart_counts = DB.get_heart_counts()

            default_locations = ["ECC", "학관", "아산공학관", "중앙도서관", "한우리집"]

            custom_locations = sorted({
                product["address"].strip()
                for product in products
                if product.get("address") and
                product["address"].strip().casefold()
                not in [loc.casefold() for loc in default_locations]
            })

            location_options = default_locations + custom_locations

            for product in products:
                product["like_count"] = heart_counts.get(product["name"], 0)
            
            # 필터링
            category = request.args.get("category", "all")
            min_price = request.args.get("min_price", "0")
            max_price = request.args.get("max_price", "")
            conditions = request.args.getlist("condition")
            locations = request.args.getlist("location")

            if "condition" not in request.args:
                conditions = ["new", "like-new", "used"]
            if "location" not in request.args:
                locations = location_options
            if "__none__" in locations:
                locations = []
            if "__none__" in conditions:
                conditions = []
            if "__none__" in locations:
                locations = []
            min_price = parse_price(min_price, 0)
            max_price = parse_price(max_price)

            filtered_products = []

            for product in products:
                if category != "all" and product["category"] != category:
                    continue
                price = product["price"]
                if price < min_price:
                    continue
                if max_price is not None and price > max_price:
                    continue
                if product["status"] not in conditions:
                    continue
                address = product["address"].strip().casefold()
                if address not in[
                    location.strip().casefold()
                    for location in locations
                ]:
                    continue
                filtered_products.append(product)

            # 정렬
            sort_type = request.args.get("sort", "default")

            if sort_type == "wishlist":
                filtered_products.sort(
                    key=lambda product: product["like_count"],
                    reverse=True
                )
            elif sort_type == "latest":
                filtered_products.sort(
                    key=lambda product: product["created_at"],
                    reverse=True
                )
            elif sort_type == "price-low":
                filtered_products.sort(
                    key=lambda product: product["price"]
                )
            elif sort_type == "price-high":
                filtered_products.sort(
                    key=lambda product: product["price"],
                    reverse=True
                )

            products = filtered_products    
        except RequestException:
            app.logger.exception("상품 목록 조회 실패")
            list_error = (
                "상품 목록을 불러오지 못했습니다. "
                "잠시 후 다시 시도해 주세요."
            )
            products = []

    # 한 페이지에 상품 6개 표시
    per_page = 6
    total_pages = (len(products) + per_page - 1) // per_page

    # 잘못된 페이지 번호는 유효한 범위로 조정
    page = request.args.get("page", default=1, type=int)
    page = min(max(page, 1), max(total_pages, 1))

    start = (page - 1) * per_page

    # 정렬·페이지 외의 조건이 걸려 있으면 '조건에 맞는 상품 없음'으로 안내
    filtered = bool(set(request.args) - {"page", "sort"})

    return render_template(
        "product_list.html",
        products=products[start:start + per_page],
        per_page=per_page,
        filtered=filtered,
        page=page,
        total_pages=total_pages,
        list_error=list_error,
        location_options=location_options,
        selected_locations=selected_locations
    ), (503 if list_error else 200)

@app.route("/products/register")
def product_register():
    if session.get("id") is None:
        return LOGIN_REQUIRED_MESSAGE, 401
    return render_template("product_register.html", writer_id=session["id"])


@app.route("/reviews")
def review_list():
    reviews = []
    list_error = None

    if DB is None:
        list_error = "DB 설정이 없어 리뷰 목록을 불러올 수 없습니다."
    else:
        try:
            reviews = DB.get_reviews()
        except RequestException:
            app.logger.exception("리뷰 목록 조회 실패")
            list_error = "리뷰 목록을 불러오지 못했습니다."

    # 정렬 기준 가져오기
    sort = request.args.get("sort", "latest")

    if sort not in ["latest", "helpful"]:
        sort = "latest"

    # 정렬
    if sort == "latest":
        reviews.sort(
            key=lambda review: review.get("created_at", ""),
            reverse=True
        )
    elif sort == "helpful":
        reviews.sort(
            key=lambda review: review.get("helpful_count", 0),
            reverse=True
        )

    # 페이지네이션
    per_page = 6
    total_pages = (len(reviews) + per_page - 1) // per_page

    page = request.args.get("page", default=1, type=int)
    page = min(max(page, 1), max(total_pages, 1))

    start = (page - 1) * per_page

    return render_template(
        "review_list.html",
        reviews=reviews[start:start + per_page],
        per_page=per_page,
        page=page,
        total_pages=total_pages,
        sort=sort,
        list_error=list_error,
    ), (503 if list_error else 200)

@app.route("/reviews/<review_key>")
def review_detail(review_key):
    if DB is None:
        return DB_DISABLED_MESSAGE
    review = DB.get_review_bykey(review_key)
    if review is None:
        return "존재하지 않는 리뷰입니다.", 404
    user_id = session.get("id")
    return render_template("review_detail.html", review=review,
                           helped=bool(user_id) and user_id in review["helpful_users"],
                           is_owner=bool(user_id) and user_id == review.get("writer_id"),
                           date_text=make_date_text(review["created_at"]))
@app.route("/reviews/<review_key>/helpful", methods=["POST"])
def review_helpful(review_key):
    if DB is None:
        return jsonify({"error": "DB not connected"}), 503
    user_id = session.get("id")
    if user_id is None:
        return jsonify({"error": "Login required"}), 401
    result = DB.toggle_helpful(review_key, user_id)
    if result is None:
        return jsonify({"error": "not found"}), 404
    count, helped = result
    return jsonify({"helpful_count": count, "helped": helped})

@app.route("/reviews/register", methods=["GET"])
def review_register():
    if session.get("id") is None:
        return LOGIN_REQUIRED_MESSAGE, 401
    product_name = request.args.get("productName", "").strip()
    is_product_selected = bool(product_name)
    return render_template("review_register.html", writer_id=session["id"], product_name=product_name, is_product_selected=is_product_selected)

@app.route("/giveaways/register")
def free_register():
    if session.get("id") is None:
        return LOGIN_REQUIRED_MESSAGE, 401
    return render_template("free_register.html", today=datetime.now().date().isoformat(), writer_id=session["id"])

@app.route("/regist/review", methods=["POST"])
def regist_review():
    if DB is None:
        return DB_DISABLED_MESSAGE
    writer_id = session.get("id")
    if writer_id is None:
        return LOGIN_REQUIRED_MESSAGE, 401
    data = request.form.to_dict()
    data["writerId"] = writer_id
    image_file = request.files.get("reviewImage")

    product_name = data.get("productName", "").strip()
    rating = data.get("rating", "").strip()
    title = data.get("reviewTitle", "").strip()
    content = data.get("reviewContent", "").strip()

    if not all([product_name, rating, title, content]):
        return """
        <script>
            alert("모든 항목을 입력해주세요.");
            history.back();
        </script>
        """ 
    
    if not image_file or not image_file.filename:
        return """
        <script>
            alert("리뷰 이미지를 첨부해주세요.");
            history.back();
        </script>
        """ 

    if not allowed_file(image_file.filename):
        return """
        <script>
            alert("지원하지 않는 이미지 형식입니다.");
            history.back();
        </script>
        """ 

    if rating not in ["1", "2", "3", "4", "5"]:
        return """
        <script>
            alert("올바른 평점을 선택해주세요.");
            history.back();
        </script>
        """

    img_name = save_image(image_file)

    DB.insert_review(data, img_name)

    return """
    <script>
        alert("리뷰가 등록되었습니다.");
        location.href = "/reviews";
    </script>
    """

@app.route("/item_like/<name>", methods=["GET", "POST"])
def item_like(name):
    if DB is None:
        return jsonify({"error": "DB unavailable"}), 503
    user_id = session.get("id")
    if user_id is None:
        return jsonify({"error": "Login required"}), 401
    if request.method == "GET":
        liked = DB.get_heart(user_id, name)
        return jsonify({"liked": liked})
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("liked"), bool):
        return jsonify({"error": "Invalid request"}), 400
    saved = DB.set_heart(user_id, name, data["liked"])
    return jsonify({"liked": saved})

@app.route("/wishlist")
def wishlist():
    user_id = session.get("id")
    if user_id is None:
        return LOGIN_REQUIRED_MESSAGE, 401

    wishlist_items = []
    list_error = None

    if DB is None:
        list_error = "DB 설정이 없어 상품 목록을 불러올 수 없습니다."
    else:
        try:
            wishlist_items = DB.get_wishlist_items(user_id)      # products → wishlist_items
            heart_counts = DB.get_heart_counts()

            for product in wishlist_items:                        # products → wishlist_items
                product["like_count"] = heart_counts.get(product["name"], 0)

            # 필터링
            category = request.args.get("category", "all")
            min_price = request.args.get("min_price", "0")
            max_price = request.args.get("max_price", "")
            conditions = request.args.getlist("condition")
            locations = request.args.getlist("location")

            if "condition" not in request.args:
                conditions = ["new", "like-new", "used"]
            if "__none__" in conditions:
                conditions = []
            if "__none__" in locations:
                locations = []
            min_price = parse_price(min_price, 0)
            max_price = parse_price(max_price)

            filtered_products = []

            for product in wishlist_items:                        # products → wishlist_items
                if category != "all" and product["category"] != category:
                    continue
                price = product["price"]
                if price < min_price:
                    continue
                if max_price is not None and price > max_price:
                    continue
                if product["status"] not in conditions:
                    continue
                if "location" in request.args:
                    address = product["address"].lower()
                    if not any(location.lower() in address for location in locations):
                        continue
                filtered_products.append(product)

            # 정렬
            sort_type = request.args.get("sort", "default")

            if sort_type == "wishlist":
                filtered_products.sort(key=lambda p: p["like_count"], reverse=True)
            elif sort_type == "latest":
                filtered_products.sort(key=lambda p: p["created_at"], reverse=True)
            elif sort_type == "price-low":
                filtered_products.sort(key=lambda p: p["price"])
            elif sort_type == "price-high":
                filtered_products.sort(key=lambda p: p["price"], reverse=True)

            wishlist_items = filtered_products                    # products → wishlist_items
        except RequestException:
            app.logger.exception("상품 목록 조회 실패")
            list_error = "상품 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요."
            wishlist_items = []

    # ↓ else 밖으로 내어쓰기
    per_page = 6
    total_pages = (len(wishlist_items) + per_page - 1) // per_page

    page = request.args.get("page", default=1, type=int)
    page = min(max(page, 1), max(total_pages, 1))
    start = (page - 1) * per_page

    filtered = bool(set(request.args) - {"page", "sort"})

    return render_template(
        "wishlist.html",
        wishlist_items=wishlist_items[start:start + per_page],   # 이제 원래 코드 그대로 맞아요
        per_page=per_page,
        filtered=filtered,
        page=page,
        total_pages=total_pages,
        list_error=list_error,
    ), (503 if list_error else 200)

@app.route("/giveaways")
def giveaway_home():
    giveaways = []
    list_error = None
    
    if DB is None:
        list_error = "DB 설정이 없어 무료나눔 목록을 불러올 수 없습니다."
    else:
        try:
            giveaways = DB.get_giveaways()
        except (RequestException, ValueError, TypeError):
            app.logger.exception("무료나눔 목록 조회 실패")
            list_error = (
                "무료나눔 목록을 불러오지 못했습니다. "
                "잠시 후 다시 시도해 주세요."
            )
    
    # 한 페이지에 물품 6개 표시
    per_page = 6
    total_pages = (len(giveaways) + per_page - 1) // per_page
    
    # 잘못된 페이지 번호는 유효한 범위로 조정
    page = request.args.get("page", default=1, type=int)
    page = min(max(page, 1), max(total_pages, 1))
    
    start = (page - 1) * per_page
    
    # 현재 페이지 주변의 페이지 번호 표시
    page_numbers = range(
        max(1, page - 2),
         min(total_pages, page + 2) + 1
    )
    
    return render_template(
        "giveaway_home.html",
        giveaways=giveaways[start:start + per_page],
        page=page,
        total_pages=total_pages,
        page_numbers=page_numbers,
        list_error=list_error,
    ), (503 if list_error else 200)

@app.route("/submit_free_post", methods=["POST"])
def free_submit_post():
    if DB is None:
        return DB_DISABLED_MESSAGE
    writer_id = session.get("id")
    if writer_id is None:
        return LOGIN_REQUIRED_MESSAGE, 401

    sharing_date = (request.form.get("sharingDate") or "").strip()
    try:
         parsed_date = date.fromisoformat(sharing_date)
    except ValueError:
        return alert_back("나눔 날짜를 올바르게 선택해 주세요.")

    if parsed_date < date.today():
        return alert_back("오늘 이전 날짜는 선택할 수 없습니다.")

    data = request.form.to_dict()
    data["writerId"] = writer_id
    image_files = request.files.getlist("freeImage")

    product_name = data.get("productName", "").strip()
    product_status = data.get("productStatus", "").strip()
    sharing_location = data.get("sharingLocation", "").strip()
    sharing_date = data.get("sharingDate", "").strip()
    sharing_time = data.get("sharingTime", "").strip()
    product_quantity = data.get("productQuantity", "").strip()
    product_description = data.get("productDescription", "").strip()

    if not all([
        product_name,
        product_status,
        sharing_location,
        sharing_date,
        sharing_time,
        product_quantity,
        product_description
    ]):
        return """
        <script>
            alert("모든 항목을 입력해주세요.");
            history.back();
        </script>
        """

    if product_status not in ["new", "like-new", "used"]:
        return """
        <script>
            alert("올바른 물품 상태를 선택해주세요.");
            history.back();
        </script>
        """

    if not product_quantity.isdigit() or int(product_quantity) < 1:
        return """
        <script>
            alert("수량은 1개 이상 입력해주세요.");
            history.back();
        </script>
        """

    if not image_files or any(not file.filename for file in image_files):
        return """
        <script>
            alert("이미지를 선택해주세요.");
            history.back();
        </script>
        """

    for image_file in image_files:
        if not allowed_file(image_file.filename):
            return """
            <script>
                alert("지원하지 않는 이미지 형식입니다.");
                history.back();
            </script>
            """

    img_names = [save_image(image_file) for image_file in image_files]

    DB.insert_free(data, img_names)

    return """
    <script>
        alert("무료나눔이 등록되었습니다.");
        location.href = "/giveaways";
    </script>
    """
@app.route("/giveaways/detail")
def giveaway_detail():
    free_key = request.args.get("free_key")

    if not free_key or DB is None:
        return redirect(url_for("giveaway_home"))

    free = DB.get_free(free_key)
    if free is None:
        return redirect(url_for("giveaway_home"))

    user_id = session.get("id")
    is_owner = bool(user_id) and user_id == free.get("writer_id")
    application = free["applicants"].get(user_id, {})
    application_status = application.get("status", "")
    remaining = free["remaining"]
    pending_count = sum(a.get("status") == "pending" for a in free["applicants"].values())
    return render_template("free_detail.html", free=free, is_owner=is_owner,
                           application_status=application_status, remaining=remaining,
                           pending_count=pending_count)

@app.route("/giveaways/<free_key>/apply", methods=["POST"])
def apply_free(free_key):
    """나눔받기 신청: 로그인 필요, 작성자 본인 불가, 1인 1회, 수량이 남아 있을 때만"""
    user_id = session.get("id")
    if user_id is None:
        return jsonify({"error": "Login required"}), 401
    if DB is None:
        return jsonify({"error": "DB unavailable"}), 503
    try:
        result = DB.apply_free(free_key, user_id)
    except RequestException:
        app.logger.exception("나눔 신청 저장 실패")
        return jsonify({"result": "unavailable"}), 503
    status = {"ok": 200, "not_found": 404, "owner": 403, "already": 409,
              "closed": 409, "busy": 503}[result]
    return jsonify({"result": result}), status


@app.route("/giveaways/<free_key>/approve", methods=["POST"])
def approve_free(free_key):
    user_id = session.get("id")
    if user_id is None:
        return jsonify({"error": "Login required"}), 401
    if DB is None:
        return jsonify({"result": "unavailable"}), 503
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"result": "invalid"}), 400
    applicant_id = data.get("applicant_id")
    if not isinstance(applicant_id, str) or not re.fullmatch(ID_PATTERN, applicant_id):
        return jsonify({"result": "invalid"}), 400
    try:
        result = DB.approve_free(free_key, user_id, applicant_id)
    except RequestException:
        app.logger.exception("나눔 승인 저장 실패")
        return jsonify({"result": "unavailable"}), 503
    status = {"ok": 200, "not_found": 404, "forbidden": 403, "already": 409,
              "closed": 409, "invalid": 400, "busy": 503}[result]
    return jsonify({"result": result}), status

@app.route("/buy_item/<name>", methods=["POST"])
def buy_item(name):
    user_id = session.get("id")
    if user_id is None:
        return jsonify({"error": "Login required"}), 401
    if DB is None:
        return jsonify({"error": "DB unavailable"}), 503
    # 판매자 본인은 자기 상품을 구매할 수 없음
    item = DB.get_item_byname(name)
    if isinstance(item, dict) and item.get("seller_id") == user_id:
        return jsonify({"error": "Own item"}), 403
    result = DB.buy_item(name, user_id)
    if result == "not_found":
        return jsonify({"error": "Not found"}), 404
    if result == "already_sold":
        return jsonify({"error": "Already sold"}), 409
    return jsonify({"sold": True})

  

# ===== 게시글 삭제: 작성자 본인만 =====
def delete_if_owner(owner_id, remove):
    user_id = session.get("id")
    if user_id is None:
        return jsonify({"error": "Login required"}), 401
    if owner_id is None:
        return jsonify({"error": "Not found"}), 404
    if owner_id != user_id:
        return jsonify({"error": "Forbidden"}), 403
    remove()
    return jsonify({"deleted": True})

@app.route("/products/<name>/delete", methods=["POST"])
def delete_product(name):
    if DB is None:
        return jsonify({"error": "DB unavailable"}), 503
    item = DB.get_item_byname(name)
    owner = item.get("seller_id") if isinstance(item, dict) else None
    return delete_if_owner(owner, lambda: DB.delete_item(name))

@app.route("/reviews/<review_key>/delete", methods=["POST"])
def delete_review(review_key):
    if DB is None:
        return jsonify({"error": "DB unavailable"}), 503
    review = DB.get_review_bykey(review_key)
    owner = review.get("writer_id") if review else None
    return delete_if_owner(owner, lambda: DB.delete_review(review_key))

@app.route("/giveaways/<free_key>/delete", methods=["POST"])
def delete_free(free_key):
    if DB is None:
        return jsonify({"error": "DB unavailable"}), 503
    free = DB.get_free(free_key)
    owner = free.get("writer_id") if free else None
    return delete_if_owner(owner, lambda: DB.delete_free(free_key))

if __name__ == '__main__':
    app.run(debug=True)
