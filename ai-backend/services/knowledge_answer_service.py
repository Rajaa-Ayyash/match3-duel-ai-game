from services.knowledge_service import knowledge_service


class KnowledgeAnswerService:

    ELEMENT_NAMES = {
        "fire": "النار",
        "water": "الماء",
        "nature": "الطبيعة",
        "lightning": "البرق",
        "magic": "السحر"
    }

    ELEMENT_COLORS = {
        "fire": ("red", "الحمراء"),
        "water": ("blue", "الزرقاء"),
        "nature": ("green", "الخضراء"),
        "lightning": ("yellow", "الصفراء"),
        "magic": ("purple", "البنفسجية")
    }

    RESOURCE_NAMES = {
        "health": "الصحة",
        "shield": "الدرع",
        "mana": "المانا"
    }

    def get_overview(self, language: str) -> str:

        rules = knowledge_service.get_game_rules()

        name = rules["game_name"]
        players = rules["player_count"]
        board = rules["board"]
        minimum = rules["matching_rules"]["minimum_match_size"]

        if language == "ar":
            return (
                f"{name} هي لعبة ألغاز وقتال تنافسية "
                f"بين {players} لاعبين بنظام الأدوار. "
                f"يتشارك اللاعبان لوحة بحجم "
                f"{board['rows']}×{board['columns']}، "
                f"ويطابقان {minimum} قطع متشابهة أو أكثر "
                "لتفعيل تأثيرات العناصر المختلفة."
            )

        return (
            f"{name} is a competitive turn-based puzzle "
            f"combat game for {players} players. "
            f"Players share a {board['rows']}×"
            f"{board['columns']} board and match "
            f"{minimum} or more identical tiles "
            "to activate elemental effects."
        )

    def get_board_rules(self, language: str) -> str:

        board = knowledge_service.get_game_rules()["board"]

        if language == "ar":
            return (
                f"تتكون لوحة اللعب من {board['rows']} "
                f"صفوف و{board['columns']} أعمدة، "
                f"وتحتوي على {board['tile_types']} "
                "أنواع من القطع. "
                "اللوحة مشتركة بين اللاعبين."
            )

        return (
            f"The shared board has {board['rows']} rows "
            f"and {board['columns']} columns, with "
            f"{board['tile_types']} different tile types."
        )

    def get_matching_rules(self, language: str) -> str:

        matching = knowledge_service.get_game_rules()[
            "matching_rules"
        ]

        minimum = matching["minimum_match_size"]

        if language == "ar":
            return (
                f"يجب مطابقة {minimum} قطع متشابهة "
                "أو أكثر أفقياً أو عمودياً. "
                "يمكن تبديل القطع المتجاورة فقط، "
                "ولا يسمح بالتبديل أو المطابقة القطرية."
            )

        return (
            f"Match at least {minimum} identical tiles "
            "horizontally or vertically. "
            "Only adjacent tiles can be swapped. "
            "Diagonal matching and swapping are not allowed."
        )

    def get_diagonal_rules(self, language: str) -> str:

        matching = knowledge_service.get_game_rules()[
            "matching_rules"
        ]

        matching_allowed = matching["diagonal_matching"]
        swapping_allowed = matching["diagonal_swapping"]

        if language == "ar":

            match_text = (
                "المطابقة القطرية مسموحة."
                if matching_allowed
                else "المطابقة القطرية غير مسموحة."
            )

            swap_text = (
                "التبديل القطري مسموح."
                if swapping_allowed
                else "التبديل القطري غير مسموح."
            )

            return f"{match_text} {swap_text}"

        match_text = (
            "Diagonal matching is allowed."
            if matching_allowed
            else "Diagonal matching is not allowed."
        )

        swap_text = (
            "Diagonal swapping is allowed."
            if swapping_allowed
            else "Diagonal swapping is not allowed."
        )

        return f"{match_text} {swap_text}"

    def get_turn_rules(self, language: str) -> str:

        turn = knowledge_service.get_game_rules()["turn_rules"]

        duration = turn["duration_seconds"]
        actions = turn["actions_per_turn"]

        if language == "ar":
            return (
                f"مدة الدور هي {duration} ثانية، "
                f"وعدد الإجراءات المسموحة هو {actions}. "
                "يمكنك تنفيذ تبديل صالح أو استخدام "
                "الهجوم الخاص خلال دورك."
            )

        return (
            f"Each turn lasts {duration} seconds "
            f"and allows {actions} action. "
            "You can perform a valid swap or use "
            "a special attack during your turn."
        )

    def get_timeout_rules(self, language: str) -> str:

        turn = knowledge_service.get_game_rules()["turn_rules"]

        if turn["timeout_action"] != "pass_turn":
            return self.get_unknown_answer(language)

        if language == "ar":
            return (
                "عند انتهاء وقت دورك دون تنفيذ إجراء صالح، "
                "ينتهي دورك وينتقل اللعب إلى الخصم."
            )

        return (
            "If your turn expires without a valid action, "
            "your turn is passed to your opponent."
        )

    def get_invalid_swap_rules(self, language: str) -> str:

        turn = knowledge_service.get_game_rules()["turn_rules"]

        reversed_swap = turn["invalid_swap_reversed"]
        resets_timer = turn["invalid_swap_resets_timer"]

        if language == "ar":

            swap_text = (
                "يتم التراجع عن التبديل غير الصالح."
                if reversed_swap
                else "لا يتم التراجع عن التبديل غير الصالح."
            )

            timer_text = (
                "يتم إعادة ضبط المؤقت."
                if resets_timer
                else "لا يتم إعادة ضبط المؤقت."
            )

            return f"{swap_text} {timer_text}"

        swap_text = (
            "An invalid swap is reversed."
            if reversed_swap
            else "An invalid swap is not reversed."
        )

        timer_text = (
            "The timer is reset."
            if resets_timer
            else "The timer is not reset."
        )

        return f"{swap_text} {timer_text}"

    def get_victory_conditions(self, language: str) -> str:

        rules = knowledge_service.get_game_rules()
        victory = rules["victory_conditions"]

        max_rounds = rules["turn_rules"]["max_rounds"]
        conditions = []

        if language == "ar":

            if victory["opponent_health_zero"]:
                conditions.append(
                    "تفوز عندما تصل صحة الخصم إلى صفر."
                )

            if victory["opponent_forfeit"]:
                conditions.append(
                    "تفوز أيضاً إذا انسحب الخصم."
                )

            tiebreakers = " ثم ".join(
                self.RESOURCE_NAMES.get(item, item)
                for item in victory["round_limit_tiebreakers"]
            )

            conditions.append(
                f"عند انتهاء {max_rounds} جولة، "
                f"يتم تحديد الفائز بمقارنة {tiebreakers}."
            )

            if victory["draw_if_equal"]:
                conditions.append(
                    "إذا تساوت القيم، تنتهي المباراة بالتعادل."
                )

        else:

            if victory["opponent_health_zero"]:
                conditions.append(
                    "You win when your opponent's health reaches zero."
                )

            if victory["opponent_forfeit"]:
                conditions.append(
                    "You also win if your opponent forfeits."
                )

            tiebreakers = ", then ".join(
                victory["round_limit_tiebreakers"]
            )

            conditions.append(
                f"After {max_rounds} rounds, the winner "
                f"is determined by comparing {tiebreakers}."
            )

            if victory["draw_if_equal"]:
                conditions.append(
                    "If both values are equal, the match is a draw."
                )

        return " ".join(conditions)

    def get_element_effect(
        self,
        element: str,
        language: str
    ) -> str:

        mechanics = knowledge_service.get_game_mechanics()

        tiles = {
            tile["name"].lower(): tile
            for tile in mechanics["tile_types"]
        }

        element = element.lower()
        tile = tiles.get(element)

        if tile is None:
            return self.get_unknown_answer(language)

        value = tile["value_per_tile"]
        effect = tile["effect"]

        arabic_effects = {
            "normal_damage": (
                f"كل قطعة مطابقة تسبب {value} من الضرر العادي لخصمك. "
                "يمتص درع الخصم الضرر أولاً."
            ),

            "direct_damage": (
                f"كل قطعة مطابقة تسبب {value} من الضرر المباشر لخصمك، "
                "وتتجاوز الدرع."
            ),

            "shield": (
                f"كل قطعة مطابقة تمنحك {value} نقاط درع لحماية صحتك، "
                "دون إلحاق ضرر بخصمك."
            ),

            "healing": (
                f"كل قطعة مطابقة تستعيد {value} نقاط من صحتك، "
                "دون إلحاق ضرر بخصمك."
            ),

            "mana": (
                f"كل قطعة مطابقة تمنحك {value} نقاط مانا "
                "لتتمكن من استخدام الهجوم الخاص، "
                "دون إلحاق ضرر مباشر بخصمك."
            )
        }

        english_effects = {
            "normal_damage": (
                f"Each matched tile deals {value} normal "
                "damage to your opponent. Shield absorbs "
                "the damage first."
            ),

            "direct_damage": (
                f"Each matched tile deals {value} direct "
                "damage to your opponent, bypassing shield."
            ),

            "shield": (
                f"Each matched tile grants {value} shield "
                "to protect your health without damaging your opponent."
            ),

            "healing": (
                f"Each matched tile restores {value} health "
                "without damaging your opponent."
            ),

            "mana": (
                f"Each matched tile grants {value} mana "
                "to power your special attack, without "
                "damaging your opponent."
            )
        }

        effects = (
            arabic_effects
            if language == "ar"
            else english_effects
        )

        description = effects.get(effect)

        if description is None:
            return self.get_unknown_answer(language)

        colors = self.ELEMENT_COLORS.get(element)

        if colors is None:
            return self.get_unknown_answer(language)

        if language == "ar":

            name = self.ELEMENT_NAMES.get(
                element,
                tile["name"]
            )

            return f"قطع {name} ({colors[1]}): {description}"

        return f"{tile['name']} tiles ({colors[0]}): {description}"



    def get_all_elements(self, language: str) -> str:

        mechanics = knowledge_service.get_game_mechanics()

        return "\n".join(
            self.get_element_effect(
                tile["name"].lower(),
                language
            )
            for tile in mechanics["tile_types"]
        )

    def get_damage_comparison(self, language: str) -> str:

        return (
            self.get_element_effect("fire", language)
            + "\n"
            + self.get_element_effect("lightning", language)
        )

    def get_resource(
        self,
        resource: str,
        language: str
    ) -> str:

        mechanics = knowledge_service.get_game_mechanics()
        rules = knowledge_service.get_game_rules()

        limits = mechanics["resource_limits"].get(resource)

        if limits is None:
            return self.get_unknown_answer(language)

        minimum = limits["min"]
        maximum = limits["max"]
        initial = rules["initial_player_state"][resource]

        arabic_descriptions = {
            "health": (
                "الصحة تمثل قدرة اللاعب على البقاء. "
                "عندما تصل إلى صفر يخسر المباراة."
            ),

            "shield": (
                "الدرع يحمي الصحة من الضرر العادي، "
                "لكنه لا يمنع الضرر المباشر."
            ),

            "mana": (
                "المانا مورد يستخدم لتنفيذ الهجوم الخاص، "
                "ويتم اكتسابها بمطابقة قطع السحر (البنفسجية)."
            )
        }

        english_descriptions = {
            "health": (
                "Health represents a player's survival. "
                "Reaching zero health results in defeat."
            ),

            "shield": (
                "Shield protects health from normal damage "
                "but does not block direct damage."
            ),

            "mana": (
                "Mana is used to perform special attacks "
                "and is gained by matching Magic tiles (purple)."
            )
        }

        if language == "ar":
            return (
                f"{arabic_descriptions[resource]} "
                f"القيمة الابتدائية هي {initial}، "
                f"والحدود المسموحة من {minimum} إلى {maximum}."
            )

        return (
            f"{english_descriptions[resource]} "
            f"The initial value is {initial}, "
            f"with a range of {minimum} to {maximum}."
        )


    def get_focused_answer(
        self,
        intent: str,
        entity: str | None,
        relation: str,
        language: str
    ) -> str | None:

        mechanics = knowledge_service.get_game_mechanics()
        attack = mechanics["special_attack"]

        is_arabic = language == "ar"

        if intent == "special_attack":

            if relation == "cost":
                cost = attack["mana_cost"]

                if is_arabic:
                    return (
                        f"يتطلب الهجوم الخاص {cost} من المانا."
                    )

                return (
                    f"The special attack costs {cost} mana."
                )

            if relation == "same_turn_swap":

                if (
                    attack["consumes_turn"]
                    or attack["replaces_swap"]
                ):
                    if is_arabic:
                        return (
                            "لا، لا يمكنك تنفيذ الهجوم الخاص "
                            "وتبديل القطع في الدور نفسه."
                        )

                    return (
                        "No. You cannot perform a special "
                        "attack and swap tiles in the same turn."
                    )

                return None

            if relation == "shield_bypass":

                if attack["bypasses_shield"]:
                    if is_arabic:
                        return (
                            "نعم، الهجوم الخاص يتجاوز الدرع."
                        )

                    return (
                        "Yes. The special attack bypasses "
                        "the opponent's shield."
                    )

                if is_arabic:
                    return (
                        "لا، يمتص الدرع ضرر الهجوم الخاص أولاً."
                    )

                return (
                    "No. Shield absorbs the special "
                    "attack's damage first."
                )

        if (
            intent == "element"
            and relation == "shield_bypass"
            and entity is not None
        ):

            tile = next(
                (
                    item
                    for item in mechanics["tile_types"]
                    if item["name"].lower() == entity.lower()
                ),
                None
            )

            if tile is None:
                return None

            effect = tile["effect"]

            if effect == "normal_damage":
                if is_arabic:
                    return (
                        "لا، هذا النوع من القطع يسبب "
                        "ضرراً عادياً يمتصه الدرع أولاً."
                    )

                return (
                    "No. These tiles deal normal damage, "
                    "which is absorbed by shield first."
                )

            if effect == "direct_damage":
                if is_arabic:
                    return (
                        "نعم، هذا النوع من القطع يسبب "
                        "ضرراً مباشراً يتجاوز الدرع."
                    )

                return (
                    "Yes. These tiles deal direct damage "
                    "that bypasses shield."
                )

            if effect in {"shield", "healing", "mana"}:
                if is_arabic:
                    return (
                        "هذه القطع لا تسبب ضرراً للخصم، "
                        "لذلك لا ينطبق عليها تجاوز الدرع."
                    )

                return (
                    "These tiles do not deal damage, "
                    "so shield bypass does not apply."
                )

        return None




    def get_special_attack(self, language: str) -> str:

        attack = knowledge_service.get_game_mechanics()[
            "special_attack"
        ]

        cost = attack["mana_cost"]
        damage = attack["damage"]

        if language == "ar":

            parts = [
                f"يتطلب الهجوم الخاص {cost} من المانا "
                "ويخصمها عند التنفيذ."
            ]

            if attack["damage_type"] == "normal_damage":
                parts.append(
                    f"يسبب {damage} من الضرر العادي للخصم."
                )

            elif attack["damage_type"] == "direct_damage":
                parts.append(
                    f"يسبب {damage} من الضرر المباشر للخصم."
                )

            if attack["bypasses_shield"]:
                parts.append(
                    "يتجاوز درع الخصم."
                )

            else:
                parts.append(
                    "يمتص الدرع الضرر أولاً."
                )

            if attack["consumes_turn"]:
                parts.append(
                    "يستهلك دورك الحالي."
                )

            if attack["replaces_swap"]:
                parts.append(
                    "يحل محل عملية تبديل القطع، "
                    "لذلك لا يمكنك تنفيذ الهجوم الخاص "
                    "وتبديل القطع في الدور نفسه."
                )

            return " ".join(parts)

        parts = [
            f"The special attack costs {cost} mana."
        ]

        if attack["damage_type"] == "normal_damage":
            parts.append(
                f"It deals {damage} normal damage."
            )

        elif attack["damage_type"] == "direct_damage":
            parts.append(
                f"It deals {damage} direct damage."
            )

        if attack["bypasses_shield"]:
            parts.append(
                "It bypasses the opponent's shield."
            )

        else:
            parts.append(
                "Shield absorbs the damage first."
            )

        if attack["consumes_turn"]:
            parts.append(
                "It consumes your current turn."
            )

        if attack["replaces_swap"]:
            parts.append(
                "The special attack replaces the swap action. "
                "You cannot perform a special attack and "
                "swap tiles during the same turn."
            )

        return " ".join(parts)

    def get_scoring_rules(self, language: str) -> str:

        scoring = knowledge_service.get_game_mechanics()[
            "scoring"
        ]

        points = scoring["points_per_unique_matched_tile"]

        if language == "ar":

            answer = (
                f"تحصل على {points} من النقاط "
                "لكل قطعة مطابقة فريدة."
            )

            if not scoring["affects_victory"]:
                answer += (
                    " مجموع النقاط لا يحدد الفائز بالمباراة."
                )

            return answer

        answer = (
            f"You earn {points} point(s) per unique matched tile."
        )

        if not scoring["affects_victory"]:
            answer += " Score does not determine the winner."

        return answer

    def get_board_resolution(self, language: str) -> str:

        resolution = knowledge_service.get_game_rules()[
            "board_resolution"
        ]

        steps = []

        if language == "ar":

            if resolution["remove_matched_tiles"]:
                steps.append(
                    "تتم إزالة القطع المطابقة."
                )

            if resolution["apply_tile_effects"]:
                steps.append(
                    "تطبق تأثيرات العناصر."
                )

            if resolution["gravity_enabled"]:
                steps.append(
                    "تسقط القطع المتبقية إلى الأسفل."
                )

            if resolution["refill_from_top"]:
                steps.append(
                    "تضاف قطع جديدة من الأعلى."
                )

            if resolution["resolve_cascades_before_next_turn"]:
                steps.append(
                    "تحل جميع المطابقات المتتالية "
                    "قبل انتقال الدور."
                )

            if resolution["reshuffle_when_no_valid_moves"]:
                steps.append(
                    "يعاد خلط اللوحة عند عدم وجود حركة صالحة."
                )

        else:

            if resolution["remove_matched_tiles"]:
                steps.append(
                    "Matched tiles are removed."
                )

            if resolution["apply_tile_effects"]:
                steps.append(
                    "Elemental effects are applied."
                )

            if resolution["gravity_enabled"]:
                steps.append(
                    "Remaining tiles fall downward."
                )

            if resolution["refill_from_top"]:
                steps.append(
                    "New tiles enter from the top."
                )

            if resolution["resolve_cascades_before_next_turn"]:
                steps.append(
                    "All cascades resolve before the next turn."
                )

            if resolution["reshuffle_when_no_valid_moves"]:
                steps.append(
                    "The board is reshuffled when no valid moves remain."
                )

        return " ".join(steps)

    def get_unknown_answer(self, language: str) -> str:

        if language == "ar":
            return (
                "هذه المعلومات غير متوفرة "
                "في قواعد اللعبة الحالية."
            )

        return (
            "This information is not available "
            "in the current game rules."
        )


knowledge_answer_service = KnowledgeAnswerService()