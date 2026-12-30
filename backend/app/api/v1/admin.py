from uuid import UUID

from fastapi import APIRouter, BackgroundTasks

from app.api.deps import Owner
from app.integrations import hub
from app.schemas.menu import CategoryIn, CategoryOut, ItemIn, ItemOut, Menu
from app.schemas.ordering import StaffIn, StaffOut, TableIn, TableOut
from app.services import management

router = APIRouter(prefix="/admin")


@router.get("/menu", response_model=Menu)
def menu(owner: Owner):
    return management.menu(owner.restaurant_id)


@router.post("/categories", response_model=CategoryOut, status_code=201)
def add_category(body: CategoryIn, owner: Owner):
    return management.save_category(owner.restaurant_id, body)


@router.put("/categories/{key}", response_model=CategoryOut)
def edit_category(key: UUID, body: CategoryIn, owner: Owner):
    return management.save_category(owner.restaurant_id, body, key)


@router.delete("/categories/{key}", status_code=204)
def delete_category(key: UUID, owner: Owner):
    management.delete_category(owner.restaurant_id, key)


@router.post("/items", response_model=ItemOut, status_code=201)
def add_item(body: ItemIn, owner: Owner):
    return management.save_item(owner.restaurant_id, body)


@router.put("/items/{key}", response_model=ItemOut)
def edit_item(key: UUID, body: ItemIn, owner: Owner, later: BackgroundTasks):
    item = management.save_item(owner.restaurant_id, body, key)
    later.add_task(hub.publish, owner.restaurant_id, "menu.changed")
    return item


@router.delete("/items/{key}", status_code=204)
def delete_item(key: UUID, owner: Owner):
    management.delete_item(owner.restaurant_id, key)


@router.post("/tables", response_model=TableOut, status_code=201)
def add_table(body: TableIn, owner: Owner):
    return management.add_table(owner.restaurant_id, body.label)


@router.get("/staff", response_model=list[StaffOut])
def staff(owner: Owner):
    return management.staff_list(owner.restaurant_id)


@router.post("/staff", response_model=StaffOut, status_code=201)
def add_staff(body: StaffIn, owner: Owner):
    return management.add_staff(owner.restaurant_id, body)


@router.delete("/staff/{key}", status_code=204)
def remove_staff(key: UUID, owner: Owner):
    management.remove_staff(owner.restaurant_id, key)
