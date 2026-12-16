class CalculationService:

    MAX_HEALTH = 100
    MAX_SHIELD = 30
    MAX_MANA = 30

    FIRE_DAMAGE = 3
    WATER_SHIELD = 2
    NATURE_HEALING = 2
    LIGHTNING_DAMAGE = 2
    MAGIC_MANA = 2

    SPECIAL_ATTACK_COST = 20
    SPECIAL_ATTACK_DAMAGE = 15

    @staticmethod
    def clamp(value: int, minimum: int, maximum: int) -> int:
        return max(minimum, min(value, maximum))

    def calculate_normal_damage(
        self,
        damage: int,
        shield: int,
        health: int
    ) -> dict:

        if damage < 0:
            raise ValueError("Damage cannot be negative.")

        shield = self.clamp(shield, 0, self.MAX_SHIELD)
        health = self.clamp(health, 0, self.MAX_HEALTH)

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

        health = self.clamp(health, 0, self.MAX_HEALTH)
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

        shield = self.clamp(shield, 0, self.MAX_SHIELD)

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

        health = self.clamp(health, 0, self.MAX_HEALTH)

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

        mana = self.clamp(mana, 0, self.MAX_MANA)

        return self.clamp(
            mana + tiles * self.MAGIC_MANA,
            0,
            self.MAX_MANA
        )

    def calculate_special_attack(
        self,
        mana: int,
        opponent_shield: int,
        opponent_health: int
    ) -> dict:

        mana = self.clamp(mana, 0, self.MAX_MANA)

        if mana < self.SPECIAL_ATTACK_COST:
            return {
                "success": False,
                "reason": "Insufficient mana.",
                "remaining_mana": mana
            }

        result = self.calculate_normal_damage(
            self.SPECIAL_ATTACK_DAMAGE,
            opponent_shield,
            opponent_health
        )

        return {
            "success": True,
            "remaining_mana": mana - self.SPECIAL_ATTACK_COST,
            **result
        }

    @staticmethod
    def validate_tiles(tiles: int) -> None:

        if type(tiles) is not int or not 3 <= tiles <= 64:
            raise ValueError(
                "Matched tile count must be between 3 and 64."
            )


calculation_service = CalculationService()