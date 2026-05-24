"""
约束冲突解释器
当求解无解时，分析约束冲突并提供调试建议
"""

from typing import Dict, List, Tuple, Optional, Set
import logging

logger = logging.getLogger(__name__)


class ConstraintExplainer:
    """约束冲突解释器"""

    def __init__(
        self,
        patients: List[Dict],
        beds: List[Dict],
        constraints: Dict
    ):
        """
        初始化解释器

        Args:
            patients: 患者列表
            beds: 床位列表
            constraints: 约束配置
        """
        self.patients = patients
        self.beds = beds
        self.constraints = constraints

        self.conflicts: List[Dict] = []

    def detect_conflicts(self) -> List[Dict]:
        """
        检测约束冲突

        Returns:
            List[Dict]: 冲突列表，每个冲突包含:
                - type: str (冲突类型)
                - patients: List[str] (涉及的 patient_id)
                - description: str (冲突描述)
                - suggestion: str (解决建议)
        """
        self.conflicts = []

        # 1. 检测性别冲突
        self._detect_gender_conflicts()

        # 2. 检测护理级别冲突
        self._detect_nursing_level_conflicts()

        # 3. 检测会诊互斥冲突
        self._detect_consult_exclusion_conflicts()

        # 4. 检测床位不足冲突
        self._detect_capacity_conflicts()

        return self.conflicts

    def _detect_gender_conflicts(self) -> None:
        """检测性别相关冲突"""
        hard_constraints = self.constraints.get('hard_constraints', {})

        if not hard_constraints.get('gender_match', True):
            return

        # 统计各性别的患者数量和可用床位
        gender_counts = {'M': 0, 'F': 0}
        gender_beds = {'M': 0, 'F': 0, 'A': 0}

        for patient in self.patients:
            gender = patient.get('gender', 'M')
            gender_counts[gender] = gender_counts.get(gender, 0) + 1

        for bed in self.beds:
            restriction = bed.get('gender_restriction', 'A')
            gender_beds[restriction] = gender_beds.get(restriction, 0) + 1

        # 检查是否有性别床位不足
        for gender in ['M', 'F']:
            patient_count = gender_counts.get(gender, 0)
            dedicated_beds = gender_beds.get(gender, 0)
            any_beds = gender_beds.get('A', 0)

            if patient_count > dedicated_beds + any_beds:
                conflict = {
                    'type': 'GENDER_CAPACITY',
                    'patients': [p['patient_id'] for p in self.patients if p.get('gender') == gender],
                    'description': f'{gender}性患者 {patient_count} 人，但专用床位仅 {dedicated_beds} 个，加上通用床位共 {dedicated_beds + any_beds} 个',
                    'suggestion': '增加该性别的专用床位，或允许部分床位跨性别使用（调整 gender_restriction 为 A）'
                }
                self.conflicts.append(conflict)

    def _detect_nursing_level_conflicts(self) -> None:
        """检测护理级别相关冲突"""
        hard_constraints = self.constraints.get('hard_constraints', {})

        if not hard_constraints.get('nursing_level_limit', True):
            return

        # 统计各护理级别需求和可用床位
        level_demand = {1: 0, 2: 0, 3: 0}
        level_capacity = {1: 0, 2: 0, 3: 0}

        for patient in self.patients:
            level = patient.get('nursing_level', 1)
            level_demand[level] = level_demand.get(level, 0) + 1

        for bed in self.beds:
            limit = bed.get('nursing_level_limit', 3)
            # 床位可以接收护理级别 <= limit 的患者
            for lvl in range(1, limit + 1):
                level_capacity[lvl] = level_capacity.get(lvl, 0) + 1

        # 检查高级别护理床位是否不足
        for level in [3, 2, 1]:
            demand = level_demand.get(level, 0)
            capacity = level_capacity.get(level, 0)

            if demand > capacity:
                conflict = {
                    'type': 'NURSING_LEVEL_CAPACITY',
                    'patients': [p['patient_id'] for p in self.patients if p.get('nursing_level') == level],
                    'description': f'护理级别 {level}（最高）需求 {demand} 张床位，但可用床位仅 {capacity} 张',
                    'suggestion': f'增加护理级别 {level} 的床位数量，或将部分床位的护理级别上限提高'
                }
                self.conflicts.append(conflict)

    def _detect_consult_exclusion_conflicts(self) -> None:
        """检测会诊互斥冲突"""
        hard_constraints = self.constraints.get('hard_constraints', {})
        consult_exclusions = hard_constraints.get('consult_dept_exclusions', {})

        if not consult_exclusions:
            return

        # 检查是否有患者的需求会诊科室相互互斥
        for patient in self.patients:
            consult_depts = patient.get('consult_depts', [])

            if len(consult_depts) < 2:
                continue

            # 检查会诊科室之间是否互斥
            for i, dept1 in enumerate(consult_depts):
                for dept2 in consult_depts[i + 1:]:
                    excluded1 = consult_exclusions.get(dept1, [])
                    excluded2 = consult_exclusions.get(dept2, [])

                    # 如果两个科室互斥
                    if dept2 in excluded1 or dept1 in excluded2:
                        conflict = {
                            'type': 'CONSULT_EXCLUSION',
                            'patients': [patient['patient_id']],
                            'description': f'患者 {patient["patient_id"]} 需要会诊 {dept1} 和 {dept2}，但这两个科室互斥',
                            'suggestion': '调整会诊需求，允许其中某个会诊跨科室进行，或修改互斥规则'
                        }
                        self.conflicts.append(conflict)

    def _detect_capacity_conflicts(self) -> None:
        """检测床位容量不足冲突"""
        # 检查患者数量是否超过总床位数量
        num_patients = len(self.patients)
        num_beds = len(self.beds)

        if num_patients > num_beds:
            conflict = {
                'type': 'TOTAL_CAPACITY',
                'patients': [p['patient_id'] for p in self.patients],
                'description': f'患者总数 {num_patients} 超过可用床位总数 {num_beds}',
                'suggestion': '增加床位数量，或分批处理患者（减少单次求解的患者数量）'
            }
            self.conflicts.append(conflict)

    def format_conflicts(self, as_json: bool = False) -> str:
        """
        格式化冲突报告

        Args:
            as_json: 是否以 JSON 格式输出

        Returns:
            str: 格式化的冲突报告
        """
        if not self.conflicts:
            return "未检测到明显冲突"

        if as_json:
            import json
            return json.dumps(self.conflicts, ensure_ascii=False, indent=2)

        lines = []
        lines.append("\n" + "=" * 60)
        lines.append("约束冲突分析报告")
        lines.append("=" * 60)

        for i, conflict in enumerate(self.conflicts, 1):
            lines.append(f"\n【冲突 {i}】类型: {conflict['type']}")
            lines.append(f"  描述: {conflict['description']}")
            lines.append(f"  涉及患者: {', '.join(conflict['patients'])}")
            lines.append(f"  建议: {conflict['suggestion']}")

        lines.append("\n" + "=" * 60)
        lines.append("调整建议：")
        lines.append("1. 检查上述冲突描述，适当放宽硬约束")
        lines.append("2. 如无法放宽约束，需增加对应资源（床位、护理人员）")
        lines.append("3. 如问题持续，建议分批处理患者或使用启发式求解器")
        lines.append("=" * 60)

        return "\n".join(lines)

    def get_conflict_summary(self) -> Dict:
        """获取冲突摘要"""
        return {
            'num_conflicts': len(self.conflicts),
            'conflict_types': list(set(c['type'] for c in self.conflicts)),
            'total_affected_patients': len(set(
                pid for c in self.conflicts for pid in c['patients']
            ))
        }


def explain_infeasibility(
    patients: List[Dict],
    beds: List[Dict],
    constraints: Dict
) -> Dict:
    """
    便捷函数：解释无解原因

    Returns:
        Dict: 包含 conflicts, summary, formatted_report
    """
    explainer = ConstraintExplainer(patients, beds, constraints)
    conflicts = explainer.detect_conflicts()

    return {
        'conflicts': conflicts,
        'summary': explainer.get_conflict_summary(),
        'formatted_report': explainer.format_conflicts()
    }


if __name__ == '__main__':
    # 简单测试
    patients = [
        {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 3},
        {'patient_id': 'P2', 'gender': 'M', 'nursing_level': 3},
        {'patient_id': 'P3', 'gender': 'M', 'nursing_level': 3},
    ]
    beds = [
        {'bed_id': 'B1', 'gender_restriction': 'F', 'nursing_level_limit': 3},
    ]
    constraints = {
        'hard_constraints': {
            'gender_match': True,
            'nursing_level_limit': True
        }
    }

    result = explain_infeasibility(patients, beds, constraints)
    print(result['formatted_report'])