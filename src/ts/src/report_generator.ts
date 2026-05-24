/**
 * 彩色报告生成器
 * 调用 Python 求解器获取结果，格式化输出
 */

import { spawn } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';
import {
  Colors,
  formatReportHeader,
  formatPatientRecommendation,
  formatStatsSummary,
} from './colors';

export interface Patient {
  patient_id: string;
  gender: string;
  age: number;
  diagnosis: string;
  priority: number;
  nursing_level: number;
  consult_depts: string[];
  expected_date?: string;
}

export interface BedInfo {
  bed_id: string;
  dept_id: string;
  dept_name: string;
  is_occupied: boolean;
  gender_restriction: string;
  nursing_level_limit: number;
}

export interface Allocation {
  patient_id: string;
  patient_info: Patient;
  bed_id: string;
  bed_info: BedInfo;
  dept_id: string;
  dept_name: string;
  score?: number;
  reason?: string;
}

export interface SolveResult {
  allocations: Allocation[];
  unassigned_patients: string[];
  summary: {
    total_patients: number;
    assigned: number;
    unassigned: number;
  };
}

export interface SolveResponse {
  solution: SolveResult | null;
  stats: {
    status: string;
    solve_time: number;
    objective_value?: number;
  };
}

/**
 * 调用 Python 求解器并返回结构化结果
 */
export function callPythonSolver(
  pythonPath: string,
  patientsFile: string,
  bedsFile: string,
  constraintsFile: string,
  timeout: number
): Promise<SolveResponse> {
  return new Promise((resolve, reject) => {
    const projectRoot = path.join(__dirname, '..', '..');
    const cliPath = path.join(projectRoot, 'src', 'cli.py');

    const child = spawn(pythonPath, [
      cliPath,
      'solve',
      '--patients', patientsFile,
      '--beds', bedsFile,
      '--constraints', constraintsFile,
      '--solve_timeout', timeout.toString(),
      '--format', 'json',
    ], {
      cwd: projectRoot,
    });

    let output = '';
    let errorOutput = '';

    child.stdout.on('data', (data) => {
      output += data.toString();
    });

    child.stderr.on('data', (data) => {
      errorOutput += data.toString();
    });

    child.on('close', (code) => {
      if (code === 0) {
        try {
          const result = JSON.parse(output);
          resolve(result);
        } catch (e) {
          reject(new Error(`JSON 解析失败: ${output}`));
        }
      } else {
        reject(new Error(`求解失败 (code ${code}): ${errorOutput || output}`));
      }
    });

    child.on('error', (err) => {
      reject(err);
    });
  });
}

/**
 * 格式化分配表输出
 */
export function formatAllocationTable(allocations: Allocation[]): string {
  if (!allocations || allocations.length === 0) {
    return Colors.warning('暂无分配记录');
  }

  const lines: string[] = [];
  lines.push(Colors.dividerBold);
  lines.push(Colors.title('【分配明细】'));
  lines.push(Colors.dividerBold);
  lines.push(
    `${'患者ID'.padEnd(12)} ${'性别'.padEnd(6)} ${'年龄'.padEnd(6)} ${'优先级'.padEnd(8)} ${'分配科室'.padEnd(15)} ${'床位'.padEnd(10)} ${'评分'.padEnd(8)}`
  );
  lines.push(Colors.divider);

  for (const alloc of allocations) {
    const p = alloc.patient_info;
    lines.push(
      `${p.patient_id.padEnd(12)} ${p.gender.padEnd(6)} ${p.age.toString().padEnd(6)} ` +
      `${p.priority.toString().padEnd(8)} ${alloc.dept_name.padEnd(15)} ${alloc.bed_id.padEnd(10)} ` +
      `${Colors.score(alloc.score || 0).padEnd(8)}`
    );
  }

  return lines.join('\n');
}

/**
 * 格式化科室床位状态
 */
