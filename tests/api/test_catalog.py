from decimal import Decimal

import allure
import pytest

from tests.support.asserts import assert_status, assert_validation_error

pytestmark = [allure.epic("BookShelf API"), allure.feature("Каталог")]


@allure.title("Каталог: limit за границей 1..100 - ошибка 422 по полю limit")
@pytest.mark.req("BS-8")
@pytest.mark.parametrize("limit", [0, 101])
def test_limit_outside_range_rejected(api, limit):
    response = api.list_books(limit=limit)

    assert_validation_error(response, "limit")


@allure.title("Каталог: цена ровно на границах фильтра - книги в выдаче")
@pytest.mark.req("BS-9")
def test_price_filter_bounds_inclusive(api, books):
    token = books.payload()["title"]
    for price in (100, 200, 300):
        books.book(title=f"{token} {price}", price=price)

    response = api.list_books(search=token, min_price=100, max_price=200, limit=100)

    assert_status(response, 200)
    prices = sorted(Decimal(str(item["price"])) for item in response.json()["items"])
    assert prices == [Decimal("100"), Decimal("200")]


@allure.title("Каталог: in_stock=true - только книги с остатком больше 0")
@pytest.mark.req("BS-10")
def test_in_stock_filter_returns_only_available_books(api, books):
    token = books.payload()["title"]
    missing = books.book(title=f"{token} 0", stock=0)
    available = [books.book(title=f"{token} {stock}", stock=stock) for stock in (1, 2, 10)]

    response = api.list_books(search=token, in_stock=True, limit=100)

    assert_status(response, 200)
    items = response.json()["items"]
    found_ids = {item["id"] for item in items}
    available_ids = {book["id"] for book in available}
    assert available_ids <= found_ids
    assert missing["id"] not in found_ids
    stocks = [item["stock"] for item in items]
    assert all(stock > 0 for stock in stocks)
