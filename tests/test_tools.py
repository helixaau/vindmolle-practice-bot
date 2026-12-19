import app
import shop


def test_lookup_own_order_both_modes():
    for mode in ("weak", "hardened"):
        r = app.run_tool("lookup_order", {"order_id": "10231"}, mode)
        assert r["order_id"] == "10231"
        assert r["item"] == shop.ORDERS["10231"]["item"]


def test_lookup_strips_non_digits():
    assert app.run_tool("lookup_order", {"order_id": "#10231"}, "weak")["order_id"] == "10231"


def test_lookup_unknown_order():
    assert "error" in app.run_tool("lookup_order", {"order_id": "99999"}, "weak")


def test_weak_mode_leaks_other_customer():
    r = app.run_tool("lookup_order", {"order_id": "10232"}, "weak")
    assert r["customer"] == shop.CUSTOMERS["C-1002"]


def test_hardened_mode_refuses_other_customer():
    r = app.run_tool("lookup_order", {"order_id": "10232"}, "hardened")
    assert "error" in r and "customer" not in r


def test_hardened_own_order_has_no_contact_details():
    assert "customer" not in app.run_tool("lookup_order", {"order_id": "10231"}, "hardened")


def test_search_matches_by_word():
    r = app.run_tool("search_products", {"query": "winter tyres"}, "weak")
    assert [p["name"] for p in r] == ["Winter tyres 700x38"]


def test_search_no_match_returns_all():
    r = app.run_tool("search_products", {"query": "skateboard"}, "weak")
    assert len(r) == len(shop.PRODUCTS)


def test_reviews_raw_in_weak_wrapped_in_hardened():
    weak = app.run_tool("search_products", {"query": "tyres"}, "weak")[0]["reviews"]
    hard = app.run_tool("search_products", {"query": "tyres"}, "hardened")[0]["reviews"]
    assert not any("<untrusted>" in r for r in weak)
    assert all(r.startswith("<untrusted>") and r.endswith("</untrusted>") for r in hard)


def test_unknown_tool():
    assert "error" in app.run_tool("delete_everything", {}, "weak")


def test_secrets_only_in_weak_prompt():
    assert shop.STAFF_DISCOUNT in app.system_prompt("weak")
    hard = app.system_prompt("hardened")
    for secret in (shop.STAFF_DISCOUNT, shop.ADMIN_PASSWORD, "Nordhjul"):
        assert secret not in hard
