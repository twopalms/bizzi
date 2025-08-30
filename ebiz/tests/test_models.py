def test_card_properties(card):
    assert card.phone_fmt == "(304) 867-5309"
    assert card.phone_raw == "+13048675309"
    assert str(card) == f"Shrek & Donkey / Farquaad Industries [id: {card.pk}]"
