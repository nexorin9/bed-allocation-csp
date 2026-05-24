/**
 * interactive 子命令实现
 * 交互式扫码模式
 */

import * as readline from 'readline';
import * as path from 'path';
import { Colors } from './colors';
import { callPythonSolver, formatFullReport, Patient } from './report_generator';

interface PatientData {
  patient_id: string;
  gender: string;
  age: number;
  diagnosis: string;
  priority: number;
  nursing_level: number;
  consult_depts: string[];
  expected_date?: string;
}

interface FeedbackRecord {
  patient_id: string;
  decision: 'accepted' | 'rejected';
  timestamp: string;
}

export async function interactive(options: any): Promise<void> {
  const { beds: bedsFile, constraints: constraintsFile, patients: patientsFile } = options;

  console.log(Colors.title('床位分配 - 交互式扫码模式'));
  console.log(Colors.divider);
  console.log('输入患者ID进行查询和分配，输入 quit 退出');
  console.log('');

  // 加载患者数据
  let patients: PatientData[] = [];
  if (patientsFile) {
    try {
      const fs = require('fs');
      const data = fs.readFileSync(patientsFile, 'utf-8');
      const lines = data.trim().split('\n');
      const headers = lines[0].split(',');

      for (let i = 1; i < lines.length; i++) {
        const values = lines[i].split(',');
        const patient: any = {};
        headers.forEach((h: string, idx: number) => {
          patient[h.trim()] = values[idx]?.trim() || '';
        });
        // 解析 consult_depts
        if (patient.consult_depts) {
          patient.consult_depts = patient.consult_depts.split('|').map((d: string) => d.trim()).filter((d: string) => d);
        } else {
          patient.consult_depts = [];
        }
        // 数字类型转换
        patient.age = parseInt(patient.age) || 0;
        patient.priority = parseInt(patient.priority) || 3;
        patient.nursing_level = parseInt(patient.nursing_level) || 1;
        patients.push(patient);
      }
      console.log(Colors.success(`已加载 ${patients.length} 条患者数据`));
      console.log('');
    } catch (e) {
      console.log(Colors.warning(`无法加载患者数据文件: ${patientsFile}`));
      console.log('');
    }
  }

  const feedbackRecords: FeedbackRecord[] = [];
  const feedbackFile = path.join(process.cwd(), 'feedback_history.json');

  const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout,
  });

  const question = (prompt: string): Promise<string> => {
    return new Promise((resolve) => {
      rl.question(prompt, (answer) => {
        resolve(answer);
      });
    });
  };

  // 保存反馈记录
  const saveFeedback = (record: FeedbackRecord) => {
    feedbackRecords.push(record);
    try {
      const fs = require('fs');
      fs.writeFileSync(feedbackFile, JSON.stringify(feedbackRecords, null, 2), 'utf-8');
    } catch (e) {
      // 忽略保存错误
    }
  };

  try {
    while (true) {
      const patientId = await question('患者ID: ');

      if (patientId.toLowerCase() === 'quit' || patientId.toLowerCase() === 'q') {
        console.log(Colors.success('退出交互模式'));
        break;
      }

      if (!patientId.trim()) {
        continue;
      }

      // 查找患者
      const patient = patients.find((p) => p.patient_id === patientId.trim());

      if (!patient) {
        console.log(Colors.warning(`未找到患者: ${patientId}`));
        console.log('');
        continue;
      }

      console.log(Colors.info(`找到患者 ${patientId}:`));
      console.log(`  性别: ${patient.gender} | 年龄: ${patient.age}`);
      console.log(`  诊断: ${patient.diagnosis}`);
      console.log(`  优先级: ${patient.priority} | 护理级别: ${patient.nursing_level}级`);
      if (patient.consult_depts && patient.consult_depts.length > 0) {
        console.log(`  会诊科室: ${patient.consult_depts.join(', ')}`);
      }
      console.log('');

      // 检查是否有床位数据和约束配置
      if (!bedsFile || !constraintsFile) {
        console.log(Colors.warning('缺少床位数据或约束配置文件，无法进行求解'));
        console.log('');
        continue;
      }

      // 创建临时单患者CSV文件
      const tempDir = path.join(process.cwd(), 'data', 'tmp');
      const fs = require('fs');
      if (!fs.existsSync(tempDir)) {
        fs.mkdirSync(tempDir, { recursive: true });
      }

      const tempPatientFile = path.join(tempDir, `temp_patient_${Date.now()}.csv`);
      const csvHeader = 'patient_id,gender,age,dept,diagnosis,priority,nursing_level,consult_depts,expected_date';
      const csvRow = [
        patient.patient_id,
        patient.gender,
        patient.age,
        patient.dept || '',
        patient.diagnosis,
        patient.priority,
        patient.nursing_level,
        (patient.consult_depts || []).join('|'),
        patient.expected_date || new Date().toISOString().split('T')[0],
      ].join(',');
      fs.writeFileSync(tempPatientFile, `${csvHeader}\n${csvRow}`, 'utf-8');

      try {
        console.log(Colors.info('正在求解推荐方案...'));
        console.log('');

        // 调用 Python 求解器
        const result = await callPythonSolver(
          'python',
          tempPatientFile,
          bedsFile,
          constraintsFile,
          60
        );

        if (result.solution && result.solution.allocations && result.solution.allocations.length > 0) {
          const alloc = result.solution.allocations[0];
          console.log(Colors.successBold('【推荐方案】'));
          console.log(`  推荐科室: ${Colors.deptBold(alloc.dept_name)}`);
          console.log(`  推荐床位: ${alloc.bed_id}`);
          if (alloc.score !== undefined) {
            console.log(`  推荐评分: ${Colors.score(alloc.score)}`);
          }
          if (alloc.reason) {
            console.log(`  推荐理由: ${alloc.reason}`);
          }
          console.log('');

          // 护士确认/拒绝
          const confirm = await question('确认分配? (y/n): ');

          if (confirm.toLowerCase() === 'y' || confirm.toLowerCase() === 'yes') {
            console.log(Colors.success('已确认分配'));
            saveFeedback({
              patient_id: patientId,
              decision: 'accepted',
              timestamp: new Date().toISOString(),
            });
          } else {
            console.log(Colors.warning('已拒绝分配'));
            console.log(Colors.info('请手动安排床位'));
            saveFeedback({
              patient_id: patientId,
              decision: 'rejected',
              timestamp: new Date().toISOString(),
            });
          }
        } else {
          console.log(Colors.warning('无法为该患者分配床位'));
          if (result.solution && result.solution.unassigned_patients &&
              result.solution.unassigned_patients.length > 0) {
            console.log(Colors.warning(`未分配患者: ${result.solution.unassigned_patients.join(', ')}`));
          }
          saveFeedback({
            patient_id: patientId,
            decision: 'rejected',
            timestamp: new Date().toISOString(),
          });
        }

        if (result.stats) {
          console.log('');
          console.log(Colors.info(`求解状态: ${result.stats.status}`));
          console.log(Colors.info(`求解时间: ${result.stats.solve_time.toFixed(2)}s`));
        }

      } catch (e: any) {
        console.log(Colors.error(`求解失败: ${e.message}`));
      } finally {
        // 清理临时文件
        try {
          fs.unlinkSync(tempPatientFile);
        } catch (e) {
          // 忽略
        }
      }

      console.log('');
    }

    if (feedbackRecords.length > 0) {
      console.log(Colors.info(`已保存 ${feedbackRecords.length} 条反馈记录到: ${feedbackFile}`));
    }

  } catch (e) {
    // Ctrl+C
  } finally {
    rl.close();
  }
}