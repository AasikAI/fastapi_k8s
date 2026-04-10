from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from bson.objectid import ObjectId
from datetime import datetime
from database import reviews_collection
from models import ReviewCreate, ReviewUpdate

app = FastAPI(title="Review Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def serialize_review(review: dict) -> dict:
    created_at = review.get("created_at")
    return {
        "id": str(review["_id"]),
        "user_id": review["user_id"],
        "product_id": review["product_id"],
        "rating": review["rating"],
        "title": review["title"],
        "comment": review["comment"],
        "created_at": created_at.isoformat() if created_at else "",
    }


@app.get("/")
async def root():
    return {"message": "Review Service is running", "service": "fastapi-review-service"}


@app.post("/reviews/", status_code=201)
async def create_review(review: ReviewCreate):
    new_review = review.model_dump()
    new_review["created_at"] = datetime.utcnow()
    result = await reviews_collection.insert_one(new_review)
    new_review["_id"] = result.inserted_id
    return serialize_review(new_review)


@app.get("/reviews/")
async def get_all_reviews(product_id: str = Query(default=None)):
    query = {}
    if product_id:
        query["product_id"] = product_id
    reviews = await reviews_collection.find(query).to_list(length=200)
    return [serialize_review(r) for r in reviews]


@app.get("/reviews/{review_id}")
async def get_review(review_id: str):
    try:
        review = await reviews_collection.find_one({"_id": ObjectId(review_id)})
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        return serialize_review(review)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid review ID")


@app.put("/reviews/{review_id}")
async def update_review(review_id: str, data: ReviewUpdate):
    try:
        update_fields = {k: v for k, v in data.model_dump().items() if v is not None}
        if not update_fields:
            raise HTTPException(status_code=400, detail="No fields to update")
        result = await reviews_collection.update_one(
            {"_id": ObjectId(review_id)}, {"$set": update_fields}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Review not found")
        review = await reviews_collection.find_one({"_id": ObjectId(review_id)})
        return serialize_review(review)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid review ID")


@app.delete("/reviews/{review_id}")
async def delete_review(review_id: str):
    try:
        result = await reviews_collection.delete_one({"_id": ObjectId(review_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Review not found")
        return {"message": "Review deleted successfully"}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid review ID")


@app.get("/reviews/product/{product_id}/summary")
async def product_review_summary(product_id: str):
    reviews = await reviews_collection.find({"product_id": product_id}).to_list(length=1000)
    if not reviews:
        return {
            "product_id": product_id,
            "total_reviews": 0,
            "average_rating": 0,
            "rating_breakdown": {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0},
        }
    ratings = [r["rating"] for r in reviews]
    return {
        "product_id": product_id,
        "total_reviews": len(reviews),
        "average_rating": round(sum(ratings) / len(ratings), 2),
        "rating_breakdown": {str(i): ratings.count(i) for i in range(1, 6)},
    }
