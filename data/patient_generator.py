#!/usr/bin/env python3
"""
患者入院申请生成器 - 模拟患者入院申请数据

生成模拟患者入院申请数据（患者ID、性别、年龄、入院诊断、病情优先级[1-5]、
护理级别[1-3]、会诊科室需求、期望入住日期）。

生成 50-100 条模拟数据，支持 --seed 参数可重现。输出 CSV 格式。
"""

import argparse
import csv
import random
import sys
from datetime import datetime, timedelta
from typing import List, Dict


# 诊断列表（按科室分类）
DIAGNOSIS_BY_DEPT = {
    "心内科": ["急性心肌梗死", "心绞痛", "心力衰竭", "心律失常", "高血压危象"],
    "神经内科": ["脑梗死", "脑出血", "癫痫持续状态", "帕金森病", "偏头痛"],
    "呼吸内科": ["肺炎", "慢性阻塞性肺疾病", "支气管哮喘", "肺栓塞", "胸腔积液"],
    "消化内科": ["消化道出血", "急性胰腺炎", "肝硬化", "肠梗阻", "胃溃疡"],
    "内分泌科": ["糖尿病酮症酸中毒", "甲状腺功能亢进", "肾上腺危象"],
    "肾内科": ["急性肾损伤", "慢性肾病", "肾病综合征"],
    "血液科": ["急性白血病", "淋巴瘤", "再生障碍性贫血", "血小板减少症"],
    "风湿免疫科": ["系统性红斑狼疮", "类风湿关节炎", "干燥综合征"],
    "感染科": ["败血症", "病毒性肝炎", "结核病", "HIV感染"],
    "普外科": ["急性阑尾炎", "胆囊炎", "腹股沟疝", "甲状腺结节", "乳腺肿瘤"],
    "骨科": ["股骨骨折", "腰椎间盘突出", "膝关节损伤", "骨盆骨折"],
    "神经外科": ["颅脑损伤", "脑肿瘤", "脑血管畸形", "脊髓肿瘤"],
    "泌尿外科": ["肾结石", "前列腺增生", "膀胱肿瘤", "尿道损伤"],
    "心外科": ["先天性心脏病", "心脏瓣膜病", "主动脉夹层", "冠脉搭桥术后"],
    "胸外科": ["肺癌", "食管癌", "胸腺瘤", "气胸"],
    "妇产科": ["子宫肌瘤", "卵巢囊肿", "前置胎盘", "妊娠期高血压", "产后出血"],
    "儿科": ["支气管肺炎", "腹泻病", "高热惊厥", "肾病综合征", "先天性心脏病"],
    "ICU": ["多器官功能障碍", "脓毒症", "重度颅脑损伤", "急性呼吸窘迫综合征"],
    "肿瘤科": ["肺癌", "胃癌", "结直肠癌", "乳腺癌", "肝癌"],
    "康复科": ["脑卒中康复", "脊髓损伤康复", "骨折术后康复", "心肺康复"],
}


def get_random_diagnosis() -> tuple:
    """随机选择一个科室和诊断"""
    dept = random.choice(list(DIAGNOSIS_BY_DEPT.keys()))
    diagnosis = random.choice(DIAGNOSIS_BY_DEPT[dept])
    return dept, diagnosis


def get_nursing_level(diagnosis: str, age: int) -> int:
    """根据诊断和年龄确定护理级别"""
    # 危重患者（ICU级别）
    critical = ["多器官功能障碍", "脓毒症", "重度颅脑损伤", "急性呼吸窘迫综合征",
                "急性心肌梗死", "脑梗死", "脑出血", "癫痫持续状态", "急性肾损伤"]
    if diagnosis in critical:
        return 3
    
    # 严重患者（一级护理）
    severe = ["心力衰竭", "心律失常", "高血压危象", "急性胰腺炎", "肝硬化",
              "消化道出血", "急性白血病", "淋巴瘤", "系统性红斑狼疮", "肾结石",
              "前列腺增生", "股骨骨折", "腰椎间盘突出", "颅脑损伤", "脑肿瘤"]
    if diagnosis in severe or age > 75:
        return 2
    
    # 普通患者（二级护理）
    return 1


