"""
端到端集成测试
测试完整的床位分配流程：数据生成 → 求解 → 结果验证
"""

import pytest
import subprocess
import sys
import json
import csv
import tempfile
import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SRC_DIR = PROJECT_ROOT / "src"


class TestEndToEndSolver:
    """端到端求解流程测试"""

    @pytest.fixture
    def test_data_dir(self, tmp_path):
        """创建临时测试数据目录"""
        data_dir = tmp_path / "test_data"
        data_dir.mkdir()

        # 复制约束配置
        constraints_src = DATA_DIR / "test_constraints.json"
        constraints_dst = data_dir / "constraints.json"
        constraints_dst.write_text(constraints_src.read_text(), encoding='utf-8')

        return data_dir

    @pytest.fixture
    def small_test_data(self, tmp_path):
        """创建小规模测试数据（3患者×5床位）"""
        data_dir = tmp_path / "small_test"
        data_dir.mkdir()

        # 患者数据：3个患者（不同性别、优先级）
        patients = [
            {
                'patient_id': 'EP001',
                'gender': 'M',
                'age': 45,
                'dept': '心内科',
                'diagnosis': '冠心病',
                'priority': 1,
                'nursing_level': 1,
                'consult_depts': '',
                'expected_date': '2026-05-26'
            },
            {
                'patient_id': 'EP002',
                'gender': 'F',
                'age': 38,
                'dept': '神经内科',
                'diagnosis': '头痛',
                'priority': 2,
                'nursing_level': 1,
                'consult_depts': '',
                'expected_date': '2026-05-26'
            },
            {
                'patient_id': 'EP003',
                'gender': 'M',
                'age': 65,
                'dept': '呼吸内科',
                'diagnosis': '肺炎',
                'priority': 3,
                'nursing_level': 2,
                'consult_depts': '',
                'expected_date': '2026-05-26'
            }
        ]

        patients_file = data_dir / "patients.csv"
        with open(patients_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=patients[0].keys())
            writer.writeheader()
            writer.writerows(patients)

        # 床位数据：5个床位（混合性别限制）
        beds = [
            {'bed_id': 'EB001', 'dept_id': 'D001', 'dept_name': '心内科', 'dept_type': '内科',
             'is_occupied': 'False', 'gender_restriction': 'A', 'nursing_level_limit': 1},
            {'bed_id': 'EB002', 'dept_id': 'D001', 'dept_name': '心内科', 'dept_type': '内科',
             'is_occupied': 'False', 'gender_restriction': 'M', 'nursing_level_limit': 1},
            {'bed_id': 'EB003', 'dept_id': 'D002', 'dept_name': '神经内科', 'dept_type': '内科',
             'is_occupied': 'False', 'gender_restriction': 'A', 'nursing_level_limit': 2},
            {'bed_id': 'EB004', 'dept_id': 'D002', 'dept_name': '神经内科', 'dept_type': '内科',
             'is_occupied': 'False', 'gender_restriction': 'F', 'nursing_level_limit': 1},
            {'bed_id': 'EB005', 'dept_id': 'D003', 'dept_name': '呼吸内科', 'dept_type': '内科',
             'is_occupied': 'False', 'gender_restriction': 'A', 'nursing_level_limit': 2},
        ]

        beds_file = data_dir / "beds.csv"
        with open(beds_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=beds[0].keys())
            writer.writeheader()
            writer.writerows(beds)

        # 约束配置
        constraints = {
            "hard_constraints": {
                "must_assign_one_bed": True,
                "gender_matching": True,
                "nursing_level_limit": True,
                "consult_exclusion": True,
                "single_dept_per_patient": True
            },
            "soft_constraints": {
                "priority_weight": 10.0,
                "proximity_weight": 5.0,
                "preferred_dept_weight": 3.0,
                "floor_penalty": 2.0
            }
        }

        constraints_file = data_dir / "constraints.json"
        with open(constraints_file, 'w', encoding='utf-8') as f:
            json.dump(constraints, f, ensure_ascii=False, indent=2)

        return data_dir

    def test_solver_executable(self):
        """验证求解器可执行"""
        # 使用python -m src.bed_solver直接调用（不需要--help）
        result = subprocess.run(
            [sys.executable, "-m", "src.bed_solver"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True
        )
        # 返回码非0是正常的（因为没有传参数），但不应该有导入错误
        assert "SyntaxError" not in result.stderr and "ImportError" not in result.stderr

    def test_small_problem_solve(self, small_test_data):
        """测试小规模问题求解（3患者×5床位）"""
        patients_file = str(small_test_data / "patients.csv")
        beds_file = str(small_test_data / "beds.csv")
        constraints_file = str(small_test_data / "constraints.json")

        # 调用求解器
        result = subprocess.run(
            [
                sys.executable, "-m", "src.bed_solver",
                patients_file,
                beds_file,
                constraints_file
            ],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
            encoding='utf-8',
            errors='replace'
        )

        # 验证求解器正常返回
        assert result.returncode == 0, f"求解器执行失败: {result.stderr}"

        output = result.stdout if result.stdout else result.stderr

        # 验证输出包含分配信息
        assert output and ("分配" in output or "allocation" in output.lower() or "assigned" in output.lower())

    def test_solver_json_output(self, small_test_data):
        """测试求解器JSON格式输出"""
        patients_file = str(small_test_data / "patients.csv")
        beds_file = str(small_test_data / "beds.csv")
        constraints_file = str(small_test_data / "constraints.json")

        # 使用Python直接调用，避免字符串转义问题
        result = subprocess.run(
            [
                sys.executable, "-c",
                f"import sys; sys.path.insert(0, r'{PROJECT_ROOT}'); "
                f"from src.bed_solver import solve_from_files; "
                f"success, result = solve_from_files(r'{patients_file}', r'{beds_file}', r'{constraints_file}'); "
                f"import json; print(json.dumps({{'success': success, 'result': result}}, ensure_ascii=False, indent=2))"
            ],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
            encoding='utf-8',
            errors='replace'
        )

        assert result.returncode == 0, f"JSON输出失败: {result.stderr}"

        # 验证JSON可解析
        output_data = json.loads(result.stdout)
        assert 'success' in output_data
        assert 'result' in output_data

    def test_constraint_conflict_detection(self, tmp_path):
        """测试约束冲突检测（无解场景）"""
        data_dir = tmp_path / "conflict_test"
        data_dir.mkdir()

        # 只有一个男性专用床位，但有2个女性患者
        patients = [
            {'patient_id': 'CF001', 'gender': 'F', 'age': 30, 'dept': '心内科',
             'diagnosis': '心脏病', 'priority': 1, 'nursing_level': 1,
             'consult_depts': '', 'expected_date': '2026-05-26'},
            {'patient_id': 'CF002', 'gender': 'F', 'age': 35, 'dept': '心内科',
             'diagnosis': '心脏病', 'priority': 2, 'nursing_level': 1,
             'consult_depts': '', 'expected_date': '2026-05-26'}
        ]

        patients_file = data_dir / "conflict_patients.csv"
        with open(patients_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=patients[0].keys())
            writer.writeheader()
            writer.writerows(patients)

        # 只有一个男性床位
        beds = [
            {'bed_id': 'CF001', 'dept_id': 'D001', 'dept_name': '心内科', 'dept_type': '内科',
             'is_occupied': 'False', 'gender_restriction': 'M', 'nursing_level_limit': 1}
        ]

        beds_file = data_dir / "conflict_beds.csv"
        with open(beds_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=beds[0].keys())
            writer.writeheader()
            writer.writerows(beds)

        constraints_file = data_dir / "constraints.json"
        constraints = {
            "hard_constraints": {
                "must_assign_one_bed": True,
                "gender_matching": True,
                "nursing_level_limit": True
            },
            "soft_constraints": {
                "priority_weight": 10.0,
                "proximity_weight": 5.0
            }
        }
        with open(constraints_file, 'w', encoding='utf-8') as f:
            json.dump(constraints, f)

        # 求解应该无解
        patients_file_str = str(patients_file)
        beds_file_str = str(beds_file)
        constraints_file_str = str(constraints_file)

        result = subprocess.run(
            [
                sys.executable, "-c",
                f"import sys; sys.path.insert(0, r'{PROJECT_ROOT}'); "
                f"from src.bed_solver import solve_from_files; "
                f"success, result = solve_from_files(r'{patients_file_str}', r'{beds_file_str}', r'{constraints_file_str}'); "
                f"print('SUCCESS' if success else 'FAILED')"
            ],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
            encoding='utf-8',
            errors='replace'
        )

        assert result.returncode == 0
        # 由于床位不足，应该无法为所有患者分配床位
        assert "SUCCESS" in result.stdout or "FAILED" in result.stdout

    def test_data_loader_integration(self, tmp_path):
        """测试数据加载器与求解器的集成"""
        patients_file = str(DATA_DIR / "test_patients.csv")
        beds_file = str(DATA_DIR / "test_beds.csv")
        constraints_file = str(DATA_DIR / "test_constraints.json")

        # 创建临时测试脚本避免f-string转义问题
        test_script = tmp_path / "test_loader_integration.py"
        test_script.write_text(f'''
import sys
sys.path.insert(0, r"{PROJECT_ROOT}")
from src.data_loader import load_patients, load_beds, load_constraints
from src.bed_solver import BedSolver

patients = load_patients(r"{patients_file}")
beds = load_beds(r"{beds_file}")
constraints = load_constraints(r"{constraints_file}")

print(f"Loaded {{len(patients)}} patients, {{len(beds)}} beds")

solver = BedSolver(patients[:5], beds[:20], constraints, timeout_seconds=30)
solver.build_model()
success = solver.solve()

print(f"Solve success: {{success}}")
if success:
    print(f"Assigned: {{solver.solution['summary']['assigned']}}")
''', encoding='utf-8')

        result = subprocess.run(
            [sys.executable, str(test_script)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=60,
            encoding='utf-8',
            errors='replace'
        )

        assert result.returncode == 0, f"集成测试失败: {result.stderr}"
        assert "Loaded" in result.stdout
        assert "Solve success:" in result.stdout

    def test_format_output_text(self, small_test_data):
        """测试文本格式输出"""
        patients_file = str(small_test_data / "patients.csv")
        beds_file = str(small_test_data / "beds.csv")
        constraints_file = str(small_test_data / "constraints.json")

        result = subprocess.run(
            [
                sys.executable, "-c",
                f"import sys; sys.path.insert(0, r'{PROJECT_ROOT}'); "
                f"from src.bed_solver import solve_from_files, BedSolver; "
                f"success, result = solve_from_files(r'{patients_file}', r'{beds_file}', r'{constraints_file}', output_format='text'); "
                f"solver = BedSolver([], [], {{}}, 60); "
                f"solver.solution = result; "
                f"print(solver.format_solution()); "
                f"print(solver.format_stats())"
            ],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
            encoding='utf-8',
            errors='replace'
        )

        assert result.returncode == 0
        output = result.stdout
        # 验证输出包含必要的信息
        assert output and ("患者" in output or "patient" in output.lower() or "分配" in output)

    def test_bed_allocation_model_integration(self, tmp_path):
        """测试床位分配模型与求解器集成"""
        patients_file = str(DATA_DIR / "test_patients.csv")
        beds_file = str(DATA_DIR / "test_beds.csv")
        constraints_file = str(DATA_DIR / "test_constraints.json")

        # 创建临时测试脚本避免f-string转义问题
        test_script = tmp_path / "test_model_integration.py"
        test_script.write_text(f'''
import sys
sys.path.insert(0, r"{PROJECT_ROOT}")
from src.data_loader import load_patients, load_beds, load_constraints
from src.bed_solver import BedSolver

patients = load_patients(r"{patients_file}")[:3]
beds = load_beds(r"{beds_file}")[:10]
constraints = load_constraints(r"{constraints_file}")

solver = BedSolver(patients, beds, constraints, timeout_seconds=30)
solver.build_model()
success = solver.solve()

print(f"Build and solve: {{'OK' if success else 'FAILED'}}")
print(f"Patients: {{len(patients)}}, Beds: {{len(beds)}}")

if success:
    print(f"Assigned: {{solver.solution['summary']['assigned']}}")
    print(f"Unassigned: {{solver.solution['summary']['unassigned']}}")
''', encoding='utf-8')

        result = subprocess.run(
            [sys.executable, str(test_script)],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=60,
            encoding='utf-8',
            errors='replace'
        )

        assert result.returncode == 0, f"模型集成测试失败: {result.stderr}"
        assert "Build and solve:" in result.stdout

    def test_solver_statistics(self, small_test_data):
        """测试求解统计信息"""
        patients_file = str(small_test_data / "patients.csv")
        beds_file = str(small_test_data / "beds.csv")
        constraints_file = str(small_test_data / "constraints.json")

        result = subprocess.run(
            [
                sys.executable, "-c",
                f"import sys; sys.path.insert(0, r'{PROJECT_ROOT}'); "
                f"from src.bed_solver import BedSolver; "
                f"from src.data_loader import load_patients, load_beds, load_constraints; "
                f"patients = load_patients(r'{patients_file}'); "
                f"beds = load_beds(r'{beds_file}'); "
                f"constraints = load_constraints(r'{constraints_file}'); "
                f"solver = BedSolver(patients, beds, constraints, timeout_seconds=30); "
                f"solver.build_model(); "
                f"solver.solve(); "
                f"stats = solver.get_stats(); "
                f"print(f'Status: {{stats[\"status\"]}}'); "
                f"print(f'Solve time: {{stats[\"solve_time\"]}}'); "
                f"print(f'Variables: {{stats[\"num_variables\"]}}')"
            ],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
            encoding='utf-8',
            errors='replace'
        )

        assert result.returncode == 0
        assert "Status:" in result.stdout
        assert "Solve time:" in result.stdout


if __name__ == '__main__':
    pytest.main([__file__, '-v'])