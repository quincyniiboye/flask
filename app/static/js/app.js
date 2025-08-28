/**
 * Ghanaian Data Dashboard - Main JavaScript Application
 */

class Dashboard {
    constructor() {
        this.currentUser = null;
        this.currentPage = 1;
        this.ordersPerPage = 50;
        this.currentSort = { field: 'order_date', order: 'desc' };
        this.currentFilters = {};
        this.charts = {};
        
        this.init();
    }

    async init() {
        // Check authentication
        await this.checkAuth();
        
        // Initialize event listeners
        this.initEventListeners();
        
        // Load initial data if authenticated
        if (this.currentUser) {
            this.showDashboard();
            await this.loadDashboardData();
        } else {
            this.showLogin();
        }
    }

    async checkAuth() {
        try {
            const response = await fetch('/auth/me');
            const data = await response.json();
            this.currentUser = data.user;
        } catch (error) {
            console.error('Auth check failed:', error);
            this.currentUser = null;
        }
    }

    initEventListeners() {
        // Login form
        document.getElementById('loginForm').addEventListener('submit', (e) => this.handleLogin(e));
        
        // Logout button
        document.getElementById('logoutBtn').addEventListener('click', () => this.handleLogout());
        
        // Sync button
        document.getElementById('syncBtn').addEventListener('click', () => this.syncData());
        
        // Export buttons
        document.getElementById('exportCsv').addEventListener('click', () => this.exportData('csv'));
        document.getElementById('exportExcel').addEventListener('click', () => this.exportData('excel'));
        document.getElementById('exportPdf').addEventListener('click', () => this.exportData('pdf'));
        
        // Network-specific download buttons
        document.getElementById('downloadMtnPaid').addEventListener('click', () => this.downloadNetworkPaidOrders('MTN'));
        document.getElementById('downloadAirtelTigoPaid').addEventListener('click', () => this.downloadNetworkPaidOrders('AirtelTigo'));
        document.getElementById('downloadTelecelPaid').addEventListener('click', () => this.downloadNetworkPaidOrders('Telecel'));
        
        // Filter buttons
        document.getElementById('applyFilters').addEventListener('click', () => this.applyFilters());
        document.getElementById('clearFilters').addEventListener('click', () => this.clearFilters());
        
        // Pagination buttons
        document.getElementById('prevPage').addEventListener('click', () => this.changePage(this.currentPage - 1));
        document.getElementById('nextPage').addEventListener('click', () => this.changePage(this.currentPage + 1));
        
        // Table sorting
        document.querySelectorAll('.sortable').forEach(header => {
            header.addEventListener('click', () => this.handleSort(header.dataset.sort));
        });

        // Modal close handlers
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('modal')) {
                this.closeModal(e.target);
            }
        });
    }

    showLogin() {
        document.getElementById('loginModal').classList.add('show');
        document.querySelector('.main-content').style.display = 'none';
        document.querySelector('.header').style.display = 'none';
        document.querySelector('.footer').style.display = 'none';
    }

    showDashboard() {
        document.getElementById('loginModal').classList.remove('show');
        document.querySelector('.main-content').style.display = 'block';
        document.querySelector('.header').style.display = 'block';
        document.querySelector('.footer').style.display = 'block';
        
        // Update user display
        document.getElementById('currentUser').textContent = this.currentUser?.username || 'User';
    }

    async handleLogin(e) {
        e.preventDefault();
        
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;
        const errorDiv = document.getElementById('loginError');
        
        this.showLoading();
        
        try {
            const response = await fetch('/auth/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ username, password }),
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.currentUser = data.user;
                this.showDashboard();
                await this.loadDashboardData();
                errorDiv.classList.remove('show');
            } else {
                errorDiv.textContent = data.error || 'Login failed';
                errorDiv.classList.add('show');
            }
        } catch (error) {
            errorDiv.textContent = 'Network error. Please try again.';
            errorDiv.classList.add('show');
        } finally {
            this.hideLoading();
        }
    }

    async handleLogout() {
        try {
            await fetch('/auth/logout', { method: 'POST' });
            this.currentUser = null;
            this.showLogin();
        } catch (error) {
            console.error('Logout error:', error);
        }
    }

    async loadDashboardData() {
        await Promise.all([
            this.loadSummaryData(),
            this.loadOrdersData(),
            this.loadChartData(),
            this.updateSyncStatus()
        ]);
    }

    async loadSummaryData() {
        try {
            const response = await fetch('/api/orders/summary');
            const data = await response.json();
            
            if (response.ok) {
                this.updateSummaryCards(data);
            }
        } catch (error) {
            console.error('Error loading summary data:', error);
        }
    }

    updateSummaryCards(data) {
        document.getElementById('totalOrders').textContent = data.total_orders || 0;
        document.getElementById('totalAmount').textContent = `GH₵${(data.total_amount || 0).toFixed(2)}`;
        
        const paidOrders = data.status_breakdown?.find(item => item.status === 'Paid')?.count || 0;
        const pendingOrders = data.status_breakdown?.find(item => item.status === 'Pending')?.count || 0;
        
        document.getElementById('paidOrders').textContent = paidOrders;
        document.getElementById('pendingOrders').textContent = pendingOrders;
    }

    async loadOrdersData() {
        const queryParams = new URLSearchParams({
            page: this.currentPage,
            per_page: this.ordersPerPage,
            sort_by: this.currentSort.field,
            sort_order: this.currentSort.order,
            ...this.currentFilters
        });

        try {
            const response = await fetch(`/api/orders?${queryParams}`);
            const data = await response.json();
            
            if (response.ok) {
                this.renderOrdersTable(data.orders);
                this.updatePagination(data.pagination);
            }
        } catch (error) {
            console.error('Error loading orders data:', error);
        }
    }

    renderOrdersTable(orders) {
        const tbody = document.getElementById('ordersTableBody');
        const noOrdersMessage = document.getElementById('noOrdersMessage');
        
        if (orders.length === 0) {
            tbody.innerHTML = '';
            noOrdersMessage.style.display = 'block';
            return;
        }
        
        noOrdersMessage.style.display = 'none';
        
        tbody.innerHTML = orders.map(order => `
            <tr>
                <td>${order.id}</td>
                <td><span class="badge">${order.api_source}</span></td>
                <td>
                    <span class="network-badge network-${order.network.toLowerCase()}">
                        ${order.network}
                    </span>
                </td>
                <td>GH₵${parseFloat(order.amount).toFixed(2)}</td>
                <td>${order.data_volume || 'N/A'}</td>
                <td>
                    <span class="status-badge status-${order.status.toLowerCase()}">
                        ${order.status}
                    </span>
                </td>
                <td>
                    <div>
                        <strong>${order.customer_name || 'N/A'}</strong><br>
                        <small>${order.customer_phone || 'N/A'}</small>
                    </div>
                </td>
                <td>${this.formatDate(order.order_date)}</td>
                <td>
                    <button class="btn btn-sm btn-secondary" onclick="dashboard.showOrderDetails(${order.id})">
                        <i class="fas fa-eye"></i> View
                    </button>
                </td>
            </tr>
        `).join('');
    }

    updatePagination(pagination) {
        document.getElementById('currentPage').textContent = pagination.page;
        document.getElementById('paginationInfo').textContent = 
            `Showing ${((pagination.page - 1) * pagination.per_page) + 1} - ${Math.min(pagination.page * pagination.per_page, pagination.total)} of ${pagination.total} orders`;
        
        document.getElementById('prevPage').disabled = !pagination.has_prev;
        document.getElementById('nextPage').disabled = !pagination.has_next;
    }

    async showOrderDetails(orderId) {
        this.showLoading();
        
        try {
            const response = await fetch(`/api/orders/${orderId}`);
            const order = await response.json();
            
            if (response.ok) {
                this.renderOrderDetailsModal(order);
                document.getElementById('orderModal').classList.add('show');
            }
        } catch (error) {
            console.error('Error loading order details:', error);
        } finally {
            this.hideLoading();
        }
    }

    renderOrderDetailsModal(order) {
        const detailsDiv = document.getElementById('orderDetails');
        
        detailsDiv.innerHTML = `
            <div class="order-details-grid">
                <div class="detail-section">
                    <h4><i class="fas fa-info-circle"></i> Order Information</h4>
                    <table class="details-table">
                        <tr><td><strong>Order ID:</strong></td><td>${order.id}</td></tr>
                        <tr><td><strong>External ID:</strong></td><td>${order.external_id}</td></tr>
                        <tr><td><strong>API Source:</strong></td><td>${order.api_source}</td></tr>
                        <tr><td><strong>Network:</strong></td><td>${order.network}</td></tr>
                        <tr><td><strong>Amount:</strong></td><td>GH₵${parseFloat(order.amount).toFixed(2)}</td></tr>
                        <tr><td><strong>Data Volume:</strong></td><td>${order.data_volume || 'N/A'}</td></tr>
                        <tr><td><strong>Status:</strong></td><td>
                            <span class="status-badge status-${order.status.toLowerCase()}">${order.status}</span>
                        </td></tr>
                    </table>
                </div>
                
                <div class="detail-section">
                    <h4><i class="fas fa-user"></i> Customer Information</h4>
                    <table class="details-table">
                        <tr><td><strong>Name:</strong></td><td>${order.customer_name || 'N/A'}</td></tr>
                        <tr><td><strong>Phone:</strong></td><td>${order.customer_phone || 'N/A'}</td></tr>
                        <tr><td><strong>Email:</strong></td><td>${order.customer_email || 'N/A'}</td></tr>
                    </table>
                </div>
                
                <div class="detail-section">
                    <h4><i class="fas fa-calendar"></i> Dates & Transaction</h4>
                    <table class="details-table">
                        <tr><td><strong>Order Date:</strong></td><td>${this.formatDate(order.order_date)}</td></tr>
                        <tr><td><strong>Processed Date:</strong></td><td>${this.formatDate(order.processed_date)}</td></tr>
                        <tr><td><strong>Transaction ID:</strong></td><td>${order.transaction_id || 'N/A'}</td></tr>
                        <tr><td><strong>Reference Number:</strong></td><td>${order.reference_number || 'N/A'}</td></tr>
                    </table>
                </div>
                
                ${order.notes ? `
                <div class="detail-section full-width">
                    <h4><i class="fas fa-sticky-note"></i> Notes</h4>
                    <p class="order-notes">${order.notes}</p>
                </div>
                ` : ''}
            </div>
        `;
    }

    closeOrderModal() {
        document.getElementById('orderModal').classList.remove('show');
    }

    async loadChartData() {
        await Promise.all([
            this.loadDailyOrdersChart(),
            this.loadNetworkDistributionChart()
        ]);
    }

    async loadDailyOrdersChart() {
        try {
            const response = await fetch('/api/charts/daily-orders');
            const data = await response.json();
            
            if (response.ok) {
                this.renderDailyOrdersChart(data);
            }
        } catch (error) {
            console.error('Error loading daily orders chart:', error);
        }
    }

    renderDailyOrdersChart(data) {
        const ctx = document.getElementById('dailyOrdersChart').getContext('2d');
        
        if (this.charts.dailyOrders) {
            this.charts.dailyOrders.destroy();
        }
        
        this.charts.dailyOrders = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.map(item => this.formatDate(item.date, false)),
                datasets: [{
                    label: 'Orders',
                    data: data.map(item => item.count),
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    tension: 0.1,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }

    async loadNetworkDistributionChart() {
        try {
            const response = await fetch('/api/charts/network-distribution');
            const data = await response.json();
            
            if (response.ok) {
                this.renderNetworkDistributionChart(data);
            }
        } catch (error) {
            console.error('Error loading network distribution chart:', error);
        }
    }

    renderNetworkDistributionChart(data) {
        const ctx = document.getElementById('networkChart').getContext('2d');
        
        if (this.charts.network) {
            this.charts.network.destroy();
        }
        
        const colors = {
            'MTN': '#ffeb3b',
            'AirtelTigo': '#f44336',
            'Telecel': '#2196f3'
        };
        
        this.charts.network = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.map(item => item.network),
                datasets: [{
                    data: data.map(item => item.count),
                    backgroundColor: data.map(item => colors[item.network] || '#ccc'),
                    borderWidth: 2,
                    borderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }

    async updateSyncStatus() {
        try {
            const response = await fetch('/api/sync/status');
            const data = await response.json();
            
            const syncStatus = document.getElementById('syncStatus');
            const syncText = document.getElementById('syncText');
            
            if (response.ok && !data.error) {
                syncText.textContent = `Last sync: ${this.formatDate(data.last_check, true)}`;
                syncStatus.className = 'sync-status success';
            } else {
                syncText.textContent = 'Sync error';
                syncStatus.className = 'sync-status error';
            }
        } catch (error) {
            const syncStatus = document.getElementById('syncStatus');
            const syncText = document.getElementById('syncText');
            syncText.textContent = 'Connection error';
            syncStatus.className = 'sync-status error';
        }
    }

    async syncData() {
        if (!this.currentUser?.is_admin) {
            alert('Admin access required for manual sync');
            return;
        }
        
        const syncBtn = document.getElementById('syncBtn');
        const originalText = syncBtn.innerHTML;
        
        syncBtn.innerHTML = '<i class="fas fa-sync-alt fa-spin"></i> Syncing...';
        syncBtn.disabled = true;
        
        try {
            const response = await fetch('/api/sync/run', { method: 'POST' });
            const data = await response.json();
            
            if (response.ok) {
                alert(`Sync completed! ${data.total_orders} orders processed.`);
                await this.loadDashboardData();
            } else {
                alert(`Sync failed: ${data.error}`);
            }
        } catch (error) {
            alert('Sync failed: Network error');
        } finally {
            syncBtn.innerHTML = originalText;
            syncBtn.disabled = false;
        }
    }

    applyFilters() {
        this.currentFilters = {
            status: document.getElementById('statusFilter').value,
            network: document.getElementById('networkFilter').value,
            api_source: document.getElementById('sourceFilter').value,
            date_from: document.getElementById('dateFromFilter').value,
            date_to: document.getElementById('dateToFilter').value,
            search: document.getElementById('searchFilter').value
        };
        
        // Remove empty filters
        Object.keys(this.currentFilters).forEach(key => {
            if (!this.currentFilters[key]) {
                delete this.currentFilters[key];
            }
        });
        
        this.currentPage = 1;
        this.loadOrdersData();
    }

    clearFilters() {
        document.getElementById('statusFilter').value = '';
        document.getElementById('networkFilter').value = '';
        document.getElementById('sourceFilter').value = '';
        document.getElementById('dateFromFilter').value = '';
        document.getElementById('dateToFilter').value = '';
        document.getElementById('searchFilter').value = '';
        
        this.currentFilters = {};
        this.currentPage = 1;
        this.loadOrdersData();
    }

    handleSort(field) {
        if (this.currentSort.field === field) {
            this.currentSort.order = this.currentSort.order === 'asc' ? 'desc' : 'asc';
        } else {
            this.currentSort.field = field;
            this.currentSort.order = 'desc';
        }
        
        this.loadOrdersData();
    }

    changePage(page) {
        if (page >= 1) {
            this.currentPage = page;
            this.loadOrdersData();
        }
    }

    async exportData(format) {
        this.showLoading();
        
        try {
            const response = await fetch(`/api/export/${format}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(this.currentFilters),
            });
            
            const data = await response.json();
            
            if (response.ok) {
                // Create a temporary link to download the file
                const a = document.createElement('a');
                a.href = data.download_url;
                a.download = data.filename;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
            } else {
                alert(`Export failed: ${data.error}`);
            }
        } catch (error) {
            alert('Export failed: Network error');
        } finally {
            this.hideLoading();
        }
    }

    async downloadNetworkPaidOrders(network) {
        this.showLoading();
        
        try {
            // Fetch orders for the specific network with 'Paid' status
            const queryParams = new URLSearchParams({
                network: network,
                status: 'Paid',
                per_page: 10000, // Large number to get all results
                page: 1
            });
            
            const response = await fetch(`/api/orders?${queryParams}`);
            const data = await response.json();
            
            if (response.ok && data.orders) {
                // Convert orders to CSV format
                const csvContent = this.convertOrdersToCSV(data.orders);
                
                // Create and download the CSV file
                const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
                const link = document.createElement('a');
                
                if (link.download !== undefined) {
                    const url = URL.createObjectURL(blob);
                    link.setAttribute('href', url);
                    link.setAttribute('download', `${network}_Paid_Orders_${this.formatDateForFilename(new Date())}.csv`);
                    link.style.visibility = 'hidden';
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                    URL.revokeObjectURL(url);
                } else {
                    alert('Download not supported in this browser');
                }
            } else {
                alert(`Failed to fetch ${network} paid orders: ${data.error || 'Unknown error'}`);
            }
        } catch (error) {
            console.error('Error downloading network paid orders:', error);
            alert(`Download failed: ${error.message}`);
        } finally {
            this.hideLoading();
        }
    }

    convertOrdersToCSV(orders) {
        if (!orders || orders.length === 0) {
            return 'No data available';
        }
        
        // Define CSV headers
        const headers = [
            'Order ID',
            'External ID',
            'API Source',
            'Network',
            'Amount (GH₵)',
            'Data Volume',
            'Status',
            'Customer Name',
            'Customer Phone',
            'Customer Email',
            'Order Date',
            'Processed Date',
            'Transaction ID',
            'Reference Number',
            'Notes'
        ];
        
        // Convert orders to CSV rows
        const rows = orders.map(order => [
            order.id || '',
            order.external_id || '',
            order.api_source || '',
            order.network || '',
            parseFloat(order.amount || 0).toFixed(2),
            order.data_volume || '',
            order.status || '',
            order.customer_name || '',
            order.customer_phone || '',
            order.customer_email || '',
            this.formatDateForCSV(order.order_date),
            this.formatDateForCSV(order.processed_date),
            order.transaction_id || '',
            order.reference_number || '',
            (order.notes || '').replace(/"/g, '""') // Escape quotes in notes
        ]);
        
        // Combine headers and rows
        const csvRows = [headers, ...rows];
        
        // Convert to CSV string
        return csvRows.map(row => 
            row.map(field => `"${String(field).replace(/"/g, '""')}"`).join(',')
        ).join('\n');
    }

    formatDateForCSV(dateString) {
        if (!dateString) return '';
        try {
            const date = new Date(dateString);
            return date.toISOString().replace('T', ' ').substring(0, 19);
        } catch {
            return '';
        }
    }

    formatDateForFilename(date) {
        return date.toISOString().substring(0, 10).replace(/-/g, '');
    }

    showLoading() {
        document.getElementById('loadingOverlay').classList.add('show');
    }

    hideLoading() {
        document.getElementById('loadingOverlay').classList.remove('show');
    }

    closeModal(modal) {
        modal.classList.remove('show');
    }

    formatDate(dateString, includeTime = true) {
        if (!dateString) return 'N/A';
        
        try {
            const date = new Date(dateString);
            if (includeTime) {
                return date.toLocaleString();
            } else {
                return date.toLocaleDateString();
            }
        } catch {
            return 'Invalid Date';
        }
    }

    // Utility method to format currency
    formatCurrency(amount) {
        return new Intl.NumberFormat('en-GH', {
            style: 'currency',
            currency: 'GHS'
        }).format(amount);
    }

    // Utility method to capitalize first letter
    capitalize(str) {
        return str.charAt(0).toUpperCase() + str.slice(1);
    }
}

// Global dashboard instance
let dashboard;

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    dashboard = new Dashboard();
});

// Global functions for modal and other interactions
function closeOrderModal() {
    if (dashboard) {
        dashboard.closeOrderModal();
    }
}

// Handle browser back/forward buttons
window.addEventListener('popstate', () => {
    if (dashboard) {
        dashboard.loadOrdersData();
    }
});

// Auto-refresh data every 5 minutes
setInterval(() => {
    if (dashboard && dashboard.currentUser) {
        dashboard.loadSummaryData();
        dashboard.updateSyncStatus();
    }
}, 300000); // 5 minutes
