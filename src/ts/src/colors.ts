/**
 * 彩色输出工具
 * 提供终端彩色输出支持
 */

import chalk from 'chalk';

export const Colors = {
  // 成功（绿色）
  success: chalk.green,
  successBold: chalk.green.bold,

  // 警告（黄色）
  warning: chalk.yellow,
  warningBold: chalk.yellow.bold,

  // 错误（红色）
  error: chalk.red,
  errorBold: chalk.red.bold,

  // 信息（蓝色）
  info: chalk.blue,
  infoBold: chalk.blue.bold,

  // 高亮标题
  title: chalk.bold.cyan,
  titleAlt: chalk.bold.blue,

  // 患者信息
  patient: chalk.cyan,
  patientHigh: chalk.cyan.bold,

  // 科室信息
  dept: chalk.magenta,
  deptBold: chalk.magenta.bold,

  // 优先级颜色（1=红，2=橙，3=黄，4=绿，5=灰）
  priority: (p: number) => {
    const colors = {
      1: chalk.red.bold,
      2: chalk.yellow.bold,
      3: chalk.yellow,
      4: chalk.green,
      5: chalk.gray,
    };
    return (colors[p] || chalk.white)(`优先级${p}`);
  },

  // 护理级别颜色
  nursingLevel: (level: number) => {
    const colors = {
      1: chalk.white,
      2: chalk.yellow,
      3: chalk.red.bold,
    };
    return (colors[level] || chalk.white)(`${level}级护理`);
  },

  // 评分颜色
  score: (s: number) => {
    if (s >= 40) return chalk.green.bold(`${s.toFixed(1)}`);
    if (s >= 25) return chalk.yellow(`${s.toFixed(1)}`);
    return chalk.gray(`${s.toFixed(1)}`);
  },

  // 分隔线
  divider: chalk.gray('─'.repeat(60)),
  dividerBold: chalk.gray.bold('─'.repeat(60)),

  // 重置
  reset: chalk.reset,
};

// 格式化患者行
export function formatPatientLine(patient: any): string {
  const parts = [
    Colors.patient(`患者: ${patient.patient_id}`),
    `性别: ${patient.gender}`,
    `年龄: ${patient.age}`,
    Colors.priority(patient.priority),
    Colors.nursingLevel(patient.nursing_level),
  ];
  return parts.join(' | ');
}

// 格式化分配行
export function formatAllocationLine(patient: any, allocation: any): string {
  return [
    formatPatientLine(patient),
    Colors.successBold(' → '),
    Colors.deptBold(`分配至: ${allocation.dept_name}`),
    `(床位: ${allocation.bed_id})`,
  ].join(' ');
}

// 格式化推荐报告头
export function formatReportHeader(): string {
  return [
    '',
    Colors.dividerBold,
    Colors.title('【床位分配推荐报告】'),
    Colors.dividerBold,
    '',
  ].join('\n');
}

// 格式化单个患者推荐
export function formatPatientRecommendation(index: number, patient: any, alloc: any, score: number, reason: string): string {
  return [
    Colors.divider,
    `${Colors.patientHigh(`【患者 ${index}】`)} ${patient.patient_id}`,
    `  性别: ${patient.gender} | 年龄: ${patient.age} | ${Colors.priority(patient.priority)}`,
    `  诊断: ${patient.diagnosis}`,
    `  护理级别: ${Colors.nursingLevel(patient.nursing_level)}`,
    patient.consult_depts?.length > 0
      ? `  会诊科室: ${patient.consult_depts.join(', ')}`
      : '',
    '',
    `  ${Colors.successBold('→')} ${Colors.successBold('推荐科室:')} ${Colors.deptBold(alloc.dept_name)}`,
    `  ${Colors.successBold('→')} ${Colors.successBold('床位:')} ${alloc.bed_id}`,
    `  ${Colors.successBold('→')} ${Colors.successBold('评分:')} ${Colors.score(score)}`,
    '',
    `  ${Colors.info('推荐理由:')} ${reason}`,
  ]
    .filter((line) => line !== '')
    .join('\n');
}

// 格式化统计摘要
export function formatStatsSummary(total: number, avgScore: number, maxScore: number, minScore: number): string {
  return [
    Colors.dividerBold,
    Colors.title('【统计摘要】'),
    `  总患者数: ${Colors.patient(total.toString())}`,
    `  平均评分: ${Colors.score(avgScore)}`,
    `  最高评分: ${Colors.score(maxScore)}`,
    `  最低评分: ${Colors.score(minScore)}`,
    Colors.dividerBold,
  ].join('\n');
}