
from typing import get_args

from models.analysis_models import (
    EvidenceSelection,
    StrengthID,
)


class SelectionValidationService:

    def validate_selection(
        self,
        selection: EvidenceSelection,
        catalog: dict
    ) -> list[str]:

        errors = []

        observations = set(
            catalog["observations"]
        )

        opportunities = set(
            catalog["improvement_opportunities"]
        )

        eligible_strengths = (
            observations & set(get_args(StrengthID))
        )

        # 1. Insufficient evidence

        if catalog["insufficient_evidence"]:

            if (
                selection.summary_evidence is not None
                or selection.strengths
                or selection.improvements
                or selection.priority_recommendation
                is not None
            ):

                errors.append(
                    "Selection must be empty when "
                    "evidence is insufficient."
                )

            return errors

        # 2. Summary evidence availability

        if observations:

            if selection.summary_evidence is None:

                errors.append(
                    "Summary evidence is required."
                )

            elif (
                selection.summary_evidence
                not in observations
            ):

                errors.append(
                    "Summary evidence is unavailable."
                )

        elif selection.summary_evidence is not None:

            errors.append(
                "No summary evidence is available."
            )

        # 3. Strength eligibility and availability

        for strength_id in selection.strengths:

            if strength_id not in eligible_strengths:

                errors.append(
                    f"Unavailable or ineligible strength: "
                    f"{strength_id}"
                )

        # 4. Duplicate detection

        if len(selection.strengths) != len(
            set(selection.strengths)
        ):

            errors.append(
                "Duplicate strength IDs."
            )

        if len(selection.improvements) != len(
            set(selection.improvements)
        ):

            errors.append(
                "Duplicate improvement IDs."
            )

        # 5. Improvement availability

        for improvement_id in selection.improvements:

            if improvement_id not in opportunities:

                errors.append(
                    f"Unavailable improvement: "
                    f"{improvement_id}"
                )

        # 6. Improvement coverage

        missing_improvements = (
            opportunities - set(selection.improvements)
        )

        if missing_improvements:

            errors.append(
                "Missing improvement opportunities: "
                + ", ".join(sorted(missing_improvements))
            )

        # 7. Recommendation consistency

        if opportunities:

            if selection.priority_recommendation is None:

                errors.append(
                    "Priority recommendation is required."
                )

            elif (
                selection.priority_recommendation
                not in opportunities
            ):

                errors.append(
                    "Priority recommendation is unavailable."
                )

            if not selection.improvements:

                errors.append(
                    "Priority requires a selected improvement."
                )

            elif (
                selection.priority_recommendation
                != selection.improvements[0]
            ):

                errors.append(
                    "Priority recommendation must match "
                    "the first selected improvement."
                )

        elif selection.priority_recommendation is not None:

            errors.append(
                "Recommendation must be null when "
                "no improvements are available."
            )

        return errors


selection_validation_service = (
    SelectionValidationService()
)
