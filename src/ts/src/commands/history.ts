/**
 * history 子命令实现
 * 查看历史记录
 */

import { Colors } from './colors';

export async function history(options: any): Promise<void> {
  const { limit = 10 } = options;

  console.log(Colors.title('求解历史记录'));
  console.log(Colors.divider);
  console.log(Colors.warning('（历史记录功能开发中...）'));
  console.log('');
  console.log(Colors.info(`显示最近 ${limit} 条记录`));
}