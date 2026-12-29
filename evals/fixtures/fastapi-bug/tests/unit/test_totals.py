from app.totals import total


def test_total_keeps_cents() -> None:
    assert total([1.25, 2.5]) == 3.75
