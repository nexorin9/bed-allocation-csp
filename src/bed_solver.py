"""
CP-SAT 床位分配求解器
调用 OR-Tools CP-SAT 求解床位分配问题
"""

from ortools.sat.python import cp_model
from typing import Dict, List, Tuple, Optional, Any
import logging
import json
import time

from .bed_allocation_model import BedAllocationModel

logger = logging.getLogger(__name__)


class BedSolver:
    """CP-SAT 床位分配求解器"""

    def __init__(
        self,
        patients: List[Dict],
        beds: List[Dict],
        constraints: Dict,
        timeout_seconds: int = 60
    ):
        """
        初始化求解器

        Args:
            patients: 患者列表
            beds: 床位列表
            constraints: 约束配置
            timeout_seconds: 求解超时时间（秒）
        """
        self.patients = patients
        self.beds = beds
        self.constraints = constraints
        self.timeout_seconds = timeout_seconds

        self.model_obj: Optional[BedAllocationModel] = None
        self.solver: Optional[cp_model.CpSolver] = None
        self.solution: Optional[Dict] = None

        # 求解统计
        self.stats = {
            'status': 'NOT_SOLVED',
            'solve_time': 0.0,
            'objective_value': None,
            'num_variables': 0,
            'num_constraints': 0
        }

    def load_patients(self, patients: List[Dict]) -> None:
        """加载患者数据"""
        self.patients = patients
        logger.info(f"加载了 {len(patients)} 位患者")

    def load_beds(self, beds: List[Dict]) -> None:
        """加载床位数据"""
        self.beds = beds
        logger.info(f"加载了 {len(beds)} 个床位")

    def load_constraints(self, constraints: Dict) -> None:
        """加载约束配置"""
        self.constraints = constraints
        logger.info("约束配置已加载")

    def build_model(self) -> None:
        """构建 CP-SAT 模型"""
        logger.info("正在构建约束模型...")

        self.model_obj = BedAllocationModel(
            self.patients,
            self.beds,
            self.constraints
        )

        # 记录模型规模（使用正确的OR-Tools API）
        # CpModel 没有 num_variables/num_constraints 方法，通过求解后获取
        # 这里只记录初步信息
        self.stats['num_variables'] = len(self.patients) * len(self.beds)
        self.stats['num_constraints'] = 0  # 无法在求解前准确获取

        logger.info(f"模型构建完成: 约 {self.stats['num_variables']} 个候选分配变量")

    def solve(self) -> bool:
        """
        执行求解

        Returns:
            bool: 是否有解
        """
        if self.model_obj is None:
            self.build_model()

        logger.info(f"开始求解（超时: {self.timeout_seconds}秒）...")

        model = self.model_obj.get_model()
        self.solver = cp_model.CpSolver()

        # 设置超时
        self.solver.parameters.max_time_in_seconds = self.timeout_seconds

        # 求解
        start_time = time.time()
        status = self.solver.solve(model)
        solve_time = time.time() - start_time

        self.stats['solve_time'] = solve_time
        self.stats['status'] = str(status)

        logger.info(f"求解完成: 状态={status}, 时间={solve_time:.2f}秒")

        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            self.stats['objective_value'] = self.solver.objective_value
            self._extract_solution()
            return True
        else:
            logger.warning(f"求解无解或超时: {status}")
            return False

    def _extract_solution(self) -> None:
        """从求解器结果提取分配方案"""
        if self.model_obj is None or self.solver is None:
            return

        allocation = self.model_obj.allocation
        solution = {
            'allocations': [],
            'unassigned_patients': [],
            'summary': {
                'total_patients': len(self.patients),
                'assigned': 0,
                'unassigned': 0
            }
        }

        # 提取分配结果
        for patient in self.patients:
            pid = patient['patient_id']
            found = False

            for bed in self.beds:
                bid = bed['bed_id']
                var = self.model_obj.get_allocation_var(pid, bid)

                # 使用 boolean_value 检查决策变量（OR-Tools CP-SAT API）
                if var is not None and self.solver.boolean_value(var):
                    allocation_record = {
                        'patient_id': pid,
                        'patient_info': patient,
                        'bed_id': bid,
                        'bed_info': bed,
                        'dept_id': bed['dept_id'],
                        'dept_name': bed['dept_name']
                    }
                    solution['allocations'].append(allocation_record)
                    found = True
                    break

            if not found:
                solution['unassigned_patients'].append(pid)

        solution['summary']['assigned'] = len(solution['allocations'])
        solution['summary']['unassigned'] = len(solution['unassigned_patients'])

        self.solution = solution

    def format_solution(self, as_json: bool = False) -> str:
        """
        格式化输出分配方案

        Args:
            as_json: 是否以 JSON 格式输出

        Returns:
            str: 格式化的分配方案
        """
        if self.solution is None:
            return "尚无求解结果"

        if as_json:
            return json.dumps(self.solution, ensure_ascii=False, indent=2)

        # 文本格式
        lines = []
        lines.append("\n" + "=" * 60)
        lines.append("床位分配方案")
        lines.append("=" * 60)

        lines.append(f"\n总患者数: {self.solution['summary']['total_patients']}")
        lines.append(f"已分配: {self.solution['summary']['assigned']}")
        lines.append(f"未分配: {self.solution['summary']['unassigned']}")

        if self.solution['allocations']:
            lines.append("\n--- 分配详情 ---")
            for alloc in self.solution['allocations']:
                patient = alloc['patient_info']
                lines.append(
                    f"\n患者: {alloc['patient_id']} | "
                    f"性别: {patient['gender']} | "
                    f"年龄: {patient['age']} | "
                    f"优先级: {patient['priority']} | "
                    f"护理级别: {patient['nursing_level']}"
                )
                lines.append(
                    f"  → 分配至: {alloc['dept_name']} (床位: {alloc['bed_id']})"
                )
                if patient.get('consult_depts'):
                    lines.append(
                        f"  会诊需求: {', '.join(patient['consult_depts'])}"
                    )

        if self.solution['unassigned_patients']:
            lines.append("\n--- 未分配患者 ---")
            for pid in self.solution['unassigned_patients']:
                patient = next(p for p in self.patients if p['patient_id'] == pid)
                lines.append(
                    f"  {pid} | 优先级: {patient['priority']} | "
                    f"护理级别: {patient['nursing_level']} | "
                    f"会诊: {', '.join(patient.get('consult_depts', [])) or '无'}"
                )

        lines.append("\n" + "=" * 60)
        return "\n".join(lines)

    def get_stats(self) -> Dict[str, Any]:
        """获取求解统计信息"""
        stats = self.stats.copy()
        if self.solution:
            stats['summary'] = self.solution['summary']
        return stats

    def format_stats(self) -> str:
        """格式化求解统计输出"""
        stats = self.get_stats()

        lines = []
        lines.append("\n--- 求解统计 ---")
        lines.append(f"求解状态: {stats['status']}")
        lines.append(f"求解时间: {stats['solve_time']:.2f} 秒")

        if stats['objective_value'] is not None:
            lines.append(f"目标值: {stats['objective_value']:.2f}")

        lines.append(f"决策变量数: {stats['num_variables']}")
        lines.append(f"约束数量: {stats['num_constraints']}")

        if 'summary' in stats:
            lines.append(f"已分配患者: {stats['summary']['assigned']}/{stats['summary']['total_patients']}")

        return "\n".join(lines)

    def has_solution(self) -> bool:
        """检查是否有有效解"""
        return self.solution is not None and len(self.solution.get('allocations', [])) > 0

    def get_allocation_for_patient(self, patient_id: str) -> Optional[Dict]:
        """获取特定患者的分配结果"""
        if self.solution is None:
            return None

        for alloc in self.solution.get('allocations', []):
            if alloc['patient_id'] == patient_id:
                return alloc

        return None


