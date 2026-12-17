import pytest

from common.crops import CROPS, get_crop, is_sensitive, months_since_sowing


def test_months_since_sowing_wraps_new_year():
    assert months_since_sowing(10, 12) == 2
    assert months_since_sowing(10, 1) == 3
    assert months_since_sowing(11, 11) == 0


def test_months_out_of_range():
    with pytest.raises(ValueError):
        months_since_sowing(0, 5)


def test_mustard_sown_october_sensitive_dec_jan_only():
    assert not is_sensitive("mustard", 10, 11)
    assert is_sensitive("mustard", 10, 12)
    assert is_sensitive("mustard", 10, 1)
    assert not is_sensitive("mustard", 10, 2)


def test_late_sown_mustard_shifts_window():
    assert not is_sensitive("mustard", 11, 12)
    assert is_sensitive("mustard", 11, 2)


def test_vegetables_always_sensitive():
    assert all(is_sensitive("vegetables", 10, m) for m in range(1, 13))


def test_wheat_is_more_tolerant():
    assert get_crop("wheat").crit_c < get_crop("mustard").crit_c


def test_unknown_crop():
    with pytest.raises(ValueError):
        get_crop("rice")


def test_every_crop_has_hindi_name():
    assert all(c.name_hi and c.stage_hi for c in CROPS.values())
