document.addEventListener('DOMContentLoaded', () => {
    loadSummary();
    loadTrend();
    loadCategories();
    loadMetrics();
    loadAnomalies();
});

function formatMoney(n) {
    return Number(n).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

async function loadSummary() {
    const data = await fetch('/api/dashboard/summary').then(r => r.json());
    document.getElementById('totalIncome').textContent = '¥' + formatMoney(data.total_income);
    document.getElementById('totalExpense').textContent = '¥' + formatMoney(data.total_expense);
    document.getElementById('netProfit').textContent = '¥' + formatMoney(data.net_profit);
    document.getElementById('totalCount').textContent = data.total_count;
}

async function loadTrend() {
    const data = await fetch('/api/dashboard/trend').then(r => r.json());
    const chart = echarts.init(document.getElementById('trendChart'));

    chart.setOption({
        tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
        legend: { data: ['收入', '支出'], bottom: 0 },
        grid: { left: 60, right: 20, top: 20, bottom: 40 },
        xAxis: { type: 'category', data: data.months, axisLabel: { fontSize: 12 } },
        yAxis: { type: 'value', axisLabel: { formatter: '¥{value}' } },
        series: [
            {
                name: '收入', type: 'bar', data: data.income,
                itemStyle: { color: '#43a047', borderRadius: [4, 4, 0, 0] },
                barMaxWidth: 30
            },
            {
                name: '支出', type: 'bar', data: data.expense,
                itemStyle: { color: '#e53935', borderRadius: [4, 4, 0, 0] },
                barMaxWidth: 30
            }
        ]
    });

    window.addEventListener('resize', () => chart.resize());
}

async function loadCategories() {
    const data = await fetch('/api/dashboard/categories?tx_type=expense').then(r => r.json());
    const chart = echarts.init(document.getElementById('categoryChart'));

    const colors = ['#1a237e', '#283593', '#3949ab', '#5c6bc0', '#7986cb', '#9fa8da', '#c5cae9', '#e8eaf6', '#ff7043', '#ffab91'];

    chart.setOption({
        tooltip: { trigger: 'item', formatter: '{b}: ¥{c} ({d}%)' },
        series: [{
            type: 'pie',
            radius: ['35%', '65%'],
            center: ['50%', '48%'],
            data: data.items,
            color: colors,
            label: { formatter: '{b}\n{d}%', fontSize: 12 },
            emphasis: {
                itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,.2)' }
            }
        }]
    });

    window.addEventListener('resize', () => chart.resize());
}

async function loadMetrics() {
    const metrics = await fetch('/api/dashboard/metrics').then(r => r.json());
    const grid = document.getElementById('metricsGrid');

    if (!metrics.length) {
        grid.innerHTML = '<p class="empty-hint">暂无足够数据计算指标</p>';
        return;
    }

    grid.innerHTML = metrics.map(m => `
        <div class="metric-item ${m.status}">
            <div class="metric-name">${m.name}</div>
            <div class="metric-value">${m.value}</div>
            <div class="metric-desc">${m.description}</div>
        </div>
    `).join('');
}

async function loadAnomalies() {
    const anomalies = await fetch('/api/dashboard/anomalies').then(r => r.json());
    const list = document.getElementById('anomalyList');

    if (!anomalies.length) {
        list.innerHTML = '<p class="empty-hint">暂无异常交易</p>';
        return;
    }

    list.innerHTML = anomalies.slice(0, 20).map(a => `
        <div class="anomaly-item">
            <div class="anomaly-desc">${a.description} — ¥${formatMoney(Math.abs(a.amount))}</div>
            <div class="anomaly-detail">${a.date} | ${a.reasons.join('; ')}</div>
        </div>
    `).join('');
}

async function loadDemoData() {
    const res = await fetch('/api/demo-data', { method: 'POST' });
    const data = await res.json();
    if (data.success) {
        showToast(data.message, 'success');
        setTimeout(() => location.reload(), 800);
    } else {
        showToast(data.message || '生成失败', 'error');
    }
}

function showToast(msg, type = 'info') {
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = msg;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}
