# 住院床位多约束智能分配与跨科协调系统

将住院床位分配建模为 CP-SAT 多约束优化问题，基于 OR-Tools CP-SAT 求解器实现病情优先级、护理级别、科室会诊、性别约束等多约束条件下的智能床位分配推荐。护士扫码即可获得最优入住科室推荐，减少人工查找空床的跨科协调成本。

## 核心概念

### CP-SAT 床位分配模型

本项目将住院床位分配问题建模为 **CP-SAT（约束规划-可满足性理论）** 多约束优化问题：

- **决策变量**：每位患者分配到某科室的某床位（0/1 二值变量）
- **硬约束**：性别匹配、护理级别上限、会诊互斥（必须满足）
- **软约束**：病情优先级越高越优先入住、跨科会诊患者优先就近（优化目标）

### 为什么用 CP-SAT？

| 特点 | CP-SAT | 传统线性规划 |
|------|--------|--------------|
| 约束表达能力 | 支持逻辑约束、集合约束 | 线性约束 |
| 问题建模 | 更直观 | 较复杂 |
| 求解效率 | 对大规模组合问题效率高 | 对大规模问题较慢 |
| 无解时的解释 | 可解释冲突约束 | 难以解释 |

## 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                     用户交互层                               │
├──────────────────────┬──────────────────────────────────────┤
│   Python CLI         │        TypeScript/Node.js CLI + Web  │
│   (求解器核心)       │        (彩色报告 + Web 可视化)        │
├──────────────────────┴──────────────────────────────────────┤
│                     核心引擎层                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │ 数据模拟层   │  │ 约束建模引擎  │  │ CP-SAT 求解器 │   │
│  │ patient_     │  │ bed_         │  │ cp_model.     │   │
│  │ generator    │  │ allocation   │  │ CpSolver      │   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
├─────────────────────────────────────────────────────────────┤
│                     数据层                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │ 患者数据     │  │ 床位状态数据  │  │ 约束配置      │   │
│  │ CSV          │  │ CSV          │  │ JSON         │   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- OR-Tools 9.0+

### 安装

#### Python 求解器

```bash
cd bed-allocation-csp
pip install ortools pandas pytest
```

#### TypeScript CLI + Web

```bash
cd bed-allocation-csp
npm install
```

### 运行示例

#### 生成测试数据

```bash
# 生成患者数据（50人）
python -m data.patient_generator --count 50 --seed 42

# 生成床位状态数据
python -m data.bed_status_generator --occupied-rate 0.75

# 生成默认约束配置
python -m data.constraint_config_generator
```

#### Python CLI 求解

```bash
python -m src.cli --patients data/patients.csv --beds data/beds.csv --constraints data/constraints.json --solve_timeout 60
```

#### TypeScript CLI 求解

```bash
npx ts-node src/cli.ts solve --patients ../data/patients.csv --beds ../data/beds.csv
```

#### TypeScript CLI 交互模式

```bash
npx ts-node src/cli.ts interactive
```

#### 启动 Web 服务

```bash
cd web
npm run start
# 访问 http://localhost:3000
```

## CLI 使用说明

### Python CLI 子命令

```bash
python -m src.cli [子命令] [选项]
```

#### solve（求解）

```bash
python -m src.cli solve --patients data/patients.csv --beds data/beds.csv --constraints data/constraints.json
```

选项：
- `--patients`：患者数据文件路径
- `--beds`：床位数据文件路径
- `--constraints`：约束配置文件路径
- `--solve_timeout`：求解超时时间（秒），默认 60
- `--output`：输出文件路径
- `--format`：输出格式（json/table），默认 table
- `--verbose`：详细输出

#### batch（批量求解）

```bash
python -m src.cli batch --input-dir data/batch/ --output-dir results/
```

### TypeScript CLI 子命令

```bash
npx ts-node src/cli.ts [子命令] [选项]
```

