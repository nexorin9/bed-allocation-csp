"""
测试推荐理由生成器
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from recommendation_generator import (
    RecommendationGenerator,
    format_colorful_report
)


class TestCalculateScore:
    """测试评分函数"""

    def setup_method(self):
        """设置测试数据"""
        self.patients = [
            {'patient_id': 'P1', 'gender': 'M', 'age': 50, 'diagnosis': '心脏病', 'priority': 1, 'nursing_level': 2, 'consult_depts': ['D1']},
            {'patient_id': 'P2', 'gender': 'F', 'age': 45, 'diagnosis': '糖尿病', 'priority': 2, 'nursing_level': 1, 'consult_depts': []},
            {'patient_id': 'P3', 'gender': 'M', 'age': 65, 'diagnosis': '肺炎', 'priority': 3, 'nursing_level': 3, 'consult_depts': ['D2']},
            {'patient_id': 'P4', 'gender': 'F', 'age': 30, 'diagnosis': '阑尾炎', 'priority': 4, 'nursing_level': 2, 'consult_depts': []},
            {'patient_id': 'P5', 'gender': 'M', 'age': 25, 'diagnosis': '体检', 'priority': 5, 'nursing_level': 1, 'consult_depts': []},
        ]

        self.beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'dept_name': '心内科', 'gender_restriction': 'A', 'nursing_level_limit': 3},
            {'bed_id': 'B2', 'dept_id': 'D2', 'dept_name': '内分泌科', 'gender_restriction': 'A', 'nursing_level_limit': 2},
            {'bed_id': 'B3', 'dept_id': 'D3', 'dept_name': '呼吸科', 'gender_restriction': 'A', 'nursing_level_limit': 3},
            {'bed_id': 'B4', 'dept_id': 'D1', 'dept_name': '心内科', 'gender_restriction': 'M', 'nursing_level_limit': 2},
        ]

        self.constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            },
            'soft_constraints': {
                'priority_weight': 10,
                'proximity_weight': 5
            }
        }

        self.generator = RecommendationGenerator(
            self.patients,
            self.beds,
            self.constraints
        )

    def test_priority_weight_higher_priority_patients_get_higher_scores(self):
        """验证评分函数：优先级高的患者（priority=1）评分高于优先级低的患者（priority=5）"""
        # 优先级1的患者
        allocation_p1 = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0]
        }
        score_p1 = self.generator.calculate_score('P1', 'B1', allocation_p1)

        # 优先级5的患者
        allocation_p5 = {
            'patient_info': self.patients[4],
            'bed_info': self.beds[1]
        }
        score_p5 = self.generator.calculate_score('P5', 'B2', allocation_p5)

        # 优先级1的患者评分应该高于优先级5的患者
        assert score_p1 > score_p5, \
            f"优先级1的患者评分({score_p1})应该高于优先级5的患者({score_p5})"

    def test_priority_weight_middle_priorities_get_middle_scores(self):
        """验证评分函数：中间优先级的患者获得中间分数"""
        allocation_p2 = {
            'patient_info': self.patients[1],
            'bed_info': self.beds[1]
        }
        score_p2 = self.generator.calculate_score('P2', 'B2', allocation_p2)

        allocation_p3 = {
            'patient_info': self.patients[2],
            'bed_info': self.beds[2]
        }
        score_p3 = self.generator.calculate_score('P3', 'B3', allocation_p3)

        # P1 > P2 > P3 > P4 > P5
        allocation_p1 = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0]
        }
        score_p1 = self.generator.calculate_score('P1', 'B1', allocation_p1)

        assert score_p1 > score_p2 > score_p3, \
            f"优先级1({score_p1}) > 优先级2({score_p2}) > 优先级3({score_p3})"

    def test_nursing_level_match_bonus(self):
        """验证评分函数：护理级别完全匹配时得高分"""
        # 护理级别1的患者分配到上限为1的床位
        allocation_level1_to_limit1 = {
            'patient_info': self.patients[1],  # nursing_level=1
            'bed_info': {'dept_id': 'D2', 'nursing_level_limit': 1}
        }
        score_exact = self.generator.calculate_score('P2', 'BX', allocation_level1_to_limit1)

        # 护理级别1的患者分配到上限为3的床位
        allocation_level1_to_limit3 = {
            'patient_info': self.patients[1],
            'bed_info': {'dept_id': 'D2', 'nursing_level_limit': 3}
        }
        score_loose = self.generator.calculate_score('P2', 'BX', allocation_level1_to_limit3)

        # 精确匹配应该比宽松匹配分数更高（bed_limit - patient_level + 1 越小分数越高）
        assert score_exact > score_loose, \
            f"精确匹配({score_exact})应该比宽松匹配({score_loose})分数更高"

    def test_consult_dept_bonus(self):
        """验证评分函数：有会诊需求的患者分配到会诊科室得高分"""
        # 有会诊需求，分配到会诊科室
        allocation_consult_match = {
            'patient_info': self.patients[0],  # consult_depts=['D1']
            'bed_info': {'dept_id': 'D1', 'nursing_level_limit': 3}
        }
        score_consult_match = self.generator.calculate_score('P1', 'B1', allocation_consult_match)

        # 有会诊需求，分配到非会诊科室
        allocation_consult_miss = {
            'patient_info': self.patients[0],
            'bed_info': {'dept_id': 'D2', 'nursing_level_limit': 3}
        }
        score_consult_miss = self.generator.calculate_score('P1', 'B1', allocation_consult_miss)

        # 分配到会诊科室应该分数更高
        assert score_consult_match > score_consult_miss, \
            f"分配到会诊科室({score_consult_match})应该比非会诊科室({score_consult_miss})分数更高"

    def test_gender_match_bonus(self):
        """验证评分函数：性别匹配得正分，性别不匹配得负分"""
        # 男性患者分配到无限制床位
        allocation_male_unrestricted = {
            'patient_info': {'gender': 'M'},
            'bed_info': {'gender_restriction': 'A'}
        }
        score_unrestricted = self.generator.calculate_score('PX', 'BX', allocation_male_unrestricted)

        # 男性患者分配到仅限女性的床位
        allocation_male_female_bed = {
            'patient_info': {'gender': 'M'},
            'bed_info': {'gender_restriction': 'F'}
        }
        score_gender_mismatch = self.generator.calculate_score('PX', 'BX', allocation_male_female_bed)

        # 性别匹配应该分数更高
        assert score_unrestricted > score_gender_mismatch, \
            f"性别匹配({score_unrestricted})应该比性别不匹配({score_gender_mismatch})分数更高"

    def test_empty_patient_info_returns_zero(self):
        """验证评分函数：患者信息为空时返回0"""
        allocation_empty = {
            'patient_info': {},
            'bed_info': self.beds[0]
        }
        score = self.generator.calculate_score('PX', 'B1', allocation_empty)
        assert score == 0.0

    def test_empty_bed_info_returns_zero(self):
        """验证评分函数：床位信息为空时返回0"""
        allocation_empty = {
            'patient_info': self.patients[0],
            'bed_info': {}
        }
        score = self.generator.calculate_score('P1', 'BX', allocation_empty)
        assert score == 0.0


class TestGenerateReason:
    """测试推荐理由生成"""

    def setup_method(self):
        """设置测试数据"""
        self.patients = [
            {'patient_id': 'P1', 'gender': 'M', 'age': 50, 'diagnosis': '心脏病', 'priority': 1, 'nursing_level': 2, 'consult_depts': ['D1']},
            {'patient_id': 'P2', 'gender': 'F', 'age': 45, 'diagnosis': '糖尿病', 'priority': 2, 'nursing_level': 1, 'consult_depts': []},
        ]

        self.beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'dept_name': '心内科', 'gender_restriction': 'A', 'nursing_level_limit': 3},
            {'bed_id': 'B2', 'dept_id': 'D2', 'dept_name': '内分泌科', 'gender_restriction': 'A', 'nursing_level_limit': 2},
        ]

        self.constraints = {
            'hard_constraints': {'gender_match': True, 'nursing_level_limit': True},
            'soft_constraints': {'priority_weight': 10, 'proximity_weight': 5}
        }

        self.generator = RecommendationGenerator(
            self.patients,
            self.beds,
            self.constraints
        )

    def test_generate_reason_returns_non_empty_string(self):
        """验证推荐理由生成：返回非空字符串"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0],
            'dept_name': '心内科'
        }
        reason = self.generator.generate_reason('P1', allocation)

        assert reason is not None
        assert isinstance(reason, str)
        assert len(reason) > 0, "推荐理由不应为空"

    def test_generate_reason_contains_priority_info(self):
        """验证推荐理由生成：包含优先级信息"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0],
            'dept_name': '心内科'
        }
        reason = self.generator.generate_reason('P1', allocation)

        assert '优先级' in reason, "推荐理由应包含优先级信息"

    def test_generate_reason_contains_nursing_level_info(self):
        """验证推荐理由生成：包含护理级别信息"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0],
            'dept_name': '心内科'
        }
        reason = self.generator.generate_reason('P1', allocation)

        assert '护理' in reason, "推荐理由应包含护理级别信息"

    def test_generate_reason_contains_department_name(self):
        """验证推荐理由生成：包含科室名称"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0],
            'dept_name': '心内科'
        }
        reason = self.generator.generate_reason('P1', allocation)

        assert '心内科' in reason, "推荐理由应包含科室名称"

    def test_generate_reason_for_missing_patient_info(self):
        """验证推荐理由生成：患者信息缺失时返回错误提示"""
        allocation = {
            'patient_info': {},
            'bed_info': self.beds[0],
            'dept_name': '心内科'
        }
        reason = self.generator.generate_reason('PX', allocation)

        assert '无法生成' in reason or '缺失' in reason.lower(), \
            "患者信息缺失时应返回错误提示"

    def test_generate_reason_consult_dept_info(self):
        """验证推荐理由生成：包含会诊科室信息"""
        allocation = {
            'patient_info': self.patients[0],  # 有会诊需求
            'bed_info': self.beds[0],  # 分配到会诊科室D1
            'dept_name': '心内科'
        }
        reason = self.generator.generate_reason('P1', allocation)

        assert '会诊' in reason, "推荐理由应包含会诊信息"


class TestConstraintSatisfactionReport:
    """测试约束满足情况报告"""

    def setup_method(self):
        """设置测试数据"""
        self.patients = [
            {'patient_id': 'P1', 'gender': 'M', 'priority': 1, 'nursing_level': 2, 'consult_depts': ['D1']},
            {'patient_id': 'P2', 'gender': 'F', 'priority': 2, 'nursing_level': 1, 'consult_depts': []},
        ]

        self.beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'gender_restriction': 'A', 'nursing_level_limit': 3},
            {'bed_id': 'B2', 'dept_id': 'D2', 'gender_restriction': 'A', 'nursing_level_limit': 2},
        ]

        self.constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True,
                'consult_dept_exclusions': {}
            },
            'soft_constraints': {'priority_weight': 10, 'proximity_weight': 5}
        }

        self.generator = RecommendationGenerator(
            self.patients,
            self.beds,
            self.constraints
        )

    def test_constraint_satisfaction_report_returns_dict(self):
        """验证约束满足情况报告：返回字典类型"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0]
        }
        report = self.generator.constraint_satisfaction_report(allocation)

        assert isinstance(report, dict), "约束满足情况报告应为字典类型"

    def test_constraint_satisfaction_report_has_required_keys(self):
        """验证约束满足情况报告：包含必需字段"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0]
        }
        report = self.generator.constraint_satisfaction_report(allocation)

        assert 'patient_id' in report, "报告应包含patient_id"
        assert 'bed_id' in report, "报告应包含bed_id"
        assert 'constraints' in report, "报告应包含constraints"
        assert 'satisfaction_rate' in report, "报告应包含satisfaction_rate"

    def test_constraint_satisfaction_report_constraints_is_list(self):
        """验证约束满足情况报告：constraints字段是列表"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0]
        }
        report = self.generator.constraint_satisfaction_report(allocation)

        assert isinstance(report['constraints'], list), "constraints应为列表"

    def test_constraint_satisfaction_report_satisfaction_rate_is_float(self):
        """验证约束满足情况报告：satisfaction_rate是浮点数"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0]
        }
        report = self.generator.constraint_satisfaction_report(allocation)

        assert isinstance(report['satisfaction_rate'], float), "satisfaction_rate应为浮点数"
        assert 0.0 <= report['satisfaction_rate'] <= 1.0, "satisfaction_rate应在0-1之间"

    def test_constraint_satisfaction_report_gender_constraint_format(self):
        """验证约束满足情况报告：性别约束格式正确"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0]
        }
        report = self.generator.constraint_satisfaction_report(allocation)

        # 检查性别约束
        gender_constraint = None
        for c in report['constraints']:
            if c['type'] == 'gender_match':
                gender_constraint = c
                break

        assert gender_constraint is not None, "应有gender_match约束"
        assert 'satisfied' in gender_constraint, "约束应有satisfied字段"
        assert 'detail' in gender_constraint, "约束应有detail字段"
        assert isinstance(gender_constraint['satisfied'], bool), "satisfied应为布尔值"

    def test_constraint_satisfaction_report_nursing_level_constraint_format(self):
        """验证约束满足情况报告：护理级别约束格式正确"""
        allocation = {
            'patient_info': self.patients[0],
            'bed_info': self.beds[0]
        }
        report = self.generator.constraint_satisfaction_report(allocation)

        # 检查护理级别约束
        nursing_constraint = None
        for c in report['constraints']:
            if c['type'] == 'nursing_level':
                nursing_constraint = c
                break

        assert nursing_constraint is not None, "应有nursing_level约束"


