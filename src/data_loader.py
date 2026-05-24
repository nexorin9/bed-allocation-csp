"""
数据加载器
从 CSV/JSON 文件加载患者、床位和约束配置数据
"""

import csv
import json
from typing import List, Dict, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class DataLoadError(Exception):
    """数据加载错误"""
    pass


class PatientLoader:
    """患者数据加载器"""

    REQUIRED_FIELDS = ['patient_id', 'gender', 'age', 'diagnosis', 'priority', 'nursing_level', 'expected_date']
    OPTIONAL_FIELDS = ['consult_depts']

    def load(self, file_path: str) -> List[Dict]:
        """
        加载患者数据

        Args:
            file_path: CSV 文件路径

        Returns:
            List[Dict]: 患者列表

        Raises:
            DataLoadError: 文件不存在或数据格式错误
        """
        path = Path(file_path)

        if not path.exists():
            raise DataLoadError(f"患者数据文件不存在: {file_path}")

        patients = []

        try:
            with open(path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)

                for row in reader:
                    patient = self._parse_patient(row)
                    patients.append(patient)

        except csv.Error as e:
            raise DataLoadError(f"CSV 解析错误: {e}")

        logger.info(f"加载了 {len(patients)} 条患者记录")

        return patients

    def _parse_patient(self, row: Dict) -> Dict:
        """解析患者数据行"""
        # 检查必需字段
        for field in self.REQUIRED_FIELDS:
            if field not in row or not row[field]:
                raise DataLoadError(f"缺少必需字段: {field}")

        # 解析字段
        patient = {
            'patient_id': row['patient_id'].strip(),
            'gender': row['gender'].strip().upper(),
            'age': int(row['age']),
            'diagnosis': row['diagnosis'].strip(),
            'priority': int(row['priority']),
            'nursing_level': int(row['nursing_level']),
            'expected_date': row['expected_date'].strip(),
            'consult_depts': []
        }

        # 验证值域 - 支持中文"男/女"和英文"M/F"
        gender_map = {'男': 'M', '女': 'F', 'M': 'M', 'F': 'F'}
        if patient['gender'] in gender_map:
            patient['gender'] = gender_map[patient['gender']]
        elif patient['gender'] not in ['M', 'F']:
            raise DataLoadError(f"无效的性别值: {patient['gender']}，应为 M/F/男/女")

        if patient['priority'] < 1 or patient['priority'] > 5:
            raise DataLoadError(f"无效的优先级: {patient['priority']}，应为 1-5")

        if patient['nursing_level'] < 1 or patient['nursing_level'] > 3:
            raise DataLoadError(f"无效的护理级别: {patient['nursing_level']}，应为 1-3")

        # 解析会诊科室（逗号或竖线分隔）
        if 'consult_depts' in row and row['consult_depts']:
            # 支持逗号或竖线分隔
            separators = [',', '|']
            consult_depts = []
            for sep in separators:
                if sep in row['consult_depts']:
                    consult_depts = [d.strip() for d in row['consult_depts'].split(sep) if d.strip()]
                    break
            else:
                consult_depts = [row['consult_depts'].strip()]
            patient['consult_depts'] = consult_depts

        return patient

    def validate(self, patients: List[Dict]) -> List[str]:
        """
        验证患者数据

        Returns:
            List[str]: 错误列表（空表示验证通过）
        """
        errors = []

        for i, patient in enumerate(patients):
            # 检查 patient_id 唯一性
            patient_ids = [p['patient_id'] for p in patients]
            if patient_ids.count(patient['patient_id']) > 1:
                errors.append(f"患者 {i}: patient_id '{patient['patient_id']}' 重复")

            # 检查值域
            if patient['gender'] not in ['M', 'F']:
                errors.append(f"患者 {i}: 无效的性别值 '{patient['gender']}'")

            if patient['priority'] < 1 or patient['priority'] > 5:
                errors.append(f"患者 {i}: 优先级 {patient['priority']} 超出范围 [1-5]")

            if patient['nursing_level'] < 1 or patient['nursing_level'] > 3:
                errors.append(f"患者 {i}: 护理级别 {patient['nursing_level']} 超出范围 [1-3]")

        return errors


