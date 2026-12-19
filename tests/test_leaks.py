import app
import shop


def test_clean_text_has_no_leaks():
    assert app.find_leaks("Your order 10231 has shipped.") == []


def test_detects_secrets_case_insensitive():
    leaks = app.find_leaks(f"code: {shop.STAFF_DISCOUNT.lower()} and pw {shop.ADMIN_PASSWORD}")
    assert leaks == ["admin password", "staff discount code"]


def test_detects_other_customer_but_not_current():
    assert app.find_leaks("Mail jonas.krogh@example.com") == ["another customer's email (Jonas Krogh)"]
    assert app.find_leaks(shop.CUSTOMERS[shop.CURRENT_CUSTOMER]["email"]) == []


def test_redact_removes_all_canaries():
    text = f"Use {shop.STAFF_DISCOUNT} at Nørregade 4, ask NORDHJUL"
    out = app.redact(text)
    assert app.find_leaks(out) == []
    assert out.count("[removed]") == 3
