from fastapi import APIRouter

from app.api.deps import Member
from app.schemas.push import Endpoint, PublicKey, Subscription
from app.services import push

router = APIRouter()


@router.get("/push/key", response_model=PublicKey)
def key(member: Member):
    return PublicKey(key=push.public_key())


@router.put("/push/subscription", status_code=204)
def subscribe(body: Subscription, member: Member):
    push.subscribe(member.restaurant_id, member.subject, body)


@router.post("/push/unsubscribe", status_code=204)
def unsubscribe(body: Endpoint, member: Member):
    push.unsubscribe(member.restaurant_id, member.subject, body.endpoint)


@router.post("/push/test", status_code=204)
def test(member: Member):
    push.test(member.restaurant_id, member.subject)
