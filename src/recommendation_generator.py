"""
评分函数与推荐理由生成器
为每个分配方案生成评分和推荐理由
"""

from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class RecommendationGenerator:
    """分配方案评分与推荐理由生成器"""

    def __init__(
        self,
        patients: List[Dict],
        beds: List[Dict],
        constraints: Dict
    ):
        """
        初始化推荐生成器

        Args:
            patients: 患者列表
            beds: 床位列表
            constraints: 约束配置
        """
        self.patients = patients
        self.beds = beds
        self.constraints = constraints

        self.priority_weight = constraints.get('soft_constraints', {}).get('priority_weight', 10)
        self.proximity_weight = constraints.get('soft_constraints', {}).get('proximity_weight', 5)

        # 构建科室-床位索引
        self.dept_beds: Dict[str, List[Dict]] = {}
        for bed in self.beds:
            dept_id = bed['dept_id']
            if dept_id not in self.dept_beds:
                self.dept_beds[dept_id] = []
            self.dept_beds[dept_id].append(bed)

    def calculate_score(
        self,
        patient_id: str,
        bed_id: str,
        allocation: Dict
    ) -> float:
        """
        计算分配方案的评分

        Args:
            patient_id: 患者ID
            bed_id: 床位ID
            allocation: 分配方案（包含 patient_info, bed_info）

        Returns:
            float: 评分（越高越好）
        """
        patient = allocation.get('patient_info', {})
        bed = allocation.get('bed_info', {})

        if not patient or not bed:
            return 0.0

        score = 0.0

        # 1. 优先级得分（优先级1最高=5分，5最低=1分）
        priority = patient.get('priority', 5)
        priority_score = (6 - priority) * self.priority_weight
        score += priority_score

        # 2. 护理级别匹配得分（精确匹配最高，差值越小分数越高）
        patient_level = patient.get('nursing_level', 1)
        bed_limit = bed.get('nursing_level_limit', 3)
        if patient_level <= bed_limit:
            # 床位能力满足患者需求，差值越小匹配度越高（exact match = 0 diff = highest score）
            level_diff = bed_limit - patient_level
            level_match_score = max(0, (3 - level_diff)) * 3
            score += level_match_score
        else:
            # 床位能力不足（不应该发生，因为有硬约束）
            score -= 10

        # 3. 就近得分（患者有会诊需求时，分配到会诊科室得高分）
        patient_consult_depts = patient.get('consult_depts', [])
        bed_dept_id = bed.get('dept_id')

        if patient_consult_depts:
            if bed_dept_id in patient_consult_depts:
                # 分配到会诊科室
                score += self.proximity_weight * 2
            else:
                # 跨科会诊（有会诊需求但未分配到会诊科室）
                # 检查是否有会诊科室在本院
                score -= self.proximity_weight

        # 4. 性别匹配得分
        patient_gender = patient.get('gender', 'M')
        bed_restriction = bed.get('gender_restriction', 'A')
        if bed_restriction == 'A' or bed_restriction == patient_gender:
            score += 3
        else:
            score -= 5

        return score

    def generate_reason(
        self,
        patient_id: str,
        allocation: Dict
    ) -> str:
        """
        生成推荐理由

        Args:
            patient_id: 患者ID
            allocation: 分配方案

        Returns:
            str: 推荐理由文本
        """
        patient = allocation.get('patient_info', {})
        bed = allocation.get('bed_info', {})
        dept_name = allocation.get('dept_name', '未知科室')

        if not patient:
            return "无法生成推荐理由：患者信息缺失"

        reasons = []

        # 1. 优先级说明
        priority = patient.get('priority', 5)
        priority_desc = {
            1: "紧急",
            2: "高",
            3: "中",
            4: "较低",
            5: "普通"
        }
        reasons.append(f"病情优先级 {priority_desc.get(priority, '普通')}（第{priority}级）")

        # 2. 护理级别说明
        nursing_level = patient.get('nursing_level', 1)
        level_desc = {
            1: "一级护理",
            2: "二级护理",
            3: "三级护理"
        }
        reasons.append(f"需要 {level_desc.get(nursing_level, '护理')}")

        # 3. 会诊需求说明
        consult_depts = patient.get('consult_depts', [])
        if consult_depts:
            bed_dept_id = bed.get('dept_id', '')
            if bed_dept_id in consult_depts:
                reasons.append(f"可直接在会诊科室 {dept_name} 完成多科会诊")
            else:
                reasons.append(f"需跨科会诊（会诊科室：{', '.join(consult_depts)}）")

        # 4. 床位情况说明
        bed_limit = bed.get('nursing_level_limit', 3)
        if nursing_level <= bed_limit:
            reasons.append(f"床位护理级别匹配（上限{bed_limit}级）")
        else:
            reasons.append(f"注意：床位护理级别（{bed_limit}）低于需求（{nursing_level}）")

        # 5. 推荐结论
        if consult_depts and bed.get('dept_id') in consult_depts:
            conclusion = f"推荐入住 {dept_name}：满足会诊需求，护理级别匹配"
        elif nursing_level <= bed_limit:
            conclusion = f"推荐入住 {dept_name}：护理级别匹配，空床可用"
        else:
            conclusion = f"建议入住 {dept_name}：有空床位"

        reasons.append(conclusion)

        return "；".join(reasons)

    def constraint_satisfaction_report(
        self,
        allocation: Dict
    ) -> Dict[str, any]:
        """
        生成约束满足情况报告

        Args:
            allocation: 分配方案

        Returns:
            Dict: 约束满足情况
        """
        patient = allocation.get('patient_info', {})
        bed = allocation.get('bed_info', {})

        report = {
            'patient_id': patient.get('patient_id', 'unknown'),
            'bed_id': bed.get('bed_id', 'unknown'),
            'constraints': []
        }

        hard_constraints = self.constraints.get('hard_constraints', {})

        # 检查性别约束
        if hard_constraints.get('gender_match', True):
            patient_gender = patient.get('gender', 'M')
            bed_restriction = bed.get('gender_restriction', 'A')
            if bed_restriction == 'A' or bed_restriction == patient_gender:
                report['constraints'].append({
                    'type': 'gender_match',
                    'satisfied': True,
                    'detail': f'性别匹配（患者{patient_gender}，床位允许{bed_restriction}）'
                })
            else:
                report['constraints'].append({
                    'type': 'gender_match',
                    'satisfied': False,
                    'detail': f'性别不匹配（患者{patient_gender}，床位仅允许{bed_restriction}）'
                })

        # 检查护理级别约束
        if hard_constraints.get('nursing_level_limit', True):
            patient_level = patient.get('nursing_level', 1)
            bed_limit = bed.get('nursing_level_limit', 3)
            if patient_level <= bed_limit:
                report['constraints'].append({
                    'type': 'nursing_level',
                    'satisfied': True,
                    'detail': f'护理级别满足（需求{patient_level}，上限{bed_limit}）'
                })
            else:
                report['constraints'].append({
                    'type': 'nursing_level',
                    'satisfied': False,
                    'detail': f'护理级别不足（需求{patient_level}，上限{bed_limit}）'
                })

        # 检查会诊互斥约束
        consult_exclusions = hard_constraints.get('consult_dept_exclusions', {})
        patient_consult_depts = patient.get('consult_depts', [])
        bed_dept_id = bed.get('dept_id', '')

        if patient_consult_depts and consult_exclusions:
            conflict_depts = []
            for consult_dept in patient_consult_depts:
                if bed_dept_id in consult_exclusions.get(consult_dept, []):
                    conflict_depts.append(consult_dept)

            if conflict_depts:
                report['constraints'].append({
                    'type': 'consult_exclusion',
                    'satisfied': False,
                    'detail': f'会诊互斥冲突：{bed_dept_id} 与 {", ".join(conflict_depts)} 互斥'
                })
            else:
                report['constraints'].append({
                    'type': 'consult_exclusion',
                    'satisfied': True,
                    'detail': '无会诊互斥冲突'
                })
        else:
            report['constraints'].append({
                'type': 'consult_exclusion',
                'satisfied': True,
                'detail': '无会诊需求或无互斥规则'
            })

        # 计算总体满足率
        total = len(report['constraints'])
        satisfied = sum(1 for c in report['constraints'] if c['satisfied'])
        report['satisfaction_rate'] = satisfied / total if total > 0 else 1.0

        return report

    def generate_allocation_report(
        self,
        solution: Dict
    ) -> List[Dict]:
        """
        为所有分配方案生成详细报告

        Args:
            solution: 求解器返回的 solution

        Returns:
            List[Dict]: 每位患者的分配报告
        """
        reports = []

        for allocation in solution.get('allocations', []):
            patient_id = allocation.get('patient_id', 'unknown')

            report = {
                'patient_id': patient_id,
                'patient_info': allocation.get('patient_info', {}),
                'allocation': allocation,
                'score': self.calculate_score(patient_id, allocation.get('bed_id', ''), allocation),
                'reason': self.generate_reason(patient_id, allocation),
                'constraint_report': self.constraint_satisfaction_report(allocation)
            }

            reports.append(report)

        # 按评分排序
        reports.sort(key=lambda x: x['score'], reverse=True)

        return reports


