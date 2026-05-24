#!/usr/bin/env python3
"""
约束配置生成器 - 生成 CP-SAT 求解器的约束配置

生成 CP-SAT 求解器的约束配置（硬约束：性别匹配、护理级别上限、会诊科室互斥；
软约束：病情优先级越高越优先入住、跨科会诊患者优先就近）。

输出 JSON 格式。
"""

import argparse
import json
import random
from typing import Dict, List, Any


def generate_hard_constraints() -> Dict[str, Any]:
    """生成硬约束配置"""
    return {
        # 硬约束1：每患者必须分配到一个床位
        "must_assign_one_bed": True,
        
        # 硬约束2：性别匹配（男患者只能分配到男床位，女患者只能分配到女床位）
        "gender_matching": True,
        
        # 硬约束3：护理级别上限（患者护理级别 ≤ 科室该级别可用床位）
        "nursing_level_limit": True,
        
        # 硬约束4：会诊互斥（需要会诊的患者不能分配到会诊科室）
        "consult_exclusion": True,
        
        # 硬约束5：同一患者只能在一个科室
        "single_dept_per_patient": True,
    }


def generate_soft_constraints() -> Dict[str, Any]:
    """生成软约束配置"""
    return {
        # 软约束1：病情优先级越高越优先入住（权重，越大越优先）
        "priority_weight": 10.0,
        
        # 软约束2：跨科会诊患者优先就近（权重，距离越近越好）
        "proximity_weight": 5.0,
        
        # 软约束3：尽量满足患者期望科室（权重）
        "preferred_dept_weight": 3.0,
        
        # 软约束4：避免跨楼层的分配（惩罚权重）
        "floor_penalty": 2.0,
    }


def generate_constraint_config(
    seed: int = None,
    priority_weight: float = 10.0,
    proximity_weight: float = 5.0,
) -> Dict[str, Any]:
    """生成完整约束配置"""
    if seed is not None:
        random.seed(seed)
    
    # 如果没有传入参数，使用随机浮动
    if priority_weight == 10.0 and proximity_weight == 5.0:
        priority_weight = random.uniform(5.0, 15.0)
        proximity_weight = random.uniform(3.0, 8.0)
    
    return {
        "hard_constraints": generate_hard_constraints(),
        "soft_constraints": generate_soft_constraints(),
        "meta": {
            "version": "1.0",
            "description": "住院床位分配约束配置",
        }
    }


def write_json(config: Dict, output_file: str):
    """写入JSON文件"""
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description="约束配置生成器")
    parser.add_argument("--seed", type=int, help="随机种子（可重现）")
    parser.add_argument("--priority-weight", type=float, default=10.0,
                      help="优先级权重（默认10.0）")
    parser.add_argument("--proximity-weight", type=float, default=5.0,
                      help="就近权重（默认5.0）")
    parser.add_argument("--output", "-o", default="constraints.json", help="输出文件路径")
    
    args = parser.parse_args()
    
    config = generate_constraint_config(
        seed=args.seed,
        priority_weight=args.priority_weight,
        proximity_weight=args.proximity_weight,
    )
    
    # 更新软约束权重
    config["soft_constraints"]["priority_weight"] = args.priority_weight
    config["soft_constraints"]["proximity_weight"] = args.proximity_weight
    
    write_json(config, args.output)
    
    print(f"约束配置已生成，输出到: {args.output}")
    print(f"\n硬约束:")
    for k, v in config["hard_constraints"].items():
        print(f"  {k}: {v}")
    print(f"\n软约束:")
    for k, v in config["soft_constraints"].items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