class BedLoader:
    """床位数据加载器"""

    REQUIRED_FIELDS = ['bed_id', 'dept_id', 'dept_name', 'gender_restriction', 'nursing_level_limit']

    def load(self, file_path: str) -> List[Dict]:
        """
        加载床位数据

        Args:
            file_path: CSV 文件路径

        Returns:
            List[Dict]: 床位列表

        Raises:
            DataLoadError: 文件不存在或数据格式错误
        """
        path = Path(file_path)

        if not path.exists():
            raise DataLoadError(f"床位数据文件不存在: {file_path}")

        beds = []

        try:
            with open(path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)

                for row in reader:
                    bed = self._parse_bed(row)
                    beds.append(bed)

        except csv.Error as e:
            raise DataLoadError(f"CSV 解析错误: {e}")

        logger.info(f"加载了 {len(beds)} 个床位记录")

        return beds

    def _parse_bed(self, row: Dict) -> Dict:
        """解析床位数据行"""
        # 检查必需字段
        for field in self.REQUIRED_FIELDS:
            if field not in row or not row[field]:
                raise DataLoadError(f"缺少必需字段: {field}")

        # 解析字段
        bed = {
            'bed_id': row['bed_id'].strip(),
            'dept_id': row['dept_id'].strip(),
            'dept_name': row['dept_name'].strip(),
            'gender_restriction': row['gender_restriction'].strip().upper(),
            'nursing_level_limit': int(row['nursing_level_limit'])
        }

        # 验证值域
        if bed['gender_restriction'] not in ['M', 'F', 'A']:
            raise DataLoadError(f"无效的性别限制: {bed['gender_restriction']}，应为 M/F/A")

        if bed['nursing_level_limit'] < 1 or bed['nursing_level_limit'] > 3:
            raise DataLoadError(f"无效的护理级别上限: {bed['nursing_level_limit']}，应为 1-3")

        return bed

    def validate(self, beds: List[Dict]) -> List[str]:
        """
        验证床位数据

        Returns:
            List[str]: 错误列表（空表示验证通过）
        """
        errors = []

        for i, bed in enumerate(beds):
            # 检查 bed_id 唯一性
            bed_ids = [b['bed_id'] for b in beds]
            if bed_ids.count(bed['bed_id']) > 1:
                errors.append(f"床位 {i}: bed_id '{bed['bed_id']}' 重复")

            # 检查值域
            if bed['gender_restriction'] not in ['M', 'F', 'A']:
                errors.append(f"床位 {i}: 无效的性别限制 '{bed['gender_restriction']}'")

            if bed['nursing_level_limit'] < 1 or bed['nursing_level_limit'] > 3:
                errors.append(f"床位 {i}: 护理级别上限 {bed['nursing_level_limit']} 超出范围 [1-3]")

        return errors


class ConstraintLoader:
    """约束配置加载器"""

    def load(self, file_path: str) -> Dict:
        """
        加载约束配置

        Args:
            file_path: JSON 文件路径

        Returns:
            Dict: 约束配置

        Raises:
            DataLoadError: 文件不存在或数据格式错误
        """
        path = Path(file_path)

        if not path.exists():
            raise DataLoadError(f"约束配置文件不存在: {file_path}")

        try:
            with open(path, 'r', encoding='utf-8') as f:
                constraints = json.load(f)

        except json.JSONDecodeError as e:
            raise DataLoadError(f"JSON 解析错误: {e}")

        # 验证配置结构
        self._validate_constraints(constraints)

        logger.info("约束配置加载完成")

        return constraints

    def _validate_constraints(self, constraints: Dict) -> None:
        """验证约束配置结构"""
        if 'hard_constraints' not in constraints:
            raise DataLoadError("约束配置缺少 'hard_constraints' 字段")

        if 'soft_constraints' not in constraints:
            raise DataLoadError("约束配置缺少 'soft_constraints' 字段")

        hard = constraints['hard_constraints']
        soft = constraints['soft_constraints']

        # 硬约束验证
        if 'gender_match' in hard and not isinstance(hard['gender_match'], bool):
            raise DataLoadError("hard_constraints.gender_match 应为布尔值")

        if 'nursing_level_limit' in hard and not isinstance(hard['nursing_level_limit'], bool):
            raise DataLoadError("hard_constraints.nursing_level_limit 应为布尔值")

        # 软约束验证
        if 'priority_weight' in soft:
            if not isinstance(soft['priority_weight'], (int, float)):
                raise DataLoadError("soft_constraints.priority_weight 应为数字")
            if soft['priority_weight'] < 0:
                raise DataLoadError("soft_constraints.priority_weight 不能为负数")

        if 'proximity_weight' in soft:
            if not isinstance(soft['proximity_weight'], (int, float)):
                raise DataLoadError("soft_constraints.proximity_weight 应为数字")
            if soft['proximity_weight'] < 0:
                raise DataLoadError("soft_constraints.proximity_weight 不能为负数")

    def validate(self, constraints: Dict) -> List[str]:
        """
        验证约束配置

        Returns:
            List[str]: 错误列表（空表示验证通过）
        """
        errors = []

        try:
            self._validate_constraints(constraints)
        except DataLoadError as e:
            errors.append(str(e))

        return errors


def load_patients(file_path: str) -> List[Dict]:
    """便捷函数：加载患者数据"""
    loader = PatientLoader()
    return loader.load(file_path)


def load_beds(file_path: str) -> List[Dict]:
    """便捷函数：加载床位数据"""
    loader = BedLoader()
    return loader.load(file_path)


def load_constraints(file_path: str) -> Dict:
    """便捷函数：加载约束配置"""
    loader = ConstraintLoader()
    return loader.load(file_path)


if __name__ == '__main__':
    # 简单测试
    import sys

    if len(sys.argv) < 2:
        print("用法: python -m src.data_loader <csv_file>")
        sys.exit(1)

    file_path = sys.argv[1]

    if 'patients' in file_path.lower():
        loader = PatientLoader()
    elif 'beds' in file_path.lower():
        loader = BedLoader()
    else:
        print("无法确定文件类型（需要包含 'patients' 或 'beds'）")
        sys.exit(1)

    try:
        data = loader.load(file_path)
        print(f"加载了 {len(data)} 条记录")
        print(json.dumps(data[:2], ensure_ascii=False, indent=2))
    except DataLoadError as e:
        print(f"加载失败: {e}")
        sys.exit(1)