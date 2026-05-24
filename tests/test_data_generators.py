#!/usr/bin/env python3
"""
数据模拟层测试 - 测试患者生成器和床位状态生成器

测试内容：
- patient_generator: 字段完整性、优先级分布、护理级别关联
- bed_status_generator: 床位数、占用率、各级别可用数

使用 pytest。
"""

import os
import sys
import csv
import tempfile
import pytest

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from data.patient_generator import generate_patients, get_nursing_level, get_random_diagnosis
from data.bed_status_generator import generate_bed_status, distribute_beds


class TestPatientGenerator:
    """患者生成器测试"""

    def test_generate_patients_count(self):
        """测试生成指定数量患者"""
        patients = generate_patients(count=50, seed=42)
        assert len(patients) == 50

    def test_generate_patients_fields(self):
        """测试患者字段完整性"""
        patients = generate_patients(count=10, seed=42)
        required_fields = [
            "patient_id", "gender", "age", "dept", "diagnosis",
            "priority", "nursing_level", "consult_depts", "expected_date"
        ]

        for p in patients:
            for field in required_fields:
                assert field in p, f"缺少字段: {field}"
                # 基本非空检查（patient_id, gender, age 必须有值）
                if field in ["patient_id", "gender", "age", "diagnosis", "priority", "nursing_level", "expected_date"]:
                    assert p[field] is not None, f"字段 {field} 不能为空"
                    assert str(p[field]).strip() != "", f"字段 {field} 不能为空字符串"

    def test_patient_id_format(self):
        """测试患者ID格式（Pxxxx）"""
        patients = generate_patients(count=20, seed=42)
        for p in patients:
            pid = p["patient_id"]
            assert pid.startswith("P"), f"患者ID应以P开头: {pid}"
            # 验证是数字
            num_part = pid[1:]
            assert num_part.isdigit(), f"患者ID数字部分应为数字: {pid}"
            assert len(num_part) == 4, f"患者ID应为4位数字: {pid}"

    def test_gender_values(self):
        """测试性别字段值"""
        patients = generate_patients(count=50, seed=42)
        valid_genders = {"男", "女"}
        for p in patients:
            assert p["gender"] in valid_genders, f"性别值无效: {p['gender']}"

    def test_age_range(self):
        """测试年龄范围（1-95）"""
        patients = generate_patients(count=100, seed=42)
        for p in patients:
            assert 1 <= p["age"] <= 95, f"年龄超出范围: {p['age']}"

    def test_priority_range(self):
        """测试优先级范围（1-5）"""
        patients = generate_patients(count=100, seed=42)
        for p in patients:
            assert 1 <= p["priority"] <= 5, f"优先级超出范围: {p['priority']}"

    def test_nursing_level_range(self):
        """测试护理级别范围（1-3）"""
        patients = generate_patients(count=100, seed=42)
        for p in patients:
            assert 1 <= p["nursing_level"] <= 3, f"护理级别超出范围: {p['nursing_level']}"

    def test_nursing_level_relationship(self):
        """测试护理级别与病情关联（危重患者应为3级）"""
        # 测试危重诊断
        critical_diagnoses = [
            "多器官功能障碍", "脓毒症", "重度颅脑损伤", "急性呼吸窘迫综合征",
            "急性心肌梗死", "脑梗死", "脑出血", "癫痫持续状态", "急性肾损伤"
        ]

        for diag in critical_diagnoses:
            level = get_nursing_level(diag, age=50)
            assert level == 3, f"危重诊断 {diag} 应为3级护理，实际: {level}"

        # 测试普通诊断
        level = get_nursing_level("普通肺炎", age=30)
        assert level == 1, f"普通诊断应为1级护理，实际: {level}"

    def test_priority_distribution(self):
        """测试优先级分布（加权分布）"""
        patients = generate_patients(count=1000, seed=42)

        priority_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for p in patients:
            priority_counts[p["priority"]] += 1

        # 3级护理患者应该有更高优先级（1-2为主）
        level3_patients = [p for p in patients if p["nursing_level"] == 3]
        if level3_patients:
            high_priority = sum(1 for p in level3_patients if p["priority"] <= 2)
            assert high_priority > len(level3_patients) * 0.5, \
                f"3级护理患者应有>50%高优先级，实际: {high_priority}/{len(level3_patients)}"

    def test_consult_depts_format(self):
        """测试会诊科室格式（pipe分隔或空）"""
        patients = generate_patients(count=50, seed=42)
        for p in patients:
            consult = p.get("consult_depts", "")
            if consult:
                # 如果有会诊科室，应该是 pipe 分隔的科室名
                depts = consult.split("|")
                assert len(depts) <= 3, f"会诊科室不应超过3个: {consult}"
                for dept in depts:
                    assert dept.strip(), f"会诊科室不能为空: {consult}"

    def test_expected_date_format(self):
        """测试期望入住日期格式（YYYY-MM-DD）"""
        patients = generate_patients(count=20, seed=42)
        for p in patients:
            date_str = p["expected_date"]
            assert len(date_str) == 10, f"日期格式应为YYYY-MM-DD: {date_str}"
            assert date_str[4] == "-", f"日期格式应为YYYY-MM-DD: {date_str}"
            assert date_str[7] == "-", f"日期格式应为YYYY-MM-DD: {date_str}"

    def test_reproducibility(self):
        """测试随机种子可重现性"""
        patients1 = generate_patients(count=20, seed=12345)
        patients2 = generate_patients(count=20, seed=12345)

        assert len(patients1) == len(patients2)

        for p1, p2 in zip(patients1, patients2):
            assert p1["patient_id"] == p2["patient_id"]
            assert p1["gender"] == p2["gender"]
            assert p1["age"] == p2["age"]
            assert p1["priority"] == p2["priority"]
            assert p1["nursing_level"] == p2["nursing_level"]

    def test_csv_output(self):
        """测试CSV输出"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            temp_file = f.name

        try:
            patients = generate_patients(count=10, seed=42)

            # 写入CSV
            fieldnames = ["patient_id", "gender", "age", "dept", "diagnosis",
                         "priority", "nursing_level", "consult_depts", "expected_date"]

            with open(temp_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(patients)

            # 读取验证
            with open(temp_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)

            assert len(rows) == 10, f"CSV行数应为10，实际: {len(rows)}"

            # 验证字段
            for row in rows:
                for field in fieldnames:
                    assert field in row, f"CSV缺少字段: {field}"

        finally:
            os.unlink(temp_file)


class TestBedStatusGenerator:
    """床位状态生成器测试"""

    def test_generate_bed_status_count(self):
        """测试生成床位数量"""
        beds = generate_bed_status(seed=42, occupied_rate=0.75)
        # 20个科室，总床位数约 40+35+35+30+25+25+20+20+25+45+40+30+30+20+20+50+45+20+35+30 = 570
        assert len(beds) > 400, f"床位数应大于400，实际: {len(beds)}"

    def test_bed_fields(self):
        """测试床位字段完整性"""
        beds = generate_bed_status(seed=42, occupied_rate=0.75)
        required_fields = [
            "bed_id", "dept_id", "dept_name", "dept_type",
            "is_occupied", "gender_restriction", "nursing_level_limit"
        ]

        for b in beds:
            for field in required_fields:
                assert field in b, f"缺少字段: {field}"

    def test_bed_id_format(self):
        """测试床位ID格式（科室ID_Bxxxx）"""
        beds = generate_bed_status(seed=42, occupied_rate=0.75)
        for b in beds:
            bid = b["bed_id"]
            # 格式应为 Dxxx_Bxxxx
            assert "_B" in bid, f"床位ID格式应为 Dxxx_Bxxxx: {bid}"
            parts = bid.split("_B")
            assert len(parts) == 2, f"床位ID格式应为 Dxxx_Bxxxx: {bid}"
            assert parts[0].startswith("D"), f"科室ID应以D开头: {parts[0]}"
            assert parts[1].isdigit(), f"床位号应为数字: {parts[1]}"

    def test_dept_coverage(self):
        """测试科室覆盖（应该有20个不同科室）"""
        beds = generate_bed_status(seed=42, occupied_rate=0.75)
        dept_ids = set(b["dept_id"] for b in beds)
        assert len(dept_ids) == 20, f"应有20个科室，实际: {len(dept_ids)}"

    def test_gender_restriction_values(self):
        """测试性别限制值（A=通用，M=男，F=女）"""
        beds = generate_bed_status(seed=42, occupied_rate=0.75)
        valid_restrictions = {"A", "M", "F"}
        for b in beds:
            assert b["gender_restriction"] in valid_restrictions, \
                f"性别限制无效: {b['gender_restriction']}"

    def test_nursing_level_limit_range(self):
        """测试护理级别上限范围（1-3）"""
        beds = generate_bed_status(seed=42, occupied_rate=0.75)
        for b in beds:
            assert 1 <= b["nursing_level_limit"] <= 3, \
                f"护理级别上限超出范围: {b['nursing_level_limit']}"

    def test_occupied_rate(self):
        """测试床位占用率"""
        beds = generate_bed_status(seed=42, occupied_rate=0.75)
        total = len(beds)
        occupied = sum(1 for b in beds if b["is_occupied"])
        actual_rate = occupied / total

        # 允许一定误差（5%）
        assert 0.70 <= actual_rate <= 0.80, \
            f"占用率应在70-80%范围，实际: {actual_rate:.2%}"

    def test_distribute_beds_logic(self):
        """测试 distribute_beds 逻辑"""
        result = distribute_beds(total_beds=100, occupied_rate=0.75)

        assert "occupied" in result
        assert "level1_free" in result
        assert "level2_free" in result
        assert "level3_free" in result

        # occupied = 75
        assert result["occupied"] == 75

        # free = 25
        total_free = result["level1_free"] + result["level2_free"] + result["level3_free"]
        assert total_free == 25, f"空闲床位总和应为25，实际: {total_free}"

    def test_distribute_beds_zero_free(self):
        """测试无空闲床位情况"""
        result = distribute_beds(total_beds=100, occupied_rate=1.0)

        assert result["occupied"] == 100
        assert result["level1_free"] == 0
        assert result["level2_free"] == 0
        assert result["level3_free"] == 0

    def test_icu_nursing_level(self):
        """测试ICU科室护理级别（应为2-3级）"""
        beds = generate_bed_status(seed=42, occupied_rate=0.75)

        icu_beds = [b for b in beds if b["dept_type"] == "ICU"]
        assert len(icu_beds) > 0, "应有ICU床位"

        for b in icu_beds:
            assert b["nursing_level_limit"] >= 2, \
                f"ICU床位护理级别应>=2，实际: {b['nursing_level_limit']}"

    def test_reproducibility(self):
        """测试随机种子可重现性"""
        beds1 = generate_bed_status(seed=12345, occupied_rate=0.75)
        beds2 = generate_bed_status(seed=12345, occupied_rate=0.75)

        assert len(beds1) == len(beds2)

        for b1, b2 in zip(beds1, beds2):
            assert b1["bed_id"] == b2["bed_id"]
            assert b1["dept_id"] == b2["dept_id"]
            assert b1["is_occupied"] == b2["is_occupied"]
            assert b1["gender_restriction"] == b2["gender_restriction"]

    def test_csv_output(self):
        """测试CSV输出"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            temp_file = f.name

        try:
            beds = generate_bed_status(seed=42, occupied_rate=0.75)

            # 写入CSV
            fieldnames = ["bed_id", "dept_id", "dept_name", "dept_type",
                         "is_occupied", "gender_restriction", "nursing_level_limit"]

            with open(temp_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(beds)

            # 读取验证
            with open(temp_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)

            assert len(rows) == len(beds), f"CSV行数应为{len(beds)}，实际: {len(rows)}"

        finally:
            os.unlink(temp_file)


class TestConstraintConfigGenerator:
    """约束配置生成器测试"""

    def test_generate_constraint_config(self):
        """测试约束配置生成"""
        from data.constraint_config_generator import generate_constraint_config

        config = generate_constraint_config(seed=42)

        assert "hard_constraints" in config
        assert "soft_constraints" in config
        assert "meta" in config

    def test_hard_constraints_structure(self):
        """测试硬约束结构"""
        from data.constraint_config_generator import generate_constraint_config

        config = generate_constraint_config(seed=42)
        hard = config["hard_constraints"]

        # 必须包含的硬约束
        required_hard = [
            "must_assign_one_bed",
            "gender_matching",
            "nursing_level_limit",
            "consult_exclusion",
            "single_dept_per_patient"
        ]

        for constraint in required_hard:
            assert constraint in hard, f"缺少硬约束: {constraint}"
            # 硬约束应该为布尔值
            assert isinstance(hard[constraint], bool), f"硬约束 {constraint} 应为布尔值"

    def test_soft_constraints_structure(self):
        """测试软约束结构"""
        from data.constraint_config_generator import generate_constraint_config

        config = generate_constraint_config(seed=42)
        soft = config["soft_constraints"]

        # 必须包含的软约束
        required_soft = [
            "priority_weight",
            "proximity_weight",
            "preferred_dept_weight",
            "floor_penalty"
        ]

        for constraint in required_soft:
            assert constraint in soft, f"缺少软约束: {constraint}"
            # 软约束应该为数值
            assert isinstance(soft[constraint], (int, float)), \
                f"软约束 {constraint} 应为数值"

    def test_soft_constraint_weights_positive(self):
        """测试软约束权重为正"""
        from data.constraint_config_generator import generate_constraint_config

        config = generate_constraint_config(seed=42)
        soft = config["soft_constraints"]

        for key, value in soft.items():
            assert value > 0, f"软约束 {key} 权重应为正数，实际: {value}"

    def test_constraint_config_json(self):
        """测试约束配置JSON输出"""
        from data.constraint_config_generator import generate_constraint_config
        import json

        config = generate_constraint_config(seed=42)

        # 应该能序列化为JSON
        json_str = json.dumps(config, ensure_ascii=False, indent=2)
        assert len(json_str) > 0

        # 应该能反序列化
        parsed = json.loads(json_str)
        assert parsed == config


if __name__ == "__main__":
    pytest.main([__file__, "-v"])