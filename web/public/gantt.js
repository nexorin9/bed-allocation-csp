/**
 * 床位分配甘特图可视化
 * X轴: 科室（行）
 * Y轴: 床位号（列）
 * 每个分配的患者显示为彩色条（按优先级着色）
 * 鼠标悬停显示患者详情+推荐理由
 */

const PRIORITY_COLORS = {
  1: '#4caf50',  // 危急 - 绿色
  2: '#8bc34a',  // 较重 - 浅绿
  3: '#ffeb3b',  // 普通 - 黄色
  4: '#ff9800',  // 较轻 - 橙色
  5: '#9e9e9e',  // 观察 - 灰色
};

const PRIORITY_NAMES = {
  1: '危急',
  2: '较重',
  3: '普通',
  4: '较轻',
  5: '观察',
};

class GanttChart {
  constructor() {
    this.beds = [];
    this.departments = [];
    this.assignments = []; // { patient_id, patient_name, dept_id, bed_id, priority, reason, ... }
    this.tooltip = document.getElementById('tooltip');
    this.container = document.getElementById('gantt-content');
  }

  async loadData() {
    try {
      // 获取床位数据
      const bedsRes = await fetch('/api/beds');
      const bedsData = await bedsRes.json();

      if (!bedsData.success || !bedsData.data) {
        this.showNoData('无法加载床位数据');
        return false;
      }

      this.departments = bedsData.data;
      this.beds = bedsData.data;

      // 获取求解结果（最后一次的分配方案）
      // 尝试从 localStorage 获取或调用求解器
      let assignments = [];
      try {
        const solveRes = await fetch('/api/solve', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            patients_file: 'data/test_patients.csv',
            beds_file: 'data/test_beds.csv',
            constraints_file: 'data/test_constraints.json',
            timeout: 30
          })
        });

