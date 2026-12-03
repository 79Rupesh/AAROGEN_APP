import math
from typing import List, Dict, Any, Tuple


class WestgardQCEngine:
    """Westgard Multirule & Levey-Jennings Quality Control Evaluation Engine.
    
    Implements standard clinical laboratory Westgard rules:
    - 1_2s (Warning): 1 control point exceeds +/- 2 SD
    - 1_3s (Rejection): 1 control point exceeds +/- 3 SD (Random error)
    - 2_2s (Rejection): 2 consecutive points exceed same side (+2 SD or -2 SD) (Systematic error)
    - R_4s (Rejection): Range across consecutive runs >= 4 SD (+2 SD to -2 SD) (Random error)
    - 4_1s (Rejection): 4 consecutive points exceed same side (+1 SD or -1 SD) (Systematic shift)
    - 10_x (Rejection): 10 consecutive points on same side of the mean (Systematic drift)
    """

    @staticmethod
    def calculate_z_score(observed: float, mean: float, sd: float) -> float:
        if sd <= 0:
            raise ValueError("Standard deviation must be strictly positive.")
        return round((observed - mean) / sd, 2)

    @classmethod
    def evaluate_rules(
        cls,
        current_value: float,
        mean: float,
        sd: float,
        historical_z_scores: List[float]
    ) -> Tuple[str, List[str]]:
        """Evaluates current run along with historical chronological z-scores (oldest to newest).
        
        Returns:
            (status: str, violated_rules: List[str])
            status is one of: 'IN_CONTROL', 'WARNING_1_2S', 'OUT_OF_CONTROL'
        """
        current_z = cls.calculate_z_score(current_value, mean, sd)
        all_z = historical_z_scores + [current_z]
        violations = []

        # 1. Check 1_3s Rule: Current point exceeds +/- 3 SD (Immediate Rejection)
        if abs(current_z) > 3.0:
            violations.append("1_3s (Random error: value exceeds 3 SD)")

        # 2. Check 2_2s Rule: 2 consecutive points exceed same side (+2 SD or -2 SD)
        if len(all_z) >= 2:
            prev_z = all_z[-2]
            if (current_z > 2.0 and prev_z > 2.0) or (current_z < -2.0 and prev_z < -2.0):
                violations.append("2_2s (Systematic error: 2 consecutive points exceed 2 SD on same side)")

        # 3. Check R_4s Rule: Difference between 2 consecutive points >= 4.0 SD
        if len(all_z) >= 2:
            range_diff = abs(current_z - all_z[-2])
            if range_diff >= 4.0:
                violations.append("R_4s (Random error: range of consecutive runs exceeds 4 SD)")

        # 4. Check 4_1s Rule: 4 consecutive points exceed +1 SD or all exceed -1 SD
        if len(all_z) >= 4:
            last_4 = all_z[-4:]
            if all(z > 1.0 for z in last_4) or all(z < -1.0 for z in last_4):
                violations.append("4_1s (Systematic shift: 4 consecutive runs exceed 1 SD on same side)")

        # 5. Check 10_x Rule: 10 consecutive points on the same side of the mean
        if len(all_z) >= 10:
            last_10 = all_z[-10:]
            if all(z > 0.0 for z in last_10) or all(z < 0.0 for z in last_10):
                violations.append("10_x (Systematic trend: 10 consecutive runs on same side of mean)")

        # Determine final status
        if violations:
            status = "OUT_OF_CONTROL"
        elif abs(current_z) > 2.0:
            # 1_2s is warning rule only if no rejection rules triggered
            status = "WARNING_1_2S"
            violations.append("1_2s (Warning: value exceeds 2 SD)")
        else:
            status = "IN_CONTROL"

        return status, violations
