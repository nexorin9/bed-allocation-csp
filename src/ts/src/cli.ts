/**
 * 床位分配 CLI 主入口
 * 支持子命令: solve, interactive, status, history
 */

import { Command } from 'commander';
import { solve } from './commands/solve';
import { interactive } from './commands/interactive';
import { status } from './commands/status';
import { history } from './commands/history';

const program = new Command();

program
  .name('bed-allocation-cli')
  .description('住院床位多约束智能分配与跨科协调系统 - CLI 彩色报告工具')
  .version('1.0.0');

// solve 子命令
program
  .command('solve')
  .description('执行床位分配求解')
  .requiredOption('--patients <file>', '患者数据文件 (CSV)')
  .requiredOption('--beds <file>', '床位数据文件 (CSV)')
  .requiredOption('--constraints <file>', '约束配置文件 (JSON)')
  .option('--solve_timeout <seconds>', '求解超时（秒）', '60')
  .option('--output <file>', '输出文件路径')
  .option('--format <format>', '输出格式 (text/json)', 'text')
  .option('--verbose', '详细输出')
  .action(solve);

// interactive 子命令
program
  .command('interactive')
  .description('交互式扫码模式')
  .requiredOption('--beds <file>', '床位数据文件 (CSV)')
  .requiredOption('--constraints <file>', '约束配置文件 (JSON)')
  .option('--patients <file>', '患者数据文件 (CSV，可选)',)
  .action(interactive);

// status 子命令
program
  .command('status')
  .description('查看床位状态')
  .requiredOption('--beds <file>', '床位数据文件 (CSV)')
  .action(status);

// history 子命令
program
  .command('history')
  .description('查看历史记录')
  .option('--limit <count>', '显示条数', '10')
  .action(history);

program.parse(process.argv);