document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const dzDefault = document.getElementById('dz-default');
    const dzSelected = document.getElementById('dz-selected');
    const selectedFileName = document.getElementById('selected-file-name');
    const selectedFileSize = document.getElementById('selected-file-size');
    const btnRemove = document.getElementById('btn-remove');
    const btnSubmit = document.getElementById('btn-submit');
    
    const mainCard = document.querySelector('.main-card');
    const loadingCard = document.getElementById('loading-card');
    const successCard = document.getElementById('success-card');
    const outFileName = document.getElementById('out-file-name');
    const btnDownload = document.getElementById('btn-download');
    const btnReset = document.getElementById('btn-reset');
    
    const errorBanner = document.getElementById('error-banner');
    const errorMessageText = document.getElementById('error-message-text');
    const btnCloseError = document.getElementById('btn-close-error');

    let selectedFile = null;
    let selectedFiles = [];

    // Sidebar toggle functionality (Bisa dibuka/tutup dari Topbar maupun Header Sidebar)
    const menuToggle = document.getElementById('menu-toggle');
    const sidebarToggleBtn = document.getElementById('sidebar-toggle-btn');
    const sidebar = document.querySelector('.sidebar');
    const appLayout = document.querySelector('.infranexia-app.sidebar-layout');
    const mainWrapper = document.getElementById('infranexia-main-wrapper');

    // Auto-resize charts on any layout or sidebar width change
    if (mainWrapper && window.ResizeObserver) {
        const ro = new ResizeObserver(() => {
            if (typeof chartRevInstance !== 'undefined' && chartRevInstance) chartRevInstance.resize();
            if (typeof chartOloInstance !== 'undefined' && chartOloInstance) chartOloInstance.resize();
            if (typeof chartMutInstance !== 'undefined' && chartMutInstance) chartMutInstance.resize();
        });
        ro.observe(mainWrapper);
    }

    function toggleSidebar(e) {
        if (e) e.stopPropagation();
        if (!sidebar) return;
        sidebar.classList.toggle('collapsed');
        if (appLayout) {
            appLayout.classList.toggle('collapsed-sidebar', sidebar.classList.contains('collapsed'));
        }
        
        [50, 150, 280].forEach(delay => {
            setTimeout(() => {
                window.dispatchEvent(new Event('resize'));
                if (typeof chartRevInstance !== 'undefined' && chartRevInstance) chartRevInstance.resize();
                if (typeof chartOloInstance !== 'undefined' && chartOloInstance) chartOloInstance.resize();
                if (typeof chartMutInstance !== 'undefined' && chartMutInstance) chartMutInstance.resize();
            }, delay);
        });
    }

    if (menuToggle) {
        menuToggle.addEventListener('click', toggleSidebar);
    }
    if (sidebarToggleBtn) {
        sidebarToggleBtn.addEventListener('click', toggleSidebar);
    }
    if (sidebar) {
        document.addEventListener('click', (e) => {
            if (window.innerWidth <= 992 && !sidebar.classList.contains('collapsed') && !sidebar.contains(e.target) && e.target !== menuToggle && e.target !== sidebarToggleBtn) {
                sidebar.classList.add('collapsed');
                if (appLayout) appLayout.classList.add('collapsed-sidebar');
            }
        });
    }

    // Trigger file selection on click
    if (dropZone) {
        dropZone.addEventListener('click', (e) => {
            // Prevent click trigger if clicking the remove button
            if (e.target !== btnRemove) {
                if (fileInput) fileInput.click();
            }
        });

        // Drag events
        ['dragenter', 'dragover'].forEach(eventName => {
            dropZone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.add('dragover');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, (e) => {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.remove('dragover');
            }, false);
        });

        // Handle dropped files
        dropZone.addEventListener('drop', (e) => {
            const dt = e.dataTransfer;
            const files = dt.files;
            if (files.length > 0) {
                handleFileSelection(files);
            }
        });
    }

    // Handle input selection
    if (fileInput) {
        fileInput.addEventListener('change', (e) => {
            if (fileInput.files.length > 0) {
                handleFileSelection(fileInput.files);
            }
        });
    }

    // Remove selected file
    if (btnRemove) {
        btnRemove.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            resetFileInput();
        });
    }

    // Reset whole UI
    if (btnReset) {
        btnReset.addEventListener('click', () => {
            resetFileInput();
            if (successCard) successCard.classList.add('hidden');
            if (mainCard) mainCard.classList.remove('hidden');
        });
    }

    // Close error banner
    if (btnCloseError) {
        btnCloseError.addEventListener('click', () => {
            hideError();
        });
    }

    // Submit and process file
    if (btnSubmit) {
        btnSubmit.addEventListener('click', () => {
            if (!selectedFile) return;
            
            hideError();
            if (mainCard) mainCard.classList.add('hidden');
            if (loadingCard) loadingCard.classList.remove('hidden');
            
            const formData = new FormData();
            selectedFiles.forEach(file => {
                formData.append('files[]', file);
            });
            
            fetch('/upload', {
                method: 'POST',
                body: formData
            })
            .then(async (response) => {
                const data = await response.json();
                if (!response.ok || !data.success) {
                    throw new Error(data.error || 'Terjadi kesalahan sistem saat memproses file.');
                }
                
                const filename = data.filename;
                const downloadUrl = data.download_url;
                const summary = data.summary;
                
                // Setup download link
                if (btnDownload) {
                    btnDownload.href = downloadUrl;
                    btnDownload.setAttribute('download', filename);
                }
                if (outFileName) outFileName.textContent = filename;
                
                // Populate summary UI
                const formatRupiah = (number) => {
                    return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }).format(number);
                };
                
                const elMentah = document.getElementById('summary-mentah');
                const elDedup = document.getElementById('summary-dedup');
                const elHasil = document.getElementById('summary-hasil');
                if (elMentah) elMentah.textContent = formatRupiah(summary.total_mentah || 0);
                if (elDedup) elDedup.textContent = formatRupiah(summary.total_setelah_dedup || 0);
                if (elHasil) elHasil.textContent = formatRupiah(summary.total_hasil || 0);
                
                const tbody = document.getElementById('preview-table-body');
                if (tbody) {
                    tbody.innerHTML = '';
                    
                    if (summary.per_olo && summary.per_olo.length > 0) {
                        summary.per_olo.forEach(olo => {
                            const tr = document.createElement('tr');
                            tr.innerHTML = `
                                <td style="font-weight: 500; color: var(--text-title);">${olo.olo}</td>
                                <td style="text-align: center;"><span class="badge-count success">${olo.record_existing} baris</span></td>
                                <td style="text-align: center;"><span class="badge-count" style="background-color: rgba(59, 130, 246, 0.1); color: #3b82f6;">${olo.upgrade || 0}</span></td>
                                <td style="text-align: center;"><span class="badge-count" style="background-color: rgba(245, 158, 11, 0.1); color: #f59e0b;">${olo.downgrade || 0}</span></td>
                                <td style="text-align: center;"><span class="badge-count" style="background-color: rgba(239, 68, 68, 0.1); color: #ef4444;">${olo.deactivate || 0}</span></td>
                                <td style="text-align: center;"><span class="badge-count warning">${olo.record_ao} baris</span></td>
                                <td style="text-align: center;"><span class="badge-count danger">${olo.dropped || 0} duplikat</span></td>
                            `;
                            tbody.appendChild(tr);
                        });
                    } else {
                        tbody.innerHTML = '<tr><td colspan="4" style="text-align: center; color: var(--text-muted); padding: 1rem;">Tidak ada data OLO ditemukan.</td></tr>';
                    }
                }
                
                // Show Success
                if (loadingCard) loadingCard.classList.add('hidden');
                if (successCard) successCard.classList.remove('hidden');
            })
            .catch(err => {
                console.error(err);
                showError(err.message);
                if (loadingCard) loadingCard.classList.add('hidden');
                if (mainCard) mainCard.classList.remove('hidden');
            });
        });
    }

    // Core handlers
    function handleFileSelection(filesInput) {
        let arr = Array.isArray(filesInput) || filesInput instanceof FileList ? Array.from(filesInput) : [filesInput];
        if (arr.length === 0) return;

        for (let file of arr) {
            const extension = file.name.split('.').pop().toLowerCase();
            if (extension !== 'xlsx' && extension !== 'xls') {
                showError('Format file tidak didukung. Silakan pilih file Excel (.xlsx atau .xls).');
                resetFileInput();
                return;
            }
            if (file.size > 16 * 1024 * 1024) {
                showError('Ukuran file terlalu besar. Batas maksimal adalah 16MB.');
                resetFileInput();
                return;
            }
        }

        selectedFiles = arr;
        selectedFile = arr[0];
        hideError();

        if (arr.length === 1) {
            if (selectedFileName) selectedFileName.textContent = arr[0].name;
            if (selectedFileSize) selectedFileSize.textContent = formatBytes(arr[0].size);
        } else {
            if (selectedFileName) selectedFileName.textContent = `${arr.length} File Excel Dipilih (${arr[0].name}, ...)`;
            const totalSize = arr.reduce((acc, f) => acc + f.size, 0);
            if (selectedFileSize) selectedFileSize.textContent = formatBytes(totalSize);
        }
        
        if (dzDefault) dzDefault.classList.add('hidden');
        if (dzSelected) dzSelected.classList.remove('hidden');
        
        if (btnSubmit) {
            btnSubmit.classList.remove('disabled');
            btnSubmit.removeAttribute('disabled');
        }
    }

    function resetFileInput() {
        selectedFile = null;
        selectedFiles = [];
        if (fileInput) fileInput.value = '';
        
        if (dzSelected) dzSelected.classList.add('hidden');
        if (dzDefault) dzDefault.classList.remove('hidden');
        
        if (btnSubmit) {
            btnSubmit.classList.add('disabled');
            btnSubmit.setAttribute('disabled', 'true');
        }
    }

    function formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }

    function showError(message) {
        if (errorMessageText) errorMessageText.textContent = message;
        if (errorBanner) errorBanner.classList.remove('hidden');
    }

    function hideError() {
        if (errorBanner) errorBanner.classList.add('hidden');
    }

    // SPA Tabs Navigation
    const menuDashboard = document.getElementById('menu-dashboard');
    const menuAutomation = document.getElementById('menu-automation');
    const menuDocgen = document.getElementById('menu-docgen');
    const menuHistory = document.getElementById('menu-history');
    const viewDashboard = document.getElementById('view-dashboard');
    const viewAutomation = document.getElementById('view-automation');
    const viewDocgen = document.getElementById('view-docgen');
    const viewHistory = document.getElementById('view-history');
    const historyTableBody = document.getElementById('history-table-body');
    const historyEmptyState = document.getElementById('history-empty-state');

    const btnRefreshAnalytic = document.getElementById('btn-refresh-analytic');
    if (btnRefreshAnalytic) {
        btnRefreshAnalytic.addEventListener('click', loadLiveAnalytics);
    }

    const analyticPeriodSelector = document.getElementById('analytic-period-selector');
    if (analyticPeriodSelector) {
        analyticPeriodSelector.addEventListener('change', (e) => {
            if (window._latestAnalyticsPeriods) {
                applySelectedPeriod(window._latestAnalyticsPeriods, e.target.value);
            }
        });
    }

    // Simple show/hide helpers - strictly manage both display style and CSS classes
    function showEl(el) {
        if (!el) return;
        el.classList.remove('hidden');
        el.classList.add('active-view');
        el.style.display = 'block';
        el.style.visibility = 'visible';
        el.style.opacity = '1';
    }
    function hideEl(el) {
        if (!el) return;
        el.classList.remove('active-view');
        el.classList.add('hidden');
        el.style.display = 'none';
    }

    function switchView(targetMenu, targetView) {
        console.log('[switchView]', targetMenu && targetMenu.id, '->', targetView && targetView.id);

        // Hide all menu active states
        [menuDashboard, menuAutomation, menuDocgen, menuHistory].forEach(m => {
            if (m) m.classList.remove('active');
        });

        // Hide ALL 4 views completely first
        [viewDashboard, viewAutomation, viewDocgen, viewHistory].forEach(v => {
            hideEl(v);
        });

        // Show ONLY the target menu & target view
        if (targetMenu) targetMenu.classList.add('active');
        if (targetView) {
            showEl(targetView);
            void targetView.offsetHeight; // Force WebKit/Safari synchronous layout reflow
            console.log('[switchView] shown:', targetView.id, 'height=', targetView.offsetHeight);
        }
        window.scrollTo(0, 0);

        const topbarTitle = document.getElementById('topbar-page-title');
        const topbarSub = document.getElementById('topbar-page-subtitle');
        if (targetMenu && topbarTitle && topbarSub) {
            const menuId = targetMenu.id;
            if (menuId === 'menu-dashboard') {
                topbarTitle.textContent = 'Dashboard Analitik';
                topbarSub.textContent = 'Monitoring pendapatan OLO, statistik rekonsiliasi TIF-4 & pengelompokan wilayah Kalimantan vs KTI';
            } else if (menuId === 'menu-automation') {
                topbarTitle.textContent = 'Pengolahan Sheet Excel';
                topbarSub.textContent = 'Unggah file mentah Excel untuk dikonversi menjadi laporan rekapitulasi secara otomatis';
            } else if (menuId === 'menu-docgen') {
                topbarTitle.textContent = 'Generator BA';
                topbarSub.textContent = 'Eksklusif pembuatan Berita Acara & Surat Pengantar wilayah Kalimantan';
            } else if (menuId === 'menu-history') {
                topbarTitle.textContent = 'History Hasil Pengolahan';
                topbarSub.textContent = 'Arsip & log pemrosesan rekonsiliasi TIF-4 sebelumnya';
            }
        }

        if (window.innerWidth <= 992 && sidebar) {
            sidebar.classList.add('collapsed');
        }
    }

    window.switchInfranexiaView = function(viewName) {
        const mDash = document.getElementById('menu-dashboard');
        const mAuto = document.getElementById('menu-automation');
        const mDoc = document.getElementById('menu-docgen');
        const mHist = document.getElementById('menu-history');
        const vDash = document.getElementById('view-dashboard');
        const vAuto = document.getElementById('view-automation');
        const vDoc = document.getElementById('view-docgen');
        const vHist = document.getElementById('view-history');

        if (viewName === 'dashboard') {
            switchView(mDash || menuDashboard, vDash || viewDashboard);
            loadLiveAnalytics();
        } else if (viewName === 'automation') {
            switchView(mAuto || menuAutomation, vAuto || viewAutomation);
        } else if (viewName === 'docgen') {
            switchView(mDoc || menuDocgen, vDoc || viewDocgen);
            initDocGenView();
        } else if (viewName === 'history') {
            switchView(mHist || menuHistory, vHist || viewHistory);
            loadHistory();
        }
    };

    // Sidebar menu navigation is handled cleanly via switchInfranexiaView inline handler

    // Chart instances
    let chartRevInstance = null;
    let chartOloInstance = null;
    let chartMutInstance = null;

    function formatRupiah(num) {
        if (num === undefined || num === null) return 'Rp 0';
        return 'Rp ' + Math.round(num).toLocaleString('id-ID');
    }

    function applySelectedPeriod(periods, selectedFilename) {
        if (!periods || periods.length === 0) return;

        let idx = periods.length - 1;
        if (selectedFilename) {
            const foundIdx = periods.findIndex(p => p.filename === selectedFilename);
            if (foundIdx !== -1) idx = foundIdx;
        }

        const selected = periods[idx];
        const prev = idx > 0 ? periods[idx - 1] : null;

        let growth = 0;
        if (selected && prev && prev.total_hasil > 0) {
            growth = Math.round(((selected.total_hasil - prev.total_hasil) / prev.total_hasil) * 10000) / 100;
        }

        // 1. Update KPI Stat Cards
        const elTotalHasil = document.getElementById('analytic-total-hasil');
        const elGrowthBadge = document.getElementById('analytic-growth-badge');
        const elTotalSsl = document.getElementById('analytic-total-ssl');
        const elAoBadge = document.getElementById('analytic-ao-badge');
        const elDedupCount = document.getElementById('analytic-dedup-count');
        const elDedupSaving = document.getElementById('analytic-dedup-saving');
        const elMutationCount = document.getElementById('analytic-mutation-count');
        const elMutationDetail = document.getElementById('analytic-mutation-detail');

        if (elTotalHasil) elTotalHasil.textContent = formatRupiah(selected.total_hasil);
        if (elGrowthBadge) {
            const isPositive = growth >= 0;
            elGrowthBadge.className = isPositive ? 'kpi-badge badge-success' : 'kpi-badge badge-warning';
            const prefix = isPositive ? '+' : '';
            if (prev) {
                elGrowthBadge.innerHTML = `<span>${prefix}${growth}% vs bulan lalu</span>`;
            } else {
                elGrowthBadge.innerHTML = `<span>Periode Awal</span>`;
            }
        }

        const totalSsl = (selected.total_existing || 0) + (selected.total_ao || 0);
        if (elTotalSsl) elTotalSsl.textContent = `${totalSsl} SID`;
        if (elAoBadge) elAoBadge.innerHTML = `<span>+${selected.total_ao || 0} Penambahan Baru (AO)</span>`;

        if (elDedupCount) elDedupCount.textContent = `${selected.total_dropped || 0} Record`;
        if (elDedupSaving) {
            const saving = Math.max(0, (selected.total_mentah || 0) - (selected.total_setelah_dedup || 0));
            elDedupSaving.innerHTML = `<span>Penghematan ${formatRupiah(saving)}</span>`;
        }

        const totalMut = (selected.total_upgrade || 0) + (selected.total_downgrade || 0) + (selected.total_deactivate || 0);
        if (elMutationCount) elMutationCount.textContent = `${totalMut} Perubahan`;
        if (elMutationDetail) elMutationDetail.innerHTML = `<span>${selected.total_upgrade || 0} Upgrade • ${selected.total_downgrade || 0} Downgrade</span>`;

        // 2. Render OLO Doughnut & Leaderboard Table for selected period
        renderOloChart(selected.per_olo || []);
        renderOloLeaderboard(selected.per_olo || [], selected.period_label);
    }

    function loadLiveAnalytics() {
        fetch('/api/analytics')
            .then(res => res.json())
            .then(data => {
                if (!data || !data.success) return;

                const periods = data.periods || [];
                if (periods.length === 0) return;

                window._latestAnalyticsPeriods = periods;

                // Populate selector options
                const selector = document.getElementById('analytic-period-selector');
                if (selector) {
                    const currentVal = selector.value;
                    const latestLabel = periods[periods.length - 1].period_label;
                    selector.innerHTML = `<option value="">Periode Terkini (${latestLabel})</option>`;

                    for (let i = periods.length - 1; i >= 0; i--) {
                        const opt = document.createElement('option');
                        opt.value = periods[i].filename;
                        opt.textContent = periods[i].period_label;
                        selector.appendChild(opt);
                    }
                    if (currentVal) selector.value = currentVal;
                }

                // Apply selected period stats & charts
                applySelectedPeriod(periods, selector ? selector.value : '');

                // Render overall trend charts across all periods
                renderRevenueChart(periods);
                renderMutationChart(periods);
            })
            .catch(err => console.error('Error loading analytics:', err));
    }

    function renderRevenueChart(periods) {
        const ctx = document.getElementById('chartRevenue');
        if (!ctx) return;
        if (chartRevInstance) chartRevInstance.destroy();

        const labels = periods.map(p => p.period_label);
        const dataMentah = periods.map(p => Math.round(p.total_mentah || 0));
        const dataHasil = periods.map(p => Math.round(p.total_hasil || 0));

        chartRevInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Total Tagihan Mentah',
                        data: dataMentah,
                        borderColor: '#94a3b8',
                        backgroundColor: 'rgba(148, 163, 184, 0.1)',
                        borderWidth: 2,
                        borderDash: [5, 5],
                        tension: 0.3,
                        fill: true
                    },
                    {
                        label: 'Hasil Rekonsiliasi (Valid)',
                        data: dataHasil,
                        borderColor: '#e11d48',
                        backgroundColor: 'rgba(225, 29, 72, 0.15)',
                        borderWidth: 3,
                        tension: 0.35,
                        fill: true
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { font: { family: 'Inter', weight: '500' } }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return context.dataset.label + ': ' + formatRupiah(context.raw);
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        ticks: {
                            callback: function(val) {
                                if (val >= 1000000000) return 'Rp ' + (val / 1000000000).toFixed(1) + ' M';
                                if (val >= 1000000) return 'Rp ' + (val / 1000000).toFixed(0) + ' Jt';
                                return formatRupiah(val);
                            }
                        }
                    }
                }
            }
        });
    }

    function renderOloChart(perOlo) {
        const ctx = document.getElementById('chartOlo');
        if (!ctx) return;
        if (chartOloInstance) chartOloInstance.destroy();

        const oloNames = perOlo.map(o => o.olo || 'OLO');
        const activeSsls = perOlo.map(o => (o.record_existing || 0) + (o.record_ao || 0));

        const palette = [
            '#e11d48', '#be123c', '#f43f5e', '#3b82f6', '#1e293b',
            '#64748b', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899'
        ];

        chartOloInstance = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: oloNames,
                datasets: [{
                    data: activeSsls,
                    backgroundColor: palette,
                    borderWidth: 1,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            boxWidth: 12,
                            font: { family: 'Inter', size: 11 }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `${context.label}: ${context.raw} SID Aktif`;
                            }
                        }
                    }
                }
            }
        });
    }

    function renderMutationChart(periods) {
        const ctx = document.getElementById('chartMutation');
        if (!ctx) return;
        if (chartMutInstance) chartMutInstance.destroy();

        const labels = periods.map(p => p.period_label);
        const exData = periods.map(p => p.total_existing || 0);
        const aoData = periods.map(p => p.total_ao || 0);
        const dwData = periods.map(p => p.total_downgrade || 0);

        chartMutInstance = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Layanan Existing',
                        data: exData,
                        backgroundColor: '#1e293b',
                        borderRadius: 6
                    },
                    {
                        label: 'Layanan Baru (AO)',
                        data: aoData,
                        backgroundColor: '#e11d48',
                        borderRadius: 6
                    },
                    {
                        label: 'Downgrade',
                        data: dwData,
                        backgroundColor: '#f59e0b',
                        borderRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { font: { family: 'Inter', weight: '500' } }
                    }
                },
                scales: {
                    x: { stacked: false },
                    y: { beginAtZero: true }
                }
            }
        });
    }

    let currentLeaderboardData = [];
    let selectedOloArea = 'ALL';

    function renderOloLeaderboard(perOlo, periodLabel) {
        if (perOlo !== null && perOlo !== undefined) {
            currentLeaderboardData = perOlo;
        }
        const tbody = document.getElementById('analytic-olo-table-body');
        const subtitle = document.getElementById('analytic-leaderboard-subtitle');
        if (subtitle && periodLabel) subtitle.textContent = `Data rekapitulasi periode ${periodLabel}`;
        if (!tbody) return;

        // Ambil kata kunci pencarian (sync antara top bar input dan table bar input)
        const tableSearchInputEl = document.getElementById('olo-table-search-input');
        const mainSearchInputEl = document.getElementById('search-olo-input');
        
        let searchKeyword = '';
        if (tableSearchInputEl && tableSearchInputEl.value.trim()) {
            searchKeyword = tableSearchInputEl.value.trim().toLowerCase();
        } else if (mainSearchInputEl && mainSearchInputEl.value.trim()) {
            searchKeyword = mainSearchInputEl.value.trim().toLowerCase();
        }

        // Filter data berdasarkan wilayah pill aktif dan pencarian teks
        const filtered = currentLeaderboardData.filter(o => {
            const oloArea = o.area || 'KALIMANTAN';
            const oloName = (o.olo || '').toLowerCase();
            
            const matchArea = selectedOloArea === 'ALL' || oloArea === selectedOloArea;
            const matchSearch = !searchKeyword || oloName.includes(searchKeyword);
            return matchArea && matchSearch;
        });

        tbody.innerHTML = '';
        if (!filtered || filtered.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" style="text-align: center; padding: 2rem 1.5rem; color: var(--text-muted); font-size: 0.9rem;"><strong>Tidak ada mitra OLO yang cocok</strong><br><span style="font-size: 0.82rem; color: #94a3b8;">Coba ubah kata kunci pencarian atau filter wilayah di atas.</span></td></tr>';
            return;
        }

        // Urutkan OLO: Area KALIMANTAN terlebih dahulu, kemudian Area KTI
        const sortedOlo = [...filtered].sort((a, b) => {
            const areaA = a.area || 'KALIMANTAN';
            const areaB = b.area || 'KALIMANTAN';
            if (areaA === areaB) return (a.olo || '').localeCompare(b.olo || '');
            return areaA === 'KALIMANTAN' ? -1 : 1;
        });

        sortedOlo.forEach(o => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${o.olo || '-'}</strong></td>
                <td style="text-align: center;">${o.record_existing || 0}</td>
                <td style="text-align: center;"><span style="color: #10b981; font-weight: 600;">+${o.record_ao || 0}</span></td>
                <td style="text-align: center;">${o.upgrade || 0}</td>
                <td style="text-align: center;">${o.downgrade || 0}</td>
                <td style="text-align: center;">${o.dropped || 0}</td>
                <td style="text-align: center;"><span class="badge-status-verified">Verified ✓</span></td>
            `;
            tbody.appendChild(tr);
        });
    }

    // Event listeners untuk Infranexia Navy Bar Select (#filter-area-select) & Segmented Pills
    const filterAreaSelectEl = document.getElementById('filter-area-select');
    if (filterAreaSelectEl) {
        filterAreaSelectEl.addEventListener('change', (e) => {
            selectedOloArea = e.target.value || 'ALL';
            renderOloLeaderboard(null);
        });
    }

    const areaFilterBtns = document.querySelectorAll('#olo-area-filter-group .area-filter-btn');
    areaFilterBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            areaFilterBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            selectedOloArea = btn.getAttribute('data-area') || 'ALL';
            if (filterAreaSelectEl) filterAreaSelectEl.value = selectedOloArea;
            renderOloLeaderboard(null);
        });
    });

    // Event listeners untuk Search Inputs (#search-olo-input & #olo-table-search-input) + tombol clear
    const searchOloInputEl = document.getElementById('search-olo-input');
    const clearOloSearchBtn = document.getElementById('clear-olo-search');
    const tableSearchInputEl = document.getElementById('olo-table-search-input');
    const tableClearSearchBtn = document.getElementById('clear-olo-table-search');

    function syncSearchInputs(val) {
        if (searchOloInputEl && searchOloInputEl.value !== val) searchOloInputEl.value = val;
        if (tableSearchInputEl && tableSearchInputEl.value !== val) tableSearchInputEl.value = val;
        
        const hasValue = val.trim().length > 0;
        if (clearOloSearchBtn) clearOloSearchBtn.classList.toggle('hidden', !hasValue);
        if (tableClearSearchBtn) tableClearSearchBtn.classList.toggle('hidden', !hasValue);
        
        renderOloLeaderboard(null);
    }

    if (searchOloInputEl) {
        searchOloInputEl.addEventListener('input', (e) => syncSearchInputs(e.target.value));
    }
    if (tableSearchInputEl) {
        tableSearchInputEl.addEventListener('input', (e) => syncSearchInputs(e.target.value));
    }

    if (clearOloSearchBtn) {
        clearOloSearchBtn.addEventListener('click', (e) => {
            e.preventDefault();
            syncSearchInputs('');
            if (searchOloInputEl) searchOloInputEl.focus();
        });
    }
    if (tableClearSearchBtn) {
        tableClearSearchBtn.addEventListener('click', (e) => {
            e.preventDefault();
            syncSearchInputs('');
            if (tableSearchInputEl) tableSearchInputEl.focus();
        });
    }

    // Load analytics automatically on start
    loadLiveAnalytics();

    let allHistoryData = [];

    function loadHistory() {
        if (!historyTableBody) return;
        historyTableBody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 2rem;">Memuat riwayat laporan...</td></tr>';
        historyEmptyState.classList.add('hidden');

        fetch('/api/history')
            .then(res => {
                if (!res.ok) throw new Error('Gagal memuat riwayat.');
                return res.json();
            })
            .then(data => {
                allHistoryData = data;
                renderHistoryTable();
            })
            .catch(err => {
                console.error(err);
                historyTableBody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--danger-color); padding: 2rem;">Error: ${err.message}</td></tr>`;
            });
    }

    function renderHistoryTable() {
        if (!historyTableBody) return;
        const searchInput = document.getElementById('history-search-input');
        const filterTypeSelect = document.getElementById('history-filter-type');
        const sortBySelect = document.getElementById('history-sort-by');
        const btnClearSearch = document.getElementById('btn-clear-search');

        const query = (searchInput ? searchInput.value : '').trim().toLowerCase();
        const type = filterTypeSelect ? filterTypeSelect.value : 'all';
        const sort = sortBySelect ? sortBySelect.value : 'newest';

        if (btnClearSearch) {
            btnClearSearch.classList.toggle('hidden', query === '');
        }

        let filtered = allHistoryData.filter(file => {
            if (query && !file.filename.toLowerCase().includes(query)) {
                return false;
            }
            if (type === 'xlsx' && !file.filename.endsWith('.xlsx') && !file.filename.endsWith('.xls')) {
                return false;
            }
            if (type === 'zip' && !file.filename.endsWith('.zip')) {
                return false;
            }
            return true;
        });

        filtered.sort((a, b) => {
            if (sort === 'newest') return b.timestamp - a.timestamp;
            if (sort === 'oldest') return a.timestamp - b.timestamp;
            if (sort === 'name_asc') return a.filename.localeCompare(b.filename);
            if (sort === 'size_desc') return b.size - a.size;
            return 0;
        });

        historyTableBody.innerHTML = '';
        if (filtered.length === 0) {
            historyEmptyState.classList.remove('hidden');
            return;
        }

        historyEmptyState.classList.add('hidden');
        filtered.forEach((file, index) => {
            const row = document.createElement('tr');
            
            // Format Date
            const dateObj = new Date(file.timestamp * 1000);
            const dateStr = dateObj.toLocaleDateString('id-ID', {
                day: '2-digit',
                month: 'short',
                year: 'numeric'
            }) + ' ' + dateObj.toLocaleTimeString('id-ID', {
                hour: '2-digit',
                minute: '2-digit'
            });

            // Badge type
            let badgeHtml = '';
            if (file.filename.endsWith('.zip')) {
                badgeHtml = `<span style="display:inline-block; margin-left: 8px; font-size: 0.72rem; background: #eff6ff; color: #2563eb; padding: 2px 6px; border-radius: 4px; font-weight: 600;">ZIP / BA</span>`;
            } else if (file.filename.endsWith('.xlsx')) {
                badgeHtml = `<span style="display:inline-block; margin-left: 8px; font-size: 0.72rem; background: #ecfdf5; color: #059669; padding: 2px 6px; border-radius: 4px; font-weight: 600;">EXCEL</span>`;
            }

            row.innerHTML = `
                <td style="font-weight: 600; color: var(--text-muted);">${index + 1}</td>
                <td style="font-weight: 500; color: var(--text-title);">${file.filename} ${badgeHtml}</td>
                <td>${dateStr}</td>
                <td>${formatBytes(file.size)}</td>
                <td>
                    <div class="history-actions">
                        ${file.has_summary ? `<button type="button" class="btn-table-view" title="Lihat Ringkasan" data-filename="${file.filename}">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="16" height="16">
                                <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                                <circle cx="12" cy="12" r="3"></circle>
                            </svg>
                        </button>` : ''}
                        <a href="${file.url}" class="btn-table-download" title="Unduh File" download="${file.filename}">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="16" height="16">
                                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                                <polyline points="7 10 12 15 17 10"></polyline>
                                <line x1="12" y1="15" x2="12" y2="3"></line>
                            </svg>
                        </a>
                        <button type="button" class="btn-table-delete" title="Hapus dari Riwayat" data-filename="${file.filename}">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="16" height="16">
                                <polyline points="3 6 5 6 21 6"></polyline>
                                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                                <line x1="10" y1="11" x2="10" y2="17"></line>
                                <line x1="14" y1="11" x2="14" y2="17"></line>
                            </svg>
                        </button>
                    </div>
                </td>
            `;
            historyTableBody.appendChild(row);
        });

        // Attach Delete Event Listeners
        document.querySelectorAll('.btn-table-delete').forEach(button => {
            button.addEventListener('click', (e) => {
                const filename = button.getAttribute('data-filename');
                if (confirm(`Apakah Anda yakin ingin menghapus laporan "${filename}" dari riwayat?`)) {
                    deleteHistoryItem(filename);
                }
            });
        });

        // Attach View Event Listeners
        document.querySelectorAll('.btn-table-view').forEach(button => {
            button.addEventListener('click', (e) => {
                const filename = button.getAttribute('data-filename');
                viewHistorySummary(filename);
            });
        });
    }

    // Attach Search & Filter Listeners
    const historySearchInput = document.getElementById('history-search-input');
    const historyFilterType = document.getElementById('history-filter-type');
    const historySortBy = document.getElementById('history-sort-by');
    const btnClearSearch = document.getElementById('btn-clear-search');

    if (historySearchInput) {
        historySearchInput.addEventListener('input', renderHistoryTable);
    }
    if (historyFilterType) {
        historyFilterType.addEventListener('change', renderHistoryTable);
    }
    if (historySortBy) {
        historySortBy.addEventListener('change', renderHistoryTable);
    }
    if (btnClearSearch) {
        btnClearSearch.addEventListener('click', () => {
            if (historySearchInput) {
                historySearchInput.value = '';
                renderHistoryTable();
            }
        });
    }

    function deleteHistoryItem(filename) {
        fetch(`/api/history/delete/${encodeURIComponent(filename)}`, { method: 'DELETE' })
            .then(res => {
                if (!res.ok) throw new Error('Gagal menghapus file.');
                return res.json();
            })
            .then(data => {
                if (data.success) {
                    loadHistory();
                }
            })
            .catch(err => {
                alert(`Error: ${err.message}`);
            });
    }

    function viewHistorySummary(filename) {
        fetch(`/api/history/summary/${encodeURIComponent(filename)}`)
            .then(res => {
                if (!res.ok) throw new Error('Gagal memuat ringkasan.');
                return res.json();
            })
            .then(summary => {
                const formatRupiah = (number) => new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }).format(number);
                
                document.getElementById('modal-filename').textContent = filename;
                document.getElementById('modal-summary-mentah').textContent = formatRupiah(summary.total_mentah || 0);
                document.getElementById('modal-summary-dedup').textContent = formatRupiah(summary.total_setelah_dedup || 0);
                document.getElementById('modal-summary-hasil').textContent = formatRupiah(summary.total_hasil || 0);
                
                const tbody = document.getElementById('modal-preview-table-body');
                tbody.innerHTML = '';
                
                if (summary.per_olo && summary.per_olo.length > 0) {
                    summary.per_olo.forEach(olo => {
                        const tr = document.createElement('tr');
                        tr.innerHTML = `
                            <td style="font-weight: 500; color: var(--text-title);">${olo.olo}</td>
                            <td style="text-align: center;"><span class="badge-count success">${olo.record_existing} baris</span></td>
                            <td style="text-align: center;"><span class="badge-count" style="background-color: rgba(59, 130, 246, 0.1); color: #3b82f6;">${olo.upgrade || 0}</span></td>
                            <td style="text-align: center;"><span class="badge-count" style="background-color: rgba(245, 158, 11, 0.1); color: #f59e0b;">${olo.downgrade || 0}</span></td>
                            <td style="text-align: center;"><span class="badge-count" style="background-color: rgba(239, 68, 68, 0.1); color: #ef4444;">${olo.deactivate || 0}</span></td>
                            <td style="text-align: center;"><span class="badge-count warning">${olo.record_ao} baris</span></td>
                            <td style="text-align: center;"><span class="badge-count danger">${olo.dropped || 0} duplikat</span></td>
                        `;
                        tbody.appendChild(tr);
                    });
                }
                
                document.getElementById('summary-modal').style.display = 'flex';
            })
            .catch(err => {
                alert(`Error: ${err.message}`);
            });
    }

    // Modal close logic
    const modal = document.getElementById('summary-modal');
    if (modal) {
        document.getElementById('modal-close-btn').addEventListener('click', () => {
            modal.style.display = 'none';
        });
        window.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.style.display = 'none';
            }
        });
    }

    // Generator Berita Acara UI Logic
    const docgenHistorySelect = document.getElementById('docgen-history-select');
    const docgenFileInput = document.getElementById('docgen-file-input');
    const oloCheckboxGrid = document.getElementById('olo-checkbox-grid');
    const btnSelectAllOlo = document.getElementById('btn-select-all-olo');
    const btnDeselectAllOlo = document.getElementById('btn-deselect-all-olo');
    const btnGenerateBa = document.getElementById('btn-generate-ba');
    const docgenLoadingCard = document.getElementById('docgen-loading-card');
    const docgenSuccessCard = document.getElementById('docgen-success-card');
    const docgenSuccessMessage = document.getElementById('docgen-success-message');
    const btnDownloadBaZip = document.getElementById('btn-download-ba-zip');

    async function initDocGenView() {
        if (docgenSuccessCard) docgenSuccessCard.classList.add('hidden');
        try {
            const res = await fetch('/api/history');
            const data = await res.json();
            if (docgenHistorySelect) {
                docgenHistorySelect.innerHTML = '<option value="">-- Pilih Laporan dari Riwayat --</option>';
                data.forEach(item => {
                    if (item.filename.endsWith('.xlsx') || item.filename.endsWith('.zip')) {
                        const opt = document.createElement('option');
                        opt.value = item.filename;
                        opt.textContent = `${item.filename} (${formatBytes(item.size)})`;
                        docgenHistorySelect.appendChild(opt);
                    }
                });
            }
        } catch (err) {
            console.error('Gagal memuat riwayat BA:', err);
        }

        try {
            const resOlo = await fetch('/api/olos');
            const dataOlo = await resOlo.json();
            const rawOlos = Array.isArray(dataOlo) ? dataOlo : (dataOlo.olos || []);
            if (oloCheckboxGrid && oloCheckboxGrid.children.length === 0) {
                oloCheckboxGrid.innerHTML = '';
                rawOlos.forEach(item => {
                    const oloName = typeof item === 'string' ? item : (item.name || '');
                    if (!oloName) return;
                    const label = document.createElement('label');
                    label.className = 'olo-checkbox-item checked';
                    label.innerHTML = `
                        <input type="checkbox" name="selected_olo" value="${oloName}" checked>
                        <span>${oloName}</span>
                    `;
                    const chk = label.querySelector('input');
                    chk.addEventListener('change', () => {
                        label.classList.toggle('checked', chk.checked);
                    });
                    oloCheckboxGrid.appendChild(label);
                });
            }
        } catch (err) {
            console.error('Gagal memuat daftar OLO:', err);
        }
    }

    if (btnSelectAllOlo) {
        btnSelectAllOlo.addEventListener('click', () => {
            document.querySelectorAll('#olo-checkbox-grid .olo-checkbox-item').forEach(item => {
                const chk = item.querySelector('input');
                if (chk) {
                    chk.checked = true;
                    item.classList.add('checked');
                }
            });
        });
    }

    if (btnDeselectAllOlo) {
        btnDeselectAllOlo.addEventListener('click', () => {
            document.querySelectorAll('#olo-checkbox-grid .olo-checkbox-item').forEach(item => {
                const chk = item.querySelector('input');
                if (chk) {
                    chk.checked = false;
                    item.classList.remove('checked');
                }
            });
        });
    }

    if (btnGenerateBa) {
        btnGenerateBa.addEventListener('click', async () => {
            const selectedHistory = docgenHistorySelect ? docgenHistorySelect.value : '';
            const fileManual = (docgenFileInput && docgenFileInput.files.length > 0) ? docgenFileInput.files[0] : null;

            if (!selectedHistory && !fileManual) {
                showError('Silakan pilih file dari riwayat atau unggah file Excel hasil rekonsiliasi (.xlsx).');
                return;
            }

            const selectedOlos = [];
            document.querySelectorAll('#olo-checkbox-grid input[name="selected_olo"]:checked').forEach(chk => {
                selectedOlos.push(chk.value);
            });

            const formData = new FormData();
            if (fileManual) {
                formData.append('file', fileManual);
            } else {
                formData.append('filename', selectedHistory);
            }
            formData.append('selected_olos', JSON.stringify(selectedOlos));

            hideError();
            if (docgenLoadingCard) docgenLoadingCard.classList.remove('hidden');
            if (docgenSuccessCard) docgenSuccessCard.classList.add('hidden');
            btnGenerateBa.disabled = true;

            try {
                const response = await fetch('/api/generate-ba', {
                    method: 'POST',
                    body: formData
                });

                const result = await response.json();
                if (!response.ok) {
                    throw new Error(result.error || 'Terjadi kesalahan saat membuat Berita Acara.');
                }

                if (docgenLoadingCard) docgenLoadingCard.classList.add('hidden');
                if (docgenSuccessCard) {
                    docgenSuccessCard.classList.remove('hidden');
                    if (docgenSuccessMessage) {
                        docgenSuccessMessage.textContent = result.message || 'Berita Acara (.DOCX & .PDF) siap diunduh!';
                    }
                    if (btnDownloadBaZip) {
                        btnDownloadBaZip.href = result.download_url;
                    }
                }
            } catch (err) {
                if (docgenLoadingCard) docgenLoadingCard.classList.add('hidden');
                showError(err.message);
            } finally {
                btnGenerateBa.disabled = false;
            }
        });
    }

    // Set initial view state
    hideEl(viewAutomation);
    hideEl(viewDocgen);
    hideEl(viewHistory);
    showEl(viewDashboard);
    if (menuDashboard) menuDashboard.classList.add('active');
    console.log('[init] viewDashboard display=', viewDashboard ? viewDashboard.style.display : 'null');
});

