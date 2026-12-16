
from services.knowledge_service import knowledge_service


class CalculationService:

    def __init__(self):

        mechanics = knowledge_service.get_game_mechanics()
        rules = knowledge_service.get_game_rules()

        limits = mechanics["resource_limits"]

        tiles = {
            tile["name"].lower(): tile
            for tile in mechanics["tile_types"]
        }

        special_attack = mechanics["special_attack"]

        self.MAX_HEALTH = limits["health"]["max"]
        self.MAX_SHIELD = limits["shield"]["max"]
        self.MAX_MANA = limits["mana"]["max"]

        self.FIRE_DAMAGE = tiles["fire"]["value_per_tile"]
        self.WATER_SHIELD = tiles["water"]["value_per_tile"]
        self.NATURE_HEALING = tiles["nature"]["value_per_tile"]
        self.LIGHTNING_DAMAGE = tiles["lightning"]["value_per_tile"]
        self.MAGIC_MANA = tiles["magic"]["value_per_tile"]

        self.SPECIAL_ATTACK_COST = special_attack["mana_cost"]
        self.SPECIAL_ATTACK_DAMAGE = special_attack["damage"]

        self.MIN_MATCH_SIZE = (
            rules["matching_rules"]["minimum_match_size"]
        )

        self.MAX_MATCH_SIZE = (
            rules["board"]["rows"]
            * rules["board"]["columns"]
        )

    @staticmethod
    def clamp(
        value: int,
        minimum: int,
        maximum: int
    ) -> int:

        return max(
            minimum,
            min(value, maximum)
        )

    def calculate_normal_damage(
        self,
        damage: int,
        shield: int,
        health: int
    ) -> dict:

        if damage < 0:
            raise ValueError("Damage cannot be negative.")

        shield = self.clamp(
            shield, 0, self.MAX_SHIELD
        )

        health = self.clamp(
            health, 0, self.MAX_HEALTH
        )

        absorbed_damage = min(damage, shield)
        remaining_damage = damage - absorbed_damage

        new_shield = shield - absorbed_damage
        new_health = max(0, health - remaining_damage)

        return {
            "total_damage": damage,
            "absorbed_damage": absorbed_damage,
            "health_damage": health - new_health,
            "remaining_shield": new_shield,
            "remaining_health": new_health
        }

    def calculate_direct_damage(
        self,
        damage: int,
        health: int
    ) -> dict:

        if damage < 0:
            raise ValueError("Damage cannot be negative.")

        health = self.clamp(
            health, 0, self.MAX_HEALTH
        )

        new_health = max(0, health - damage)

        return {
            "total_damage": damage,
            "health_damage": health - new_health,
            "remaining_health": new_health
        }

    def calculate_fire(
        self,
        tiles: int,
        shield: int,
        health: int
    ) -> dict:

        self.validate_tiles(tiles)

        return self.calculate_normal_damage(
            tiles * self.FIRE_DAMAGE,
            shield,
            health
        )

    def calculate_lightning(
        self,
        tiles: int,
        health: int
    ) -> dict:

        self.validate_tiles(tiles)

        return self.calculate_direct_damage(
            tiles * self.LIGHTNING_DAMAGE,
            health
        )

    def calculate_water(
        self,
        tiles: int,
        shield: int
    ) -> int:

        self.validate_tiles(tiles)

        shield = self.clamp(
            shield, 0, self.MAX_SHIELD
        )

        return self.clamp(
            shield + tiles * self.WATER_SHIELD,
            0,
            self.MAX_SHIELD
        )

    def calculate_nature(
        self,
        tiles: int,
        health: int
    ) -> int:

        self.validate_tiles(tiles)

        health = self.clamp(
            health, 0, self.MAX_HEALTH
        )

        return self.clamp(
            health + tiles * self.NATURE_HEALING,
            0,
            self.MAX_HEALTH
        )

    def calculate_magic(
        self,
        tiles: int,
        mana: int
    ) -> int:

        self.validate_tiles(tiles)

        mana = self.clamp(
            mana, 0, self.MAX_MANA
        )

        return self.clamp(
            mana + tiles * self.MAGIC_MANA,
            0,
            self.MAX_MANA
        )

    def calculate_special_attack_mana(
        self,
        mana: int
    ) -> dict:

        if type(mana) is not int:
            raise ValueError(
                "Mana must be an integer."
            )

        if not 0 <= mana <= self.MAX_MANA:
            raise ValueError(
                f"Mana must be between 0 and "
                f"{self.MAX_MANA}."
            )

        if mana < self.SPECIAL_ATTACK_COST:

            return {
                "success": False,
                "reason": "Insufficient mana.",
                "remaining_mana": mana
            }

        return {
            "success": True,
            "remaining_mana": (
                mana - self.SPECIAL_ATTACK_COST
            )
        }

    def calculate_special_attack(
        self,
        mana: int,
        opponent_shield: int,
        opponent_health: int
    ) -> dict:

        mana = self.clamp(
            mana,
            0,
            self.MAX_MANA
        )

        mana_result = (
            self.calculate_special_attack_mana(
                mana
            )
        )

        if not mana_result["success"]:
            return mana_result

        damage_result = (
            self.calculate_normal_damage(
                self.SPECIAL_ATTACK_DAMAGE,
                opponent_shield,
                opponent_health
            )
        )

        return {
            **mana_result,
            **damage_result
        }

    def validate_tiles(
        self,
        tiles: int
    ) -> None:

        if (
            type(tiles) is not int
            or not self.MIN_MATCH_SIZE
            <= tiles
            <= self.MAX_MATCH_SIZE
        ):
            raise ValueError(
                "Matched tile count must be between "
                f"{self.MIN_MATCH_SIZE} and "
                f"{self.MAX_MATCH_SIZE}."
            )


calculation_service = CalculationService()
