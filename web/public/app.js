// API Base URL
const API_BASE = 'http://localhost:3000/api';

// State
let currentTab = 'beds';
let bedsData = [];
let patientsData = [];

// Tab switching
document.querySelectorAll('.tab').forEach(tab => {
  tab.addEventListener('click', () => {
    const tabId = tab.dataset.tab;
    switchTab(tabId);
  });
});

function switchTab(tabId) {
  // Update tab buttons
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelector(`[data-tab="${tabId}"]`).classList.add('active');

  // Update tab content
  document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
  document.getElementById(`${tabId}-tab`).classList.add('active');

  currentTab = tabId;

  // Load data for tab
  if (tabId === 'beds') loadBedsData();
  else if (tabId === 'patients') loadPatientsData();
  else if (tabId === 'gantt' && !ganttInitialized) {
    ganttInitialized = true;
    if (window.loadGantt) window.loadGantt();
  }
}

// Load beds data
async function loadBedsData() {
  try {
    const response = await fetch(`${API_BASE}/beds`);
    const json = await response.json();

    if (json.success) {
      bedsData = json.data;
      renderBedsGrid();
      document.getElementById('last-update').textContent = `最后更新: ${new Date().toLocaleTimeString()}`;
    }
  } catch (error) {
    console.error('Failed to load beds:', error);
    document.getElementById('beds-grid').innerHTML = '<div class="error">无法连接到服务器，请确保Web服务已启动</div>';
  }
}

// Render beds grid
function renderBedsGrid() {
  const grid = document.getElementById('beds-grid');

  if (!bedsData || bedsData.length === 0) {
    grid.innerHTML = '<div class="loading">暂无床位数据</div>';
    return;
  }

  grid.innerHTML = bedsData.map(dept => `
    <div class="dept-card">
      <div class="dept-name">${dept.dept_name || dept.dept_id}</div>
      <div class="dept-stats">
        <div class="stat">
          <span class="stat-label">总床位</span>
          <span class="stat-value">${dept.total_beds || 0}</span>
        </div>
        <div class="stat">
          <span class="stat-label">占用</span>
          <span class="stat-value occupied-beds">${dept.occupied || 0}</span>
        </div>
        <div class="stat">
          <span class="stat-label">空床</span>
          <span class="stat-value free-beds">${dept.free || 0}</span>
        </div>
        <div class="stat">
          <span class="stat-label">占用率</span>
          <span class="stat-value">${dept.total_beds ? Math.round((dept.occupied / dept.total_beds) * 100) : 0}%</span>
        </div>
      </div>
      <div class="nursing-levels">
        <div class="nursing-level">
          <span>一级护理空床</span>
          <span class="level-1">${dept.level1_free || 0}</span>
        </div>
        <div class="nursing-level">
          <span>二级护理空床</span>
          <span class="level-2">${dept.level2_free || 0}</span>
        </div>
        <div class="nursing-level">
          <span>三级护理空床</span>
          <span class="level-3">${dept.level3_free || 0}</span>
        </div>
      </div>
    </div>
  `).join('');
}

// Load patients data
async function loadPatientsData() {
  try {
    const response = await fetch(`${API_BASE}/patients/pending`);
    const json = await response.json();

    if (json.success) {
      patientsData = json.data;
      renderPatientsTable();
    }
  } catch (error) {
    console.error('Failed to load patients:', error);
    document.querySelector('#patients-table tbody').innerHTML = '<tr><td colspan="9" class="loading">无法连接到服务器</td></tr>';
  }
}

// Render patients table
function renderPatientsTable() {
  const tbody = document.querySelector('#patients-table tbody');

  if (!patientsData || patientsData.length === 0) {
    tbody.innerHTML = '<tr><td colspan="9" class="loading">暂无待分配患者</td></tr>';
    return;
  }

  tbody.innerHTML = patientsData.map(p => `
    <tr>
      <td>${p.patient_id}</td>
      <td>${p.gender}</td>
      <td>${p.age}</td>
      <td>${p.dept || '-'}</td>
      <td>${p.diagnosis || '-'}</td>
      <td class="priority-${p.priority}">${p.priority}</td>
      <td>${p.nursing_level}</td>
      <td>${p.consult_depts || '-'}</td>
      <td>${p.expected_date || '-'}</td>
    </tr>
  `).join('');
}

// Run solver
document.getElementById('run-solve')?.addEventListener('click', async () => {
  const resultArea = document.getElementById('solve-result');
  resultArea.innerHTML = '<div class="loading">求解中，请稍候...</div>';

  try {
    const response = await fetch(`${API_BASE}/solve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        patients: patientsData,
        options: { timeout: parseInt(document.getElementById('timeout').value) }
      })
    });

    const json = await response.json();
    const stats = json.stats || {};

    if (json.success) {
      resultArea.innerHTML = `
        <div class="solve-success">
          <h3>✓ 求解完成</h3>
          <p>求解时间: ${stats.duration_ms || 0}ms</p>
          <p>求解状态: ${stats.status || 'completed'}</p>
          <pre>${JSON.stringify(json.result, null, 2)}</pre>
        </div>
      `;
    } else {
      resultArea.innerHTML = `
        <div class="solve-error">
          <h3>✗ 求解失败</h3>
          <p>${json.error || 'Unknown error'}</p>
          ${json.details ? `<pre>${json.details}</pre>` : ''}
        </div>
      `;
    }
  } catch (error) {
    console.error('Solve failed:', error);
    resultArea.innerHTML = `
      <div class="solve-error">
        <h3>✗ 请求失败</h3>
        <p>无法连接到求解器服务: ${error.message}</p>
        <p>请确保Python求解器和Web服务正在运行</p>
      </div>
    `;
  }
});

// Load gantt when gantt tab is activated
let ganttInitialized = false;
document.getElementById('refresh-gantt')?.addEventListener('click', async () => {
  if (window.loadGantt) {
    await window.loadGantt();
  }
});

// Initial load
loadBedsData();

// WebSocket for real-time updates
function initWebSocket() {
  const ws = new WebSocket('ws://localhost:3000/ws/beds');

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      if (data.type === 'bed_status') {
        console.log('Received bed status update');
        if (currentTab === 'beds') loadBedsData();
      }
    } catch (e) {
      console.error('Failed to parse WebSocket message:', e);
    }
  };

  ws.onerror = (error) => {
    console.log('WebSocket connection failed - real-time updates disabled');
  };

  ws.onclose = () => {
    console.log('WebSocket disconnected');
  };
}

// Initialize WebSocket
initWebSocket();

// Auto-refresh beds every 30 seconds
setInterval(() => {
  if (currentTab === 'beds') loadBedsData();
}, 30000);