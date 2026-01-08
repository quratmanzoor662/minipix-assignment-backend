from fastapi import APIRouter, Query
from typing import Optional
from datetime import datetime
from app.database import collection

routes = APIRouter(prefix="/api", tags=["Renewals"])


# =========================================================
# WEEKLY / PIVOT API  (FOR CHARTS)
# =========================================================
@routes.get("/pivot-renewals")
async def get_pivot_renewals(
    month: Optional[str] = Query(None),
    subscription_status: Optional[str] = Query(None),
    upfront_amount: Optional[float] = Query(None),
    weekofmonth: Optional[int] = Query(None),
    updatedweek: Optional[int] = Query(None),
    payment_type: Optional[str] = Query(None),
):
    pre_match = {}

    if month:
        pre_match["month"] = month
    if subscription_status:
        pre_match["subscription_status"] = subscription_status
    if upfront_amount is not None:
        pre_match["upfront_amount"] = upfront_amount
    if weekofmonth is not None:
        pre_match["weekofmonth"] = weekofmonth
    if updatedweek is not None:
        pre_match["updatedweek"] = updatedweek

    pipeline = []

    if pre_match:
        pipeline.append({"$match": pre_match})

    pipeline.append({
        "$project": {
            "creation_date": {
                "$dateFromString": {
                    "dateString": "$creation_date_mm_final",
                    "format": "%m/%d/%Y"
                }
            },
            "subscription_status": 1,
            "upfront_amount": 1,
            "month": 1,
            "weekofmonth": 1,
            "updatedweek": 1,
            "Payment_Type": {
                "$cond": [
                    {"$eq": ["$upfront_amount", 1]},
                    "Mandate",
                    "Subscription"
                ]
            }
        }
    })

    if payment_type:
        pipeline.append({"$match": {"Payment_Type": payment_type}})

    pipeline.append({
        "$group": {
            "_id": {
                "week": "$weekofmonth",
                "status": "$subscription_status"
            },
            "count": {"$sum": 1}
        }
    })

    pipeline.append({
        "$group": {
            "_id": "$_id.week",
            "total": {"$sum": "$count"},
            "statuses": {
                "$push": {
                    "status": "$_id.status",
                    "count": "$count"
                }
            }
        }
    })

    pipeline.append({
        "$project": {
            "_id": 0,
            "week": "$_id",
            "total": 1,
            "status_summary": {
                "$arrayToObject": {
                    "$map": {
                        "input": "$statuses",
                        "as": "s",
                        "in": {
                            "k": "$$s.status",
                            "v": {"count": "$$s.count"}
                        }
                    }
                }
            }
        }
    })

    result = []
    async for doc in collection.aggregate(pipeline, allowDiskUse=True):
        result.append(doc)

    return result


# =========================================================
# MONTHLY DRILL-DOWN API (FOR TABLE)
# =========================================================
@routes.get("/monthly-renewals")
async def get_monthly_renewals(
    from_date: str = Query(..., description="YYYY-MM-DD"),
    to_date: str = Query(..., description="YYYY-MM-DD"),
    subscription_status: Optional[str] = Query(None),
):
    from_dt = datetime.strptime(from_date, "%Y-%m-%d")
    to_dt = datetime.strptime(to_date, "%Y-%m-%d")
    to_dt = to_dt.replace(hour=23, minute=59, second=59, microsecond=999999)

    pipeline = [
        {
            "$project": {
                "_id": 0,
                "merchant_customer_id": 1,
                "subscription_status": 1,
                "updated_date": {
                    "$dateFromString": {
                        "dateString": "$creation_date_mm_final",
                        "format": "%m/%d/%Y",
                        "onError": None,
                        "onNull": None
                    }
                }
            }
        },
        {
            "$match": {
                "updated_date": {
                    "$gte": from_dt,
                    "$lte": to_dt
                }
            }
        }
    ]

    if subscription_status and subscription_status.strip():
        pipeline.append({
            "$match": {
                "subscription_status": subscription_status.strip()
            }
        })

    cursor = collection.aggregate(pipeline, allowDiskUse=True)

    data = []
    async for doc in cursor:
        data.append(doc)

    return {
        "count": len(data),
        "data": data
    }

