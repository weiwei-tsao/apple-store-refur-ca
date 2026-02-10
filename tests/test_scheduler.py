from monitor.scheduler import compute_next_interval, parse_price


class TestComputeNextInterval:
    def test_base_interval_at_zero_empties(self):
        assert compute_next_interval(0, 300, 1800) == 300

    def test_stays_at_base_for_first_three(self):
        assert compute_next_interval(0, 300, 1800) == 300
        assert compute_next_interval(1, 300, 1800) == 300
        assert compute_next_interval(2, 300, 1800) == 300

    def test_doubles_at_three(self):
        assert compute_next_interval(3, 300, 1800) == 600

    def test_doubles_again_at_six(self):
        assert compute_next_interval(6, 300, 1800) == 1200

    def test_caps_at_max(self):
        assert compute_next_interval(9, 300, 1800) == 1800
        assert compute_next_interval(12, 300, 1800) == 1800
        assert compute_next_interval(100, 300, 1800) == 1800

    def test_full_progression(self):
        expected = [
            (0, 300), (1, 300), (2, 300),
            (3, 600), (4, 600), (5, 600),
            (6, 1200), (7, 1200), (8, 1200),
            (9, 1800), (10, 1800), (11, 1800),
        ]
        for consecutive, expected_interval in expected:
            assert compute_next_interval(consecutive, 300, 1800) == expected_interval, \
                f"Failed at consecutive_empty={consecutive}"

    def test_different_base_and_max(self):
        assert compute_next_interval(0, 60, 600) == 60
        assert compute_next_interval(3, 60, 600) == 120
        assert compute_next_interval(6, 60, 600) == 240
        assert compute_next_interval(9, 60, 600) == 480
        assert compute_next_interval(12, 60, 600) == 600  # capped


class TestParsePrice:
    def test_simple_price(self):
        assert parse_price("$1,609.00") == 1609.0

    def test_no_currency_symbol(self):
        assert parse_price("1609.00") == 1609.0

    def test_invalid_returns_zero(self):
        assert parse_price("N/A") == 0.0

    def test_empty_string(self):
        assert parse_price("") == 0.0
