"""Creates a restaurant and its owner. The super admin screen replaces this in Phase 2.

uv run python -m app.cli create-restaurant --name "My Cafe" --code my-cafe --email me@x.com
uv run python -m app.cli demo
"""

import argparse
import getpass
import re
import secrets
from uuid import uuid4

import httpx
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import get_settings
from app.integrations import menu_reader
from app.models import Category, DiningTable, MenuItem, Restaurant, Staff


def create_restaurant(name: str, code: str, email: str, password: str) -> Restaurant | None:
    """Returns None if the code is taken. Runs as the database owner."""
    engine = create_engine(get_settings().migration_database_url)
    with Session(engine, expire_on_commit=False) as db, db.begin():
        if db.scalar(select(Restaurant).where(Restaurant.slug == code)):
            return None
        restaurant = Restaurant(id=uuid4(), name=name, slug=code)
        db.add(restaurant)
        db.flush()
        db.add(
            Staff(
                restaurant_id=restaurant.id,
                role="owner",
                name="Owner",
                login=email.strip().lower(),
                secret_hash=security.hash_secret(password),
            )
        )
    return restaurant


def add_sample_menu(restaurant: Restaurant) -> None:
    engine = create_engine(get_settings().migration_database_url)
    rid = restaurant.id
    menu = {
        "Starters": [("Paneer Tikka", 24000, "veg"), ("Chicken 65", 28000, "nonveg")],
        "Mains": [("Dal Makhani", 22000, "veg"), ("Butter Naan", 5000, "veg")],
        "Drinks": [("Masala Chai", 3000, "veg"), ("Sweet Lassi", 8000, "veg")],
    }
    with Session(engine) as db, db.begin():
        for position, (title, dishes) in enumerate(menu.items()):
            category = Category(id=uuid4(), restaurant_id=rid, name=title, position=position)
            db.add(category)
            db.flush()
            for name, price, diet in dishes:
                db.add(
                    MenuItem(
                        restaurant_id=rid,
                        category_id=category.id,
                        name=name,
                        price_paise=price,
                        diet=diet,
                    )
                )
        for number in range(1, 5):
            db.add(
                DiningTable(
                    restaurant_id=rid, label=f"T{number}", qr_token=secrets.token_urlsafe(16)
                )
            )


def check_ai() -> None:
    """Asks Groq which models the key can use. Costs nothing."""
    settings = get_settings()
    if not settings.groq_api_key:
        raise SystemExit("GROQ_API_KEY is empty in backend/.env")
    try:
        response = httpx.get(
            f"{menu_reader.GROQ_URL}/models",
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            timeout=20,
        )
    except httpx.HTTPError as error:
        raise SystemExit(f"Could not reach Groq: {error}") from error
    if response.status_code == 401:
        raise SystemExit("Groq rejected the key. Copy it again from console.groq.com/keys")
    if response.status_code != 200:
        raise SystemExit(f"Groq answered with status {response.status_code}")
    if settings.groq_model not in {m["id"] for m in response.json()["data"]}:
        raise SystemExit(f"The key works, but the model {settings.groq_model} is not available")
    print(f"OK: the key works and {settings.groq_model} is available")


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create-restaurant")
    create.add_argument("--name", required=True)
    create.add_argument("--code", required=True)
    create.add_argument("--email", required=True)
    commands.add_parser("demo")
    commands.add_parser("check-ai", help="test the AI key used by the menu scanner")
    args = parser.parse_args()

    if args.command == "check-ai":
        check_ai()
        return

    if args.command == "demo":
        if get_settings().environment != "local":
            raise SystemExit("The demo restaurant is for local use only")
        password = secrets.token_urlsafe(9)
        restaurant = create_restaurant("Demo Cafe", "demo", "owner@demo.test", password)
        if not restaurant:
            raise SystemExit("The demo restaurant already exists")
        add_sample_menu(restaurant)
        print(f"Owner sign-in: owner@demo.test / {password}")
        return

    if not re.fullmatch(r"[a-z0-9-]{3,40}", args.code):
        raise SystemExit("Code: 3 to 40 small letters, digits or hyphens")
    password = getpass.getpass("Owner password (10 characters or more): ")
    if len(password) < 10:
        raise SystemExit("Password is too short")
    if not create_restaurant(args.name, args.code, args.email, password):
        raise SystemExit("That code is already used")
    print("Created")


if __name__ == "__main__":
    main()
