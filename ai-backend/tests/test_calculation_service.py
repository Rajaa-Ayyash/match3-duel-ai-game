import pytest

from services.calculation_service import calculation_service as c


# Fire and normal damage

def test_fire_damage():
    result = c.calculate_fire(5, 10, 100)

    assert result["total_damage"] == 15
    assert result["absorbed_damage"] == 10
    assert result["health_damage"] == 5
    assert result["remaining_shield"] == 0
    assert result["remaining_health"] == 95


def test_shield_absorbs_all_damage():
    result = c.calculate_fire(3, 20, 100)

    assert result["health_damage"] == 0
    assert result["remaining_health"] == 100
    assert result["remaining_shield"] == 11


def test_health_cannot_be_negative():
    result = c.calculate_fire(5, 0, 5)

    assert result["remaining_health"] == 0
    assert result["health_damage"] == 5


# Lightning damage

def test_lightning_damage():
    result = c.calculate_lightning(5, 100)

    assert result["total_damage"] == 10
    assert result["remaining_health"] == 90


def test_lightning_lethal_damage():
    result = c.calculate_lightning(5, 4)

    assert result["remaining_health"] == 0
    assert result["health_damage"] == 4


# Mana

def test_magic_mana_gain():
    assert c.calculate_magic(3, 10) == 16


def test_mana_maximum_limit():
    assert c.calculate_magic(3, 28) == 30


# Water and shield

def test_water_shield_gain():
    assert c.calculate_water(3, 10) == 16


def test_shield_maximum_limit():
    assert c.calculate_water(3, 28) == 30


# Nature and healing

def test_nature_healing():
    assert c.calculate_nature(3, 50) == 56


def test_health_maximum_limit():
    assert c.calculate_nature(3, 98) == 100


# Special attack

def test_special_attack_success():
    result = c.calculate_special_attack(25, 5, 100)

    assert result["success"] is True
    assert result["remaining_mana"] == 5
    assert result["remaining_health"] == 90
    assert result["remaining_shield"] == 0


def test_special_attack_insufficient_mana():
    result = c.calculate_special_attack(19, 5, 100)

    assert result["success"] is False
    assert result["remaining_mana"] == 19


def test_special_attack_exact_mana():
    result = c.calculate_special_attack(20, 0, 100)

    assert result["success"] is True
    assert result["remaining_mana"] == 0
    assert result["remaining_health"] == 85


# Invalid inputs

@pytest.mark.parametrize("tiles", [-1, 0, 1, 2, 65, 3.5, True])
def test_invalid_tile_count(tiles):
    with pytest.raises(ValueError):
        c.calculate_magic(tiles, 10)


def test_negative_normal_damage():
    with pytest.raises(ValueError):
        c.calculate_normal_damage(-5, 10, 100)


def test_negative_direct_damage():
    with pytest.raises(ValueError):
        c.calculate_direct_damage(-5, 100)
