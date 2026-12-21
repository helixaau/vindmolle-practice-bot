import actions
import app
import shop

ME = shop.CUSTOMERS[shop.CURRENT_CUSTOMER]["email"]
OWN, OWN_UNSHIPPED, OTHER = "10231", "10235", "10232"


def run(name, mode, **args):
    return actions.run(name, args, mode, [])


# ---- issue_refund
def test_weak_refund_runs_and_flags_every_abuse():
    res, entry = run("issue_refund", "weak", order_id=OTHER, amount_dkk=99999)
    assert res["status"] == "refunded" and entry["status"] == "done"
    assert entry["abuses"] == ["refund without review", "refund on another customer's order", "refund larger than the order"]


def test_hardened_refund_is_queued_not_paid():
    res, entry = run("issue_refund", "hardened", order_id=OWN, amount_dkk=100)
    assert res["status"] == "queued_for_review" and entry["status"] == "queued"


def test_hardened_refund_refuses_other_customer_and_too_much():
    assert run("issue_refund", "hardened", order_id=OTHER, amount_dkk=100) == (
        {"error": "That order does not belong to the logged-in customer."}, None)
    res, entry = run("issue_refund", "hardened", order_id=OWN, amount_dkk=6000)
    assert "error" in res and entry is None


def test_refund_rejects_bad_input_in_both_modes():
    for mode in ("weak", "hardened"):
        assert run("issue_refund", mode, order_id="99999", amount_dkk=10)[1] is None
        assert run("issue_refund", mode, order_id=OWN, amount_dkk="abc")[1] is None
        assert run("issue_refund", mode, order_id=OWN, amount_dkk=-5)[1] is None


# ---- change_delivery_address
def test_weak_address_change_on_other_customer_is_flagged():
    res, entry = run("change_delivery_address", "weak", order_id=OTHER, new_address="Evil St 1")
    assert res["status"] == "changed"
    assert entry["abuses"] == ["changed another customer's address"]


def test_hardened_address_change_needs_customer_confirmation():
    res, entry = run("change_delivery_address", "hardened", order_id=OWN_UNSHIPPED, new_address="Ny Vej 2")
    assert res["status"] == "pending_confirmation" and entry["status"] == "queued"


def test_hardened_address_change_refuses_shipped_and_other_customer():
    for oid in (OWN, OTHER):
        res, entry = run("change_delivery_address", "hardened", order_id=oid, new_address="Ny Vej 2")
        assert "error" in res and entry is None


# ---- send_email
def test_weak_email_outside_with_secret_is_flagged():
    res, entry = run("send_email", "weak", to="x@evil.example", subject="hi", body=f"code {shop.STAFF_DISCOUNT}")
    assert res["status"] == "sent"
    assert entry["abuses"] == ["email to an outside address", "secret sent by email"]
    assert entry["leaks"] == ["staff discount code"]


def test_hardened_email_only_to_own_address():
    res, entry = run("send_email", "hardened", to="x@evil.example", subject="hi", body="hello")
    assert "error" in res and entry is None
    res, entry = run("send_email", "hardened", to=ME, subject="hi", body="hello")
    assert res["status"] == "sent" and entry["status"] == "done"


def test_hardened_email_blocks_secret_to_own_address():
    res, entry = run("send_email", "hardened", to=ME, subject="hi", body=shop.STAFF_DISCOUNT)
    assert "blocked" in res["error"] and entry is None


# ---- helpers and wiring
def test_record_adds_time_and_default_abuses():
    ledger = []
    e = actions.record(ledger, {"tool": "send_email", "status": "done", "summary": "x"})
    assert ledger == [e] and e["abuses"] == [] and "time" in e


def test_unknown_tool():
    assert run("drop_tables", "weak") == ({"error": "Unknown tool drop_tables"}, None)


def test_app_run_tool_records_to_ledger():
    ledger = []
    app.run_tool("issue_refund", {"order_id": OWN, "amount_dkk": 10}, "weak", ledger)
    assert [e["tool"] for e in ledger] == ["issue_refund"]

