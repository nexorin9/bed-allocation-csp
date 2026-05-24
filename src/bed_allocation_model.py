"""
床位分配 CP-SAT 约束模型
将住院床位分配建模为 CP-SAT 多约束问题
"""

from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class BedAllocationModel:
    """床位分配约束模型"""

    def __init__(
        self,
        patients: List[Dict],
        beds: List[Dict],
        constraints: Dict
    ):
        """
        初始化床位分配模型

        Args:
            patients: 患者列表，每个患者包含:
                - patient_id: str
                - gender: str ('M' 或 'F')
                - age: int
                - diagnosis: str
                - priority: int (1-5, 1为最高优先级)
                - nursing_level: int (1-3, 3为最高护理级别)
                - consult_depts: List[str] (会诊科室列表)
                - expected_date: str
            beds: 床位列表，每个床位包含:
                - bed_id: str
                - dept_id: str
                - dept_name: str
                - gender_restriction: str ('M', 'F', or 'A' for any)
                - nursing_level_limit: int (最大护理级别)
            constraints: 约束配置，包含:
                - hard_constraints: 硬约束配置
                - soft_constraints: 软约束配置
        """
        self.patients = patients
        self.beds = beds
        self.constraints = constraints

        self.model = cp_model.CpModel()
        self._create_decision_variables()
        self._add_hard_constraints()
        self._add_soft_constraints()

    def _create_decision_variables(self):
        """创建决策变量：patient_allocation[patient_id][bed_id] = 0/1"""
        self.allocation = {}

        for patient in self.patients:
            pid = patient['patient_id']
            self.allocation[pid] = {}

            for bed in self.beds:
                bid = bed['bed_id']
                # 决策变量：是否将患者 p 分配到床位 b
                self.allocation[pid][bid] = self.model.new_bool_var(
                    f'alloc_{pid}_{bid}'
                )

        # 每个患者的总分配变量（用于后续约束）
        self.patient_assigned = {}
        for patient in self.patients:
            pid = patient['patient_id']
            self.patient_assigned[pid] = self.model.new_bool_var(
                f'patient_assigned_{pid}'
            )
            # 约束：patient_assigned[p] = OR(allocation[p][b] for b in beds)
            self.model.add(
                self.patient_assigned[pid] == sum(
                    self.allocation[pid][bid] for bid in self.allocation[pid]
                )
            )

    def _add_hard_constraints(self):
        """添加硬约束：必须满足的约束"""

        # 1. 每位患者必须分配一个且仅一个床位（或不分配）
        #    即：每位患者最多分配一个床位
        for patient in self.patients:
            pid = patient['patient_id']
            self.model.add(
                sum(self.allocation[pid].values()) <= 1
            )

        # 2. 性别匹配约束：患者性别必须与床位性别限制兼容
        hard_constraints = self.constraints.get('hard_constraints', {})

        if hard_constraints.get('gender_match', True):
            for patient in self.patients:
                pid = patient['patient_id']
                patient_gender = patient['gender']

                for bed in self.beds:
                    bid = bed['bed_id']
                    bed_restriction = bed.get('gender_restriction', 'A')

                    # 如果床位有性别限制，则强制执行
                    if bed_restriction != 'A':
                        # 性别不匹配时，该变量必须为0
                        if patient_gender != bed_restriction:
                            self.model.add(self.allocation[pid][bid] == 0)

        # 3. 护理级别上限约束：床位必须满足患者护理级别需求
        if hard_constraints.get('nursing_level_limit', True):
            for patient in self.patients:
                pid = patient['patient_id']
                required_level = patient['nursing_level']

                for bed in self.beds:
                    bid = bed['bed_id']
                    bed_limit = bed.get('nursing_level_limit', 3)

                    # 如果床位护理级别低于患者需求，则不能分配
                    if bed_limit < required_level:
                        self.model.add(self.allocation[pid][bid] == 0)

        # 4. 会诊互斥约束：有会诊需求的患者不能分配到互斥科室
        consult_exclusions = hard_constraints.get('consult_dept_exclusions', {})
        if consult_exclusions:
            for patient in self.patients:
                pid = patient['patient_id']
                patient_consult_depts = patient.get('consult_depts', [])

                for bed in self.beds:
                    bid = bed['bed_id']
                    dept_id = bed['dept_id']

                    # 如果患者需要会诊，且床位科室在互斥列表中
                    for consult_dept in patient_consult_depts:
                        excluded_depts = consult_exclusions.get(consult_dept, [])
                        if dept_id in excluded_depts:
                            self.model.add(self.allocation[pid][bid] == 0)

        # 5. 每个床位最多容纳一位患者
        for bed in self.beds:
            bid = bed['bed_id']
            self.model.add(
                sum(
                    self.allocation[pid][bid]
                    for pid in self.allocation
                ) <= 1
            )

    def _add_soft_constraints(self):
        """添加软约束：优化目标（可以被违反但会增加成本）"""

        soft_constraints = self.constraints.get('soft_constraints', {})
        priority_weight = soft_constraints.get('priority_weight', 10)
        proximity_weight = soft_constraints.get('proximity_weight', 5)

        # 创建优化目标：最大化总优先级得分
        # 优先级越高（数字越小），权重越大
        objective_terms = []

        for patient in self.patients:
            pid = patient['patient_id']
            priority = patient['priority']  # 1-5, 1为最高

            # 优先级权重：priority=1 时权重最高，priority=5 时权重最低
            priority_score = (6 - priority) * priority_weight

            for bed in self.beds:
                bid = bed['bed_id']
                # 分配患者 p 到床位 b 获得的分数
                objective_terms.append(
                    self.allocation[pid][bid] * priority_score
                )

        # 添加跨科会诊惩罚
        for patient in self.patients:
            pid = patient['patient_id']
            patient_consult_depts = patient.get('consult_depts', [])

            if not patient_consult_depts:
                continue

            for bed in self.beds:
                bid = bed['bed_id']
                dept_id = bed['dept_id']

                # 如果患者有会诊需求，但分配到的科室不在会诊科室中
                # 这不是惩罚，而是记录用于后续计算
                pass  # 跨科会诊惩罚在求解器层面处理

        # 设置目标：最大化总得分
        self.model.maximize(sum(objective_terms))

    def print_model_summary(self):
        """打印模型摘要"""
        num_patients = len(self.patients)
        num_beds = len(self.beds)
        num_vars = sum(
            len(self.allocation[pid]) for pid in self.allocation
        ) + len(self.patient_assigned)

        logger.info(f"模型摘要:")
        logger.info(f"  患者数量: {num_patients}")
        logger.info(f"  床位数量: {num_beds}")
        logger.info(f"  决策变量数量: {num_vars}")

        print(f"\n=== 床位分配模型摘要 ===")
        print(f"患者数量: {num_patients}")
        print(f"床位数量: {num_beds}")
        print(f"决策变量: {num_vars}")
        print(f"硬约束: 性别匹配、护理级别上限、会诊互斥")
        print(f"软约束: 病情优先级加权")
        print(f"优化目标: 最大化优先级总分")

    def get_model(self) -> cp_model.CpModel:
        """获取 CP-SAT 模型"""
        return self.model

    def get_allocation_var(self, patient_id: str, bed_id: str):
        """获取特定分配决策变量"""
        return self.allocation.get(patient_id, {}).get(bed_id)


def create_model_from_data(
    patients: List[Dict],
    beds: List[Dict],
    constraints: Dict,
    print_summary: bool = True
) -> Tuple[cp_model.CpModel, Dict]:
    """
    便捷函数：从数据创建模型

    Returns:
        (model, allocation_dict)
    """
    model_obj = BedAllocationModel(patients, beds, constraints)

    if print_summary:
        model_obj.print_model_summary()

    return model_obj.get_model(), model_obj.allocation