        if (solveRes.ok) {
          const solveData = await solveRes.json();
          if (solveData.success && solveData.data) {
            assignments = this.parseAssignments(solveData.data);
          }
        }
      } catch (e) {
        console.warn('求解器调用失败，尝试加载模拟数据:', e);
        // 使用模拟数据进行演示
        assignments = this.generateMockAssignments();
      }

      this.assignments = assignments;
      return true;
    } catch (error) {
      console.error('加载甘特图数据失败:', error);
      this.showNoData('数据加载失败: ' + error.message);
      return false;
    }
  }

  parseAssignments(solveData) {
    const assignments = [];

    // 解析分配结果 - 从 solveData 结构中提取
    if (solveData.assignments && Array.isArray(solveData.assignments)) {
      solveData.assignments.forEach(a => {
        assignments.push({
          patient_id: a.patient_id || a.patient?.patient_id,
          patient_name: a.patient_name || a.patient?.name || a.patient_id,
          gender: a.gender || a.patient?.gender,
          age: a.age || a.patient?.age,
          diagnosis: a.diagnosis || a.patient?.diagnosis,
          dept_id: a.dept_id || a.assigned_dept,
          dept_name: a.dept_name || a.assigned_dept_name,
          bed_id: a.bed_id || a.assigned_bed,
          priority: parseInt(a.priority || a.patient?.priority || 3, 10),
          nursing_level: a.nursing_level || a.patient?.nursing_level,
          consult_depts: a.consult_depts || a.patient?.consult_depts,
          reason: a.reason || a.recommendation_reason || '',
          score: a.score || 0
        });
      });
    }

    return assignments;
  }

  generateMockAssignments() {
    // 生成模拟分配数据用于演示
    const mockAssignments = [];
    const depts = this.departments.slice(0, 4); // 取前4个科室
    let patientId = 1001;

    depts.forEach((dept, deptIdx) => {
      const numBeds = Math.min(Math.floor(dept.free / 2) + 1, 3);
      for (let i = 0; i < numBeds; i++) {
        const priority = (deptIdx % 5) + 1;
        mockAssignments.push({
          patient_id: `P${patientId++}`,
          patient_name: `患者${patientId - 1001}`,
          gender: patientId % 2 === 0 ? '男' : '女',
          age: 30 + (patientId % 50),
          diagnosis: ['肺炎', '胆结石', '阑尾炎', '骨折', '心肌炎'][patientId % 5],
          dept_id: dept.dept_id,
          dept_name: dept.dept_name,
          bed_id: `${dept.dept_id}-BED${i + 1}`,
          priority: priority,
          nursing_level: (priority % 3) + 1,
          consult_depts: priority > 2 ? '' : '心内科',
          reason: `优先收治${PRIORITY_NAMES[priority]}患者，科室${dept.dept_name}具备相应专科能力`,
          score: 85 + (priority * 2)
        });
      }
    });

    return mockAssignments;
  }

  render() {
    if (this.departments.length === 0) {
      this.showNoData('暂无科室数据');
      return;
    }

    // 计算 SVG 尺寸
    const DEPT_ROW_HEIGHT = 80;
    const BED_COLUMN_WIDTH = 100;
    const HEADER_HEIGHT = 50;
    const DEPT_LABEL_WIDTH = 140;

    const numBedsPerRow = 6; // 每行显示的床位数量上限
    const width = DEPT_LABEL_WIDTH + numBedsPerRow * BED_COLUMN_WIDTH + 40;
    const height = HEADER_HEIGHT + this.departments.length * DEPT_ROW_HEIGHT + 40;

    let svg = `
      <svg class="gantt-svg" viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="1" dy="1" stdDeviation="2" flood-opacity="0.2"/>
          </filter>
        </defs>

        <!-- 背景 -->
        <rect x="0" y="0" width="${width}" height="${height}" fill="#fafafa"/>

        <!-- 表头 -->
        <rect x="0" y="0" width="${width}" height="${HEADER_HEIGHT}" fill="#f0f4f8"/>
        <line x1="0" y1="${HEADER_HEIGHT}" x2="${width}" y2="${HEADER_HEIGHT}" stroke="#ddd"/>

        <!-- 科室列标题 -->
        <text x="${DEPT_LABEL_WIDTH / 2}" y="${HEADER_HEIGHT / 2 + 5}"
              text-anchor="middle" fill="#333" font-weight="600" font-size="13">科室/床位</text>

        <!-- 床位列标题 -->
        ${Array.from({ length: numBedsPerRow }, (_, i) => `
          <text x="${DEPT_LABEL_WIDTH + i * BED_COLUMN_WIDTH + BED_COLUMN_WIDTH / 2}"
                y="${HEADER_HEIGHT / 2 + 5}"
                text-anchor="middle" fill="#333" font-weight="600" font-size="12">
            床位 ${i + 1}
          </text>
          <line x1="${DEPT_LABEL_WIDTH + i * BED_COLUMN_WIDTH}"
                y1="0" x2="${DEPT_LABEL_WIDTH + i * BED_COLUMN_WIDTH}"
                y2="${height}" stroke="#eee"/>
        `).join('')}

        <line x1="${DEPT_LABEL_WIDTH}" y1="0" x2="${DEPT_LABEL_WIDTH}"
              y2="${height}" stroke="#ccc"/>
    `;

    // 渲染每一行（每个科室）
    this.departments.forEach((dept, deptIdx) => {
      const y = HEADER_HEIGHT + deptIdx * DEPT_ROW_HEIGHT;
      const deptColor = deptIdx % 2 === 0 ? '#fff' : '#f8fafc';

      // 科室行背景
      svg += `<rect x="0" y="${y}" width="${width}" height="${DEPT_ROW_HEIGHT}" fill="${deptColor}"/>`;

      // 科室名称标签
      svg += `
        <text x="${DEPT_LABEL_WIDTH / 2}" y="${y + DEPT_ROW_HEIGHT / 2}"
              text-anchor="middle" fill="#333" font-size="12" font-weight="500">
          ${dept.dept_name}
        </text>
        <text x="${DEPT_LABEL_WIDTH / 2}" y="${y + DEPT_ROW_HEIGHT / 2 + 14}"
              text-anchor="middle" fill="#888" font-size="10">
          空:${dept.free} 总:${dept.total_beds}
        </text>
      `;

      // 科室分隔线
      svg += `<line x1="0" y1="${y + DEPT_ROW_HEIGHT}" x2="${width}"
                   y2="${y + DEPT_ROW_HEIGHT}" stroke="#ddd"/>`;
      svg += `<line x1="${DEPT_LABEL_WIDTH}" y1="${y}" x2="${DEPT_LABEL_WIDTH}"
                   y2="${y + DEPT_ROW_HEIGHT}" stroke="#ccc"/>`;

      // 为该科室生成床位条
      // 根据空闲床位数显示空闲条或分配条
      const assignmentsInDept = this.assignments.filter(a => a.dept_id === dept.dept_id);

      for (let bedIdx = 0; bedIdx < numBedsPerRow; bedIdx++) {
        const x = DEPT_LABEL_WIDTH + bedIdx * BED_COLUMN_WIDTH;
        const bedX = x + 4;
        const bedW = BED_COLUMN_WIDTH - 8;
        const bedY = y + 12;
        const bedH = DEPT_ROW_HEIGHT - 24;

        const assignment = assignmentsInDept[bedIdx];

        if (assignment) {
          // 有分配的床位 - 显示彩色分配条
          const color = PRIORITY_COLORS[assignment.priority] || '#9e9e9e';
          const tooltipData = assignment;

          svg += `
            <g class="gantt-row" data-tooltip='${JSON.stringify(tooltipData).replace(/'/g, "&apos;")}'>
              <rect class="bar" x="${bedX}" y="${bedY}" width="${bedW}" height="${bedH}"
                    fill="${color}" filter="url(#shadow)"
                    rx="4" ry="4"/>
              <text x="${x + BED_COLUMN_WIDTH / 2}" y="${y + DEPT_ROW_HEIGHT / 2 + 4}"
                    text-anchor="middle" fill="#fff" font-size="11" font-weight="500">
                ${assignment.patient_id}
              </text>
            </g>
          `;
        } else if (bedIdx < dept.free) {
          // 空闲床位 - 显示淡色空条
          svg += `
            <g class="gantt-row">
              <rect class="bar" x="${bedX}" y="${bedY}" width="${bedW}" height="${bedH}"
                    fill="#e3f2fd" stroke="#b3d9ff" stroke-width="1"
                    rx="3" ry="3"/>
              <text x="${x + BED_COLUMN_WIDTH / 2}" y="${y + DEPT_ROW_HEIGHT / 2 + 4}"
                    text-anchor="middle" fill="#90caf9" font-size="10">
                空闲
              </text>
            </g>
          `;
        } else {
          // 占用或不存在 - 显示灰色
          svg += `
            <g class="gantt-row">
              <rect class="bar" x="${bedX}" y="${bedY}" width="${bedW}" height="${bedH}"
                    fill="#f5f5f5" stroke="#e0e0e0" stroke-width="1"
                    rx="3" ry="3"/>
            </g>
          `;
        }
      }
    });

    svg += '</svg>';

    this.container.innerHTML = svg;

    // 绑定悬停事件
    this.container.querySelectorAll('.gantt-row').forEach(row => {
      row.addEventListener('mouseenter', (e) => this.showTooltip(e, row));
      row.addEventListener('mousemove', (e) => this.moveTooltip(e));
      row.addEventListener('mouseleave', () => this.hideTooltip());
    });
  }

  showTooltip(event, row) {
    try {
      const dataStr = row.getAttribute('data-tooltip');
      if (!dataStr) return;

      const data = JSON.parse(dataStr.replace(/&apos;/g, "'"));

      const tooltip = this.tooltip;
      tooltip.innerHTML = `
        <div class="tooltip-title">${data.patient_id} - ${data.patient_name || '患者'}</div>
        <div class="tooltip-row">
          <span class="tooltip-label">性别/年龄:</span>
          <span class="tooltip-value">${data.gender || '-'} / ${data.age || '-'}</span>
        </div>
        <div class="tooltip-row">
          <span class="tooltip-label">诊断:</span>
          <span class="tooltip-value">${data.diagnosis || '-'}</span>
        </div>
        <div class="tooltip-row">
          <span class="tooltip-label">入住科室:</span>
          <span class="tooltip-value">${data.dept_name || data.dept_id || '-'}</span>
        </div>
        <div class="tooltip-row">
          <span class="tooltip-label">床位:</span>
          <span class="tooltip-value">${data.bed_id || '-'}</span>
        </div>
        <div class="tooltip-row">
          <span class="tooltip-label">优先级:</span>
          <span class="tooltip-value" style="color: ${PRIORITY_COLORS[data.priority] || '#fff'}">
            ${PRIORITY_NAMES[data.priority] || '未知'} (${data.priority})
          </span>
        </div>
        <div class="tooltip-row">
          <span class="tooltip-label">护理级别:</span>
          <span class="tooltip-value">${data.nursing_level ? '级别 ' + data.nursing_level : '-'}</span>
        </div>
        ${data.reason ? `
        <div style="margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.3);">
          <div class="tooltip-label" style="margin-bottom: 4px;">推荐理由:</div>
          <div style="color: #ccc; font-size: 12px;">${data.reason}</div>
        </div>
        ` : ''}
        ${data.score !== undefined ? `
        <div class="tooltip-row" style="margin-top: 4px;">
          <span class="tooltip-label">评分:</span>
          <span class="tooltip-value">${data.score}</span>
        </div>
        ` : ''}
      `;

      tooltip.style.display = 'block';
      this.moveTooltip(event);
    } catch (e) {
      console.error('Tooltip parse error:', e);
    }
  }

  moveTooltip(event) {
    const tooltip = this.tooltip;
    const padding = 15;
    let x = event.clientX + padding;
    let y = event.clientY + padding;

    // 边界检测 - 防止超出视口
    const rect = tooltip.getBoundingClientRect();
    if (x + rect.width > window.innerWidth) {
      x = event.clientX - rect.width - padding;
    }
    if (y + rect.height > window.innerHeight) {
      y = event.clientY - rect.height - padding;
    }

    tooltip.style.left = x + 'px';
    tooltip.style.top = y + 'px';
  }

  hideTooltip() {
    this.tooltip.style.display = 'none';
  }

  showNoData(message) {
    this.container.innerHTML = `
      <div class="no-data">
        <p>${message || '暂无数据'}</p>
        <p style="font-size: 12px; color: #999; margin-top: 10px;">
          请先在"求解器"页面运行床位分配
        </p>
      </div>
    `;
  }
}

// 页面加载时初始化甘特图
document.addEventListener('DOMContentLoaded', async () => {
  const gantt = new GanttChart();

  // 如果甘特图被单独打开（gantt.html），直接加载
  if (document.getElementById('gantt-content')) {
    const hasData = await gantt.loadData();
    if (hasData) {
      gantt.render();
    }
  }
});

// 导出给外部调用
window.GanttChart = GanttChart;
window.loadGantt = async () => {
  const gantt = new GanttChart();
  const hasData = await gantt.loadData();
  if (hasData) {
    gantt.render();
  }
  return gantt;
};