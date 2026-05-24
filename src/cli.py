"""
床位分配 CLI 主入口
支持求解、批量模式、交互式扫码、状态查询、历史记录
"""

import argparse
import sys
import json
import logging
from pathlib import Path

from .bed_solver import BedSolver
from .data_loader import PatientLoader, BedLoader, ConstraintLoader
from .recommendation_generator import RecommendationGenerator, format_colorful_report
from .constraint_explainer import explain_infeasibility

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

__version__ = '1.0.0'


def solve(
    patients_file: str,
    beds_file: str,
    constraints_file: str,
    output_file: str = None,
    output_format: str = 'text',
    verbose: bool = False,
    timeout: int = 60
) -> int:
    """
    执行床位分配求解

    Returns:
        0: 成功
        1: 失败
    """
    try:
        # 加载数据
        if verbose:
            logger.info(f"加载患者数据: {patients_file}")

        patient_loader = PatientLoader()
        patients = patient_loader.load(patients_file)

        if verbose:
            logger.info(f"加载床位数据: {beds_file}")

        bed_loader = BedLoader()
        beds = bed_loader.load(beds_file)

        if verbose:
            logger.info(f"加载约束配置: {constraints_file}")

        constraint_loader = ConstraintLoader()
        constraints = constraint_loader.load(constraints_file)

        logger.info(f"数据加载完成: {len(patients)} 患者, {len(beds)} 床位")

        # 创建求解器
        solver = BedSolver(patients, beds, constraints, timeout_seconds=timeout)

        # 构建模型
        if verbose:
            logger.info("构建约束模型...")

        solver.build_model()

        # 求解
        if verbose:
            logger.info("开始求解...")

        success = solver.solve()

        # 输出结果
        if output_format == 'json':
            result = solver.format_solution(as_json=True)
        else:
            result = solver.format_solution()
            result += "\n" + solver.format_stats()

        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(result)
            print(f"结果已保存到: {output_file}")
        else:
            print(result)

        # 如果无解，输出冲突解释
        if not success:
            logger.warning("求解无解，输出约束冲突分析...")

            explainer = explain_infeasibility(patients, beds, constraints)
            print(explainer['formatted_report'])

            return 1

        # 生成推荐报告
        if solver.has_solution():
            gen = RecommendationGenerator(patients, beds, constraints)
            reports = gen.generate_allocation_report(solver.solution)

            if verbose:
                print("\n" + format_colorful_report(reports, show_constraints=False))

        return 0

    except FileNotFoundError as e:
        logger.error(f"文件不存在: {e}")
        return 1
    except ValueError as e:
        logger.error(f"数据格式错误: {e}")
        return 1
    except Exception as e:
        logger.error(f"求解失败: {e}")
        if verbose:
            import traceback
            traceback.print_exc()
        return 1


def batch_solve(
    patients_files: list,
    beds_file: str,
    constraints_file: str,
    output_dir: str = None,
    timeout: int = 60
) -> int:
    """
    批量求解模式

    Returns:
        0: 全部成功
        1: 部分或全部失败
    """
    from .data_loader import BedLoader, ConstraintLoader

    logger.info(f"批量求解模式: {len(patients_files)} 个患者数据文件")

    # 加载床位和约束配置（只加载一次）
    bed_loader = BedLoader()
    beds = bed_loader.load(beds_file)

    constraint_loader = ConstraintLoader()
    constraints = constraint_loader.load(constraints_file)

    results = []

    for patients_file in patients_files:
        logger.info(f"处理: {patients_file}")

        try:
            # 加载患者数据
            patient_loader = PatientLoader()
            patients = patient_loader.load(patients_file)

            # 求解
            solver = BedSolver(patients, beds, constraints, timeout_seconds=timeout)
            solver.build_model()
            success = solver.solve()

            # 输出结果
            if output_dir:
                output_file = Path(output_dir) / f"{Path(patients_file).stem}_result.txt"
            else:
                output_file = None

            if output_file:
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(solver.format_solution())
                    f.write(solver.format_stats())

            results.append({
                'file': patients_file,
                'status': 'SUCCESS' if success else 'FAILED',
                'assigned': solver.solution.get('summary', {}).get('assigned', 0) if success else 0
            })

        except Exception as e:
            logger.error(f"处理 {patients_file} 失败: {e}")
            results.append({
                'file': patients_file,
                'status': 'ERROR',
                'error': str(e)
            })

    # 输出汇总报告
    print("\n" + "=" * 60)
    print("批量求解汇总报告")
    print("=" * 60)

    for r in results:
        status_icon = '✓' if r['status'] == 'SUCCESS' else '✗'
        print(f"{status_icon} {r['file']}: {r['status']}", end='')
        if 'assigned' in r:
            print(f" (分配: {r['assigned']})", end='')
        print()

    success_count = sum(1 for r in results if r['status'] == 'SUCCESS')
    print(f"\n成功: {success_count}/{len(results)}")

    return 0 if success_count == len(results) else 1


