let currentPage = 1;
let searchTimer = null;

document.addEventListener('DOMContentLoaded', () => {
    setupUpload();
    loadTransactions();
});

function setupUpload() {
    const area = document.getElementById('uploadArea');
    const input = document.getElementById('fileInput');

    area.addEventListener('click', (e) => {
        if (e.target.tagName !== 'BUTTON') input.click();
    });

    area.addEventListener('dragover', (e) => {
        e.preventDefault();
        area.classList.add('dragover');
    });

    area.addEventListener('dragleave', () => area.classList.remove('dragover'));

    area.addEventListener('drop', (e) => {
        e.preventDefault();
        area.classList.remove('dragover');
        if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
    });

    input.addEventListener('change', () => {
        if (input.files.length) uploadFile(input.files[0]);
    });
}

async function uploadFile(file) {
    const validExts = ['.csv', '.xlsx', '.xls'];
    const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
    if (!validExts.includes(ext)) {
        showToast('不支持的文件格式，请上传 CSV 或 Excel 文件', 'error');
        return;
    }

    const area = document.getElementById('uploadArea');
    const progress = document.getElementById('uploadProgress');
    const fill = document.getElementById('progressFill');
    const status = document.getElementById('uploadStatus');

    area.style.display = 'none';
    progress.style.display = 'block';
    fill.style.width = '30%';
    status.textContent = `正在上传 ${file.name}...`;

    const formData = new FormData();
    formData.append('file', file);

    try {
        fill.style.width = '60%';
        const res = await fetch('/api/upload', { method: 'POST', body: formData });
        fill.style.width = '90%';
        const data = await res.json();

        if (data.success) {
            fill.style.width = '100%';
            status.textContent = data.message;
            showToast(data.message, 'success');
            setTimeout(() => {
                area.style.display = 'block';
                progress.style.display = 'none';
                fill.style.width = '0%';
                loadTransactions();
            }, 1500);
        } else {
            status.textContent = '上传失败: ' + data.message;
            showToast(data.message, 'error');
            setTimeout(() => {
                area.style.display = 'block';
                progress.style.display = 'none';
                fill.style.width = '0%';
            }, 2000);
        }
    } catch (e) {
        status.textContent = '上传出错';
        showToast('网络错误，请重试', 'error');
        setTimeout(() => {
            area.style.display = 'block';
            progress.style.display = 'none';
        }, 2000);
    }
}

async function loadTransactions(page = 1) {
    currentPage = page;
    const type = document.getElementById('filterType').value;
    const keyword = document.getElementById('filterKeyword').value;
    let url = `/api/transactions?page=${page}&size=15`;
    if (type) url += `&tx_type=${type}`;
    if (keyword) url += `&keyword=${encodeURIComponent(keyword)}`;

    const data = await fetch(url).then(r => r.json());
    renderTransactions(data);
}

function renderTransactions(data) {
    const tbody = document.getElementById('transactionBody');

    if (!data.items || !data.items.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="empty-hint">暂无数据</td></tr>';
        document.getElementById('pagination').innerHTML = '';
        return;
    }

    tbody.innerHTML = data.items.map(tx => `
        <tr>
            <td>${tx.date}</td>
            <td>${tx.description}</td>
            <td><span class="type-badge ${tx.type}">${tx.type === 'income' ? '收入' : '支出'}</span></td>
            <td><span class="badge">${tx.category}</span></td>
            <td class="amount ${tx.type}">¥${formatMoney(tx.amount)}</td>
            <td>${tx.is_anomaly ? '<span class="anomaly-tag">⚠ 异常</span>' : '<span style="color:#43a047">正常</span>'}</td>
            <td><button class="btn btn-danger btn-sm" onclick="deleteTx(${tx.id})">删除</button></td>
        </tr>
    `).join('');

    renderPagination(data.page, data.pages);
}

function renderPagination(current, total) {
    const el = document.getElementById('pagination');
    if (total <= 1) { el.innerHTML = ''; return; }

    let html = '';
    if (current > 1) html += `<button onclick="loadTransactions(${current - 1})">上一页</button>`;

    const start = Math.max(1, current - 2);
    const end = Math.min(total, current + 2);

    if (start > 1) html += `<button onclick="loadTransactions(1)">1</button>`;
    if (start > 2) html += '<button disabled>...</button>';

    for (let i = start; i <= end; i++) {
        html += `<button class="${i === current ? 'active' : ''}" onclick="loadTransactions(${i})">${i}</button>`;
    }

    if (end < total - 1) html += '<button disabled>...</button>';
    if (end < total) html += `<button onclick="loadTransactions(${total})">${total}</button>`;
    if (current < total) html += `<button onclick="loadTransactions(${current + 1})">下一页</button>`;

    el.innerHTML = html;
}

async function deleteTx(id) {
    if (!confirm('确认删除此记录？')) return;
    const res = await fetch(`/api/transactions/${id}`, { method: 'DELETE' });
    const data = await res.json();
    if (data.success) {
        showToast('已删除', 'success');
        loadTransactions(currentPage);
    }
}

async function clearAllData() {
    if (!confirm('确认清空所有数据？此操作不可撤销！')) return;
    const res = await fetch('/api/transactions', { method: 'DELETE' });
    const data = await res.json();
    if (data.success) {
        showToast('数据已清空', 'success');
        loadTransactions();
    }
}

function debounceSearch() {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => loadTransactions(1), 300);
}

function formatMoney(n) {
    return Number(n).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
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