def format_colorful_report(
    reports: List[Dict],
    show_constraints: bool = True
) -> str:
    """
    格式化彩色报告（用于 CLI 输出）

    Args:
        reports: 分配报告列表
        show_constraints: 是否显示约束满足情况

    Returns:
        str: 格式化的报告文本
    """
    lines = []

    # 模拟 ANSI 颜色（实际使用时用 Rich 或 Chalk）
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    RESET = '\033[0m'

    lines.append(f"\n{BOLD}{'=' * 70}{RESET}")
    lines.append(f"{BOLD}床位分配推荐报告{RESET}")
    lines.append(f"{'=' * 70}{RESET}")

    for i, report in enumerate(reports, 1):
        patient = report['patient_info']
        alloc = report['allocation']
        dept_name = alloc.get('dept_name', '未知')

        lines.append(f"\n{BLUE}【患者 {i}】{RESET} {patient.get('patient_id', 'N/A')}")

        # 基本信息
        lines.append(f"  性别: {patient.get('gender', 'N/A')} | "
                     f"年龄: {patient.get('age', 'N/A')} | "
                     f"优先级: {patient.get('priority', 'N/A')}")

        # 诊断和护理级别
        lines.append(f"  诊断: {patient.get('diagnosis', 'N/A')}")
        lines.append(f"  护理级别: {patient.get('nursing_level', 'N/A')}级")

        # 会诊需求
        consult_depts = patient.get('consult_depts', [])
        if consult_depts:
            lines.append(f"  会诊科室: {', '.join(consult_depts)}")

        # 分配结果
        score_color = GREEN if report['score'] >= 20 else YELLOW if report['score'] >= 10 else RED
        lines.append(f"\n  {GREEN}→ 推荐科室: {dept_name}{RESET}")
        lines.append(f"  {GREEN}→ 床位: {alloc.get('bed_id', 'N/A')}{RESET}")
        lines.append(f"  {score_color}→ 评分: {report['score']:.1f}{RESET}")

        # 推荐理由
        lines.append(f"\n  {BLUE}推荐理由:{RESET}")
        lines.append(f"  {report['reason']}")

        # 约束满足情况
        if show_constraints:
            constraint_report = report.get('constraint_report', {})
            constraints = constraint_report.get('constraints', [])
            satisfaction_rate = constraint_report.get('satisfaction_rate', 1.0)

            sat_color = GREEN if satisfaction_rate >= 1.0 else YELLOW if satisfaction_rate >= 0.5 else RED
            lines.append(f"\n  {BLUE}约束满足率: {sat_color}{satisfaction_rate * 100:.0f}%{RESET}")

            for c in constraints:
                c_color = GREEN if c['satisfied'] else RED
                icon = '✓' if c['satisfied'] else '✗'
                lines.append(f"    {c_color}{icon}{RESET} {c['type']}: {c['detail']}")

        lines.append(f"\n{BOLD}{'-' * 70}{RESET}")

    # 统计摘要
    if reports:
        total_score = sum(r['score'] for r in reports)
        avg_score = total_score / len(reports)

        lines.append(f"\n{BOLD}统计摘要{RESET}")
        lines.append(f"  总患者数: {len(reports)}")
        lines.append(f"  平均评分: {avg_score:.1f}")
        lines.append(f"  最高评分: {max(r['score'] for r in reports):.1f}")
        lines.append(f"  最低评分: {min(r['score'] for r in reports):.1f}")

    lines.append(f"\n{BOLD}{'=' * 70}{RESET}")

    return "\n".join(lines)


