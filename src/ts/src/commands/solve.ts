/**
 * solve 子命令实现
 * 调用 Python 求解器并格式化输出
 */

import { Command } from 'commander';
import { spawn } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';
import {
  formatReportHeader,
  formatPatientLine,
  formatAllocationLine,
  formatPatientRecommendation,
  formatStatsSummary,
  Colors,
} from './colors';

interface Patient {
  patient_id: string;
  gender: string;
  age: number;
  diagnosis: string;
  priority: number;
  nursing_level: number;
  consult_depts: string[];
}

interface Allocation {
  patient_id: string;
  patient_info: Patient;
  bed_id: string;
  bed_info: any;
  dept_id: string;
  dept_name: string;
}

interface Solution {
  allocations: Allocation[];
  unassigned_patients: string[];
  summary: {
    total_patients: number;
    assigned: number;
    unassigned: number;
  };
}

interface SolveResult {
  solution: Solution | null;
  stats: {
    status: string;
    solve_time: number;
    objective_value?: number;
  };
}

export async function solve(options: any): Promise<void> {
  const {
    patients: patientsFile,
    beds: bedsFile,
    constraints: constraintsFile,
    solve_timeout: timeout,
    output: outputFile,
    format = 'text',
    verbose = false,
  } = options;

  if (verbose) {
    console.log(Colors.info(`加载患者数据: ${patientsFile}`));
    console.log(Colors.info(`加载床位数据: ${bedsFile}`));
    console.log(Colors.info(`加载约束配置: ${constraintsFile}`));
  }

  // 确定 Python 路径
  const pythonPath = process.env.PYTHON_PATH || 'python';

  // 调用 Python 求解器
  const result = await runPythonSolver(
    pythonPath,
    patientsFile,
    bedsFile,
    constraintsFile,
    parseInt(timeout, 10)
  );

  if (outputFile) {
    fs.writeFileSync(outputFile, result, 'utf-8');
    console.log(Colors.success(`结果已保存到: ${outputFile}`));
  } else {
    console.log(result);
  }
}

function runPythonSolver(
  pythonPath: string,
  patientsFile: string,
  bedsFile: string,
  constraintsFile: string,
  timeout: number
): Promise<string> {
  return new Promise((resolve, reject) => {
    const cliPath = path.join(__dirname, '..', '..', 'cli.py');

    // 检查 CLI 是否存在
    if (!fs.existsSync(cliPath)) {
      // 尝试从项目根目录
      const altPath = path.join(__dirname, '..', '..', '..', '..', '..', 'src', 'cli.py');
      if (fs.existsSync(altPath)) {
        // 使用 CLI 运行
        const child = spawn(pythonPath, [
          altPath,
          'solve',
          '--patients', patientsFile,
          '--beds', bedsFile,
          '--constraints', constraintsFile,
          '--solve_timeout', timeout.toString(),
          '--format', 'json',
        ]);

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
              resolve(formatSolutionResult(result));
            } catch {
              resolve(output);
            }
          } else {
            reject(new Error(`求解失败: ${errorOutput || output}`));
          }
        });
        return;
      }
    }

    // 直接调用 Python 模块
    const child = spawn(pythonPath, [
      '-m', 'src.cli',
      'solve',
      '--patients', patientsFile,
      '--beds', bedsFile,
      '--constraints', constraintsFile,
      '--solve_timeout', timeout.toString(),
      '--format', 'json',
    ], {
      cwd: path.join(__dirname, '..', '..'),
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
          resolve(formatSolutionResult(result));
        } catch {
          resolve(output);
        }
      } else {
        reject(new Error(`求解失败: ${errorOutput || output}`));
      }
    });

    child.on('error', (err) => {
      reject(err);
    });
  });
}

function formatSolutionResult(result: any): string {
  if (!result.allocations || result.allocations.length === 0) {
    return Colors.warning('无分配结果');
  }

  const lines: string[] = [];

  // 报告头
  lines.push(formatReportHeader());

  // 分配详情
  for (const alloc of result.allocations) {
    lines.push(formatAllocationLine(alloc.patient_info, alloc));
    if (alloc.patient_info.consult_depts?.length > 0) {
      lines.push(`  会诊需求: ${alloc.patient_info.consult_depts.join(', ')}`);
    }
  }

  return lines.join('\n');
}