class TestGenerateAllocationReport:
    """测试完整分配报告生成"""

    def setup_method(self):
        """设置测试数据"""
        self.patients = [
            {'patient_id': 'P1', 'gender': 'M', 'age': 50, 'diagnosis': '心脏病', 'priority': 1, 'nursing_level': 2, 'consult_depts': ['D1']},
            {'patient_id': 'P2', 'gender': 'F', 'age': 45, 'diagnosis': '糖尿病', 'priority': 2, 'nursing_level': 1, 'consult_depts': []},
        ]

        self.beds = [
            {'bed_id': 'B1', 'dept_id': 'D1', 'dept_name': '心内科', 'gender_restriction': 'A', 'nursing_level_limit': 3},
            {'bed_id': 'B2', 'dept_id': 'D2', 'dept_name': '内分泌科', 'gender_restriction': 'A', 'nursing_level_limit': 2},
        ]

        self.constraints = {
            'hard_constraints': {'gender_match': True, 'nursing_level_limit': True},
            'soft_constraints': {'priority_weight': 10, 'proximity_weight': 5}
        }

        self.generator = RecommendationGenerator(
            self.patients,
            self.beds,
            self.constraints
        )

    def test_generate_allocation_report_returns_list(self):
        """验证分配报告生成：返回列表"""
        solution = {
            'allocations': [
                {'patient_id': 'P1', 'patient_info': self.patients[0], 'bed_id': 'B1', 'bed_info': self.beds[0], 'dept_id': 'D1', 'dept_name': '心内科'},
                {'patient_id': 'P2', 'patient_info': self.patients[1], 'bed_id': 'B2', 'bed_info': self.beds[1], 'dept_id': 'D2', 'dept_name': '内分泌科'},
            ],
            'summary': {'total_patients': 2, 'assigned': 2, 'unassigned': 0}
        }

        reports = self.generator.generate_allocation_report(solution)

        assert isinstance(reports, list), "分配报告应为列表"

    def test_generate_allocation_report_returns_correct_count(self):
        """验证分配报告生成：返回正确数量的报告"""
        solution = {
            'allocations': [
                {'patient_id': 'P1', 'patient_info': self.patients[0], 'bed_id': 'B1', 'bed_info': self.beds[0], 'dept_id': 'D1', 'dept_name': '心内科'},
                {'patient_id': 'P2', 'patient_info': self.patients[1], 'bed_id': 'B2', 'bed_info': self.beds[1], 'dept_id': 'D2', 'dept_name': '内分泌科'},
            ],
            'summary': {'total_patients': 2, 'assigned': 2, 'unassigned': 0}
        }

        reports = self.generator.generate_allocation_report(solution)

        assert len(reports) == 2, "应为每位患者生成一份报告"

    def test_generate_allocation_report_sorted_by_score(self):
        """验证分配报告生成：报告按评分降序排列"""
        solution = {
            'allocations': [
                {'patient_id': 'P1', 'patient_info': self.patients[0], 'bed_id': 'B1', 'bed_info': self.beds[0], 'dept_id': 'D1', 'dept_name': '心内科'},
                {'patient_id': 'P2', 'patient_info': self.patients[1], 'bed_id': 'B2', 'bed_info': self.beds[1], 'dept_id': 'D2', 'dept_name': '内分泌科'},
            ],
            'summary': {'total_patients': 2, 'assigned': 2, 'unassigned': 0}
        }

        reports = self.generator.generate_allocation_report(solution)

        # 验证按评分降序排列
        scores = [r['score'] for r in reports]
        assert scores == sorted(scores, reverse=True), "报告应按评分降序排列"