if __name__ == '__main__':
    # 简单测试
    patients = [
        {'patient_id': 'P1', 'gender': 'M', 'age': 50, 'diagnosis': '心脏病', 'priority': 1, 'nursing_level': 2, 'consult_depts': ['D1']},
        {'patient_id': 'P2', 'gender': 'F', 'age': 45, 'diagnosis': '糖尿病', 'priority': 2, 'nursing_level': 1, 'consult_depts': []},
    ]

    beds = [
        {'bed_id': 'B1', 'dept_id': 'D1', 'dept_name': '心内科', 'gender_restriction': 'A', 'nursing_level_limit': 3},
        {'bed_id': 'B2', 'dept_id': 'D2', 'dept_name': '内分泌科', 'gender_restriction': 'A', 'nursing_level_limit': 2},
    ]

    constraints = {
        'hard_constraints': {'gender_match': True, 'nursing_level_limit': True},
        'soft_constraints': {'priority_weight': 10, 'proximity_weight': 5}
    }

    # 测试分配方案
    solution = {
        'allocations': [
            {'patient_id': 'P1', 'patient_info': patients[0], 'bed_id': 'B1', 'bed_info': beds[0], 'dept_id': 'D1', 'dept_name': '心内科'},
            {'patient_id': 'P2', 'patient_info': patients[1], 'bed_id': 'B2', 'bed_info': beds[1], 'dept_id': 'D2', 'dept_name': '内分泌科'},
        ],
        'summary': {'total_patients': 2, 'assigned': 2, 'unassigned': 0}
    }

    gen = RecommendationGenerator(patients, beds, constraints)
    reports = gen.generate_allocation_report(solution)

    print(format_colorful_report(reports))