def show_status(beds_file: str) -> int:
    """显示床位状态"""
    try:
        bed_loader = BedLoader()
        beds = bed_loader.load(beds_file)

        print("\n" + "=" * 60)
        print("科室床位状态")
        print("=" * 60)

        # 按科室汇总
        dept_status = {}
        for bed in beds:
            dept_id = bed['dept_id']
            dept_name = bed['dept_name']

            if dept_id not in dept_status:
                dept_status[dept_id] = {
                    'name': dept_name,
                    'total': 0,
                    'gender_restricted': {'M': 0, 'F': 0, 'A': 0}
                }

            dept_status[dept_id]['total'] += 1
            restriction = bed.get('gender_restriction', 'A')
            dept_status[dept_id]['gender_restricted'][restriction] += 1

        # 输出
        print(f"\n{'科室ID':<10} {'科室名称':<15} {'总床位':<8} {'男床':<6} {'女床':<6} {'通用':<6}")
        print("-" * 60)

        for dept_id, status in sorted(dept_status.items()):
            print(f"{dept_id:<10} {status['name']:<15} {status['total']:<8} "
                  f"{status['gender_restricted']['M']:<6} "
                  f"{status['gender_restricted']['F']:<6} "
                  f"{status['gender_restricted']['A']:<6}")

        print(f"\n总床位数: {sum(s['total'] for s in dept_status.values())}")

        return 0

    except Exception as e:
        logger.error(f"查询床位状态失败: {e}")
        return 1


def interactive_mode(beds_file: str, constraints_file: str) -> int:
    """交互式扫码模式"""
    try:
        # 加载床位和约束配置
        bed_loader = BedLoader()
        beds = bed_loader.load(beds_file)

        constraint_loader = ConstraintLoader()
        constraints = constraint_loader.load(constraints_file)

        print("\n" + "=" * 60)
        print("床位分配 - 交互式扫码模式")
        print("=" * 60)
        print("输入患者ID进行查询和分配，输入 'quit' 退出")

        # 简单的交互循环
        while True:
            try:
                patient_id = input("\n患者ID: ").strip()

                if patient_id.lower() == 'quit':
                    print("退出交互模式")
                    break

                if not patient_id:
                    continue

                # 提示：需要从患者数据文件加载患者信息
                print(f"请提供患者 {patient_id} 的信息")
                print("（提示：在实际使用中，应从入院系统获取患者信息）")

                # 显示床位状态
                print("\n当前床位状态:")
                print(f"  总床位数: {len(beds)}")

            except KeyboardInterrupt:
                print("\n退出交互模式")
                break
            except EOFError:
                break

        return 0

    except Exception as e:
        logger.error(f"交互模式失败: {e}")
        return 1


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description='住院床位多约束智能分配与跨科协调系统',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--version',
        action='version',
        version=f'%(prog)s {__version__}'
    )

    # 子命令
    subparsers = parser.add_subparsers(dest='command', help='子命令')

    # solve 子命令
    solve_parser = subparsers.add_parser('solve', help='执行床位分配求解')
    solve_parser.add_argument('--patients', required=True, help='患者数据文件 (CSV)')
    solve_parser.add_argument('--beds', required=True, help='床位数据文件 (CSV)')
    solve_parser.add_argument('--constraints', required=True, help='约束配置文件 (JSON)')
    solve_parser.add_argument('--solve_timeout', type=int, default=60, help='求解超时（秒）')
    solve_parser.add_argument('--output', help='输出文件路径')
    solve_parser.add_argument('--format', choices=['text', 'json'], default='text', help='输出格式')
    solve_parser.add_argument('--verbose', action='store_true', help='详细输出')

    # batch 子命令
    batch_parser = subparsers.add_parser('batch', help='批量求解模式')
    batch_parser.add_argument('--patients', nargs='+', required=True, help='患者数据文件列表')
    batch_parser.add_argument('--beds', required=True, help='床位数据文件')
    batch_parser.add_argument('--constraints', required=True, help='约束配置文件')
    batch_parser.add_argument('--output_dir', help='输出目录')
    batch_parser.add_argument('--solve_timeout', type=int, default=60, help='求解超时（秒）')

    # status 子命令
    status_parser = subparsers.add_parser('status', help='查看床位状态')
    status_parser.add_argument('--beds', required=True, help='床位数据文件')

    # interactive 子命令
    interactive_parser = subparsers.add_parser('interactive', help='交互式扫码模式')
    interactive_parser.add_argument('--beds', required=True, help='床位数据文件')
    interactive_parser.add_argument('--constraints', required=True, help='约束配置文件')

    # history 子命令（预留）
    history_parser = subparsers.add_parser('history', help='查看历史记录')
    history_parser.add_argument('--limit', type=int, default=10, help='显示条数')

    # 解析参数
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 0

    # 执行子命令
    if args.command == 'solve':
        return solve(
            args.patients,
            args.beds,
            args.constraints,
            args.output,
            args.format,
            args.verbose,
            args.solve_timeout
        )
    elif args.command == 'batch':
        return batch_solve(
            args.patients,
            args.beds,
            args.constraints,
            args.output_dir,
            args.solve_timeout
        )
    elif args.command == 'status':
        return show_status(args.beds)
    elif args.command == 'interactive':
        return interactive_mode(args.beds, args.constraints)
    elif args.command == 'history':
        print("历史记录功能开发中...")
        return 0

    return 0


if __name__ == '__main__':
    sys.exit(main())