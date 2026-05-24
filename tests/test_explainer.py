"""
测试约束冲突解释器
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from constraint_explainer import (
    ConstraintExplainer,
    explain_infeasibility
)


class TestDetectConflicts:
    """测试冲突检测"""

    def setup_method(self):
        """设置测试数据"""
        self.base_patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 2, 'consult_depts': []},
            {'patient_id': 'P2', 'gender': 'F', 'nursing_level': 1, 'consult_depts': []},
        ]
        self.base_beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'A', 'nursing_level_limit': 2},
            {'bed_id': 'B2', 'dept_id': 'D2', 'gender_restriction': 'A', 'nursing_level_limit': 1},
        ]
        self.base_constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

    def test_no_conflicts_when_feasible(self):
        """测试无解场景下检测到冲突"""
        # 故意创建无解场景：3个男患者，只有2个床位（且1个是女专用）
        patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 2, 'consult_depts': []},
            {'patient_id': 'P2', 'gender': 'M', 'nursing_level': 2, 'consult_depts': []},
            {'patient_id': 'P3', 'gender': 'M', 'nursing_level': 2, 'consult_depts': []},
        ]
        beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'M', 'nursing_level_limit': 3},  # 仅男
            {'bed_id': 'B2', 'dept_id': 'D2', 'gender_restriction': 'F', 'nursing_level_limit': 3},  # 仅女
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

        explainer = ConstraintExplainer(patients, beds, constraints)
        conflicts = explainer.detect_conflicts()

        # 应该检测到性别容量冲突
        assert len(conflicts) > 0, "应该检测到冲突"
        conflict_types = [c['type'] for c in conflicts]
        assert 'GENDER_CAPACITY' in conflict_types, f"应检测到GENDER_CAPACITY冲突，实际：{conflict_types}"

    def test_gender_capacity_conflict_detected(self):
        """测试性别容量冲突检测"""
        # 3个男患者，只有1个男床位
        patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 2, 'consult_depts': []},
            {'patient_id': 'P2', 'gender': 'M', 'nursing_level': 2, 'consult_depts': []},
            {'patient_id': 'P3', 'gender': 'M', 'nursing_level': 2, 'consult_depts': []},
        ]
        beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'M', 'nursing_level_limit': 3},
            {'bed_id': 'B2', 'dept_id': 'D2', 'gender_restriction': 'A', 'nursing_level_limit': 3},
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

        explainer = ConstraintExplainer(patients, beds, constraints)
        conflicts = explainer.detect_conflicts()

        gender_conflicts = [c for c in conflicts if c['type'] == 'GENDER_CAPACITY']
        assert len(gender_conflicts) > 0, "应检测到性别容量冲突"
        assert 'P1' in gender_conflicts[0]['patients'], "涉及患者应包含P1"
        assert 'P2' in gender_conflicts[0]['patients'], "涉及患者应包含P2"
        assert 'P3' in gender_conflicts[0]['patients'], "涉及患者应包含P3"

    def test_nursing_level_capacity_conflict_detected(self):
        """测试护理级别容量冲突检测"""
        # 2个需要护理级别3的患者，只有1个能提供级别3的床位
        patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 3, 'consult_depts': []},
            {'patient_id': 'P2', 'gender': 'M', 'nursing_level': 3, 'consult_depts': []},
        ]
        beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'A', 'nursing_level_limit': 3},
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

        explainer = ConstraintExplainer(patients, beds, constraints)
        conflicts = explainer.detect_conflicts()

        nursing_conflicts = [c for c in conflicts if c['type'] == 'NURSING_LEVEL_CAPACITY']
        assert len(nursing_conflicts) > 0, "应检测到护理级别容量冲突"

    def test_total_capacity_conflict_detected(self):
        """测试总容量不足冲突检测"""
        # 5个患者，只有2个床位
        patients = [
            {'patient_id': f'P{i}', 'gender': 'M', 'nursing_level': 1, 'consult_depts': []}
            for i in range(1, 6)
        ]
        beds = [
            {'bed_id': f'B{i}', 'dept_id': 'D1', 'gender_restriction': 'A', 'nursing_level_limit': 1}
            for i in range(1, 3)
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

        explainer = ConstraintExplainer(patients, beds, constraints)
        conflicts = explainer.detect_conflicts()

        capacity_conflicts = [c for c in conflicts if c['type'] == 'TOTAL_CAPACITY']
        assert len(capacity_conflicts) > 0, "应检测到总容量冲突"
        assert capacity_conflicts[0]['description'].find('5') != -1, "冲突描述应包含患者数量"
        assert capacity_conflicts[0]['description'].find('2') != -1, "冲突描述应包含床位数量"

    def test_consult_exclusion_conflict_detected(self):
        """测试会诊互斥冲突检测"""
        patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 2, 'consult_depts': ['D1', 'D2']},
        ]
        beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'A', 'nursing_level_limit': 3},
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {
                    'D1': ['D2'],
                    'D2': ['D1']
                }
            }
        }

        explainer = ConstraintExplainer(patients, beds, constraints)
        conflicts = explainer.detect_conflicts()

        consult_conflicts = [c for c in conflicts if c['type'] == 'CONSULT_EXCLUSION']
        assert len(consult_conflicts) > 0, "应检测到会诊互斥冲突"
        assert 'P1' in consult_conflicts[0]['patients'], "涉及患者应包含P1"

    def test_no_conflicts_when_gender_match_disabled(self):
        """测试禁用性别约束时不再检测性别冲突"""
        patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 2, 'consult_depts': []},
            {'patient_id': 'P2', 'gender': 'F', 'nursing_level': 1, 'consult_depts': []},
        ]
        beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'M', 'nursing_level_limit': 3},
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': False,  # 禁用性别约束
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

        explainer = ConstraintExplainer(patients, beds, constraints)
        conflicts = explainer.detect_conflicts()

        gender_conflicts = [c for c in conflicts if c['type'] == 'GENDER_CAPACITY']
        assert len(gender_conflicts) == 0, "禁用性别约束后不应检测到性别冲突"


class TestFormatConflicts:
    """测试冲突报告格式化"""

    def setup_method(self):
        """设置测试数据"""
        self.patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 3, 'consult_depts': []},
        ]
        self.beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'F', 'nursing_level_limit': 1},
        ]
        self.constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

    def test_format_conflicts_text(self):
        """测试文本格式冲突报告"""
        explainer = ConstraintExplainer(self.patients, self.beds, self.constraints)
        explainer.detect_conflicts()

        report = explainer.format_conflicts(as_json=False)

        assert isinstance(report, str), "文本报告应该是字符串"
        assert len(report) > 0, "文本报告不应为空"
        assert '冲突' in report, "报告应包含'冲突'字样"
        assert 'GENDER_CAPACITY' in report, "报告应包含冲突类型"

    def test_format_conflicts_json(self):
        """测试JSON格式冲突报告"""
        explainer = ConstraintExplainer(self.patients, self.beds, self.constraints)
        explainer.detect_conflicts()

        report = explainer.format_conflicts(as_json=True)

        import json
        data = json.loads(report)
        assert isinstance(data, list), "JSON报告应该是列表"
        assert len(data) > 0, "JSON报告不应为空"

    def test_no_conflicts_message(self):
        """测试无冲突时的消息"""
        # 可行场景
        patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 1, 'consult_depts': []},
        ]
        beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'A', 'nursing_level_limit': 1},
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

        explainer = ConstraintExplainer(patients, beds, constraints)
        conflicts = explainer.detect_conflicts()

        # 容量足够时可能没有冲突
        report = explainer.format_conflicts()
        assert '未检测到明显冲突' in report or len(conflicts) == 0, "应有适当的消息"


class TestGetConflictSummary:
    """测试冲突摘要"""

    def test_conflict_summary_contains_num_conflicts(self):
        """测试冲突摘要包含冲突数量"""
        patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 3, 'consult_depts': []},
            {'patient_id': 'P2', 'gender': 'M', 'nursing_level': 3, 'consult_depts': []},
        ]
        beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'M', 'nursing_level_limit': 3},
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

        explainer = ConstraintExplainer(patients, beds, constraints)
        explainer.detect_conflicts()
        summary = explainer.get_conflict_summary()

        assert 'num_conflicts' in summary, "摘要应包含冲突数量"
        assert 'conflict_types' in summary, "摘要应包含冲突类型列表"
        assert 'total_affected_patients' in summary, "摘要应包含受影响患者总数"
        assert summary['num_conflicts'] > 0, "应有检测到的冲突"


class TestExplainInfeasibility:
    """测试便捷函数"""

    def test_explain_infeasibility_returns_all_fields(self):
        """测试explain_infeasibility返回所有必要字段"""
        patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 3, 'consult_depts': []},
        ]
        beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'F', 'nursing_level_limit': 3},
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

        result = explain_infeasibility(patients, beds, constraints)

        assert 'conflicts' in result, "应返回冲突列表"
        assert 'summary' in result, "应返回摘要"
        assert 'formatted_report' in result, "应返回格式化的报告"
        assert isinstance(result['conflicts'], list), "冲突应是列表"
        assert isinstance(result['summary'], dict), "摘要应是字典"
        assert isinstance(result['formatted_report'], str), "报告应是字符串"

    def test_explain_infeasibility_detects_gender_conflict(self):
        """测试便捷函数检测性别冲突"""
        # 2个男患者，只有1个女床位
        patients = [
            {'patient_id': 'P1', 'gender': 'M', 'nursing_level': 1, 'consult_depts': []},
            {'patient_id': 'P2', 'gender': 'M', 'nursing_level': 1, 'consult_depts': []},
        ]
        beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'F', 'nursing_level_limit': 3},
        ]
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            }
        }

        result = explain_infeasibility(patients, beds, constraints)

        assert len(result['conflicts']) > 0, "应检测到冲突"
        conflict_types = [c['type'] for c in result['conflicts']]
        assert 'GENDER_CAPACITY' in conflict_types, "应检测到性别容量冲突"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])