def solve_from_files(
    patients_file: str,
    beds_file: str,
    constraints_file: str,
    timeout_seconds: int = 60,
    output_file: Optional[str] = None,
    output_format: str = 'text'
) -> Tuple[bool, Optional[Dict]]:
    """
    从文件加载数据并求解

    Args:
        patients_file: 患者数据文件路径
        beds_file: 床位数据文件路径
        constraints_file: 约束配置文件路径
        timeout_seconds: 求解超时（秒）
        output_file: 输出文件路径
        output_format: 输出格式（text/json）

    Returns:
        (success, solution_or_error)
    """
    import csv
    from .data_loader import PatientLoader, BedLoader, ConstraintLoader

    try:
        # 加载数据
        patient_loader = PatientLoader()
        patients = patient_loader.load(patients_file)

        bed_loader = BedLoader()
        beds = bed_loader.load(beds_file)

        constraint_loader = ConstraintLoader()
        constraints = constraint_loader.load(constraints_file)

        # 创建求解器
        solver = BedSolver(patients, beds, constraints, timeout_seconds)

        # 构建模型
        solver.build_model()

        # 求解
        success = solver.solve()

        # 输出结果
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                if output_format == 'json':
                    f.write(solver.format_solution(as_json=True))
                else:
                    f.write(solver.format_solution())
                    f.write(solver.format_stats())

        if success:
            return True, solver.solution
        else:
            return False, {"error": "求解无解或超时", "stats": solver.get_stats()}

    except Exception as e:
        logger.error(f"求解失败: {e}")
        return False, {"error": str(e)}


if __name__ == '__main__':
    # 简单测试
    import sys

    if len(sys.argv) < 4:
        print("用法: python -m src.bed_solver <patients.csv> <beds.csv> <constraints.json>")
        sys.exit(1)

    patients_file = sys.argv[1]
    beds_file = sys.argv[2]
    constraints_file = sys.argv[3]

    success, result = solve_from_files(patients_file, beds_file, constraints_file)

    if success:
        solver = BedSolver([], [], {}, 60)
        solver.solution = result
        print(solver.format_solution())
        print(solver.format_stats())
    else:
        print(f"求解失败: {result}")
        sys.exit(1)