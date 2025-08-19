def test_profile_properties(profile):
    assert profile.phone_fmt == "(304) 867-5309"
    assert profile.phone_raw == "+13048675309"
    assert str(profile) == f"Shrek & Donkey / Farquaad Industries [id: {profile.pk}]"

