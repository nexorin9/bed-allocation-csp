#!/usr/bin/env python3
"""
科室空床状态生成器 - 模拟各科室空床状态数据

生成当前各科室空床状态数据（科室ID、科室名称、床位数、已占用床位数、
各护理级别可用床位数）。

生成 10-15 个科室数据，模拟真实医院科室分布（内科、外科、妇产科、儿科等）。
输出 CSV 格式。
"""

import argparse
import csv
import random
from typing import List, Dict


# 科室定义（ID、名称、科室类型、床位总数）
DEPARTMENTS = [
    {"dept_id": "D001", "dept_name": "心内科", "dept_type": "内科", "total_beds": 40},
    {"dept_id": "D002", "dept_name": "神经内科", "dept_type": "内科", "total_beds": 35},
    {"dept_id": "D003", "dept_name": "呼吸内科", "dept_type": "内科", "total_beds": 35},
    {"dept_id": "D004", "dept_name": "消化内科", "dept_type": "内科", "total_beds": 30},
    {"dept_id": "D005", "dept_name": "内分泌科", "dept_type": "内科", "total_beds": 25},
    {"dept_id": "D006", "dept_name": "肾内科", "dept_type": "内科", "total_beds": 25},
    {"dept_id": "D007", "dept_name": "血液科", "dept_type": "内科", "total_beds": 20},
    {"dept_id": "D008", "dept_name": "风湿免疫科", "dept_type": "内科", "total_beds": 20},
    {"dept_id": "D009", "dept_name": "感染科", "dept_type": "内科", "total_beds": 25},
    {"dept_id": "D010", "dept_name": "普外科", "dept_type": "外科", "total_beds": 45},
    {"dept_id": "D011", "dept_name": "骨科", "dept_type": "外科", "total_beds": 40},
    {"dept_id": "D012", "dept_name": "神经外科", "dept_type": "外科", "total_beds": 30},
    {"dept_id": "D013", "dept_name": "泌尿外科", "dept_type": "外科", "total_beds": 30},
    {"dept_id": "D014", "dept_name": "心外科", "dept_type": "外科", "total_beds": 20},
    {"dept_id": "D015", "dept_name": "胸外科", "dept_type": "外科", "total_beds": 20},
    {"dept_id": "D016", "dept_name": "妇产科", "dept_type": "妇产科", "total_beds": 50},
    {"dept_id": "D017", "dept_name": "儿科", "dept_type": "儿科", "total_beds": 45},
    {"dept_id": "D018", "dept_name": "ICU", "dept_type": "ICU", "total_beds": 20},
    {"dept_id": "D019", "dept_name": "肿瘤科", "dept_type": "肿瘤科", "total_beds": 35},
    {"dept_id": "D020", "dept_name": "康复科", "dept_type": "康复科", "total_beds": 30},
]


def distribute_beds(total_beds: int, occupied_rate: float) -> Dict:
    """分配床位：总床位、已占用、各护理级别可用"""
    occupied = int(total_beds * occupied_rate)
    free = total_beds - occupied
    
    # 护理级别分布（ICU主要是一级和二级）
    # 三级护理（重症）：5-10%
    # 二级护理（重病）：30-40%
    # 一级护理（普通）：50-60%
    
    # 根据剩余空床分配各级别
    if free <= 0:
        return {"occupied": occupied, "level1_free": 0, "level2_free": 0, "level3_free": 0}
    
    # 随机生成各级别空床（考虑科室特色）
    level3 = random.randint(0, max(1, free // 10))  # 5-10%重症
    level2 = random.randint(max(1, free // 4), free // 2)  # 30-50%
    level1 = free - level2 - level3  # 剩余为普通
    
    # 确保非负
    level1 = max(0, level1)
    level2 = max(0, level2)
    level3 = max(0, level3)
    
    # 再次调整确保总数正确
    total_free = level1 + level2 + level3
    if total_free != free:
        diff = free - total_free
        level1 += diff
    
    return {
        "occupied": occupied,
        "level1_free": level1,
        "level2_free": level2,
        "level3_free": level3,
    }


def generate_bed_status(seed: int = None, occupied_rate: float = 0.75) -> List[Dict]:
    """生成单个床位数据（按床位展开）"""
    if seed is not None:
        random.seed(seed)

    beds = []
    for dept in DEPARTMENTS:
        # 每个科室的床位编号
        for bed_num in range(1, dept["total_beds"] + 1):
            bed_id = f"{dept['dept_id']}_B{bed_num:04d}"

            # 根据占用率决定是否已占用
            is_occupied = random.random() < occupied_rate

            # 床位性别限制（大多数为通用，少数为男/女）
            gender_restriction = random.choices(
                ['A', 'A', 'A', 'M', 'F'],
                weights=[0.7, 0.7, 0.7, 0.15, 0.15]
            )[0]

            # 护理级别上限（大多数为1-2级，少数为3级ICU）
            if dept["dept_type"] == "ICU":
                nursing_level_limit = random.choices([2, 3], weights=[0.3, 0.7])[0]
            else:
                nursing_level_limit = random.choices([1, 2, 3], weights=[0.6, 0.35, 0.05])[0]

            beds.append({
                "bed_id": bed_id,
                "dept_id": dept["dept_id"],
                "dept_name": dept["dept_name"],
                "dept_type": dept["dept_type"],
                "is_occupied": is_occupied,
                "gender_restriction": gender_restriction,
                "nursing_level_limit": nursing_level_limit,
            })

    return beds


def write_csv(beds: List[Dict], output_file: str):
    """写入CSV文件"""
    fieldnames = ["bed_id", "dept_id", "dept_name", "dept_type",
                   "is_occupied", "gender_restriction", "nursing_level_limit"]

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(beds)


def main():
    parser = argparse.ArgumentParser(description="科室空床状态生成器")
    parser.add_argument("--occupied-rate", type=float, default=0.75,
                      help="床位占用率（默认0.75）")
    parser.add_argument("--seed", type=int, help="随机种子（可重现）")
    parser.add_argument("--output", "-o", default="beds.csv", help="输出文件路径")

    args = parser.parse_args()

    beds = generate_bed_status(args.seed, args.occupied_rate)
    write_csv(beds, args.output)

    # 统计信息
    total_beds = len(beds)
    total_occupied = sum(1 for b in beds if b["is_occupied"])
    total_free = total_beds - total_occupied

    print(f"已生成 {len(beds)} 个床位数据，输出到: {args.output}")
    print(f"总床位: {total_beds}, 已占用: {total_occupied}, 空床: {total_free}")
    print(f"实际占用率: {total_occupied / total_beds:.2%}")


if __name__ == "__main__":
    main()