class TestFormatColorfulReport:
    """测试彩色报告格式化"""

    def test_format_colorful_report_returns_string(self):
        """验证彩色报告格式化：返回字符串"""
        reports = [
            {
                'patient_info': {'patient_id': 'P1', 'gender': 'M', 'age': 50, 'diagnosis': '心脏病', 'priority': 1, 'nursing_level': 2, 'consult_depts': ['D1']},
                'allocation': {'patient_id': 'P1', 'bed_id': 'B1', 'dept_name': '心内科', 'patient_info': {}, 'bed_info': {}},
                'score': 25.0,
                'reason': '推荐入住心内科',
                'constraint_report': {
                    'constraints': [],
                    'satisfaction_rate': 1.0
                }
            }
        ]

        output = format_colorful_report(reports)

        assert isinstance(output, str), "彩色报告应为字符串"
        assert len(output) > 0, "彩色报告不应为空"

    def test_format_colorful_report_contains_patient_id(self):
        """验证彩色报告格式化：包含患者ID"""
        reports = [
            {
                'patient_info': {'patient_id': 'P1', 'gender': 'M', 'age': 50, 'diagnosis': '心脏病', 'priority': 1, 'nursing_level': 2, 'consult_depts': []},
                'allocation': {'patient_id': 'P1', 'bed_id': 'B1', 'dept_name': '心内科', 'patient_info': {}, 'bed_info': {}},
                'score': 25.0,
                'reason': '推荐入住心内科',
                'constraint_report': {
                    'constraints': [],
                    'satisfaction_rate': 1.0
                }
            }
        ]

        output = format_colorful_report(reports)

        assert 'P1' in output, "报告应包含患者ID"

    def test_format_colorful_report_contains_score(self):
        """验证彩色报告格式化：包含评分"""
        reports = [
            {
                'patient_info': {'patient_id': 'P1', 'gender': 'M', 'age': 50, 'diagnosis': '心脏病', 'priority': 1, 'nursing_level': 2, 'consult_depts': []},
                'allocation': {'patient_id': 'P1', 'bed_id': 'B1', 'dept_name': '心内科', 'patient_info': {}, 'bed_info': {}},
                'score': 25.0,
                'reason': '推荐入住心内科',
                'constraint_report': {
                    'constraints': [],
                    'satisfaction_rate': 1.0
                }
            }
        ]

        output = format_colorful_report(reports)

        assert '25.0' in output or '25' in output, "报告应包含评分"

    def test_format_colorful_report_contains_statistics(self):
        """验证彩色报告格式化：包含统计信息"""
        reports = [
            {
                'patient_info': {'patient_id': 'P1', 'gender': 'M', 'age': 50, 'diagnosis': '心脏病', 'priority': 1, 'nursing_level': 2, 'consult_depts': []},
                'allocation': {'patient_id': 'P1', 'bed_id': 'B1', 'dept_name': '心内科', 'patient_info': {}, 'bed_info': {}},
                'score': 25.0,
                'reason': '推荐入住心内科',
                'constraint_report': {
                    'constraints': [],
                    'satisfaction_rate': 1.0
                }
            }
        ]

        output = format_colorful_report(reports)

        assert '统计' in output or '统计' in output or '总患者数' in output or 'patient' in output.lower(), \
            "报告应包含统计信息"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])