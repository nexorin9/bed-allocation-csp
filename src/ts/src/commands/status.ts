/**
 * status 子命令实现
 * 查看床位状态
 */

import * as fs from 'fs';
import * as csv from 'csv-parse';
import { Colors } from './colors';

interface BedRecord {
  bed_id: string;
  dept_id: string;
  dept_name: string;
  dept_type: string;
  is_occupied: string;
  gender_restriction: string;
  nursing_level_limit: string;
}

export async function status(options: any): Promise<void> {
  const { beds: bedsFile } = options;

  if (!fs.existsSync(bedsFile)) {
    console.log(Colors.error(`文件不存在: ${bedsFile}`));
    return;
  }

  const fileContent = fs.readFileSync(bedsFile, 'utf-8');

  return new Promise((resolve, reject) => {
    csv.parse(fileContent, { columns: true }, (err, records: BedRecord[]) => {
      if (err) {
        console.log(Colors.error(`CSV 解析错误: ${err.message}`));
        reject(err);
        return;
      }

      // 按科室汇总
      const deptStats: Record<string, any> = {};

      for (const bed of records) {
        if (!deptStats[bed.dept_id]) {
          deptStats[bed.dept_id] = {
            name: bed.dept_name,
            type: bed.dept_type,
            total: 0,
            occupied: 0,
            free: 0,
            gender_restricted: { M: 0, F: 0, A: 0 },
          };
        }

        deptStats[bed.dept_id].total += 1;
        if (bed.is_occupied === 'true' || bed.is_occupied === '1') {
          deptStats[bed.dept_id].occupied += 1;
        } else {
          deptStats[bed.dept_id].free += 1;
        }

        const restriction = bed.gender_restriction || 'A';
        if (!deptStats[bed.dept_id].gender_restricted[restriction]) {
          deptStats[bed.dept_id].gender_restricted[restriction] = 0;
        }
        deptStats[bed.dept_id].gender_restricted[restriction] += 1;
      }

      // 输出
      console.log(Colors.title('科室床位状态'));
      console.log(Colors.divider);
      console.log(
        `${'科室ID'.padEnd(10)} ${'科室名称'.padEnd(15)} ${'总床位'.padEnd(8)} ${'已占'.padEnd(6)} ${'空床'.padEnd(6)} ${'男床'.padEnd(6)} ${'女床'.padEnd(6)} ${'通用'.padEnd(6)}`
      );
      console.log(Colors.divider);

      let totalBeds = 0;
      let totalOccupied = 0;
      let totalFree = 0;

      for (const [deptId, stats] of Object.entries(deptStats)) {
        totalBeds += stats.total;
        totalOccupied += stats.occupied;
        totalFree += stats.free;

        console.log(
          `${deptId.padEnd(10)} ${stats.name.padEnd(15)} ${stats.total.toString().padEnd(8)} ` +
          `${stats.occupied.toString().padEnd(6)} ${Colors.success(stats.free.toString()).padEnd(6)} ` +
          `${stats.gender_restricted.M.toString().padEnd(6)} ` +
          `${stats.gender_restricted.F.toString().padEnd(6)} ` +
          `${stats.gender_restricted.A.toString().padEnd(6)}`
        );
      }

      console.log(Colors.divider);
      console.log(
        `${'合计'.padEnd(10)} ${''.padEnd(15)} ${Colors.infoBold(totalBeds.toString()).padEnd(8)} ` +
        `${Colors.warning(totalOccupied.toString()).padEnd(6)} ` +
        `${Colors.successBold(totalFree.toString()).padEnd(6)}`
      );

      resolve();
    });
  });
}