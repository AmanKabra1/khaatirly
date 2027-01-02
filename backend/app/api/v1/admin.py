from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Query

from app.api.deps import Owner
from app.integrations import hub
from app.models import DiaryEvent, Expense
from app.schemas.activity import Activity
from app.schemas.billing import BillingSettings, BillOut, ManualBill
from app.schemas.loyalty import OfferIn, OfferOut
from app.schemas.menu import CategoryIn, CategoryOut, ItemIn, ItemOut, Menu
from app.schemas.menu_import import (
    DraftMenu,
    ImportRequest,
    ImportResult,
    ReaderStatus,
    ReadRequest,
)
from app.schemas.money import CalendarSettings, EventIn, EventOut, ExpenseIn, ExpenseOut, MonthOut
from app.schemas.ordering import (
    StaffIn,
    StaffOut,
    StationIn,
    TableArea,
    TableIn,
    TableOut,
)
from app.schemas.service import Wifi
from app.services import (
    activity,
    billing,
    dispatch,
    loyalty,
    management,
    menu_import,
    money,
    service_requests,
)

router = APIRouter(prefix="/admin")
MONTH = r"^20\d{2}-(0[1-9]|1[0-2])$"


@router.get("/menu", response_model=Menu)
def menu(owner: Owner):
    return management.menu(owner.restaurant_id)


@router.post("/categories", response_model=CategoryOut, status_code=201)
def add_category(body: CategoryIn, owner: Owner):
    return management.save_category(owner.restaurant_id, body)


@router.put("/categories/{key}", response_model=CategoryOut)
def edit_category(key: UUID, body: CategoryIn, owner: Owner):
    return management.save_category(owner.restaurant_id, body, key)


@router.get("/activity", response_model=Activity)
def staff_activity(owner: Owner):
    return activity.today(owner.restaurant_id)


@router.put("/categories/{key}/station", status_code=204)
def set_station(key: UUID, body: StationIn, owner: Owner):
    management.set_station(owner.restaurant_id, key, body.station)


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
    return management.add_table(owner.restaurant_id, body.label, body.area)


@router.put("/tables/{table_id}/area", status_code=204)
def set_table_area(table_id: UUID, body: TableArea, owner: Owner):
    management.set_table_area(owner.restaurant_id, table_id, body.area)


@router.get("/staff", response_model=list[StaffOut])
def staff(owner: Owner):
    return management.staff_list(owner.restaurant_id)


@router.post("/staff", response_model=StaffOut, status_code=201)
def add_staff(body: StaffIn, owner: Owner):
    return management.add_staff(owner.restaurant_id, body)


@router.delete("/staff/{key}", status_code=204)
def remove_staff(key: UUID, owner: Owner):
    management.remove_staff(owner.restaurant_id, key)
    dispatch.run(owner.restaurant_id)


@router.post("/tables/{table_id}/pin", status_code=204)
def new_table_pin(table_id: UUID, owner: Owner):
    management.new_table_pin(owner.restaurant_id, table_id)


@router.get("/menu-import", response_model=ReaderStatus)
def reader_status(owner: Owner):
    return ReaderStatus(provider=menu_import.ai_provider())


@router.post("/menu-import/read", response_model=DraftMenu)
def read_menu_photo(body: ReadRequest, owner: Owner):
    return menu_import.read(owner.restaurant_id, body)


@router.post("/menu-import/publish", response_model=ImportResult)
def publish_menu(body: ImportRequest, owner: Owner, later: BackgroundTasks):
    result = menu_import.publish(owner.restaurant_id, body)
    later.add_task(hub.publish, owner.restaurant_id, "menu.changed")
    return result


@router.get("/wifi", response_model=Wifi)
def wifi(owner: Owner):
    return service_requests.wifi(owner.restaurant_id)


@router.put("/wifi", response_model=Wifi)
def save_wifi(body: Wifi, owner: Owner):
    return service_requests.save_wifi(owner.restaurant_id, body)


@router.get("/offers", response_model=list[OfferOut])
def offers(owner: Owner):
    return loyalty.list_offers(owner.restaurant_id)


@router.post("/offers", response_model=OfferOut, status_code=201)
def add_offer(body: OfferIn, owner: Owner):
    return loyalty.save_offer(owner.restaurant_id, body)


@router.put("/offers/{offer_id}", response_model=OfferOut)
def change_offer(offer_id: UUID, body: OfferIn, owner: Owner):
    return loyalty.save_offer(owner.restaurant_id, body, offer_id)


@router.delete("/offers/{offer_id}", status_code=204)
def remove_offer(offer_id: UUID, owner: Owner):
    loyalty.delete_offer(owner.restaurant_id, offer_id)


@router.get("/billing", response_model=BillingSettings)
def billing_settings(owner: Owner):
    return billing.settings(owner.restaurant_id)


@router.put("/billing", response_model=BillingSettings)
def save_billing(body: BillingSettings, owner: Owner):
    return billing.save_settings(owner.restaurant_id, body)


@router.get("/bills", response_model=list[BillOut])
def recent_bills(owner: Owner):
    return billing.recent(owner.restaurant_id)


@router.post("/bills", response_model=BillOut, status_code=201)
def make_bill(body: ManualBill, owner: Owner):
    return billing.make(owner.restaurant_id, body.table_id, body.discount_percent)


@router.put("/calendar", status_code=204)
def set_calendar(body: CalendarSettings, owner: Owner):
    money.set_country(owner.restaurant_id, body.country)


@router.get("/money", response_model=MonthOut)
def money_month(owner: Owner, month: Annotated[str | None, Query(pattern=MONTH)] = None):
    return money.month(owner.restaurant_id, month)


@router.post("/expenses", response_model=ExpenseOut, status_code=201)
def add_expense(body: ExpenseIn, owner: Owner):
    return money.add_expense(owner.restaurant_id, body)


@router.delete("/expenses/{expense_id}", status_code=204)
def remove_expense(expense_id: UUID, owner: Owner):
    money.remove(owner.restaurant_id, Expense, expense_id)


@router.post("/events", response_model=EventOut, status_code=201)
def add_event(body: EventIn, owner: Owner):
    return money.add_event(owner.restaurant_id, body)


@router.delete("/events/{event_id}", status_code=204)
def remove_event(event_id: UUID, owner: Owner):
    money.remove(owner.restaurant_id, DiaryEvent, event_id)
