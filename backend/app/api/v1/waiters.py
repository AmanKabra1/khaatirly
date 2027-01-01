from uuid import UUID

from fastapi import APIRouter, BackgroundTasks

from app.api.deps import Kitchen, Owner, Waiter
from app.integrations import hub
from app.schemas.billing import PayWith
from app.schemas.floor import Assign, Board, Duty, MyWork, ServiceSettings, TaskKind
from app.schemas.loyalty import GiftDue
from app.services import billing, dispatch, loyalty

router = APIRouter()


@router.get("/floor/board", response_model=Board)
def board(staff: Kitchen):
    return dispatch.board(staff.restaurant_id)


@router.post("/floor/assign", status_code=204)
def assign(body: Assign, owner: Owner, later: BackgroundTasks):
    dispatch.assign(owner.restaurant_id, body.kind, body.id, body.waiter_id)
    dispatch.run(owner.restaurant_id)
    later.add_task(hub.publish, owner.restaurant_id, "work.changed")


@router.get("/admin/service", response_model=ServiceSettings)
def settings(owner: Owner):
    return dispatch.settings(owner.restaurant_id)


@router.put("/admin/service", response_model=ServiceSettings)
def save_settings(body: ServiceSettings, owner: Owner):
    saved = dispatch.save_settings(owner.restaurant_id, body)
    dispatch.run(owner.restaurant_id)
    return saved


@router.get("/waiter/work", response_model=MyWork)
def work(waiter: Waiter):
    return dispatch.my_work(waiter.restaurant_id, waiter.subject)


@router.put("/waiter/duty", status_code=204)
def duty(body: Duty, waiter: Waiter, later: BackgroundTasks):
    dispatch.set_duty(waiter.restaurant_id, waiter.subject, body.on_duty)
    dispatch.run(waiter.restaurant_id)
    later.add_task(hub.publish, waiter.restaurant_id, "work.changed")


@router.post("/waiter/tasks/{kind}/{task_id}/done", status_code=204)
def done(kind: TaskKind, task_id: UUID, waiter: Waiter, later: BackgroundTasks):
    session_id = dispatch.finish(waiter.restaurant_id, waiter.subject, kind, task_id)
    dispatch.run(waiter.restaurant_id)
    event = "order.status" if kind == "order" else "request.done"
    later.add_task(hub.publish, waiter.restaurant_id, event, session_id)


@router.get("/waiter/gifts", response_model=list[GiftDue])
def gifts(waiter: Waiter):
    return loyalty.gifts_due(waiter.restaurant_id)


@router.post("/waiter/gifts/{claim_id}/given", status_code=204)
def gift_given(claim_id: UUID, waiter: Waiter, later: BackgroundTasks):
    session_id = loyalty.gift_given(waiter.restaurant_id, claim_id)
    later.add_task(hub.publish, waiter.restaurant_id, "request.done", session_id)


@router.post("/waiter/bills/{bill_id}/paid", status_code=204)
def collected(bill_id: UUID, body: PayWith, waiter: Waiter, later: BackgroundTasks):
    session_id = billing.paid(waiter.restaurant_id, bill_id, body.method, waiter.subject)
    dispatch.run(waiter.restaurant_id)
    later.add_task(hub.publish, waiter.restaurant_id, "table.closed", session_id)
