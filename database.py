from datetime import date, datetime
import time
import pyrebase
import json
import hashlib
import re
from urllib.parse import quote
import requests


GIVEAWAY_STATUS_LABELS = {
    "new": "새 상품",
    "like-new": "거의 새 것",
    "used": "사용감 있음",
}


def giveaway_images(value):
    if isinstance(value, list):
        return [name for name in value if name]
    return [value] if value else []


def giveaway_applicants(item):
    """예전 신청 시각 문자열은 기존 수량 반영을 유지하도록 승인으로 취급한다."""
    applicants = {}
    for user_id, value in (item.get("applicants") or {}).items():
        if isinstance(value, str):
            applicants[user_id] = {"status": "approved", "applied_at": value}
        elif isinstance(value, dict):
            applicants[user_id] = dict(value)
    return applicants


def giveaway_remaining(item, applicants):
    approved = sum(value.get("status") == "approved" for value in applicants.values())
    return max(int(item.get("productQuantity", 0) or 0) - approved, 0)


class DBhandler:
    def __init__(self):
        with open('./authentication/firebase_auth.json') as f:
            config = json.load(f)
        firebase = pyrebase.initialize_app(config)
        self.db = firebase.database()
        self.database_url = config["databaseURL"].rstrip("/")
    
    def insert_item(self, name, data, img_paths):
        # img_paths: 저장한 사진 파일명 목록. 목록 화면은 첫 장(img_path)을, 상세 화면은 전체(images)를 사용
        if isinstance(img_paths, str):
            img_paths = [img_paths]
        img_path = img_paths[0] if img_paths else ""
        item_info = {
            "seller_id": data["seller_id"],
            "price": int(data["price"]),
            "address": data["address"],
            "status": data["status"],
            "img_path": img_path,
            "images": list(img_paths),
            "category": data.get("category", ""),
            "description": data["description"],
            "created_at": int(time.time())
        }

        if self.db.child("item").child(name).get().val() is not None:
            return False
        self.db.child("item").child(name).set(item_info)
        return True

    def user_duplicate_check(self, id_string):
        users = self.db.child("user").get()
        if users.val() is None:
            return True
        for res in users.each():
            if (res.val() or {}).get('id') == id_string:
                return False
        return True

    def find_user_conflict(self, user_id, email, phone):
        email = email.strip().lower()
        phone_digits = re.sub(r"\D", "", phone)
        users = self.db.child("user").get().val() or {}
        for user in users.values():
            if not isinstance(user, dict):
                continue
            if user.get("id") == user_id:
                return "id"
            if str(user.get("email", "")).strip().lower() == email:
                return "email"
            if re.sub(r"\D", "", str(user.get("phone", ""))) == phone_digits:
                return "phone"
        return None

    def insert_user(self, data, pw):
        """가입에 성공하면 None, 중복이 있으면 겹친 항목 이름을 돌려준다."""
        user_id = str(data['id']).strip()
        email = data['email'].strip()
        phone = data['phone'].strip()
        conflict = self.find_user_conflict(user_id, email, phone)
        if conflict:
            return conflict
        user_info = {
            "id": user_id,
            "pw": hashlib.sha256(pw.encode('utf-8')).hexdigest(),
            "email": email,
            "phone": phone
        }
        self.db.child("user").push(user_info)
        return None

    def find_user(self, id_string, pw):
        pw_hash = hashlib.sha256(pw.encode('utf-8')).hexdigest()
        users = self.db.child("user").get().val() or {}
        for user in users.values():
            if isinstance(user, dict) and user.get('id') == id_string and user.get('pw') == pw_hash:
                return True
        return False

    def get_reviews(self):
        records = self.db.child("review").get().val() or {}
        reviews = []

        for key, review in records.items():
            if not isinstance(review, dict):
                continue

            reviews.append({
                "key": key,
                "product_name": review.get("product_name", ""),
                "title": review.get("title", ""),
                "content": review.get("content", ""),
                "rating": int(review.get("rating", 0) or 0),
                "img_path": review.get("img_path") or "",
                "created_at": review.get("created_at", ""),
                "helpful_count": int(review.get("helpful_count", 0) or 0)
            })

        return reviews
    
    def get_products(self):
        records = self.db.child("item").get().val() or {}
        products = []

        for key, item in sorted(records.items()):
            if not isinstance(item, dict):
                continue

            products.append({
                "key": key,
                "name": key,
                "price": int(item.get("price", 0) or 0),
                "img_path": item.get("img_path") or "",
                "status": item.get("status", ""),
                "address": item.get("address", ""),
                "category": item.get("category", ""),
                "created_at": int(item.get("created_at", 0) or 0),
                "sold": bool(item.get("sold"))
            })

        return products

    
    def get_wishlist_items(self, user_id):
        # 이 사용자가 하트를 누른 기록: {상품이름: {"liked": True/False}}
        hearts = self.db.child("heart").child(str(user_id)).get().val() or {}

        liked_names = [
            name for name, info in hearts.items()
            if isinstance(info, dict) and info.get("liked") is True
        ]
        if not liked_names:
            return []

        # 상품을 하나씩 조회하지 않고 한 번에 가져와서 필터링
        records = self.db.child("item").get().val() or {}

        products = []
        for name in sorted(liked_names):
            item = records.get(name)
            if not isinstance(item, dict):
                continue  # 하트는 있는데 삭제된 상품은 건너뜀

            products.append({
                "key": name,
                "name": name,
                "price": int(item.get("price", 0) or 0),
                "img_path": item.get("img_path") or "",
                "sold": bool(item.get("sold")),
                "category": item.get("category") or "",
                "status": item.get("status") or "",
                "address": item.get("address") or "",
                "created_at": item.get("created_at") or "",
            })

        return products

    def get_items(self):
        return self.db.child("item").get().val()

    def get_item_byname(self, name):
        return self.db.child("item").child(name).get().val()
    
    def set_heart(self, user_id, name, liked):
        self.db.child("heart").child(str(user_id)).child(name).child("liked").set(liked)
        return liked
    def get_heart(self,user_id, name):
        result = self.db.child("heart").child(str(user_id)).child(name).child("liked").get()
        if result.val() is None:
            return False
        return result.val()

    def get_heart_counts(self):
        """상품별 좋아요 수: {상품이름: 개수}
        heart/{사용자}/{상품이름}/liked 구조를 dict로 한 번에 읽어서 센다.
        (pyrebase의 Pyre 객체에는 each()가 없어서, 예전 코드는 좋아요 기록이
        하나라도 생기면 AttributeError로 상품 목록이 500 오류가 났음)"""
        hearts = self.db.child("heart").get().val() or {}
        counts = {}

        for user_hearts in hearts.values():
            if not isinstance(user_hearts, dict):
                continue
            for name, info in user_hearts.items():
                if isinstance(info, dict) and info.get("liked") is True:
                    counts[name] = counts.get(name, 0) + 1

        return counts

    def get_review_bykey(self, review_key):
        review = self.db.child("review").child(review_key).get().val()
        if not isinstance(review, dict):
            return None
        return {
            "key": review_key,
            "product_name": review.get("product_name", ""),
            "title": review.get("title", ""),
            "content": review.get("content", ""),
            "rating": int(review.get("rating", 0) or 0),
            "img_path": review.get("img_path") or "",
            "created_at": review.get("created_at", ""),
            "helpful_count": int(review.get("helpful_count", 0) or 0),
            "writer_id": review.get("writerId", ""),
            "helpful_users": list((review.get("helpful_users") or {}).keys()),
        }

    def toggle_helpful(self, review_key, user_id):
        """사용자별로 '도움이 돼요'를 한 번만 반영한다. 다시 누르면 취소.
        반환값: (새 개수, 지금 누른 상태인지) / 리뷰가 없으면 None"""
        ref = self.db.child("review").child(review_key)
        review = ref.get().val()
        if not isinstance(review, dict):
            return None
        users = review.get("helpful_users") or {}
        count = int(review.get("helpful_count", 0) or 0)
        user_id = str(user_id)

        if user_id in users:
            helped = False
            count = max(0, count - 1)
            self.db.child("review").child(review_key).child("helpful_users").child(user_id).remove()
        else:
            helped = True
            count += 1
            self.db.child("review").child(review_key).child("helpful_users").child(user_id).set(True)

        self.db.child("review").child(review_key).update({"helpful_count": count})
        return count, helped
    
    def insert_review(self, data, img_path):
        review_info = {
            "writerId": data["writerId"],
            "product_name": data["productName"],
            "rating": int(data["rating"]),
            "title": data["reviewTitle"],
            "content": data["reviewContent"],
            "img_path": img_path,
            "created_at": datetime.now().strftime("%Y%m%d"),
            "helpful_count": 0,
        }
        self.db.child("review").push(review_info)  
        return True

    def buy_item(self, name, buyer_id):
        item = self.db.child("item").child(name).get().val()
        if item is None:
            return "not_found"
        if item.get("sold"):
            return "already_sold"
        self.db.child("item").child(name).update({"sold": True, "buyer_id": buyer_id})
        return "ok"
    def get_giveaways(self):
        records = self.db.child("giveaway").get().val()

        if records is None:
            return []

        if not isinstance(records, dict):
            raise ValueError("giveaway 데이터는 고유 키별로 저장해야 합니다.")

        weekdays = "월화수목금토일"
        giveaways = []

        for key, item in sorted(records.items(), reverse=True):
            if not isinstance(item, dict):
                continue

            sharing_date = str(item.get("sharingDate") or "").strip()
            sharing_time = str(item.get("sharingTime") or "").strip()
            status = str(item.get("productStatus") or "").strip()

            # 2026-11-23 → 11.23(월)
            if sharing_date:
                try:
                    parsed_date = date.fromisoformat(sharing_date)

                    sharing_date = (
                        f"{parsed_date.month:02}.{parsed_date.day:02}"
                        f"({weekdays[parsed_date.weekday()]})"
                    )
                except ValueError:
                    # "날짜 협의"처럼 날짜 형식이 아닌 내용은 그대로 표시
                    pass

            schedule = " ".join(
                value
                for value in [sharing_date, sharing_time]
                if value
            )

            giveaways.append({
                "key": key,
                "name": item.get("productName") or "이름 없는 물품",
                "image": (giveaway_images(item.get("freeImage")) or [""])[0],
                "place": item.get("sharingLocation") or "장소 미입력",
                "schedule": schedule or "일정 미입력",
                "condition": GIVEAWAY_STATUS_LABELS.get(
                    status,
                    status or "미입력"
                ),
            })

        return giveaways

    def insert_free(self, data, img_path):
        free_info = {
            "writerId": data["writerId"],
            "productName": data["productName"],
            "productStatus": data["productStatus"],
            "sharingLocation": data["sharingLocation"],
            "sharingDate": data["sharingDate"],
            "sharingTime": data["sharingTime"],
            "productQuantity": int(data["productQuantity"]),
            "productDescription": data["productDescription"],
            "freeImage": img_path
        }
    
        self.db.child("giveaway").push(free_info)
        return True

    def get_free(self, key):
        item = self.db.child("giveaway").child(key).get().val()
        if not isinstance(item, dict):
            return None
        images = giveaway_images(item.get("freeImage"))
        status = str(item.get("productStatus") or "").strip()
        applicants = giveaway_applicants(item)
        return {
            "key": key,
            "writer_id": item.get("writerId", ""),
            "product_name": item.get("productName", ""),
            "product_status": GIVEAWAY_STATUS_LABELS.get(status, status),
            "sharing_location": item.get("sharingLocation", ""),
            "sharing_date": item.get("sharingDate", ""),
            "sharing_time": item.get("sharingTime", ""),
            "product_quantity": int(item.get("productQuantity", 0) or 0),
            "product_description": item.get("productDescription", ""),
            "img_path": images[0] if images else "",
            "images": images,
            "applicants": applicants,
            "remaining": giveaway_remaining(item, applicants),
        }

    def apply_free(self, key, user_id):
        return self._update_free_application(key, user_id)

    def approve_free(self, key, owner_id, applicant_id):
        return self._update_free_application(key, owner_id, applicant_id)

    def _update_free_application(self, key, actor_id, applicant_id=None):
        """ETag 조건부 저장으로 동시에 신청·승인해도 기록과 수량을 보존한다."""
        url = f"{self.database_url}/giveaway/{quote(key, safe='')}.json"
        for _ in range(5):
            response = requests.get(url, headers={"X-Firebase-ETag": "true"}, timeout=10)
            response.raise_for_status()
            item = response.json()
            if not isinstance(item, dict):
                return "not_found"
            applicants = giveaway_applicants(item)
            if applicant_id is None:
                if item.get("writerId") == actor_id:
                    return "owner"
                if actor_id in applicants:
                    return "already"
                if giveaway_remaining(item, applicants) == 0:
                    return "closed"
                applicants[actor_id] = {
                    "status": "pending",
                    "applied_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                }
            else:
                if item.get("writerId") != actor_id:
                    return "forbidden"
                application = applicants.get(applicant_id)
                if application is None:
                    return "not_found"
                if application.get("status") == "approved":
                    return "already"
                if application.get("status") != "pending":
                    return "invalid"
                if giveaway_remaining(item, applicants) == 0:
                    return "closed"
                application["status"] = "approved"
                application["approved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            item["applicants"] = applicants
            etag = response.headers.get("ETag")
            if not etag:
                raise requests.RequestException("Firebase ETag missing")
            saved = requests.put(url, headers={"if-match": etag}, json=item, timeout=10)
            if saved.status_code == 412:
                continue
            saved.raise_for_status()
            return "ok"
        return "busy"

    # ===== 게시글 삭제 (작성자 확인은 app.py에서) =====
    def delete_item(self, name):
        self.db.child("item").child(name).remove()
        # 이 상품에 남은 좋아요 기록도 정리 (같은 이름으로 다시 등록될 때 숫자가 섞이지 않게)
        hearts = self.db.child("heart").get().val() or {}
        for user_id, user_hearts in hearts.items():
            if isinstance(user_hearts, dict) and name in user_hearts:
                self.db.child("heart").child(user_id).child(name).remove()
        return True

    def delete_review(self, key):
        self.db.child("review").child(key).remove()
        return True

    def delete_free(self, key):
        self.db.child("giveaway").child(key).remove()
        return True
