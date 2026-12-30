from uuid import UUID

from app.core.config import get_settings
from app.core.db import tenant_session
from app.core.errors import Conflict
from app.core.security import RateLimit
from app.integrations import menu_reader
from app.models import Category, MenuItem
from app.repositories import menu as menu_repo
from app.schemas.menu_import import DraftMenu, ImportRequest, ImportResult, ReadRequest

reads = RateLimit(tries=10, seconds=600)  # each read costs money


def ai_available() -> bool:
    return bool(get_settings().anthropic_api_key)


def read(restaurant_id: UUID, data: ReadRequest) -> DraftMenu:
    if not ai_available():
        raise Conflict("AI reading is not set up. Use the free reader")
    reads.check(str(restaurant_id))
    return DraftMenu(items=menu_reader.read_menu(data.media_type, data.data))


def publish(restaurant_id: UUID, data: ImportRequest) -> ImportResult:
    """Adds all items in one transaction. Never changes an item that already exists."""
    with tenant_session(restaurant_id) as db:
        categories = {c.name.casefold(): c for c in menu_repo.categories(db)}
        existing = {(i.category_id, i.name.casefold()) for i in menu_repo.items(db)}
        added, skipped = 0, []
        for new in data.items:
            title, name = new.category.strip(), new.name.strip()
            category = categories.get(title.casefold())
            if not category:
                category = Category(
                    restaurant_id=restaurant_id, name=title, position=len(categories)
                )
                db.add(category)
                db.flush()
                categories[title.casefold()] = category
            if (category.id, name.casefold()) in existing:
                skipped.append(name)
                continue
            existing.add((category.id, name.casefold()))
            db.add(
                MenuItem(
                    restaurant_id=restaurant_id,
                    category_id=category.id,
                    name=name,
                    description=new.description.strip(),
                    price_paise=new.price_paise,
                    diet=new.diet,
                )
            )
            added += 1
        return ImportResult(added=added, skipped=skipped)