def generate_consult_depts(dept: str) -> List[str]:
    """生成会诊科室需求（可能跨科）"""
    all_depts = list(DIAGNOSIS_BY_DEPT.keys())
    all_depts.remove(dept)  # 移除本科室
    
    # 30%概率需要会诊
    if random.random() < 0.3:
        num_consult = random.randint(1, 2)
        return random.sample(all_depts, num_consult)
    return []


def generate_patient(patient_id: int, base_date: datetime) -> Dict:
    """生成单个患者数据"""
    gender = random.choice(["男", "女"])
    age = random.randint(1, 95)
    
    dept, diagnosis = get_random_diagnosis()
    nursing_level = get_nursing_level(diagnosis, age)
    consult_depts = generate_consult_depts(dept)
    
    # 病情优先级：1最高（最急），5最低
    # 根据诊断严重程度加权分布
    if nursing_level == 3:
        priority = random.choices([1, 2, 3], weights=[0.6, 0.3, 0.1])[0]
    elif nursing_level == 2:
        priority = random.choices([1, 2, 3, 4], weights=[0.2, 0.4, 0.3, 0.1])[0]
    else:
        priority = random.choices([2, 3, 4, 5], weights=[0.2, 0.4, 0.3, 0.1])[0]
    
    # 期望入住日期（未来1-7天内）
    expected_days = random.randint(1, 7)
    expected_date = base_date + timedelta(days=expected_days)
    
    return {
        "patient_id": f"P{patient_id:04d}",
        "gender": gender,
        "age": age,
        "dept": dept,
        "diagnosis": diagnosis,
        "priority": priority,
        "nursing_level": nursing_level,
        "consult_depts": "|".join(consult_depts) if consult_depts else "",
        "expected_date": expected_date.strftime("%Y-%m-%d"),
    }


def generate_patients(count: int, seed: int = None, base_date: datetime = None) -> List[Dict]:
    """生成多个患者数据"""
    if seed is not None:
        random.seed(seed)
    
    if base_date is None:
        base_date = datetime.now()
    
    patients = []
    for i in range(count):
        patient = generate_patient(i + 1, base_date)
        patients.append(patient)
    
    return patients


def write_csv(patients: List[Dict], output_file: str):
    """写入CSV文件"""
    fieldnames = ["patient_id", "gender", "age", "dept", "diagnosis", 
                 "priority", "nursing_level", "consult_depts", "expected_date"]
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(patients)


def main():
    parser = argparse.ArgumentParser(description="患者入院申请生成器")
    parser.add_argument("--count", type=int, default=50, help="生成患者数量（默认50）")
    parser.add_argument("--seed", type=int, help="随机种子（可重现）")
    parser.add_argument("--output", "-o", default="patients.csv", help="输出文件路径")
    parser.add_argument("--base-date", help="基准日期（YYYY-MM-DD格式）")
    
    args = parser.parse_args()
    
    base_date = datetime.now()
    if args.base_date:
        base_date = datetime.strptime(args.base_date, "%Y-%m-%d")
    
    patients = generate_patients(args.count, args.seed, base_date)
    write_csv(patients, args.output)
    
    print(f"已生成 {len(patients)} 条患者数据，输出到: {args.output}")
    
    # 输出统计信息
    priority_dist = {}
    nursing_dist = {}
    for p in patients:
        priority_dist[p["priority"]] = priority_dist.get(p["priority"], 0) + 1
        nursing_dist[p["nursing_level"]] = nursing_dist.get(p["nursing_level"], 0) + 1
    
    print("\n统计信息:")
    print(f"  病情优先级分布: {dict(sorted(priority_dist.items()))}")
    print(f"  护理级别分布: {dict(sorted(nursing_dist.items()))}")


if __name__ == "__main__":
    main()