export function formatBedStatus(beds: BedInfo[]): string {
  const deptStats: Record<string, any> = {};

  for (const bed of beds) {
    if (!deptStats[bed.dept_id]) {
      deptStats[bed.dept_id] = {
        name: bed.dept_name,
        total: 0,
        occupied: 0,
        free: 0,
      };
    }
    deptStats[bed.dept_id].total += 1;
    if (bed.is_occupied) {
      deptStats[bed.dept_id].occupied += 1;
    } else {
      deptStats[bed.dept_id].free += 1;
    }
  }

  const lines: string[] = [];
  lines.push(Colors.dividerBold);
  lines.push(Colors.title('【科室床位状态】'));
  lines.push(Colors.dividerBold);
  lines.push(
    `${'科室ID'.padEnd(10)} ${'科室名称'.padEnd(15)} ${'总床位'.padEnd(8)} ${'已占'.padEnd(6)} ${'空床'.padEnd(6)}`
  );
  lines.push(Colors.divider);

  let totalBeds = 0;
  let totalOccupied = 0;
  let totalFree = 0;

  for (const [deptId, stats] of Object.entries(deptStats)) {
    totalBeds += stats.total;
    totalOccupied += stats.occupied;
    totalFree += stats.free;

    lines.push(
      `${deptId.padEnd(10)} ${stats.name.padEnd(15)} ${stats.total.toString().padEnd(8)} ` +
      `${Colors.warning(stats.occupied.toString()).padEnd(6)} ` +
      `${Colors.success(stats.free.toString()).padEnd(6)}`
    );
  }

  lines.push(Colors.divider);
  lines.push(
    `${'合计'.padEnd(10)} ${''.padEnd(15)} ${Colors.infoBold(totalBeds.toString()).padEnd(8)} ` +
    `${Colors.warning(totalOccupied.toString()).padEnd(6)} ` +
    `${Colors.successBold(totalFree.toString()).padEnd(6)}`
  );

  return lines.join('\n');
}

/**
 * 格式化求解统计
 */
export function formatSolveStats(stats: SolveResponse['stats']): string {
  const lines: string[] = [];
  lines.push(Colors.dividerBold);
  lines.push(Colors.title('【求解统计】'));
  lines.push(Colors.dividerBold);
  lines.push(`  状态: ${stats.status === 'OPTIMAL' ? Colors.success('已找到最优解') : Colors.warning(stats.status)}`);
  lines.push(`  求解时间: ${Colors.info(`${stats.solve_time.toFixed(2)}s`)}`);
  if (stats.objective_value !== undefined) {
    lines.push(`  目标值: ${Colors.score(stats.objective_value)}`);
  }
  return lines.join('\n');
}

/**
 * 格式化完整推荐报告
 */
export function formatFullReport(response: SolveResponse): string {
  const lines: string[] = [];

  lines.push(formatReportHeader());

  if (response.solution && response.solution.allocations.length > 0) {
    // 分配详情
    lines.push(formatAllocationTable(response.solution.allocations));
    lines.push('');

    // 每个患者推荐理由
    for (let i = 0; i < response.solution.allocations.length; i++) {
      const alloc = response.solution.allocations[i];
      const patient = alloc.patient_info;
      lines.push(
        formatPatientRecommendation(
          i + 1,
          patient,
          alloc,
          alloc.score || 0,
          alloc.reason || '符合分配条件'
        )
      );
      lines.push('');
    }

    // 未分配患者
    if (response.solution.unassigned_patients.length > 0) {
      lines.push(Colors.warning(`未分配患者: ${response.solution.unassigned_patients.join(', ')}`));
      lines.push('');
    }
  } else {
    lines.push(Colors.warning('无分配结果'));
    lines.push('');
  }

  // 统计信息
  lines.push(formatSolveStats(response.stats));

  return lines.join('\n');
}

/**
 * 生成报告并可选保存到文件
 */
export async function generateReport(
  patientsFile: string,
  bedsFile: string,
  constraintsFile: string,
  options: {
    pythonPath?: string;
    timeout?: number;
    outputFile?: string;
    verbose?: boolean;
  } = {}
): Promise<string> {
  const {
    pythonPath = 'python',
    timeout = 60,
    outputFile,
    verbose = false,
  } = options;

  if (verbose) {
    console.log(Colors.info('开始求解...'));
  }

  const response = await callPythonSolver(
    pythonPath,
    patientsFile,
    bedsFile,
    constraintsFile,
    timeout
  );

  const report = formatFullReport(response);

  if (outputFile) {
    fs.writeFileSync(outputFile, report, 'utf-8');
    return Colors.success(`报告已保存到: ${outputFile}`);
  }

  return report;
}