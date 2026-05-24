"""
数据加载器测试
测试患者、床位和约束配置的数据加载
"""

import pytest
import csv
import json
import tempfile
import os
from pathlib import Path

from src.data_loader import (
    PatientLoader,
    BedLoader,
    ConstraintLoader,
    DataLoadError,
    load_patients,
    load_beds,
    load_constraints
)


class TestPatientLoader:
    """患者数据加载器测试"""

    def test_load_valid_patients(self):
        """测试加载有效患者数据"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'patient_id', 'gender', 'age', 'diagnosis', 'priority',
                'nursing_level', 'expected_date', 'consult_depts'
            ])
            writer.writeheader()
            writer.writerow({
                'patient_id': 'P001',
                'gender': 'M',
                'age': '45',
                'diagnosis': '肺炎',
                'priority': '2',
                'nursing_level': '2',
                'expected_date': '2026-05-26',
                'consult_depts': '心内科'
            })
            writer.writerow({
                'patient_id': 'P002',
                'gender': 'F',
                'age': '32',
                'diagnosis': '阑尾炎',
                'priority': '3',
                'nursing_level': '1',
                'expected_date': '2026-05-27',
                'consult_depts': ''
            })
            temp_path = f.name

        try:
            loader = PatientLoader()
            patients = loader.load(temp_path)

            assert len(patients) == 2
            assert patients[0]['patient_id'] == 'P001'
            assert patients[0]['gender'] == 'M'
            assert patients[0]['age'] == 45
            assert patients[0]['priority'] == 2
            assert patients[0]['nursing_level'] == 2
            assert patients[0]['consult_depts'] == ['心内科']

            assert patients[1]['patient_id'] == 'P002'
            assert patients[1]['gender'] == 'F'
        finally:
            os.unlink(temp_path)

    def test_load_patients_with_chinese_gender(self):
        """测试中文性别值"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'patient_id', 'gender', 'age', 'diagnosis', 'priority',
                'nursing_level', 'expected_date'
            ])
            writer.writeheader()
            writer.writerow({
                'patient_id': 'P001',
                'gender': '男',
                'age': '50',
                'diagnosis': '肺炎',
                'priority': '2',
                'nursing_level': '2',
                'expected_date': '2026-05-26'
            })
            temp_path = f.name

        try:
            loader = PatientLoader()
            patients = loader.load(temp_path)

            assert patients[0]['gender'] == 'M'
        finally:
            os.unlink(temp_path)

    def test_load_patients_with_consult_depts_separators(self):
        """测试会诊科室分隔符（逗号和竖线）"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'patient_id', 'gender', 'age', 'diagnosis', 'priority',
                'nursing_level', 'expected_date', 'consult_depts'
            ])
            writer.writeheader()
            writer.writerow({
                'patient_id': 'P001',
                'gender': 'M',
                'age': '50',
                'diagnosis': '肺炎',
                'priority': '2',
                'nursing_level': '2',
                'expected_date': '2026-05-26',
                'consult_depts': '心内科,呼吸科'
            })
            writer.writerow({
                'patient_id': 'P002',
                'gender': 'F',
                'age': '32',
                'diagnosis': '阑尾炎',
                'priority': '3',
                'nursing_level': '1',
                'expected_date': '2026-05-27',
                'consult_depts': '消化科|普外科'
            })
            temp_path = f.name

        try:
            loader = PatientLoader()
            patients = loader.load(temp_path)

            assert patients[0]['consult_depts'] == ['心内科', '呼吸科']
            assert patients[1]['consult_depts'] == ['消化科', '普外科']
        finally:
            os.unlink(temp_path)

    def test_load_patients_file_not_found(self):
        """测试文件不存在"""
        loader = PatientLoader()
        with pytest.raises(DataLoadError, match="患者数据文件不存在"):
            loader.load('/nonexistent/path/patients.csv')

    def test_load_patients_missing_required_field(self):
        """测试缺少必需字段"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'patient_id', 'gender', 'age', 'diagnosis', 'priority',
                'nursing_level', 'expected_date'
            ])
            writer.writeheader()
            writer.writerow({
                'patient_id': 'P001',
                'gender': 'M',
                'age': '45',
                'diagnosis': '肺炎',
                'priority': '2',
                'nursing_level': '2'
                # 缺少 expected_date
            })
            temp_path = f.name

        try:
            loader = PatientLoader()
            with pytest.raises(DataLoadError, match="缺少必需字段"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_patients_invalid_gender(self):
        """测试无效的性别值"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'patient_id', 'gender', 'age', 'diagnosis', 'priority',
                'nursing_level', 'expected_date'
            ])
            writer.writeheader()
            writer.writerow({
                'patient_id': 'P001',
                'gender': 'X',  # 无效
                'age': '45',
                'diagnosis': '肺炎',
                'priority': '2',
                'nursing_level': '2',
                'expected_date': '2026-05-26'
            })
            temp_path = f.name

        try:
            loader = PatientLoader()
            with pytest.raises(DataLoadError, match="无效的性别值"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_patients_invalid_priority(self):
        """测试无效的优先级"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'patient_id', 'gender', 'age', 'diagnosis', 'priority',
                'nursing_level', 'expected_date'
            ])
            writer.writeheader()
            writer.writerow({
                'patient_id': 'P001',
                'gender': 'M',
                'age': '45',
                'diagnosis': '肺炎',
                'priority': '6',  # 无效
                'nursing_level': '2',
                'expected_date': '2026-05-26'
            })
            temp_path = f.name

        try:
            loader = PatientLoader()
            with pytest.raises(DataLoadError, match="无效的优先级"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_patients_invalid_nursing_level(self):
        """测试无效的护理级别"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'patient_id', 'gender', 'age', 'diagnosis', 'priority',
                'nursing_level', 'expected_date'
            ])
            writer.writeheader()
            writer.writerow({
                'patient_id': 'P001',
                'gender': 'M',
                'age': '45',
                'diagnosis': '肺炎',
                'priority': '2',
                'nursing_level': '5',  # 无效
                'expected_date': '2026-05-26'
            })
            temp_path = f.name

        try:
            loader = PatientLoader()
            with pytest.raises(DataLoadError, match="无效的护理级别"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_validate_patients_no_errors(self):
        """测试患者数据验证 - 无错误"""
        patients = [
            {
                'patient_id': 'P001',
                'gender': 'M',
                'age': 45,
                'diagnosis': '肺炎',
                'priority': 2,
                'nursing_level': 2,
                'expected_date': '2026-05-26',
                'consult_depts': []
            },
            {
                'patient_id': 'P002',
                'gender': 'F',
                'age': 32,
                'diagnosis': '阑尾炎',
                'priority': 3,
                'nursing_level': 1,
                'expected_date': '2026-05-27',
                'consult_depts': []
            }
        ]

        loader = PatientLoader()
        errors = loader.validate(patients)
        assert len(errors) == 0

    def test_validate_patients_duplicate_id(self):
        """测试患者数据验证 - 重复ID"""
        patients = [
            {
                'patient_id': 'P001',
                'gender': 'M',
                'age': 45,
                'diagnosis': '肺炎',
                'priority': 2,
                'nursing_level': 2,
                'expected_date': '2026-05-26',
                'consult_depts': []
            },
            {
                'patient_id': 'P001',  # 重复
                'gender': 'F',
                'age': 32,
                'diagnosis': '阑尾炎',
                'priority': 3,
                'nursing_level': 1,
                'expected_date': '2026-05-27',
                'consult_depts': []
            }
        ]

        loader = PatientLoader()
        errors = loader.validate(patients)
        assert len(errors) == 2  # 两个 P001 都报告重复
        assert any('重复' in e for e in errors)


class TestBedLoader:
    """床位数据加载器测试"""

    def test_load_valid_beds(self):
        """测试加载有效床位数据"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'bed_id', 'dept_id', 'dept_name', 'gender_restriction', 'nursing_level_limit'
            ])
            writer.writeheader()
            writer.writerow({
                'bed_id': 'B001',
                'dept_id': 'D01',
                'dept_name': '心内科',
                'gender_restriction': 'M',
                'nursing_level_limit': '2'
            })
            writer.writerow({
                'bed_id': 'B002',
                'dept_id': 'D01',
                'dept_name': '心内科',
                'gender_restriction': 'A',
                'nursing_level_limit': '3'
            })
            temp_path = f.name

        try:
            loader = BedLoader()
            beds = loader.load(temp_path)

            assert len(beds) == 2
            assert beds[0]['bed_id'] == 'B001'
            assert beds[0]['gender_restriction'] == 'M'
            assert beds[0]['nursing_level_limit'] == 2

            assert beds[1]['bed_id'] == 'B002'
            assert beds[1]['gender_restriction'] == 'A'
        finally:
            os.unlink(temp_path)

    def test_load_beds_file_not_found(self):
        """测试文件不存在"""
        loader = BedLoader()
        with pytest.raises(DataLoadError, match="床位数据文件不存在"):
            loader.load('/nonexistent/path/beds.csv')

    def test_load_beds_missing_required_field(self):
        """测试缺少必需字段"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'bed_id', 'dept_id', 'dept_name', 'gender_restriction', 'nursing_level_limit'
            ])
            writer.writeheader()
            writer.writerow({
                'bed_id': 'B001',
                'dept_id': 'D01',
                'dept_name': '心内科',
                'gender_restriction': 'M'
                # 缺少 nursing_level_limit
            })
            temp_path = f.name

        try:
            loader = BedLoader()
            with pytest.raises(DataLoadError, match="缺少必需字段"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_beds_invalid_gender_restriction(self):
        """测试无效的性别限制"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'bed_id', 'dept_id', 'dept_name', 'gender_restriction', 'nursing_level_limit'
            ])
            writer.writeheader()
            writer.writerow({
                'bed_id': 'B001',
                'dept_id': 'D01',
                'dept_name': '心内科',
                'gender_restriction': 'X',  # 无效
                'nursing_level_limit': '2'
            })
            temp_path = f.name

        try:
            loader = BedLoader()
            with pytest.raises(DataLoadError, match="无效的性别限制"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_beds_invalid_nursing_level_limit(self):
        """测试无效的护理级别上限"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'bed_id', 'dept_id', 'dept_name', 'gender_restriction', 'nursing_level_limit'
            ])
            writer.writeheader()
            writer.writerow({
                'bed_id': 'B001',
                'dept_id': 'D01',
                'dept_name': '心内科',
                'gender_restriction': 'A',
                'nursing_level_limit': '5'  # 无效
            })
            temp_path = f.name

        try:
            loader = BedLoader()
            with pytest.raises(DataLoadError, match="无效的护理级别上限"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_validate_beds_no_errors(self):
        """测试床位数据验证 - 无错误"""
        beds = [
            {
                'bed_id': 'B001',
                'dept_id': 'D01',
                'dept_name': '心内科',
                'gender_restriction': 'M',
                'nursing_level_limit': 2
            },
            {
                'bed_id': 'B002',
                'dept_id': 'D01',
                'dept_name': '心内科',
                'gender_restriction': 'A',
                'nursing_level_limit': 3
            }
        ]

        loader = BedLoader()
        errors = loader.validate(beds)
        assert len(errors) == 0

    def test_validate_beds_duplicate_id(self):
        """测试床位数据验证 - 重复ID"""
        beds = [
            {
                'bed_id': 'B001',
                'dept_id': 'D01',
                'dept_name': '心内科',
                'gender_restriction': 'M',
                'nursing_level_limit': 2
            },
            {
                'bed_id': 'B001',  # 重复
                'dept_id': 'D02',
                'dept_name': '呼吸科',
                'gender_restriction': 'F',
                'nursing_level_limit': 2
            }
        ]

        loader = BedLoader()
        errors = loader.validate(beds)
        assert len(errors) == 2  # 两个 B001 都报告重复
        assert any('重复' in e for e in errors)


class TestConstraintLoader:
    """约束配置加载器测试"""

    def test_load_valid_constraints(self):
        """测试加载有效约束配置"""
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True
            },
            'soft_constraints': {
                'priority_weight': 10,
                'proximity_weight': 5
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(constraints, f)
            temp_path = f.name

        try:
            loader = ConstraintLoader()
            loaded = loader.load(temp_path)

            assert loaded['hard_constraints']['gender_match'] is True
            assert loaded['soft_constraints']['priority_weight'] == 10
        finally:
            os.unlink(temp_path)

    def test_load_constraints_file_not_found(self):
        """测试文件不存在"""
        loader = ConstraintLoader()
        with pytest.raises(DataLoadError, match="约束配置文件不存在"):
            loader.load('/nonexistent/path/constraints.json')

    def test_load_constraints_invalid_json(self):
        """测试无效JSON"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            f.write("invalid json {")
            temp_path = f.name

        try:
            loader = ConstraintLoader()
            with pytest.raises(DataLoadError, match="JSON 解析错误"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_constraints_missing_hard_constraints(self):
        """测试缺少硬约束"""
        constraints = {
            'soft_constraints': {
                'priority_weight': 10
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(constraints, f)
            temp_path = f.name

        try:
            loader = ConstraintLoader()
            with pytest.raises(DataLoadError, match="缺少 'hard_constraints'"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_constraints_missing_soft_constraints(self):
        """测试缺少软约束"""
        constraints = {
            'hard_constraints': {
                'gender_match': True
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(constraints, f)
            temp_path = f.name

        try:
            loader = ConstraintLoader()
            with pytest.raises(DataLoadError, match="缺少 'soft_constraints'"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_constraints_invalid_gender_match_type(self):
        """测试硬约束中无效的性别匹配类型"""
        constraints = {
            'hard_constraints': {
                'gender_match': 'yes',  # 应为布尔值
                'nursing_level_limit': True
            },
            'soft_constraints': {
                'priority_weight': 10
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(constraints, f)
            temp_path = f.name

        try:
            loader = ConstraintLoader()
            with pytest.raises(DataLoadError, match="应为布尔值"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_constraints_negative_priority_weight(self):
        """测试负数优先级权重"""
        constraints = {
            'hard_constraints': {
                'gender_match': True
            },
            'soft_constraints': {
                'priority_weight': -5,  # 不能为负
                'proximity_weight': 5
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(constraints, f)
            temp_path = f.name

        try:
            loader = ConstraintLoader()
            with pytest.raises(DataLoadError, match="不能为负数"):
                loader.load(temp_path)
        finally:
            os.unlink(temp_path)

    def test_validate_constraints_no_errors(self):
        """测试约束配置验证 - 无错误"""
        constraints = {
            'hard_constraints': {
                'gender_match': True,
                'nursing_level_limit': True
            },
            'soft_constraints': {
                'priority_weight': 10,
                'proximity_weight': 5
            }
        }

        loader = ConstraintLoader()
        errors = loader.validate(constraints)
        assert len(errors) == 0

    def test_validate_constraints_with_errors(self):
        """测试约束配置验证 - 有错误"""
        constraints = {
            'hard_constraints': {
                'gender_match': 'invalid'
            },
            'soft_constraints': {
                'priority_weight': -5
            }
        }

        loader = ConstraintLoader()
        errors = loader.validate(constraints)
        assert len(errors) > 0


class TestConvenienceFunctions:
    """便捷函数测试"""

    def test_load_patients_function(self):
        """测试便捷函数 load_patients"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'patient_id', 'gender', 'age', 'diagnosis', 'priority',
                'nursing_level', 'expected_date'
            ])
            writer.writeheader()
            writer.writerow({
                'patient_id': 'P001',
                'gender': 'M',
                'age': '45',
                'diagnosis': '肺炎',
                'priority': '2',
                'nursing_level': '2',
                'expected_date': '2026-05-26'
            })
            temp_path = f.name

        try:
            patients = load_patients(temp_path)
            assert len(patients) == 1
            assert patients[0]['patient_id'] == 'P001'
        finally:
            os.unlink(temp_path)

    def test_load_beds_function(self):
        """测试便捷函数 load_beds"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'bed_id', 'dept_id', 'dept_name', 'gender_restriction', 'nursing_level_limit'
            ])
            writer.writeheader()
            writer.writerow({
                'bed_id': 'B001',
                'dept_id': 'D01',
                'dept_name': '心内科',
                'gender_restriction': 'M',
                'nursing_level_limit': '2'
            })
            temp_path = f.name

        try:
            beds = load_beds(temp_path)
            assert len(beds) == 1
            assert beds[0]['bed_id'] == 'B001'
        finally:
            os.unlink(temp_path)

    def test_load_constraints_function(self):
        """测试便捷函数 load_constraints"""
        constraints = {
            'hard_constraints': {
                'gender_match': True
            },
            'soft_constraints': {
                'priority_weight': 10
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(constraints, f)
            temp_path = f.name

        try:
            loaded = load_constraints(temp_path)
            assert 'hard_constraints' in loaded
        finally:
            os.unlink(temp_path)