#### solve（求解）

```bash
npx ts-node src/cli.ts solve --patients ../data/patients.csv --beds ../data/beds.csv
```

#### interactive（交互式扫码）

```bash
npx ts-node src/cli.ts interactive
# 输入患者ID → 系统查询 → 输出推荐科室+理由 → 护士确认/拒绝
```

#### status（床位状态）

```bash
npx ts-node src/cli.ts status
```

#### history（历史记录）

```bash
npx ts-node src/cli.ts history
```

## API 文档

Web 服务默认端口 **3000**。

### 床位状态 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/beds` | GET | 获取所有科室床位状态 |
| `/api/beds/:deptId` | GET | 获取指定科室床位详情 |

### 患者 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/patients/pending` | GET | 获取待分配患者列表 |

### 求解 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/solve` | POST | 执行床位分配求解 |

请求示例：

```json
{
  "patients": [
    {"patient_id": "P001", "gender": "M", "priority": 3, "nursing_level": 2}
  ],
  "timeout": 60
}
```

响应示例：

```json
{
  "status": "OPTIMAL",
  "allocations": [
    {"patient_id": "P001", "dept_id": "D003", "bed_id": "B012", "reason": "优先推荐：泌尿外科，护理级别匹配，会诊科室就近"}
  ],
  "statistics": {
    "solve_time": 0.23,
    "objective": 156.5
  }
}
```

## 约束配置说明

### 硬约束（必须满足）

1. **性别匹配**：男女患者不能混住同一病房
2. **护理级别上限**：每床位有最大护理级别限制
3. **会诊互斥**：需要同时会诊的科室不能为同一科室

### 软约束（优化目标）

1. **病情优先级**：优先级越高（数值越大）越优先分配
2. **就近原则**：有会诊需求的患者优先分配到会诊科室就近

### 约束配置示例（constraints.json）

```json
{
  "hard_constraints": {
    "gender_match": true,
    "nursing_level_limit": true,
    "consult_mutual_exclusion": true
  },
  "soft_constraints": {
    "priority_weight": 10.0,
    "proximity_weight": 5.0
  }
}
```

## 扩展方法

### 1. 添加新约束

在 `src/bed_allocation_model.py` 中添加新约束方法：

```python
def add_custom_constraint(self, model, variables):
    # 添加自定义约束逻辑
    pass
```

### 2. 添加新数据源

在 `src/data_loader.py` 中添加新数据加载器：

```python
class CustomLoader:
    def load(self, path):
        # 自定义数据加载逻辑
        pass
```

### 3. 多目标优化

使用 `src/bed_allocation_model.py` 中的多目标优化扩展：

```bash
python -m src.cli solve --multi-objective --objective1 distance --objective2 priority
```

## 项目结构

```
bed-allocation-csp/
├── src/                    # Python 源代码
│   ├── bed_allocation_model.py  # 约束模型
│   ├── bed_solver.py           # CP-SAT 求解器
│   ├── constraint_explainer.py # 冲突解释器
│   ├── recommendation_generator.py # 推荐理由生成
│   ├── data_loader.py        # 数据加载器
│   ├── cli.py               # CLI 入口
│   └── logger.py            # 日志系统
├── data/                   # 数据目录
│   ├── patient_generator.py      # 患者数据生成器
│   ├── bed_status_generator.py   # 床位状态生成器
│   ├── constraint_config_generator.py # 约束配置生成器
│   └── examples/            # 示例数据
├── web/                    # TypeScript Web
│   ├── src/
│   │   ├── index.ts        # Express 服务
│   │   └── routes/        # API 路由
│   └── public/            # 静态页面
├── tests/                 # Python 测试
└── scripts/               # 工具脚本
```

## 技术栈

- **Python**：OR-Tools CP-SAT、pandas、pytest
- **TypeScript/Node.js**：Express、chalk、commander
- **前端**：Vanilla JS + CSS

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |