from crud import format_indian_currency


def test_format_indian_currency_keeps_values_below_one_crore_in_lakhs():
    assert format_indian_currency(85.5) == "₹85.50 Lakhs"
    assert format_indian_currency(0) == "₹0.00 Lakhs"


def test_format_indian_currency_converts_one_hundred_lakhs_to_one_crore():
    assert format_indian_currency(100) == "₹1.00 Crores"


def test_format_indian_currency_formats_multiple_crores():
    assert format_indian_currency(245.25) == "₹2.45 Crores"