// ==============================================================================
// MASTER DATA OLO MANAGEMENT (NON-IT FRIENDLY)
// ==============================================================================

let globalMasterOlos = [];

window.openOloMasterModal = async function() {
    const modal = document.getElementById('olo-master-modal');
    if (modal) {
        modal.style.display = 'flex';
        await loadMasterOlos();
    }
};

window.closeOloMasterModal = function() {
    const modal = document.getElementById('olo-master-modal');
    if (modal) {
        modal.style.display = 'none';
    }
};

async function loadMasterOlos() {
    try {
        const res = await fetch('/api/olos');
        const data = await res.json();
        if (data.success) {
            globalMasterOlos = data.olos || [];
            renderMasterOloTable(globalMasterOlos);
        }
    } catch (err) {
        console.error('Gagal mengambil master data OLO:', err);
    }
}

function renderMasterOloTable(olos) {
    const tbody = document.getElementById('olo-master-table-body');
    const countSpan = document.getElementById('olo-master-count');
    if (countSpan) countSpan.textContent = olos.length;
    if (!tbody) return;

    tbody.innerHTML = '';
    if (!olos || olos.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: #94a3b8; padding: 1.5rem;">Belum ada data OLO master.</td></tr>';
        return;
    }

    olos.forEach(item => {
        const tr = document.createElement('tr');
        const isKal = (item.area || 'KALIMANTAN').toUpperCase() === 'KALIMANTAN';
        const badgeBg = isKal ? '#ffe4e6' : '#e0f2fe';
        const badgeColor = isKal ? '#e11d48' : '#0284c7';
        
        tr.innerHTML = `
            <td><strong>${item.name || '-'}</strong></td>
            <td style="text-align: center;">
                <span style="display: inline-block; background: ${badgeBg}; color: ${badgeColor}; padding: 0.2rem 0.6rem; border-radius: 50px; font-size: 0.75rem; font-weight: 700;">
                    ${item.area || 'KALIMANTAN'}
                </span>
            </td>
            <td style="font-size: 0.82rem; color: #475569;">${item.kontrak || '-'}</td>
            <td style="font-size: 0.82rem; color: #475569;">${item.account || '-'}</td>
            <td style="text-align: center;">
                <button type="button" onclick="handleEditOlo('${item.name}')" style="background: #f1f5f9; border: 1px solid #cbd5e1; color: #334155; padding: 0.25rem 0.5rem; border-radius: 6px; font-size: 0.75rem; cursor: pointer; margin-right: 4px;">Edit</button>
                <button type="button" onclick="handleDeleteOlo('${item.name}')" style="background: #fef2f2; border: 1px solid #fecaca; color: #ef4444; padding: 0.25rem 0.5rem; border-radius: 6px; font-size: 0.75rem; cursor: pointer;">Hapus</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

window.filterMasterOloTable = function() {
    const query = (document.getElementById('search-olo-master')?.value || '').toLowerCase().trim();
    if (!query) {
        renderMasterOloTable(globalMasterOlos);
        return;
    }
    const filtered = globalMasterOlos.filter(o => 
        (o.name || '').toLowerCase().includes(query) ||
        (o.area || '').toLowerCase().includes(query) ||
        (o.kontrak || '').toLowerCase().includes(query)
    );
    renderMasterOloTable(filtered);
};

window.handleSaveOlo = async function(event) {
    event.preventDefault();
    const nameEl = document.getElementById('olo-form-name');
    const areaEl = document.getElementById('olo-form-area');
    const kontrakEl = document.getElementById('olo-form-kontrak');
    const accountEl = document.getElementById('olo-form-account');

    if (!nameEl || !nameEl.value.trim()) {
        alert('Nama OLO wajib diisi!');
        return;
    }

    const payload = {
        name: nameEl.value.trim(),
        area: areaEl ? areaEl.value : 'KALIMANTAN',
        kontrak: kontrakEl ? kontrakEl.value.trim() : '',
        account: accountEl ? accountEl.value.trim() : ''
    };

    try {
        const res = await fetch('/api/olos', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data.success) {
            alert(data.message || 'Mitra OLO berhasil disimpan!');
            nameEl.value = '';
            if (kontrakEl) kontrakEl.value = '';
            if (accountEl) accountEl.value = '';
            await loadMasterOlos();
        } else {
            alert('Gagal: ' + (data.error || 'Terjadi kesalahan'));
        }
    } catch (err) {
        alert('Terjadi kesalahan koneksi saat menyimpan OLO.');
    }
};

window.handleEditOlo = function(oloName) {
    const item = globalMasterOlos.find(o => o.name === oloName);
    if (!item) return;
    const nameEl = document.getElementById('olo-form-name');
    const areaEl = document.getElementById('olo-form-area');
    const kontrakEl = document.getElementById('olo-form-kontrak');
    const accountEl = document.getElementById('olo-form-account');

    if (nameEl) nameEl.value = item.name || '';
    if (areaEl) areaEl.value = item.area || 'KALIMANTAN';
    if (kontrakEl) kontrakEl.value = item.kontrak || '';
    if (accountEl) accountEl.value = item.account || '';

    nameEl.focus();
};

window.handleDeleteOlo = async function(oloName) {
    if (!confirm(`Apakah Anda yakin ingin menghapus Master Data OLO "${oloName}"?`)) {
        return;
    }
    try {
        const res = await fetch(`/api/olos/${encodeURIComponent(oloName)}`, {
            method: 'DELETE'
        });
        const data = await res.json();
        if (data.success) {
            alert(data.message || 'Mitra OLO berhasil dihapus');
            await loadMasterOlos();
        } else {
            alert('Gagal: ' + (data.error || 'Terjadi kesalahan'));
        }
    } catch (err) {
        alert('Terjadi kesalahan koneksi saat menghapus OLO.');
    }
};
