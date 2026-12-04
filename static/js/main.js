// ─── Keamanan: CSRF & escaping ─────────────────────────────────────────────
// Semua request non-GET ke origin yang sama otomatis membawa header X-CSRFToken.
(function installCsrfFetch() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    const token = meta ? meta.getAttribute('content') : '';
    if (!token || !window.fetch) return;
    const nativeFetch = window.fetch.bind(window);
    window.fetch = function (input, init) {
        init = init || {};
        const method = (init.method || (input && input.method) || 'GET').toUpperCase();
        const url = typeof input === 'string' ? input : (input && input.url) || '';
        const sameOrigin = url.startsWith('/') || url.startsWith(window.location.origin);
        if (sameOrigin && !['GET', 'HEAD', 'OPTIONS'].includes(method)) {
            const headers = new Headers(init.headers || (input && input.headers) || {});
            if (!headers.has('X-CSRFToken')) headers.set('X-CSRFToken', token);
            init = Object.assign({}, init, { headers });
        }
        return nativeFetch(input, init);
    };
})();

// Escape teks sebelum disisipkan ke innerHTML (nama OLO, nama file, pesan error, dll.)
function escapeHtml(value) {
    return String(value === null || value === undefined ? '' : value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

// Argumen string aman untuk atribut onclick="fn(...)": JSON-literal lalu di-escape HTML.
// Contoh: onclick="handleEditOlo(${jsArg(item.name)})"  → aman untuk nama seperti D'NET.
function jsArg(value) {
    return escapeHtml(JSON.stringify(String(value === null || value === undefined ? '' : value)));
}
window.escapeHtml = escapeHtml;

window.jsArg = jsArg;

// Chart.js memakai font & warna aplikasi (tanpa ini legenda jatuh ke font serif bawaan).
if (window.Chart) {
    Chart.defaults.font.family = "'Outfit', sans-serif";
    Chart.defaults.font.size = 12;
}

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

    // ---- Sidebar Collapsible Toggle ----
    const sidebarEl   = document.getElementById('infra-sidebar');
    const mainEl      = document.getElementById('infra-main');
    const sidebarToggleBtn = document.getElementById('sidebar-toggle-btn');

    // Auto-resize charts when sidebar animates
    function resizeCharts() {
        [50, 150, 280].forEach(delay => {
            setTimeout(() => {
                window.dispatchEvent(new Event('resize'));
                ['chartRevInstance','chartOloInstance','chartMutInstance','chartAreaInstance'].forEach(name => {
                    if (window[name]) try { window[name].resize(); } catch(e) {}
                });
            }, delay);
        });
    }

    const isPhone = () => window.matchMedia('(max-width: 767px)').matches;

    function toggleSidebar() {
        if (!sidebarEl) return;
        if (isPhone()) {
            document.body.classList.toggle('nav-open');
            return;
        }
        const isCollapsed = sidebarEl.classList.toggle('collapsed');
        if (mainEl) mainEl.classList.toggle('sidebar-collapsed', isCollapsed);
        resizeCharts();
    }

    if (sidebarToggleBtn) {
        sidebarToggleBtn.addEventListener('click', (e) => { e.stopPropagation(); toggleSidebar(); });
    }
    // HP: tutup laci menu saat area di luar sidebar diketuk
    document.addEventListener('click', (e) => {
        if (document.body.classList.contains('nav-open') && sidebarEl && !sidebarEl.contains(e.target)) {
            document.body.classList.remove('nav-open');
        }
    });

    // Global helper to release any scroll lock from SweetAlert
    function removeSwalLock() {
        try {
            document.documentElement.classList.remove('swal2-shown', 'swal2-height-auto');
            document.body.classList.remove('swal2-shown', 'swal2-height-auto');
            document.body.style.removeProperty('overflow');
            document.body.style.removeProperty('padding-right');
            document.documentElement.style.removeProperty('overflow');
            document.documentElement.style.removeProperty('height');
            document.body.style.removeProperty('height');
        } catch(e) {}
    }
    window.removeSwalLock = removeSwalLock;
    removeSwalLock();

    // Trigger file selection on click
    if (dropZone) {
        dropZone.addEventListener('click', (e) => {
            // Prevent click trigger if clicking the remove button
            if (e.target.closest('#btn-remove')) {
                return;
            }
            if (fileInput) {
                fileInput.value = '';
                fileInput.click();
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

            // Lampirkan Data Adjustment (Tabel C) jika tersedia
            if (typeof window.getAdjustmentPayload === 'function') {
                const adjPayload = window.getAdjustmentPayload();
                if (adjPayload && adjPayload.length > 0) {
                    formData.append('adjustment_data', JSON.stringify(adjPayload));
                }
            }
            if (window._selectedAdjFile) {
                formData.append('adjustment_file', window._selectedAdjFile);
            }
            
            fetch('/upload', {
                method: 'POST',
                headers: {
                    'Accept': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                },
                body: formData
            })
            .then(async (response) => {
                let data = null;
                const contentType = response.headers.get('content-type') || '';
                
                if (contentType.includes('application/json')) {
                    try {
                        data = await response.json();
                    } catch (e) {
                        throw new Error('Format respon server tidak valid.');
                    }
                } else {
                    const text = await response.text();
                    if (response.status === 401 || response.redirected || text.includes('/login') || text.includes('login')) {
                        throw new Error('Sesi login Anda telah kedaluwarsa. Silakan refresh halaman dan login kembali.');
                    }
                    throw new Error(`Terjadi kesalahan server (${response.status}).`);
                }
                
                if (!response.ok || !data || !data.success) {
                    throw new Error(data?.error || 'Terjadi kesalahan sistem saat memproses file.');
                }
                
                const filename = data.filename;
                const downloadUrl = data.download_url;
                const summary = data.summary || {};
                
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
                
                const totalActive = (summary.record_existing || 0) + (summary.record_ao || 0);
                const ingestMatched = document.getElementById('ingest-matched-count');
                const ingestAnomalies = document.getElementById('ingest-anomalies-count');
                const ingestMatchRate = document.getElementById('ingest-match-rate');
                if (ingestMatched) ingestMatched.textContent = `${totalActive.toLocaleString('id-ID')} SID`;
                if (ingestAnomalies) ingestAnomalies.textContent = `${(summary.dropped || 0).toLocaleString('id-ID')} Record`;
                if (ingestMatchRate) {
                    const totalRec = (summary.total_record_awal || 0);
                    const rate = totalRec > 0 ? ((totalActive / totalRec) * 100).toFixed(1) : '100.0';
                    ingestMatchRate.textContent = `${rate}%`;
                }
                
                // Trigger background refresh of Dashboard analytics & Matrix Table
                loadLiveAnalytics();
                loadHistory();
                
                // Show Success
                if (loadingCard) loadingCard.classList.add('hidden');
                if (successCard) successCard.classList.remove('hidden');
            })
            .catch(err => {
                console.error('Upload Error:', err);
                showError(err.message || 'Gagal memproses file.');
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
            if (file.size > 64 * 1024 * 1024) {
                showError('Ukuran file terlalu besar. Batas maksimal 64 MB.');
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
    const menuOloMaster = document.getElementById('menu-olo-master');
    const menuTemplateBa = document.getElementById('menu-template-ba');
    const viewDashboard = document.getElementById('view-dashboard');
    const viewAutomation = document.getElementById('view-automation');
    const viewDocgen = document.getElementById('view-docgen');
    const viewHistory = document.getElementById('view-history');
    const viewOloMaster = document.getElementById('view-olo-master');
    const viewTemplateBa = document.getElementById('view-template-ba');
    const historyTableBody = document.getElementById('history-table-body');
    const historyEmptyState = document.getElementById('history-empty-state');

    const btnRefreshAnalytic = document.getElementById('btn-refresh-analytic');
    if (btnRefreshAnalytic) {
        btnRefreshAnalytic.addEventListener('click', loadLiveAnalytics);
    }

    const analyticPeriodSelector = document.getElementById('analytic-period-selector');
    if (analyticPeriodSelector) {
        analyticPeriodSelector.addEventListener('change', () => {
            updateDashboardAnalytics();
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
        el.style.visibility = 'hidden';
        el.style.opacity = '0';
    }

    function switchView(targetMenu, targetView) {
        console.log('[switchView]', targetMenu && targetMenu.id, '->', targetView && targetView.id);

        const allNavLinks = [
            document.getElementById('menu-dashboard') || menuDashboard,
            document.getElementById('menu-automation') || menuAutomation,
            document.getElementById('menu-docgen') || menuDocgen,
            document.getElementById('menu-history') || menuHistory,
            document.getElementById('menu-olo-master') || menuOloMaster,
            document.getElementById('menu-template-ba') || menuTemplateBa
        ];

        // Reset all navigation items to default inactive styling
        allNavLinks.forEach(m => {
            if (!m) return;
            m.classList.remove('active', 'bg-[#2563eb]', 'text-white', 'font-bold', 'shadow-sm');
            m.classList.add('text-on-surface-variant', 'hover:bg-surface-variant', 'font-medium');
        });

        // Hide ALL 6 views completely first
        const allViews = [
            document.getElementById('view-dashboard') || viewDashboard,
            document.getElementById('view-automation') || viewAutomation,
            document.getElementById('view-docgen') || viewDocgen,
            document.getElementById('view-history') || viewHistory,
            document.getElementById('view-olo-master') || viewOloMaster,
            document.getElementById('view-template-ba') || viewTemplateBa
        ];
        allViews.forEach(v => {
            if (v) hideEl(v);
        });

        // Set active blue highlight on the clicked menu item
        if (targetMenu) {
            targetMenu.classList.remove('text-on-surface-variant', 'hover:bg-surface-variant', 'font-medium');
            targetMenu.classList.add('active', 'bg-[#2563eb]', 'text-white', 'font-bold', 'shadow-sm');
        }

        // Show the target view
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
                topbarSub.textContent = 'Monitoring pendapatan OLO, statistik rekonsiliasi TIF-4 & pengelompokan Area Kalimantan vs KTI';
            } else if (menuId === 'menu-automation') {
                topbarTitle.textContent = 'Pengolahan Sheet Excel';
                topbarSub.textContent = 'Unggah file mentah Excel untuk dikonversi menjadi laporan rekapitulasi secara otomatis';
            } else if (menuId === 'menu-docgen') {
                topbarTitle.textContent = 'Generator BA';
                topbarSub.textContent = 'Eksklusif pembuatan Berita Acara & Surat Pengantar Area Kalimantan';
            } else if (menuId === 'menu-history') {
                topbarTitle.textContent = 'History Hasil Pengolahan';
                topbarSub.textContent = 'Arsip & log pemrosesan rekonsiliasi TIF-4 sebelumnya';
            } else if (menuId === 'menu-olo-master') {
                topbarTitle.textContent = 'Kelola Master Data Mitra OLO';
                topbarSub.textContent = 'Atur Area operasional, nomor kontrak BA, rekening, serta penanggung jawab mitra';
            } else if (menuId === 'menu-template-ba') {
                topbarTitle.textContent = 'Kelola Template Berita Acara';
                topbarSub.textContent = 'Unggah template Word BA (.docx) serta atur pejabat penandatangan Pihak I & Pihak II';
            }
        }

        document.body.classList.remove('nav-open');
        const sidebarNode = document.getElementById('infra-sidebar');
        const mainNode = document.getElementById('infra-main');
        if (window.innerWidth <= 992 && window.innerWidth > 767 && sidebarNode) {
            sidebarNode.classList.add('collapsed');
            if (mainNode) mainNode.classList.add('sidebar-collapsed');
        }
    }

    window.switchInfranexiaView = function(viewName) {
        const mDash    = document.getElementById('menu-dashboard');
        const mAuto    = document.getElementById('menu-automation');
        const mDoc     = document.getElementById('menu-docgen');
        const mHist    = document.getElementById('menu-history');
        const mOlo     = document.getElementById('menu-olo-master');
        const mTemp    = document.getElementById('menu-template-ba');
        const vDash    = document.getElementById('view-dashboard');
        const vAuto    = document.getElementById('view-automation');
        const vDoc     = document.getElementById('view-docgen');
        const vHist    = document.getElementById('view-history');
        const vOlo     = document.getElementById('view-olo-master');
        const vTemp    = document.getElementById('view-template-ba');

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
        } else if (viewName === 'olo-master' || viewName === 'olo') {
            switchView(mOlo, vOlo);
            loadMasterOlos();
        } else if (viewName === 'template-ba' || viewName === 'templates') {
            switchView(mTemp, vTemp);
            loadPihak1Config();
            populateOloDropdownForTemplates();
            populatePihak2QuickOloDropdown();
            loadBaTemplates();
        }
    };

    // Sidebar menu navigation is handled cleanly via switchInfranexiaView inline handler

    // Chart instances (exposed to window so sidebar toggle can resize them)
    let chartRevInstance = null;
    let chartOloInstance = null;
    let chartMutInstance = null;
    let chartAreaInstance = null;
    Object.defineProperties(window, {
        chartRevInstance:  { get: () => chartRevInstance,  set: v => { chartRevInstance  = v; } },
        chartOloInstance:  { get: () => chartOloInstance,  set: v => { chartOloInstance  = v; } },
        chartMutInstance:  { get: () => chartMutInstance,  set: v => { chartMutInstance  = v; } },
        chartAreaInstance: { get: () => chartAreaInstance, set: v => { chartAreaInstance = v; } },
    });

    function formatRupiah(num) {
        if (num === undefined || num === null) return 'Rp 0';
        return 'Rp ' + Math.round(num).toLocaleString('id-ID');
    }

    let selectedOloArea = 'ALL';
    window._latestAnalyticsPeriods = [];

    function checkOloAreaMatch(areaStr, selectedFilter) {
        if (!selectedFilter || selectedFilter === 'ALL') return true;
        const a = (areaStr || '-').toUpperCase().trim();
        const f = (selectedFilter || '').toUpperCase().trim();

        if (f === 'PENDING' || f === '-') return a === '-' || a === 'PENDING' || a === 'PENDING_REVIEW' || !a;
        if (a === f) return true;

        // Area 1 Sumatra (Kode 11)
        if (f.includes('SUMATRA') || f === '11' || f.includes('AREA 1')) {
            return a.includes('SUMATRA') || a === '11' || a.includes('AREA 1');
        }
        // Area 2 Jakarta Jabar Banten (Kode 12 & 13)
        if (f.includes('JAKARTA') || f.includes('JABAR') || f.includes('BANTEN') || f === '12' || f === '13' || f.includes('AREA 2')) {
            return a.includes('JAKARTA') || a.includes('JABAR') || a.includes('BANTEN') || a === '12' || a === '13' || a.includes('AREA 2');
        }
        // Area 3 Jateng DIY (Kode 14)
        if (f.includes('JATENG') || f.includes('DIY') || f === '14') {
            return a.includes('JATENG') || a.includes('DIY') || a === '14';
        }
        // Area 3 Jatim Balnus (Kode 15)
        if (f.includes('JATIM') || f.includes('BALNUS') || f.includes('BALI') || f === '15') {
            return a.includes('JATIM') || a.includes('BALNUS') || a.includes('BALI') || a === '15';
        }
        // Area 4 Kalimantan (Kode 16)
        if (f.includes('KALIMANTAN') || f === '16' || f.includes('AREA 4 KALIMANTAN')) {
            return a.includes('KALIMANTAN') || a === '16' || a.includes('AREA 4 KALIMANTAN');
        }
        // Area 4 KTI (Kode 17)
        if (f.includes('KTI') || f === '17' || f.includes('AREA 4 KTI')) {
            return a.includes('KTI') || a === '17' || a.includes('AREA 4 KTI');
        }

        return false;
    }

    function updateDashboardAnalytics() {
        const periods = window._latestAnalyticsPeriods || [];
        if (!periods || periods.length === 0) return;

        const selector = document.getElementById('analytic-period-selector');
        const selectedPeriodKey = selector ? selector.value : 'ALL_PERIODS';

        const elTotalHasil = document.getElementById('analytic-total-hasil');
        const elGrowthBadge = document.getElementById('analytic-growth-badge');
        const elTotalSsl = document.getElementById('analytic-total-ssl');
        const elAoBadge = document.getElementById('analytic-ao-badge');
        const elDedupCount = document.getElementById('analytic-dedup-count');
        const elDedupSaving = document.getElementById('analytic-dedup-saving');
        const elMutationCount = document.getElementById('analytic-mutation-count');
        const elMutationDetail = document.getElementById('analytic-mutation-detail');

        if (selectedPeriodKey === 'ALL_PERIODS') {
            // --- AGGREGATED ALL PERIODS ---
            let aggTotalHasil = 0;
            let aggTotalMentah = 0;
            let aggTotalSetelahDedup = 0;
            let aggTotalAo = 0;
            let aggTotalDropped = 0;
            let aggTotalUpgrade = 0;
            let aggTotalDowngrade = 0;
            let aggTotalDeactivate = 0;

            const oloAggMap = {};

            periods.forEach((p, index) => {
                const isLatest = index === periods.length - 1;
                const perOlo = p.per_olo || [];
                const filteredOlo = perOlo.filter(o => checkOloAreaMatch(o.area, selectedOloArea));
                
                const allActiveInP = perOlo.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
                const areaActiveInP = filteredOlo.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
                const ratio = allActiveInP > 0 ? (areaActiveInP / allActiveInP) : (selectedOloArea === 'ALL' ? 1 : 0);

                aggTotalHasil += (p.total_hasil || 0) * ratio;
                aggTotalMentah += (p.total_mentah || 0) * ratio;
                aggTotalSetelahDedup += (p.total_setelah_dedup || 0) * ratio;

                filteredOlo.forEach(o => {
                    aggTotalAo += (o.record_ao || 0);
                    aggTotalDropped += (o.dropped || 0);
                    aggTotalUpgrade += (o.upgrade || 0);
                    aggTotalDowngrade += (o.downgrade || 0);
                    aggTotalDeactivate += (o.deactivate || 0);

                    const name = o.olo || 'OLO';
                    const key = name.toUpperCase();
                    if (!oloAggMap[key]) {
                        oloAggMap[key] = {
                            olo: key,
                            area: o.area || 'KALIMANTAN',
                            record_existing: 0,
                            record_ao: 0,
                            upgrade: 0,
                            downgrade: 0,
                            deactivate: 0,
                            dropped: 0
                        };
                    }
                    
                    if (isLatest) {
                        oloAggMap[key].record_existing = (o.record_existing || 0);
                        oloAggMap[key].record_ao = (o.record_ao || 0);
                    }
                    
                    oloAggMap[key].upgrade += (o.upgrade || 0);
                    oloAggMap[key].downgrade += (o.downgrade || 0);
                    oloAggMap[key].deactivate += (o.deactivate || 0);
                    oloAggMap[key].dropped += (o.dropped || 0);
                });
            });

            // For active SSL in All Periods mode, we take active SIDs from the latest period
            const latestP = periods[periods.length - 1];
            const latestFilteredOlo = (latestP.per_olo || []).filter(o => checkOloAreaMatch(o.area, selectedOloArea));
            const activeSslCount = latestFilteredOlo.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);

            const hasilText = formatRupiah(aggTotalHasil);
            const sslText = `${activeSslCount} SID`;
            const dedupText = `${aggTotalDropped} Record`;
            const mutText = `${aggTotalUpgrade + aggTotalDowngrade + aggTotalDeactivate} Perubahan`;

            animateCountUp(elTotalHasil, hasilText);
            if (elGrowthBadge) {
                elGrowthBadge.className = 'text-[11px] font-medium text-white/95 mt-2 flex items-center gap-1.5';
                elGrowthBadge.innerHTML = `<span style="color: #ffffff !important; font-weight: 500;">Akumulasi ${periods.length} Periode</span>`;
            }
            animateCountUp(elTotalSsl, sslText);
            if (elAoBadge) elAoBadge.innerHTML = `<span>+${aggTotalAo} Penambahan Baru</span>`;

            animateCountUp(elDedupCount, dedupText);
            if (elDedupSaving) {
                elDedupSaving.innerHTML = `<span>Deduplikasi</span>`;
            }

            animateCountUp(elMutationCount, mutText);
            if (elMutationDetail) elMutationDetail.innerHTML = `<span>${aggTotalUpgrade} Upgrade • ${aggTotalDowngrade} Downgrade</span>`;
            const aggOloList = Object.values(oloAggMap);
            try { renderOloChart(aggOloList); } catch(e) { console.error('Error renderOloChart:', e); }
            try { renderOloLeaderboard(aggOloList, `Total Semua Bulan (${periods.length} Periode)`, aggTotalHasil); } catch(e) { console.error('Error renderOloLeaderboard:', e); }
            try { renderAreaComparisonChart(aggOloList); } catch(e) { console.error('Error renderAreaComparisonChart:', e); }
            try { renderStatsSummary(aggOloList, periods, `Total Semua Bulan (${periods.length} Periode)`); } catch(e) { console.error('Error renderStatsSummary:', e); }
            try { renderTop5Olo(aggOloList); } catch(e) { console.error('Error renderTop5Olo:', e); }
            updatePeriodBadge(`Semua Periode (${periods.length})`);

        } else {
            // --- SINGLE PERIOD SELECTED ---
            let idx = periods.length - 1;
            if (selectedPeriodKey) {
                const foundIdx = periods.findIndex(p => p.filename === selectedPeriodKey);
                if (foundIdx !== -1) idx = foundIdx;
            }

            const selected = periods[idx];
            const prev = idx > 0 ? periods[idx - 1] : null;

            const filteredOlo = (selected.per_olo || []).filter(o => checkOloAreaMatch(o.area, selectedOloArea));
            const allActiveInP = (selected.per_olo || []).reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
            const areaActiveInP = filteredOlo.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
            const ratio = allActiveInP > 0 ? (areaActiveInP / allActiveInP) : (selectedOloArea === 'ALL' ? 1 : 0);

            const totalHasil = (selected.total_hasil || 0) * ratio;
            const totalMentah = (selected.total_mentah || 0) * ratio;
            const totalSetelahDedup = (selected.total_setelah_dedup || 0) * ratio;

            let prevTotalHasil = 0;
            if (prev) {
                const prevFilteredOlo = (prev.per_olo || []).filter(o => checkOloAreaMatch(o.area, selectedOloArea));
                const prevAllActive = (prev.per_olo || []).reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
                const prevAreaActive = prevFilteredOlo.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
                const prevRatio = prevAllActive > 0 ? (prevAreaActive / prevAllActive) : (selectedOloArea === 'ALL' ? 1 : 0);
                prevTotalHasil = (prev.total_hasil || 0) * prevRatio;
            }

            let growth = 0;
            if (prev && prevTotalHasil > 0) {
                growth = Math.round(((totalHasil - prevTotalHasil) / prevTotalHasil) * 10000) / 100;
            }

            const totEx = filteredOlo.reduce((sum, o) => sum + (o.record_existing || 0), 0);
            const totAo = filteredOlo.reduce((sum, o) => sum + (o.record_ao || 0), 0);
            const totUp = filteredOlo.reduce((sum, o) => sum + (o.upgrade || 0), 0);
            const totDw = filteredOlo.reduce((sum, o) => sum + (o.downgrade || 0), 0);
            const totDe = filteredOlo.reduce((sum, o) => sum + (o.deactivate || 0), 0);
            const totDr = filteredOlo.reduce((sum, o) => sum + (o.dropped || 0), 0);

            const hasilTextS = formatRupiah(totalHasil);
            const sslTextS = `${totEx + totAo} SID`;
            const dedupTextS = `${totDr} Record`;
            const mutTextS = `${totUp + totDw + totDe} Perubahan`;

            animateCountUp(elTotalHasil, hasilTextS);
            if (elGrowthBadge) {
                const isPositive = growth >= 0;
                const prefix = isPositive ? '+' : '';
                elGrowthBadge.className = 'text-[11px] font-medium text-white/95 mt-2 flex items-center gap-1.5';
                if (prev) {
                    elGrowthBadge.innerHTML = `<span style="color: #ffffff !important; font-weight: 500;">${prefix}${growth}% vs bulan lalu</span>`;
                } else {
                    elGrowthBadge.innerHTML = `<span style="color: #ffffff !important; font-weight: 500;">Periode Awal</span>`;
                }
            }

            animateCountUp(elTotalSsl, sslTextS);
            if (elAoBadge) elAoBadge.innerHTML = `<span>+${totAo} Penambahan Baru</span>`;

            animateCountUp(elDedupCount, dedupTextS);
            if (elDedupSaving) {
                elDedupSaving.innerHTML = `<span>Deduplikasi</span>`;
            }

            animateCountUp(elMutationCount, mutTextS);
            if (elMutationDetail) elMutationDetail.innerHTML = `<span>${totUp} Upgrade • ${totDw} Downgrade</span>`;

            try { renderOloChart(filteredOlo); } catch(e) { console.error('Error renderOloChart:', e); }
            try { renderOloLeaderboard(filteredOlo, selected.period_label, totalHasil); } catch(e) { console.error('Error renderOloLeaderboard:', e); }
            try { renderAreaComparisonChart(filteredOlo, selected.period_label); } catch(e) { console.error('Error renderAreaComparisonChart:', e); }
            try { renderStatsSummary(filteredOlo, periods, selected.period_label); } catch(e) { console.error('Error renderStatsSummary:', e); }
            try { renderTop5Olo(filteredOlo); } catch(e) { console.error('Error renderTop5Olo:', e); }
            updatePeriodBadge(selected.period_label);
        }

        try { renderRevenueChart(periods, selectedOloArea); } catch(e) { console.error('Error renderRevenueChart:', e); }
        try { renderMutationChart(periods, selectedOloArea); } catch(e) { console.error('Error renderMutationChart:', e); }
        try { renderAllSparklines(periods, selectedOloArea); } catch(e) { console.error('Error renderAllSparklines:', e); }
    }

    function formatCleanMonthLabel(label, filename = '') {
        const months = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"];
        const str = `${filename || ''} ${label || ''}`.trim();
        
        let foundMonth = null;
        let foundYear = null;
        
        // If "USAGE" in label, prefer USAGE month
        if (str.toUpperCase().includes('USAGE')) {
            const usageParts = str.toUpperCase().split('USAGE')[1].split(/\s+/);
            for (const p of usageParts) {
                const pClean = p.replace(/[^A-Za-z0-9]/g, '');
                for (const m of months) {
                    if (m.toUpperCase() === pClean.toUpperCase()) {
                        foundMonth = m;
                    }
                }
                if (/^\d{4}$/.test(pClean)) {
                    foundYear = pClean;
                }
            }
        }
        
        if (!foundMonth) {
            const tokens = str.split(/[\s_.-]+/);
            for (const t of tokens) {
                for (const m of months) {
                    if (m.toUpperCase() === t.toUpperCase()) {
                        foundMonth = m;
                    }
                }
                if (/^\d{4}$/.test(t)) {
                    foundYear = t;
                }
            }
        }
        
        if (foundMonth) {
            return foundYear ? `${foundMonth} ${foundYear}` : foundMonth;
        }
        return label || filename || 'Periode';
    }

    function loadLiveAnalytics() {
        fetch('/api/analytics')
            .then(res => res.json())
            .then(data => {
                if (!data || !data.success) return;

                const periods = data.periods || [];
                if (periods.length === 0) return;

                periods.forEach(p => {
                    p.period_label = formatCleanMonthLabel(p.period_label, p.filename);
                });

                window._latestAnalyticsPeriods = periods;

                // Populate selector options
                const selector = document.getElementById('analytic-period-selector');
                if (selector) {
                    const currentVal = selector.value;
                    selector.innerHTML = `<option value="ALL_PERIODS">Total Semua Bulan</option>`;

                    for (let i = periods.length - 1; i >= 0; i--) {
                        const opt = document.createElement('option');
                        opt.value = periods[i].filename;
                        opt.textContent = periods[i].period_label;
                        selector.appendChild(opt);
                    }
                    if (currentVal) {
                        selector.value = currentVal;
                    } else {
                        selector.value = periods[periods.length - 1].filename;
                    }
                }

                updateDashboardAnalytics();
                try { updateAutomationViewRealData(periods); } catch(e) { console.error('Error updateAutomationViewRealData:', e); }
            })
            .catch(err => console.error('Error loading analytics:', err));
    }

    function renderRevenueChart(periods, area = 'ALL') {
        const ctx = document.getElementById('chartRevenue');
        if (!ctx) return;
        if (chartRevInstance) {
            try { chartRevInstance.destroy(); } catch (e) {}
            chartRevInstance = null;
        }

        if (!periods || periods.length === 0) return;

        const labels = periods.map(p => p.period_label || 'Periode');
        
        const dataMentah = periods.map(p => {
            const perOlo = p.per_olo || [];
            const filteredOlo = perOlo.filter(o => checkOloAreaMatch(o.area, area));
            const allActive = perOlo.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
            const areaActive = filteredOlo.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
            const ratio = allActive > 0 ? (areaActive / allActive) : (area === 'ALL' ? 1 : 0);
            return Math.round((p.total_mentah || 0) * ratio);
        });

        const dataHasil = periods.map(p => {
            const perOlo = p.per_olo || [];
            const filteredOlo = perOlo.filter(o => checkOloAreaMatch(o.area, area));
            const allActive = perOlo.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
            const areaActive = filteredOlo.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
            const ratio = allActive > 0 ? (areaActive / allActive) : (area === 'ALL' ? 1 : 0);
            return Math.round((p.total_hasil || 0) * ratio);
        });

        chartRevInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Hasil Rekonsiliasi',
                        data: dataHasil,
                        borderColor: '#2563eb',
                        backgroundColor: 'rgba(37, 99, 235, 0.12)',
                        borderWidth: 3,
                        pointBackgroundColor: '#2563eb',
                        pointBorderColor: '#ffffff',
                        pointBorderWidth: 2,
                        pointRadius: 6,
                        pointHoverRadius: 8,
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
                        labels: {
                            boxWidth: 12,
                            font: { family: 'Outfit', size: 11 }
                        }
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
                        beginAtZero: true,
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

        const blueShades = [
            '#1d4ed8', '#2563eb', '#3b82f6', '#60a5fa', '#93c5fd',
            '#1e40af', '#1e3a8a', '#0284c7', '#0369a1', '#0ea5e9',
            '#38bdf8', '#7dd3fc', '#0284c7', '#075985', '#0c4a6e',
            '#4338ca', '#4f46e5', '#6366f1', '#818cf8', '#a5b4fc',
            '#2563eb', '#3b82f6', '#60a5fa', '#93c5fd', '#1d4ed8'
        ];

        chartOloInstance = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: oloNames,
                datasets: [{
                    data: activeSsls,
                    backgroundColor: blueShades.slice(0, oloNames.length),
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            boxWidth: 8,
                            padding: 8,
                            font: { size: 9, family: 'Outfit' }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const pct = total > 0 ? ((context.raw / total) * 100).toFixed(1) : 0;
                                return `${context.label}: ${context.raw} SID (${pct}%)`;
                            }
                        }
                    }
                }
            }
        });
    }

    function renderMutationChart(periods, area = 'ALL') {
        const ctx = document.getElementById('chartMutation');
        if (!ctx) return;
        if (chartMutInstance) chartMutInstance.destroy();

        const labels = periods.map(p => p.period_label || 'Periode');
        
        const exData = periods.map(p => {
            const perOlo = p.per_olo || [];
            const filteredOlo = perOlo.filter(o => checkOloAreaMatch(o.area, area));
            return filteredOlo.reduce((sum, o) => sum + (o.record_existing || 0), 0);
        });

        const aoData = periods.map(p => {
            const perOlo = p.per_olo || [];
            const filteredOlo = perOlo.filter(o => checkOloAreaMatch(o.area, area));
            return filteredOlo.reduce((sum, o) => sum + (o.record_ao || 0), 0);
        });

        const upData = periods.map(p => {
            const perOlo = p.per_olo || [];
            const filteredOlo = perOlo.filter(o => checkOloAreaMatch(o.area, area));
            return filteredOlo.reduce((sum, o) => sum + (o.upgrade || 0), 0);
        });

        const dwData = periods.map(p => {
            const perOlo = p.per_olo || [];
            const filteredOlo = perOlo.filter(o => checkOloAreaMatch(o.area, area));
            return filteredOlo.reduce((sum, o) => sum + (o.downgrade || 0), 0);
        });

        chartMutInstance = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Layanan Existing',
                        data: exData,
                        backgroundColor: '#1e3a8a', // Dark Navy
                        borderRadius: 6
                    },
                    {
                        label: 'Penambahan Baru',
                        data: aoData,
                        backgroundColor: '#2563eb', // Primary Blue
                        borderRadius: 6
                    },
                    {
                        label: 'Upgrade',
                        data: upData,
                        backgroundColor: '#60a5fa', // Light Blue
                        borderRadius: 6
                    },
                    {
                        label: 'Downgrade',
                        data: dwData,
                        backgroundColor: '#dc2626', // Red (from logo)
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
                        labels: { font: { family: 'Outfit', weight: '500', size: 11 } }
                    }
                },
                scales: {
                    x: { stacked: false },
                    y: { 
                        beginAtZero: true,
                        ticks: { stepSize: 50 }
                    }
                }
            }
        });
    }

    /* =====================================================================
       DASHBOARD ENHANCEMENT: NEW RENDERING FUNCTIONS
       ===================================================================== */

    // --- Area Comparison Horizontal Bar Chart ---
    function renderAreaComparisonChart(perOlo, periodLabel) {
        const ctx = document.getElementById('chartAreaComparison');
        if (!ctx) return;
        if (chartAreaInstance) chartAreaInstance.destroy();

        // Area buckets (Nasional 1 s.d 4 + Pending)
        const areaConfig = [
            { key: 'Area 1 Sumatra', label: 'Area 1 Sumatra', color: '#3b82f6' },
            { key: 'Area 2 Jakarta Jabar Banten', label: 'Area 2 Jkt Jbr Btn', color: '#6366f1' },
            { key: 'Area 3 Jateng DIY', label: 'Area 3 Jateng DIY', color: '#06b6d4' },
            { key: 'Area 3 Jatim Balnus', label: 'Area 3 Jatim Balnus', color: '#10b981' },
            { key: 'Area 4 Kalimantan', label: 'Area 4 Kalimantan', color: '#1e3a8a' },
            { key: 'Area 4 KTI', label: 'Area 4 KTI', color: '#8b5cf6' },
        ];

        const counts = {};
        areaConfig.forEach(c => counts[c.key] = 0);
        let pendingSID = 0;

        (perOlo || []).forEach(o => {
            const total = (o.record_existing || 0) + (o.record_ao || 0);
            const a = (o.area || '-').trim();

            let matched = false;
            for (const cfg of areaConfig) {
                if (checkOloAreaMatch(a, cfg.key)) {
                    counts[cfg.key] += total;
                    matched = true;
                    break;
                }
            }
            if (!matched) {
                pendingSID += total;
            }
        });

        const labels = [];
        const data = [];
        const bgColors = [];

        areaConfig.forEach(cfg => {
            if (counts[cfg.key] > 0 || cfg.key.includes('Kalimantan') || cfg.key.includes('KTI')) {
                labels.push(cfg.label);
                data.push(counts[cfg.key]);
                bgColors.push(cfg.color);
            }
        });

        if (pendingSID > 0) {
            labels.push('Pending Review');
            data.push(pendingSID);
            bgColors.push('#f59e0b');
        }

        const totalSID = data.reduce((sum, v) => sum + v, 0);

        chartAreaInstance = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Jumlah Layanan Aktif (SID)',
                    data: data,
                    backgroundColor: bgColors,
                    borderRadius: 6,
                    barThickness: labels.length > 4 ? 18 : 26
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const pct = totalSID > 0 ? ((context.raw / totalSID) * 100).toFixed(1) : 0;
                                return `${context.raw.toLocaleString('id-ID')} SID (${pct}%)`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(val) { return val.toLocaleString('id-ID'); }
                        }
                    },
                    y: {
                        ticks: {
                            font: { family: 'Outfit', weight: '600', size: 11 }
                        }
                    }
                }
            }
        });
    }

    // --- Stats Summary Panel ---
    function renderStatsSummary(perOlo, periods, periodLabel) {
        const elTotalOlo = document.getElementById('stats-total-olo');
        const elAvgSid = document.getElementById('stats-avg-sid');
        const elTopOlo = document.getElementById('stats-top-olo');
        const elBottomOlo = document.getElementById('stats-bottom-olo');
        const elTotalPeriods = document.getElementById('stats-total-periods');
        const elOloPending = document.getElementById('stats-olo-pending');
        const elSubtitle = document.getElementById('stats-summary-subtitle');

        if (!elTotalOlo) return;

        const oloList = (perOlo || []).filter(o => (o.record_existing || 0) + (o.record_ao || 0) > 0);
        const totalSID = oloList.reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
        const avgSid = oloList.length > 0 ? Math.round(totalSID / oloList.length) : 0;

        // Sort to find top and bottom
        const sorted = [...oloList].sort((a, b) => {
            const aTotal = (a.record_existing || 0) + (a.record_ao || 0);
            const bTotal = (b.record_existing || 0) + (b.record_ao || 0);
            return bTotal - aTotal;
        });

        const topOlo = sorted.length > 0 ? sorted[0] : null;
        const bottomOlo = sorted.length > 0 ? sorted[sorted.length - 1] : null;

        const pendingCount = oloList.filter(o => {
            const a = (o.area || '-').toUpperCase().trim();
            return a === '-' || a === 'PENDING' || a === 'PENDING_REVIEW' || !a;
        }).length;

        if (elTotalOlo) elTotalOlo.textContent = oloList.length;
        if (elAvgSid) elAvgSid.textContent = avgSid.toLocaleString('id-ID');
        if (elTopOlo) elTopOlo.textContent = topOlo ? `${topOlo.olo} (${((topOlo.record_existing || 0) + (topOlo.record_ao || 0))})` : '—';
        if (elBottomOlo) elBottomOlo.textContent = bottomOlo ? `${bottomOlo.olo} (${((bottomOlo.record_existing || 0) + (bottomOlo.record_ao || 0))})` : '—';
        if (elTotalPeriods) elTotalPeriods.textContent = (periods || []).length;
        if (elOloPending) {
            const masterPendingCount = (globalMasterOlos && globalMasterOlos.length > 0)
                ? globalMasterOlos.filter(o => o.area === '-' || o.status === 'PENDING_REVIEW').length
                : pendingCount;
            elOloPending.textContent = masterPendingCount;
        }
        if (elSubtitle && periodLabel) elSubtitle.textContent = periodLabel;
    }

    // --- Top 20 Mitra OLO List ---
    function renderTop5Olo(perOlo) {
        const container = document.getElementById('top5-olo-list');
        if (!container) return;

        const oloList = (perOlo || []).map(o => ({
            name: o.olo || 'OLO',
            area: o.area || 'KALIMANTAN',
            total: (o.record_existing || 0) + (o.record_ao || 0),
            existing: o.record_existing || 0,
            ao: o.record_ao || 0
        })).filter(o => o.total > 0);

        oloList.sort((a, b) => b.total - a.total);
        const top20 = oloList.slice(0, 20);
        const maxVal = top20.length > 0 ? top20[0].total : 1;

        container.innerHTML = '';
        if (top20.length === 0) {
            container.innerHTML = '<div class="text-center py-6 text-xs text-on-surface-variant">Tidak ada data mitra OLO aktif</div>';
            return;
        }

        top20.forEach((o, i) => {
            const barWidth = Math.max(10, Math.round((o.total / maxVal) * 100));
            const row = document.createElement('div');
            row.className = 'flex items-center justify-between p-3 rounded-xl bg-surface-container-low border border-surface-container/70 hover:border-[#2563eb]/40 transition-colors';
            
            let rankBadgeClass = 'bg-surface-container text-on-surface-variant';
            if (i === 0) rankBadgeClass = 'bg-[#2563eb] text-white shadow-sm';
            else if (i === 1) rankBadgeClass = 'bg-blue-100 text-[#2563eb] font-bold';
            else if (i === 2) rankBadgeClass = 'bg-blue-50 text-[#2563eb] font-semibold';

            let areaDotClass = 'bg-[#2563eb]';
            if (o.area === 'KTI') areaDotClass = 'bg-indigo-500';
            else if (o.area === 'PENDING' || o.area === '-') areaDotClass = 'bg-amber-500';

            row.innerHTML = `
                <div class="flex items-center gap-3 min-w-0 flex-1 mr-3">
                    <div class="w-6 h-6 rounded-lg flex items-center justify-center font-bold text-xs flex-shrink-0 ${rankBadgeClass}">${i + 1}</div>
                    <div class="min-w-0 flex-1">
                        <div class="font-semibold text-xs text-on-surface truncate">${escapeHtml(o.name)}</div>
                        <div class="text-[10px] text-on-surface-variant flex items-center gap-1.5 mt-0.5">
                            <span class="inline-block w-1.5 h-1.5 rounded-full ${areaDotClass}"></span>
                            <span class="truncate">${escapeHtml(o.area)}</span>
                        </div>
                    </div>
                </div>
                <div class="text-right flex-shrink-0">
                    <div class="font-mono-data text-xs font-semibold text-on-surface">${o.total.toLocaleString('id-ID')} SID</div>
                    <div class="w-16 bg-surface-container rounded-full h-1.5 mt-1 overflow-hidden">
                        <div class="bg-[#2563eb] h-1.5 rounded-full" style="width: ${barWidth}%"></div>
                    </div>
                </div>
            `;
            container.appendChild(row);
        });
    }

    // --- KPI Sparkline Renderer ---
    function renderSparkline(canvasId, data, color) {
        const canvas = document.getElementById(canvasId);
        if (!canvas || !data || data.length < 2) {
            if (canvas) canvas.style.display = 'none';
            return;
        }
        canvas.style.display = 'block';

        const ctx = canvas.getContext('2d');
        const w = canvas.width;
        const h = canvas.height;
        const dpr = window.devicePixelRatio || 1;

        canvas.width = w * dpr;
        canvas.height = h * dpr;
        canvas.style.width = w + 'px';
        canvas.style.height = h + 'px';
        ctx.scale(dpr, dpr);

        const maxVal = Math.max(...data, 1);
        const minVal = Math.min(...data, 0);
        const range = maxVal - minVal || 1;
        const padding = 2;

        ctx.clearRect(0, 0, w, h);

        // Draw gradient fill
        const gradient = ctx.createLinearGradient(0, 0, 0, h);
        gradient.addColorStop(0, color + '30');
        gradient.addColorStop(1, color + '05');

        ctx.beginPath();
        data.forEach((val, i) => {
            const x = padding + (i / (data.length - 1)) * (w - padding * 2);
            const y = h - padding - ((val - minVal) / range) * (h - padding * 2);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        });
        // Close for fill
        ctx.lineTo(w - padding, h - padding);
        ctx.lineTo(padding, h - padding);
        ctx.closePath();
        ctx.fillStyle = gradient;
        ctx.fill();

        // Draw line
        ctx.beginPath();
        data.forEach((val, i) => {
            const x = padding + (i / (data.length - 1)) * (w - padding * 2);
            const y = h - padding - ((val - minVal) / range) * (h - padding * 2);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        });
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.lineJoin = 'round';
        ctx.stroke();

        // Draw end dot
        const lastX = w - padding;
        const lastY = h - padding - ((data[data.length - 1] - minVal) / range) * (h - padding * 2);
        ctx.beginPath();
        ctx.arc(lastX, lastY, 2.5, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
    }

    function renderAllSparklines(periods, area) {
        if (!periods || periods.length < 2) return;

        const revenueData = periods.map(p => {
            const perOlo = p.per_olo || [];
            const filtered = perOlo.filter(o => checkOloAreaMatch(o.area, area));
            const allActive = perOlo.reduce((s, o) => s + (o.record_existing || 0) + (o.record_ao || 0), 0);
            const areaActive = filtered.reduce((s, o) => s + (o.record_existing || 0) + (o.record_ao || 0), 0);
            const ratio = allActive > 0 ? (areaActive / allActive) : (area === 'ALL' ? 1 : 0);
            return Math.round((p.total_hasil || 0) * ratio);
        });

        const sslData = periods.map(p => {
            const filtered = (p.per_olo || []).filter(o => checkOloAreaMatch(o.area, area));
            return filtered.reduce((s, o) => s + (o.record_existing || 0) + (o.record_ao || 0), 0);
        });

        const dedupData = periods.map(p => {
            const filtered = (p.per_olo || []).filter(o => checkOloAreaMatch(o.area, area));
            return filtered.reduce((s, o) => s + (o.dropped || 0), 0);
        });

        const mutationData = periods.map(p => {
            const filtered = (p.per_olo || []).filter(o => checkOloAreaMatch(o.area, area));
            return filtered.reduce((s, o) => s + (o.upgrade || 0) + (o.downgrade || 0) + (o.deactivate || 0), 0);
        });

        renderSparkline('sparkline-revenue', revenueData, '#2563eb');
        renderSparkline('sparkline-ssl', sslData, '#3b82f6');
        renderSparkline('sparkline-dedup', dedupData, '#60a5fa');
        renderSparkline('sparkline-mutation', mutationData, '#93c5fd');
    }

    // --- Count-Up Animation ---
    function animateCountUp(element, targetText) {
        if (!element) return;
        // Extract number from text like "Rp 515.442.065" or "1264 SID"
        const numMatch = targetText.replace(/[Rp\s]/g, '').match(/[\d.,]+/);
        if (!numMatch) {
            element.textContent = targetText;
            return;
        }

        const numStr = numMatch[0].replace(/\./g, '').replace(',', '.');
        const target = parseFloat(numStr);
        if (isNaN(target) || target === 0) {
            element.textContent = targetText;
            return;
        }

        const duration = 800;
        const startTime = performance.now();
        const startVal = 0;

        function update(currentTime) {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            // Ease-out cubic
            const eased = 1 - Math.pow(1 - progress, 3);
            const current = Math.round(startVal + (target - startVal) * eased);

            // Reconstruct formatted text
            if (targetText.startsWith('Rp')) {
                element.textContent = 'Rp ' + current.toLocaleString('id-ID');
            } else if (targetText.includes('SID')) {
                element.textContent = current.toLocaleString('id-ID') + ' SID';
            } else if (targetText.includes('Record')) {
                element.textContent = current.toLocaleString('id-ID') + ' Record';
            } else if (targetText.includes('Perubahan')) {
                element.textContent = current.toLocaleString('id-ID') + ' Perubahan';
            } else {
                element.textContent = current.toLocaleString('id-ID');
            }

            if (progress < 1) {
                requestAnimationFrame(update);
            } else {
                element.textContent = targetText;
            }
        }

        requestAnimationFrame(update);
    }

    // --- Period Badge ---
    function updatePeriodBadge(periodLabel) {
        const badge = document.getElementById('active-period-label');
        if (badge) {
            badge.textContent = periodLabel || '—';
        }
    }

    let currentLeaderboardData = [];

    function renderOloLeaderboard(perOlo, periodLabel, totalHasilValue) {
        if (perOlo !== null && perOlo !== undefined) {
            currentLeaderboardData = perOlo;
            if (totalHasilValue !== undefined) {
                window._currentLeaderboardTotalHasil = totalHasilValue;
            }
        }
        const tbody = document.getElementById('leaderboard-table-body') || document.getElementById('analytic-olo-table-body');
        const subtitle = document.getElementById('analytic-leaderboard-subtitle');
        if (subtitle && periodLabel) subtitle.textContent = `Data rekapitulasi periode ${periodLabel}`;
        if (!tbody) return;

        const searchInputEl = document.getElementById('search-leaderboard') || document.getElementById('olo-table-search-input') || document.getElementById('search-olo-input');
        const searchKeyword = searchInputEl ? searchInputEl.value.trim().toLowerCase() : '';

        const filtered = (currentLeaderboardData || []).filter(o => {
            const oloName = (o.olo || '').toLowerCase();
            const matchArea = checkOloAreaMatch(o.area, selectedOloArea);
            const matchSearch = !searchKeyword || oloName.includes(searchKeyword);
            return matchArea && matchSearch;
        });

        tbody.innerHTML = '';
        if (!filtered || filtered.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center py-8 text-on-surface-variant text-xs"><strong>Tidak ada mitra OLO yang cocok</strong><br><span class="text-[11px] text-on-surface-variant/70">Coba ubah kata kunci pencarian atau filter Area di atas.</span></td></tr>';
            return;
        }

        const totalActiveAll = (currentLeaderboardData || []).reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
        const totalHasil = window._currentLeaderboardTotalHasil || 0;

        const sortedOlo = [...filtered].sort((a, b) => {
            const aRev = (a.total_tagihan !== undefined && a.total_tagihan !== null) ? Number(a.total_tagihan) : (a.total_billing ? Number(a.total_billing) : 0);
            const bRev = (b.total_tagihan !== undefined && b.total_tagihan !== null) ? Number(b.total_tagihan) : (b.total_billing ? Number(b.total_billing) : 0);
            if (bRev !== aRev && (aRev > 0 || bRev > 0)) return bRev - aRev;
            const aTot = (a.record_existing || 0) + (a.record_ao || 0);
            const bTot = (b.record_existing || 0) + (b.record_ao || 0);
            if (bTot !== aTot) return bTot - aTot;
            return (a.olo || '').localeCompare(b.olo || '');
        });

        sortedOlo.forEach((o, index) => {
            const tr = document.createElement('tr');
            tr.className = 'border-b border-surface-container/60 hover:bg-surface-container-low/50 transition-colors';

            const totalSid = (o.record_existing || 0) + (o.record_ao || 0);
            const oloRevenue = (o.total_tagihan !== undefined && o.total_tagihan !== null && Number(o.total_tagihan) > 0) ? Number(o.total_tagihan) :
                               (o.total_billing !== undefined && o.total_billing !== null && Number(o.total_billing) > 0) ? Number(o.total_billing) :
                               (totalActiveAll > 0 ? Math.round((totalSid / totalActiveAll) * totalHasil) : 0);

            const a = (o.area || '-').trim();
            let areaBadge = '<div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium text-amber-800 bg-amber-50/80"><span class="w-1.5 h-1.5 rounded-full bg-amber-500 flex-shrink-0"></span> Pending</div>';
            let kalRp = 0;
            let ktiRp = 0;

            if (a.includes('Sumatra') || a === '11') {
                areaBadge = '<div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium text-blue-700 bg-blue-50/80 border border-blue-200/50"><span class="w-1.5 h-1.5 rounded-full bg-[#3b82f6] flex-shrink-0"></span> Area 1 Sumatra</div>';
            } else if (a.includes('Jakarta') || a.includes('Jabar') || a.includes('Banten') || a === '12' || a === '13') {
                areaBadge = '<div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium text-indigo-700 bg-indigo-50/80 border border-indigo-200/50"><span class="w-1.5 h-1.5 rounded-full bg-[#6366f1] flex-shrink-0"></span> Area 2 Jkt/Jbr</div>';
            } else if (a.includes('Jateng') || a.includes('DIY') || a === '14') {
                areaBadge = '<div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium text-cyan-700 bg-cyan-50/80 border border-cyan-200/50"><span class="w-1.5 h-1.5 rounded-full bg-[#06b6d4] flex-shrink-0"></span> Area 3 Jateng</div>';
            } else if (a.includes('Jatim') || a.includes('Balnus') || a.includes('Bali') || a === '15') {
                areaBadge = '<div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium text-emerald-700 bg-emerald-50/80 border border-emerald-200/50"><span class="w-1.5 h-1.5 rounded-full bg-[#10b981] flex-shrink-0"></span> Area 3 Jatim</div>';
            } else if (a.includes('Kalimantan') || a === '16' || a === 'KALIMANTAN') {
                areaBadge = '<div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium text-slate-700 bg-slate-100/80 border border-slate-200/50"><span class="w-1.5 h-1.5 rounded-full bg-[#1e3a8a] flex-shrink-0"></span> Area 4 Kalimantan</div>';
                kalRp = oloRevenue;
            } else if (a.includes('KTI') || a === '17' || a === 'KTI') {
                areaBadge = '<div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium text-purple-700 bg-purple-50/80 border border-purple-200/50"><span class="w-1.5 h-1.5 rounded-full bg-[#8b5cf6] flex-shrink-0"></span> Area 4 KTI</div>';
                ktiRp = oloRevenue;
            }

            tr.innerHTML = `
                <td class="py-3 px-2 font-mono-data text-xs text-on-surface-variant font-semibold">${index + 1}</td>
                <td class="py-3 px-2">
                    <div class="font-semibold text-on-surface text-sm">${escapeHtml(o.olo || '-')}</div>
                    <div class="text-[11px] text-on-surface-variant font-mono-data">${totalSid.toLocaleString('id-ID')} SID (${(o.record_existing || 0).toLocaleString('id-ID')} Existing • +${(o.record_ao || 0).toLocaleString('id-ID')} Baru)</div>
                </td>
                <td class="py-3 px-2 text-center">${areaBadge}</td>
                <td class="py-3 px-2 text-right font-mono-data text-xs text-on-surface">${kalRp > 0 ? formatRupiah(kalRp) : '—'}</td>
                <td class="py-3 px-2 text-right font-mono-data text-xs text-on-surface">${ktiRp > 0 ? formatRupiah(ktiRp) : '—'}</td>
                <td class="py-3 px-2 text-right font-mono-data text-xs font-semibold text-[#2563eb]">${formatRupiah(oloRevenue)}</td>
            `;
            tbody.appendChild(tr);
        });
    }

    const filterAreaSelectEl = document.getElementById('filter-area-select');
    if (filterAreaSelectEl) {
        filterAreaSelectEl.addEventListener('change', (e) => {
            selectedOloArea = e.target.value || 'ALL';
            
            const areaFilterBtns = document.querySelectorAll('#olo-area-filter-group .area-filter-btn');
            areaFilterBtns.forEach(b => {
                b.classList.toggle('active', (b.getAttribute('data-area') || 'ALL') === selectedOloArea);
            });

            updateDashboardAnalytics();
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

            updateDashboardAnalytics();
        });
    });

    // Event listener untuk Search Leaderboard
    const searchLeaderboardEl = document.getElementById('search-leaderboard');
    if (searchLeaderboardEl) {
        searchLeaderboardEl.addEventListener('input', () => {
            renderOloLeaderboard(null);
        });
    }

    // Event listeners untuk Search Inputs (#search-olo-input & #olo-table-search-input) + tombol clear
    const searchOloInputEl = document.getElementById('search-olo-input');
    const clearOloSearchBtn = document.getElementById('clear-olo-search');
    const tableSearchInputEl = document.getElementById('olo-table-search-input');
    const tableClearSearchBtn = document.getElementById('clear-olo-table-search');

    function syncSearchInputs(val) {
        if (searchOloInputEl && searchOloInputEl.value !== val) searchOloInputEl.value = val;
        if (tableSearchInputEl && tableSearchInputEl.value !== val) tableSearchInputEl.value = val;
        if (searchLeaderboardEl && searchLeaderboardEl.value !== val) searchLeaderboardEl.value = val;
        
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

    // --- Reconciliation Matrix Tabs, Real-Data Table & Search Handlers ---
    let currentMatrixTab = 'all';
    let currentMatrixSearch = '';

    function updateAutomationViewRealData(periods) {
        if (!periods || periods.length === 0) return;
        const latest = periods[periods.length - 1];
        const realOloList = latest.per_olo || [];
        
        let totEx = 0, totAo = 0, totUp = 0, totDw = 0, totDeact = 0, totDrop = 0;
        realOloList.forEach(o => {
            totEx += (o.record_existing || 0);
            totAo += (o.record_ao || 0);
            totUp += (o.upgrade || 0);
            totDw += (o.downgrade || 0);
            totDeact += (o.deactivate || 0);
            totDrop += (o.dropped || 0);
        });

        const totalActive = totEx + totAo;
        const totalMut = totUp + totDw + totDeact;
        const matchRatePct = (totalActive + totDrop > 0)
            ? ((totalActive / (totalActive + totDrop)) * 100).toFixed(1) + '%' 
            : '98.4%';

        const formatRupiah = (number) => {
            return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }).format(number);
        };

        const elMatchRate = document.getElementById('ingest-match-rate');
        const elMatched = document.getElementById('ingest-matched-count');
        const elAnomalies = document.getElementById('ingest-anomalies-count');
        const elHasil = document.getElementById('summary-hasil');
        const elMentah = document.getElementById('summary-mentah');
        const elDedup = document.getElementById('summary-dedup');

        if (elMatchRate) elMatchRate.textContent = matchRatePct;
        if (elMatched) elMatched.textContent = `${totalActive.toLocaleString('id-ID')} SID`;
        if (elAnomalies) elAnomalies.textContent = `${totDrop.toLocaleString('id-ID')} Record`;
        if (elHasil) elHasil.textContent = formatRupiah(latest.total_hasil || 0);
        if (elMentah) elMentah.textContent = formatRupiah(latest.total_mentah || 0);
        if (elDedup) elDedup.textContent = formatRupiah(latest.total_setelah_dedup || 0);

        const bAll = document.getElementById('tab-badge-all');
        const bEx = document.getElementById('tab-badge-existing');
        const bAo = document.getElementById('tab-badge-ao');
        const bDeact = document.getElementById('tab-badge-deact');
        const bDrop = document.getElementById('tab-badge-anomaly');

        if (bAll) bAll.textContent = `${realOloList.length} OLO`;
        if (bEx) bEx.textContent = `${totEx.toLocaleString('id-ID')} SID`;
        if (bAo) bAo.textContent = `${totAo.toLocaleString('id-ID')} SID`;
        if (bDeact) bDeact.textContent = `${totalMut.toLocaleString('id-ID')} Mutasi`;
        if (bDrop) bDrop.textContent = `${totDrop.toLocaleString('id-ID')} Record`;

        renderMatrixTabRows(currentMatrixTab, currentMatrixSearch);
    }

    function renderMatrixTabRows(tabKey, searchQuery) {
        const matrixTableBody = document.getElementById('matrix-table-body');
        const matrixTableFoot = document.getElementById('matrix-table-foot');
        if (!matrixTableBody) return;
        matrixTableBody.innerHTML = '';
        if (matrixTableFoot) matrixTableFoot.innerHTML = '';

        const periods = window._latestAnalyticsPeriods || [];
        const latest = periods.length > 0 ? periods[periods.length - 1] : null;
        let realOloList = latest ? (latest.per_olo || []) : [];

        // Apply Tab Filter
        if (tabKey === 'existing') {
            realOloList = realOloList.filter(o => (o.record_existing || 0) > 0);
        } else if (tabKey === 'ao') {
            realOloList = realOloList.filter(o => (o.record_ao || 0) > 0);
        } else if (tabKey === 'mutation') {
            realOloList = realOloList.filter(o => (o.upgrade || 0) > 0 || (o.downgrade || 0) > 0 || (o.deactivate || 0) > 0);
        } else if (tabKey === 'anomaly') {
            realOloList = realOloList.filter(o => (o.dropped || 0) > 0);
        }

        // Apply Search Filter
        if (searchQuery && searchQuery.trim() !== '') {
            const q = searchQuery.toLowerCase().trim();
            realOloList = realOloList.filter(o => (o.olo || '').toLowerCase().includes(q));
        }

        if (realOloList.length === 0) {
            matrixTableBody.innerHTML = `
                <tr>
                    <td colspan="10" class="text-center py-8 text-on-surface-variant text-xs font-medium">
                        Tidak ada data mitra OLO yang sesuai dengan filter ini.
                    </td>
                </tr>
            `;
            return;
        }

        const totalSIDAll = (latest?.per_olo || []).reduce((sum, o) => sum + (o.record_existing || 0) + (o.record_ao || 0), 0);
        const totalHasil = latest?.total_hasil || 0;

        let sumEx = 0, sumAo = 0, sumUp = 0, sumDw = 0, sumDeact = 0, sumDrop = 0, sumBilling = 0;

        realOloList.forEach((o, idx) => {
            const tr = document.createElement('tr');
            tr.className = 'border-b border-surface-container/60 hover:bg-surface-container-low/50 transition-colors';

            const sidEx = o.record_existing || 0;
            const sidAo = o.record_ao || 0;
            const up = o.upgrade || 0;
            const dw = o.downgrade || 0;
            const deact = o.deactivate || 0;
            const drop = o.dropped || 0;
            const totalSidOlo = sidEx + sidAo;
            const billingEst = totalSIDAll > 0 ? Math.round((totalSidOlo / totalSIDAll) * totalHasil) : 0;

            sumEx += sidEx;
            sumAo += sidAo;
            sumUp += up;
            sumDw += dw;
            sumDeact += deact;
            sumDrop += drop;
            sumBilling += billingEst;

            const areaVal = (o.area || '-').toUpperCase().trim();
            let areaDot = `<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200"><span class="w-2 h-2 rounded-full bg-amber-500"></span> Pending</span>`;
            if (areaVal === 'KALIMANTAN') {
                areaDot = `<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100/90 text-slate-700 border border-slate-200"><span class="w-2 h-2 rounded-full bg-[#2563eb]"></span> Kalimantan</span>`;
            } else if (areaVal === 'KTI') {
                areaDot = `<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100/90 text-slate-700 border border-slate-200"><span class="w-2 h-2 rounded-full bg-indigo-500"></span> KTI</span>`;
            }

            tr.innerHTML = `
                <td class="py-3 px-3 font-mono-data text-xs text-on-surface-variant font-medium">${idx + 1}</td>
                <td class="py-3 px-3 font-semibold text-xs text-on-surface">${escapeHtml(o.olo || 'OLO')}</td>
                <td class="py-3 px-3 text-center">${areaDot}</td>
                <td class="py-3 px-3 text-center font-mono-data text-xs ${sidEx > 0 ? 'text-on-surface font-semibold' : 'text-slate-400'}">${sidEx > 0 ? sidEx.toLocaleString('id-ID') : '-'}</td>
                <td class="py-3 px-3 text-center font-mono-data text-xs ${sidAo > 0 ? 'text-[#2563eb] font-bold' : 'text-slate-400'}">${sidAo > 0 ? '+' + sidAo.toLocaleString('id-ID') : '-'}</td>
                <td class="py-3 px-3 text-center font-mono-data text-xs ${up > 0 ? 'text-emerald-600 font-semibold' : 'text-slate-400'}">${up > 0 ? up.toLocaleString('id-ID') : '-'}</td>
                <td class="py-3 px-3 text-center font-mono-data text-xs ${dw > 0 ? 'text-amber-600 font-semibold' : 'text-slate-400'}">${dw > 0 ? dw.toLocaleString('id-ID') : '-'}</td>
                <td class="py-3 px-3 text-center font-mono-data text-xs ${deact > 0 ? 'text-red-600 font-semibold' : 'text-slate-400'}">${deact > 0 ? deact.toLocaleString('id-ID') : '-'}</td>
                <td class="py-3 px-3 text-center font-mono-data text-xs ${drop > 0 ? 'text-slate-600 font-semibold' : 'text-slate-400'}">${drop > 0 ? drop.toLocaleString('id-ID') : '-'}</td>
                <td class="py-3 px-3 text-right font-mono-data text-xs font-semibold text-on-surface">${billingEst > 0 ? 'Rp ' + billingEst.toLocaleString('id-ID') : 'Rp 0'}</td>
            `;
            matrixTableBody.appendChild(tr);
        });

        // Populate Table Foot Summary
        if (matrixTableFoot) {
            matrixTableFoot.innerHTML = `
                <tr>
                    <td class="py-3 px-3 text-center" colspan="3">TOTAL REKAPITULASI (${realOloList.length} OLO)</td>
                    <td class="py-3 px-3 text-center font-mono-data">${sumEx.toLocaleString('id-ID')}</td>
                    <td class="py-3 px-3 text-center font-mono-data text-[#2563eb]">${sumAo > 0 ? '+' + sumAo.toLocaleString('id-ID') : '0'}</td>
                    <td class="py-3 px-3 text-center font-mono-data text-emerald-600">${sumUp.toLocaleString('id-ID')}</td>
                    <td class="py-3 px-3 text-center font-mono-data text-amber-600">${sumDw.toLocaleString('id-ID')}</td>
                    <td class="py-3 px-3 text-center font-mono-data text-red-600">${sumDeact.toLocaleString('id-ID')}</td>
                    <td class="py-3 px-3 text-center font-mono-data">${sumDrop.toLocaleString('id-ID')}</td>
                    <td class="py-3 px-3 text-right font-mono-data font-bold">Rp ${sumBilling.toLocaleString('id-ID')}</td>
                </tr>
            `;
        }
    }

    // Tabs Click Event
    const matrixTabBtns = document.querySelectorAll('.matrix-tab-btn');
    matrixTabBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            matrixTabBtns.forEach(b => {
                b.className = 'matrix-tab-btn pb-3 text-on-surface-variant hover:text-on-surface font-medium text-xs transition-colors whitespace-nowrap flex items-center gap-2';
            });
            btn.className = 'matrix-tab-btn pb-3 text-[#2563eb] border-b-2 border-[#2563eb] font-semibold text-xs whitespace-nowrap flex items-center gap-2';
            currentMatrixTab = btn.getAttribute('data-tab') || 'all';
            renderMatrixTabRows(currentMatrixTab, currentMatrixSearch);
        });
    });

    // Real-time Search Handler for Matrix OLO Table
    const searchMatrixOlo = document.getElementById('search-matrix-olo');
    if (searchMatrixOlo) {
        searchMatrixOlo.addEventListener('input', (e) => {
            currentMatrixSearch = e.target.value;
            renderMatrixTabRows(currentMatrixTab, currentMatrixSearch);
        });
    }

    // Load analytics automatically on start
    loadLiveAnalytics();
    loadMasterOlos();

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
                historyTableBody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--danger-color); padding: 2rem;">Error: ${escapeHtml(err.message)}</td></tr>`;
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
            
            // Format Date (Full month name e.g. '30 Agustus 2026')
            const dateObj = new Date(file.timestamp * 1000);
            const dateStr = dateObj.toLocaleDateString('id-ID', {
                day: '2-digit',
                month: 'long',
                year: 'numeric'
            });

            // Badge type
            let badgeHtml = '';
            if (file.filename.endsWith('.zip')) {
                badgeHtml = `<span style="display:inline-block; margin-left: 8px; font-size: 0.68rem; background: transparent; border: 1px solid #cbd5e1; color: #475569; padding: 2px 6px; border-radius: 6px; font-weight: 600; letter-spacing: 0.5px;">ZIP / BA</span>`;
            } else if (file.filename.endsWith('.xlsx')) {
                badgeHtml = `<span style="display:inline-block; margin-left: 8px; font-size: 0.68rem; background: transparent; border: 1px solid #cbd5e1; color: #475569; padding: 2px 6px; border-radius: 6px; font-weight: 600; letter-spacing: 0.5px;">EXCEL</span>`;
            }

            row.innerHTML = `
                <td style="font-weight: 600; color: var(--text-muted);">${index + 1}</td>
                <td style="font-weight: 500; color: var(--text-title);">${escapeHtml(file.filename)} ${badgeHtml}</td>
                <td>${dateStr}</td>
                <td>${formatBytes(file.size)}</td>
                <td>
                    <div class="history-actions">
                        ${file.has_summary ? `<button type="button" class="btn-table-view" title="Lihat Ringkasan" data-filename="${escapeHtml(file.filename)}" onclick="window.viewHistorySummary(${jsArg(file.filename)})">
                            <span class="material-symbols-outlined" style="font-size: 17px; pointer-events: none;">visibility</span>
                        </button>` : ''}
                        <a href="${escapeHtml(file.url)}" class="btn-table-download" title="Unduh File" download="${escapeHtml(file.filename)}">
                            <span class="material-symbols-outlined" style="font-size: 17px; pointer-events: none;">download</span>
                        </a>
                        <button type="button" class="btn-table-delete" title="Hapus dari Riwayat" data-filename="${escapeHtml(file.filename)}" onclick="window.deleteHistoryItem(${jsArg(file.filename)})">
                            <span class="material-symbols-outlined" style="font-size: 17px; pointer-events: none;">delete</span>
                        </button>
                    </div>
                </td>
            `;
            historyTableBody.appendChild(row);
        });

        // Attach event delegation for View and Delete actions on history table
        historyTableBody.onclick = (e) => {
            const btnView = e.target.closest('.btn-table-view');
            if (btnView) {
                e.preventDefault();
                e.stopPropagation();
                const filename = btnView.getAttribute('data-filename');
                if (filename) window.viewHistorySummary(filename);
                return;
            }
            const btnDelete = e.target.closest('.btn-table-delete');
            if (btnDelete) {
                e.preventDefault();
                e.stopPropagation();
                const filename = btnDelete.getAttribute('data-filename');
                if (filename) window.deleteHistoryItem(filename);
                return;
            }
        };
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
        Swal.fire({
            html: `
                <div style="text-align: left;">
                    <div style="display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 0.75rem;">
                        <h3 style="font-family: var(--font-heading, sans-serif); font-size: 1.05rem; font-weight: 600; color: #0f172a; margin: 0;">Hapus Laporan Rekonsiliasi</h3>
                        <button type="button" id="btn-x-close-del" style="background: transparent; border: none; color: #94a3b8; cursor: pointer; padding: 2px; border-radius: 4px; display: flex; transition: color 0.15s;" onmouseover="this.style.color='#475569'" onmouseout="this.style.color='#94a3b8'" aria-label="Tutup Dialog">
                            <span class="material-symbols-outlined" style="font-size: 18px;">close</span>
                        </button>
                    </div>
                    
                    <p style="font-size: 0.85rem; color: #475569; line-height: 1.5; margin: 0 0 1.25rem 0;">
                        Apakah Anda yakin ingin menghapus berkas <code style="font-family: ui-monospace, monospace; font-size: 0.8rem; background: #f1f5f9; color: #0f172a; padding: 0.15rem 0.4rem; border-radius: 0.25rem; border: 1px solid #e2e8f0; font-weight: 500;">${escapeHtml(filename)}</code>? Tindakan ini bersifat permanen dan akan menghapus data riwayat serta ringkasan analitik terkait.
                    </p>

                    <div style="display: flex; justify-content: flex-end; gap: 0.5rem; border-top: 1px solid #f1f5f9; padding-top: 0.875rem;">
                        <button type="button" id="btn-del-cancel" class="shadcn-btn-secondary" style="height: 34px; padding: 0 0.95rem; font-size: 0.8125rem; font-weight: 500; border-radius: 0.5rem;">Batal</button>
                        <button type="button" id="btn-del-confirm" class="shadcn-btn-destructive" style="height: 34px; padding: 0 0.95rem; font-size: 0.8125rem; font-weight: 500; border-radius: 0.5rem;">Hapus Laporan</button>
                    </div>
                </div>
            `,
            showConfirmButton: false,
            showCancelButton: false,
            allowOutsideClick: true,
            allowEscapeKey: true,
            customClass: {
                container: 'shadcn-dialog-container',
                popup: 'shadcn-dialog-popup',
                htmlContainer: 'shadcn-dialog-html'
            },
            buttonsStyling: false,
            didOpen: (popup) => {
                const btnCancel = popup.querySelector('#btn-del-cancel');
                if (btnCancel) btnCancel.onclick = () => { Swal.close(); removeSwalLock(); };
                const btnX = popup.querySelector('#btn-x-close-del');
                if (btnX) btnX.onclick = () => { Swal.close(); removeSwalLock(); };
                const btnConfirm = popup.querySelector('#btn-del-confirm');
                if (btnConfirm) {
                    btnConfirm.onclick = () => {
                        performDeleteHistory(filename);
                    };
                }
            },
            didClose: () => {
                removeSwalLock();
            }
        });
    }

    function performDeleteHistory(filename) {
        // 1. Instant optimistic UI removal: immediately hide the row from view
        allHistoryData = allHistoryData.filter(f => f.filename !== filename);
        renderHistoryTable();

        Swal.fire({
            html: `
                <div style="text-align: left; display: flex; align-items: center; gap: 0.75rem; padding: 0.25rem 0;">
                    <span class="animate-spin inline-block w-4 h-4 border-2 border-slate-700 border-t-transparent rounded-full flex-shrink-0"></span>
                    <div>
                        <h4 style="font-size: 0.875rem; font-weight: 600; color: #0f172a; margin: 0;">Menghapus Laporan</h4>
                        <p style="font-size: 0.75rem; color: #64748b; margin: 2px 0 0 0;">Sedang membersihkan berkas dan sinkronisasi data...</p>
                    </div>
                </div>
            `,
            allowOutsideClick: false,
            showConfirmButton: false,
            customClass: {
                container: 'shadcn-dialog-container',
                popup: 'shadcn-dialog-popup',
                htmlContainer: 'shadcn-dialog-html'
            }
        });

        fetch(`/api/history/delete/${encodeURIComponent(filename)}`, { method: 'DELETE' })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    Swal.fire({
                        html: `
                            <div style="text-align: left; display: flex; align-items: center; gap: 0.75rem; padding: 0.25rem 0;">
                                <div style="width: 20px; height: 20px; border-radius: 50%; background: #ecfdf5; color: #059669; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">
                                    <span class="material-symbols-outlined" style="font-size: 14px;">check</span>
                                </div>
                                <div>
                                    <h4 style="font-size: 0.875rem; font-weight: 600; color: #0f172a; margin: 0;">Laporan Dihapus</h4>
                                    <p style="font-size: 0.75rem; color: #64748b; margin: 2px 0 0 0;">Berkas berhasil dibersihkan dari server.</p>
                                </div>
                            </div>
                        `,
                        showConfirmButton: false,
                        timer: 1100,
                        timerProgressBar: false,
                        customClass: {
                            container: 'shadcn-dialog-container',
                            popup: 'shadcn-dialog-popup',
                            htmlContainer: 'shadcn-dialog-html'
                        },
                        didClose: () => {
                            removeSwalLock();
                            loadHistory();
                            loadLiveAnalytics();
                        }
                    });
                } else {
                    throw new Error(data.error || 'Gagal menghapus riwayat');
                }
            })
            .catch(err => {
                loadHistory();
                Swal.fire({
                    html: `
                        <div style="text-align: left;">
                            <div style="display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 0.5rem;">
                                <h3 style="font-size: 0.95rem; font-weight: 600; color: #991b1b; margin: 0;">Gagal Menghapus</h3>
                                <button type="button" id="btn-del-err-close" style="background: transparent; border: none; color: #94a3b8; cursor: pointer; padding: 2px;" aria-label="Tutup">
                                    <span class="material-symbols-outlined" style="font-size: 18px;">close</span>
                                </button>
                            </div>
                            <p style="font-size: 0.82rem; color: #475569; margin: 0 0 1rem 0;">${escapeHtml(err.message)}</p>
                            <div style="display: flex; justify-content: flex-end;">
                                <button type="button" id="btn-del-err-ok" class="shadcn-btn-secondary" style="height: 32px; padding: 0 0.85rem; font-size: 0.8125rem;">Tutup</button>
                            </div>
                        </div>
                    `,
                    showConfirmButton: false,
                    customClass: {
                        container: 'shadcn-dialog-container',
                        popup: 'shadcn-dialog-popup',
                        htmlContainer: 'shadcn-dialog-html'
                    },
                    buttonsStyling: false,
                    didOpen: (popup) => {
                        const btnClose = popup.querySelector('#btn-del-err-close');
                        if (btnClose) btnClose.onclick = () => { Swal.close(); removeSwalLock(); };
                        const btnOk = popup.querySelector('#btn-del-err-ok');
                        if (btnOk) btnOk.onclick = () => { Swal.close(); removeSwalLock(); };
                    },
                    didClose: () => {
                        removeSwalLock();
                    }
                });
            });
    }

    function viewHistorySummary(filename) {
        Swal.fire({
            html: `
                <div class="shadcn-dialog-icon-wrapper loading" style="width: 3rem; height: 3rem; margin: 0 auto 0.75rem auto;">
                    <span class="animate-spin inline-block w-5 h-5 border-2 border-blue-600 border-t-transparent rounded-full"></span>
                </div>
                <h3 class="shadcn-dialog-title" style="font-size: 1.1rem; margin-bottom: 0.25rem;">Memuat Ringkasan Laporan...</h3>
                <p class="shadcn-dialog-desc" style="font-size: 0.78rem; margin: 0; font-family: monospace;">${escapeHtml(filename)}</p>
            `,
            showConfirmButton: false,
            allowOutsideClick: false,
            customClass: {
                container: 'shadcn-dialog-container',
                popup: 'shadcn-dialog-popup',
                htmlContainer: 'shadcn-dialog-html'
            }
        });

        fetch(`/api/history/summary/${encodeURIComponent(filename)}`)
            .then(res => {
                if (!res.ok) throw new Error('Gagal memuat ringkasan atau berkas summary tidak ditemukan.');
                return res.json();
            })
            .then(summary => {
                const formatRupiah = (num) => new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }).format(num || 0);

                const perOlo = summary.per_olo || [];
                let totExisting = 0, totUpgrade = 0, totDowngrade = 0, totDeact = 0, totBaru = 0, totDropped = 0;

                let tableRowsHtml = '';
                if (perOlo.length === 0) {
                    tableRowsHtml = `<tr><td colspan="7" style="text-align: center; color: #94a3b8; padding: 2rem 1rem; font-size: 0.85rem;">Tidak ada rincian data OLO ditemukan.</td></tr>`;
                } else {
                    perOlo.forEach(o => {
                        const ex = parseInt(o.record_existing || 0, 10);
                        const up = parseInt(o.upgrade || 0, 10);
                        const dw = parseInt(o.downgrade || 0, 10);
                        const de = parseInt(o.deactivate || 0, 10);
                        const ba = parseInt(o.record_ao || 0, 10);
                        const dr = parseInt(o.dropped || 0, 10);

                        totExisting += ex;
                        totUpgrade += up;
                        totDowngrade += dw;
                        totDeact += de;
                        totBaru += ba;
                        totDropped += dr;

                        tableRowsHtml += `
                            <tr>
                                <td style="font-weight: 600; color: #0f172a; padding: 0.6rem 0.75rem;">${escapeHtml(o.olo || '-')}</td>
                                <td style="text-align: center; font-family: monospace; font-size: 0.8rem; padding: 0.6rem 0.75rem; ${ex > 0 ? 'font-weight: 600; color: #334155;' : 'color: #94a3b8;'}">${ex > 0 ? ex.toLocaleString('id-ID') : '—'}</td>
                                <td style="text-align: center; font-family: monospace; font-size: 0.8rem; padding: 0.6rem 0.75rem; ${up > 0 ? 'font-weight: 600; color: #059669;' : 'color: #94a3b8;'}">${up > 0 ? '+' + up : '—'}</td>
                                <td style="text-align: center; font-family: monospace; font-size: 0.8rem; padding: 0.6rem 0.75rem; ${dw > 0 ? 'font-weight: 600; color: #d97706;' : 'color: #94a3b8;'}">${dw > 0 ? '-' + dw : '—'}</td>
                                <td style="text-align: center; font-family: monospace; font-size: 0.8rem; padding: 0.6rem 0.75rem; ${de > 0 ? 'font-weight: 600; color: #dc2626;' : 'color: #94a3b8;'}">${de > 0 ? de : '—'}</td>
                                <td style="text-align: center; font-family: monospace; font-size: 0.8rem; padding: 0.6rem 0.75rem; ${ba > 0 ? 'font-weight: 700; color: #2563eb;' : 'color: #94a3b8;'}">${ba > 0 ? '+' + ba : '—'}</td>
                                <td style="text-align: center; font-family: monospace; font-size: 0.8rem; padding: 0.6rem 0.75rem; ${dr > 0 ? 'font-weight: 600; color: #64748b;' : 'color: #94a3b8;'}">${dr > 0 ? dr : '—'}</td>
                            </tr>
                        `;
                    });
                }

                Swal.fire({
                    html: `
                        <div style="display: flex; align-items: flex-start; justify-content: space-between; padding-bottom: 0.75rem; border-bottom: 1px solid #f1f5f9; margin-bottom: 1rem; text-align: left;">
                            <div style="min-width: 0; flex: 1;">
                                <h3 style="font-size: 1.1rem; font-weight: 700; color: #0f172a; margin: 0; line-height: 1.25;">Ringkasan Hasil Rekonsiliasi</h3>
                                <p style="font-size: 0.75rem; color: #64748b; font-family: ui-monospace, monospace; margin: 3px 0 0 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${escapeHtml(filename)}</p>
                            </div>
                            <button type="button" id="btn-x-close-summary" class="shadcn-dialog-close-btn" aria-label="Tutup Dialog" style="position: static; margin-left: 0.5rem;">
                                <span class="material-symbols-outlined" style="font-size: 18px;">close</span>
                            </button>
                        </div>

                        <!-- 3 KPI Cards -->
                        <div class="shadcn-summary-grid" style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.75rem; margin-bottom: 1rem;">
                            <div class="shadcn-summary-card">
                                <div class="label">Total Pendapatan Mentah</div>
                                <div class="val" style="color: #334155; font-size: 1.1rem;">${formatRupiah(summary.total_mentah)}</div>
                            </div>
                            <div class="shadcn-summary-card">
                                <div class="label">Setelah Deduplikasi</div>
                                <div class="val" style="color: #334155; font-size: 1.1rem;">${formatRupiah(summary.total_setelah_dedup)}</div>
                            </div>
                            <div class="shadcn-summary-card highlight">
                                <div class="label">Total Hasil Akhir (Net)</div>
                                <div class="val" style="color: #1d4ed8; font-size: 1.1rem;">${formatRupiah(summary.total_hasil)}</div>
                            </div>
                        </div>

                        <!-- OLO Table Header -->
                        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.4rem; text-align: left;">
                            <span style="font-size: 0.76rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: #475569;">Rincian Mutasi Per Mitra OLO</span>
                            <span style="font-size: 0.7rem; color: #64748b; background: #f1f5f9; padding: 2px 8px; border-radius: 9999px; font-weight: 600;">${perOlo.length} Mitra</span>
                        </div>

                        <!-- OLO Table Breakdown -->
                        <div class="shadcn-summary-table-wrap" style="max-height: 280px; overflow-y: auto; border: 1px solid #e2e8f0; border-radius: 0.75rem; background: #ffffff; margin-bottom: 1rem;">
                            <table class="shadcn-summary-table" style="width: 100%; border-collapse: collapse; font-size: 0.8rem;">
                                <thead>
                                    <tr>
                                        <th style="background: #f8fafc; color: #475569; font-weight: 600; padding: 0.65rem 0.75rem; text-align: left; position: sticky; top: 0; z-index: 10; border-bottom: 1px solid #e2e8f0;">Mitra OLO</th>
                                        <th style="background: #f8fafc; color: #475569; font-weight: 600; padding: 0.65rem 0.75rem; text-align: center; position: sticky; top: 0; z-index: 10; border-bottom: 1px solid #e2e8f0;">Existing</th>
                                        <th style="background: #f8fafc; color: #475569; font-weight: 600; padding: 0.65rem 0.75rem; text-align: center; position: sticky; top: 0; z-index: 10; border-bottom: 1px solid #e2e8f0;">Upgrade</th>
                                        <th style="background: #f8fafc; color: #475569; font-weight: 600; padding: 0.65rem 0.75rem; text-align: center; position: sticky; top: 0; z-index: 10; border-bottom: 1px solid #e2e8f0;">Downgrade</th>
                                        <th style="background: #f8fafc; color: #475569; font-weight: 600; padding: 0.65rem 0.75rem; text-align: center; position: sticky; top: 0; z-index: 10; border-bottom: 1px solid #e2e8f0;">Deaktivasi</th>
                                        <th style="background: #f8fafc; color: #475569; font-weight: 600; padding: 0.65rem 0.75rem; text-align: center; position: sticky; top: 0; z-index: 10; border-bottom: 1px solid #e2e8f0;">Baru (AO)</th>
                                        <th style="background: #f8fafc; color: #475569; font-weight: 600; padding: 0.65rem 0.75rem; text-align: center; position: sticky; top: 0; z-index: 10; border-bottom: 1px solid #e2e8f0;">Dropped</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${tableRowsHtml}
                                </tbody>
                                <tfoot>
                                    <tr>
                                        <td style="padding: 0.65rem 0.75rem; font-weight: 700; color: #0f172a; background: #f8fafc; border-top: 2px solid #cbd5e1; position: sticky; bottom: 0;">TOTAL (${perOlo.length} OLO)</td>
                                        <td style="padding: 0.65rem 0.75rem; text-align: center; font-family: monospace; font-weight: 700; color: #0f172a; background: #f8fafc; border-top: 2px solid #cbd5e1; position: sticky; bottom: 0;">${totExisting.toLocaleString('id-ID')}</td>
                                        <td style="padding: 0.65rem 0.75rem; text-align: center; font-family: monospace; font-weight: 700; color: #059669; background: #f8fafc; border-top: 2px solid #cbd5e1; position: sticky; bottom: 0;">${totUpgrade > 0 ? '+' + totUpgrade : '—'}</td>
                                        <td style="padding: 0.65rem 0.75rem; text-align: center; font-family: monospace; font-weight: 700; color: #d97706; background: #f8fafc; border-top: 2px solid #cbd5e1; position: sticky; bottom: 0;">${totDowngrade > 0 ? '-' + totDowngrade : '—'}</td>
                                        <td style="padding: 0.65rem 0.75rem; text-align: center; font-family: monospace; font-weight: 700; color: #dc2626; background: #f8fafc; border-top: 2px solid #cbd5e1; position: sticky; bottom: 0;">${totDeact > 0 ? totDeact : '—'}</td>
                                        <td style="padding: 0.65rem 0.75rem; text-align: center; font-family: monospace; font-weight: 700; color: #2563eb; background: #f8fafc; border-top: 2px solid #cbd5e1; position: sticky; bottom: 0;">${totBaru > 0 ? '+' + totBaru : '—'}</td>
                                        <td style="padding: 0.65rem 0.75rem; text-align: center; font-family: monospace; font-weight: 700; color: #64748b; background: #f8fafc; border-top: 2px solid #cbd5e1; position: sticky; bottom: 0;">${totDropped > 0 ? totDropped : '—'}</td>
                                    </tr>
                                </tfoot>
                            </table>
                        </div>

                        <div class="shadcn-dialog-actions" style="display: flex; justify-content: flex-end; gap: 0.75rem; padding-top: 0.85rem; border-top: 1px solid #f1f5f9; margin: 0;">
                            <button type="button" id="btn-close-summary-modal" class="shadcn-btn-secondary" style="height: 38px; padding: 0 1.25rem; font-size: 0.82rem;">
                                Tutup
                            </button>
                            <a href="/api/download/${encodeURIComponent(filename)}" class="shadcn-btn-primary" download="${escapeHtml(filename)}" style="height: 38px; padding: 0 1.25rem; font-size: 0.82rem; text-decoration: none;">
                                <span class="material-symbols-outlined" style="font-size: 17px;">download</span>
                                <span>Unduh File Excel</span>
                            </a>
                        </div>
                    `,
                    showConfirmButton: false,
                    showCancelButton: false,
                    allowOutsideClick: true,
                    allowEscapeKey: true,
                    customClass: {
                        container: 'shadcn-dialog-container',
                        popup: 'shadcn-dialog-popup shadcn-wide-modal',
                        htmlContainer: 'shadcn-dialog-html'
                    },
                    buttonsStyling: false,
                    didOpen: (popup) => {
                        const closeHandler = (e) => {
                            if (e) {
                                e.preventDefault();
                                e.stopPropagation();
                            }
                            Swal.close();
                            removeSwalLock();
                        };
                        const btnClose = popup.querySelector('#btn-close-summary-modal');
                        if (btnClose) btnClose.onclick = closeHandler;
                        const btnX = popup.querySelector('#btn-x-close-summary');
                        if (btnX) btnX.onclick = closeHandler;
                    },
                    didClose: () => {
                        removeSwalLock();
                    }
                });
            })
            .catch(err => {
                Swal.fire({
                    html: `
                        <div class="shadcn-dialog-icon-wrapper destructive" style="width: 3rem; height: 3rem; margin: 0 auto 0.75rem auto;">
                            <span class="material-symbols-outlined" style="font-size: 22px;">error</span>
                        </div>
                        <h3 class="shadcn-dialog-title" style="color: #991b1b; font-size: 1.1rem; margin-bottom: 0.25rem;">Ringkasan Tidak Tersedia</h3>
                        <p class="shadcn-dialog-desc" style="font-size: 0.78rem; margin-bottom: 0.75rem;">${escapeHtml(err.message)}</p>
                        <div class="shadcn-dialog-actions">
                            <button type="button" id="btn-err-close" class="shadcn-btn-secondary" style="height: 36px; padding: 0 1.25rem;">Tutup</button>
                        </div>
                    `,
                    showConfirmButton: false,
                    showCancelButton: false,
                    customClass: {
                        container: 'shadcn-dialog-container',
                        popup: 'shadcn-dialog-popup',
                        htmlContainer: 'shadcn-dialog-html'
                    },
                    buttonsStyling: false,
                    didOpen: (popup) => {
                        const btn = popup.querySelector('#btn-err-close');
                        if (btn) btn.onclick = () => { Swal.close(); removeSwalLock(); };
                    },
                    didClose: () => {
                        removeSwalLock();
                    }
                });
            });
    }
    window.deleteHistoryItem = deleteHistoryItem;
    window.viewHistorySummary = viewHistorySummary;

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

    function updateBaMasterPreview(oloName) {
        const badgeEl = document.getElementById('ba-preview-target-badge');
        const elNoKontrak1 = document.getElementById('preview-nomor-kontrak');
        const elNoKontrak2 = document.getElementById('preview-data-nomor-kontrak');
        const elCustAcc = document.getElementById('preview-customer-account');

        const elP2Nama = document.getElementById('preview-pihak2-nama');
        const elP2Jabatan = document.getElementById('preview-pihak2-jabatan');
        const elP2Perusahaan = document.getElementById('preview-pihak2-perusahaan');
        const elP2Alamat = document.getElementById('preview-pihak2-alamat');
        const elSignP2Nama = document.getElementById('preview-sign-pihak2-nama');
        const elSignP2Jabatan = document.getElementById('preview-sign-pihak2-jabatan');
        const elSignP2Perusahaan = document.getElementById('preview-sign-pihak2-perusahaan');

        const oloObj = oloName && (typeof globalMasterOlos !== 'undefined' && globalMasterOlos.length > 0)
            ? globalMasterOlos.find(o => (o.name || '').toUpperCase() === oloName.toUpperCase())
            : null;

        if (oloObj) {
            if (badgeEl) badgeEl.textContent = `Mitra OLO: ${oloObj.name}`;
            const noKontrak = oloObj.ba_no || oloObj.contract_no || '{{ NOMOR_KONTRAK }}';
            if (elNoKontrak1) elNoKontrak1.textContent = noKontrak;
            if (elNoKontrak2) elNoKontrak2.textContent = noKontrak;
            if (elCustAcc) elCustAcc.textContent = oloObj.account_no || '{{ CUSTOMER_ACCOUNT }}';

            if (elP2Nama) elP2Nama.textContent = oloObj.pihak2_name || '{{ PIHAK2_NAMA }}';
            if (elP2Jabatan) elP2Jabatan.textContent = oloObj.pihak2_position || '{{ PIHAK2_JABATAN }}';
            if (elP2Perusahaan) elP2Perusahaan.textContent = oloObj.pihak2_company || oloObj.name || '{{ PIHAK2_PERUSAHAAN }}';
            if (elP2Alamat) elP2Alamat.textContent = oloObj.pihak2_address || '{{ PIHAK2_ALAMAT }}';

            if (elSignP2Nama) elSignP2Nama.textContent = oloObj.pihak2_name || '{{ PIHAK2_NAMA }}';
            if (elSignP2Jabatan) elSignP2Jabatan.textContent = oloObj.pihak2_position || '{{ PIHAK2_JABATAN }}';
            if (elSignP2Perusahaan) elSignP2Perusahaan.textContent = oloObj.pihak2_company || oloObj.name || '{{ PIHAK2_PERUSAHAAN }}';
        } else {
            if (badgeEl) badgeEl.textContent = 'Master Template Berita Acara';
            if (elNoKontrak1) elNoKontrak1.textContent = '{{ NOMOR_KONTRAK }}';
            if (elNoKontrak2) elNoKontrak2.textContent = '{{ NOMOR_KONTRAK }}';
            if (elCustAcc) elCustAcc.textContent = '{{ CUSTOMER_ACCOUNT }}';

            if (elP2Nama) elP2Nama.textContent = '{{ PIHAK2_NAMA }}';
            if (elP2Jabatan) elP2Jabatan.textContent = '{{ PIHAK2_JABATAN }}';
            if (elP2Perusahaan) elP2Perusahaan.textContent = '{{ PIHAK2_PERUSAHAAN }}';
            if (elP2Alamat) elP2Alamat.textContent = '{{ PIHAK2_ALAMAT }}';

            if (elSignP2Nama) elSignP2Nama.textContent = '{{ PIHAK2_NAMA }}';
            if (elSignP2Jabatan) elSignP2Jabatan.textContent = '{{ PIHAK2_JABATAN }}';
            if (elSignP2Perusahaan) elSignP2Perusahaan.textContent = '{{ PIHAK2_PERUSAHAAN }}';
        }
    }

    async function initDocGenView() {
        if (docgenSuccessCard) docgenSuccessCard.classList.add('hidden');
        updateBaMasterPreview(null);
        try {
            const res = await fetch('/api/history');
            const data = await res.json();
            if (docgenHistorySelect) {
                docgenHistorySelect.innerHTML = '<option value="">-- Pilih Laporan dari Riwayat --</option>';
                const xlsxItems = (Array.isArray(data) ? data : []).filter(item => item.filename && item.filename.endsWith('.xlsx'));
                xlsxItems.forEach(item => {
                    const opt = document.createElement('option');
                    opt.value = item.filename;
                    opt.textContent = `${item.filename} (${formatBytes(item.size || item.size_bytes)})`;
                    docgenHistorySelect.appendChild(opt);
                });

                // Auto-select latest report if nothing selected yet
                if (!docgenHistorySelect.value && xlsxItems.length > 0) {
                    docgenHistorySelect.value = xlsxItems[0].filename;
                    docgenHistorySelect.dispatchEvent(new Event('change'));
                }
            }
        } catch (err) {
            console.error('Gagal memuat riwayat BA:', err);
        }

        if (oloCheckboxGrid && oloCheckboxGrid.children.length === 0) {
            oloCheckboxGrid.innerHTML = '<p style="color:var(--text-secondary); width:100%; grid-column:1/-1; text-align:center; padding: 2rem 0;">Silakan pilih file dari riwayat atau unggah file Excel untuk memuat daftar OLO.</p>';
        }
    }

    function updateOloCheckboxes(olosList) {
        if (!oloCheckboxGrid) return;
        oloCheckboxGrid.innerHTML = '';
        if (olosList.length === 0) {
            oloCheckboxGrid.innerHTML = '<p style="color:var(--text-secondary); width:100%; grid-column:1/-1; text-align:center; padding: 2rem 0;">Tidak ada OLO yang terdeteksi di dalam file ini.</p>';
            updateBaMasterPreview(null);
            return;
        }
        olosList.forEach((oloName, idx) => {
            if (!oloName) return;
            const label = document.createElement('label');
            label.className = 'olo-checkbox-item checked cursor-pointer';
            label.innerHTML = `
                <input type="checkbox" name="selected_olo" value="${escapeHtml(oloName)}" checked>
                <span>${escapeHtml(oloName)}</span>
            `;
            const chk = label.querySelector('input');
            chk.addEventListener('change', () => {
                label.classList.toggle('checked', chk.checked);
                if (chk.checked) {
                    updateBaMasterPreview(oloName);
                }
            });
            label.addEventListener('click', (e) => {
                if (e.target !== chk) {
                    updateBaMasterPreview(oloName);
                }
            });
            oloCheckboxGrid.appendChild(label);
        });

        if (olosList.length > 0) {
            updateBaMasterPreview(olosList[0]);
        }
    }

    if (docgenHistorySelect) {
        docgenHistorySelect.addEventListener('change', async (e) => {
            const filename = e.target.value;
            if (docgenFileInput) docgenFileInput.value = '';
            if (!filename) {
                if (oloCheckboxGrid) oloCheckboxGrid.innerHTML = '<p style="color:var(--text-secondary); width:100%; grid-column:1/-1; text-align:center; padding: 2rem 0;">Silakan pilih file dari riwayat atau unggah file Excel untuk memuat daftar OLO.</p>';
                return;
            }
            if (oloCheckboxGrid) oloCheckboxGrid.innerHTML = '<p style="color:var(--text-secondary); width:100%; grid-column:1/-1; text-align:center; padding: 2rem 0;">Memuat daftar OLO...</p>';
            try {
                const res = await fetch(`/api/history/summary/${encodeURIComponent(filename)}`);
                if (res.ok) {
                    const data = await res.json();
                    const olos = (data.per_olo || []).map(row => row.olo);
                    updateOloCheckboxes(olos);
                } else {
                    if (oloCheckboxGrid) oloCheckboxGrid.innerHTML = '<p style="color:var(--error); width:100%; grid-column:1/-1; text-align:center; padding: 2rem 0;">Ringkasan file tidak ditemukan. Daftar OLO gagal dimuat.</p>';
                }
            } catch (err) {
                console.error(err);
            }
        });
    }

    if (docgenFileInput) {
        docgenFileInput.addEventListener('change', async (e) => {
            const file = e.target.files[0];
            if (docgenHistorySelect) docgenHistorySelect.value = '';
            if (!file) {
                if (oloCheckboxGrid) oloCheckboxGrid.innerHTML = '<p style="color:var(--text-secondary); width:100%; grid-column:1/-1; text-align:center; padding: 2rem 0;">Silakan pilih file dari riwayat atau unggah file Excel untuk memuat daftar OLO.</p>';
                return;
            }
            if (oloCheckboxGrid) oloCheckboxGrid.innerHTML = '<p style="color:var(--text-secondary); width:100%; grid-column:1/-1; text-align:center; padding: 2rem 0;">Memindai file Excel untuk mencari OLO...</p>';
            
            const formData = new FormData();
            formData.append('file', file);
            try {
                const res = await fetch('/api/inspect-excel', {
                    method: 'POST',
                    body: formData
                });
                const data = await res.json();
                if (data.success) {
                    updateOloCheckboxes(data.olos);
                } else {
                    throw new Error(data.error);
                }
            } catch (err) {
                console.error(err);
                if (oloCheckboxGrid) oloCheckboxGrid.innerHTML = '<p style="color:var(--error); width:100%; grid-column:1/-1; text-align:center; padding: 2rem 0;">Gagal membaca isi file Excel.</p>';
            }
        });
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
                showError('Silakan pilih file dari riwayat atau unggah file Excel hasil rekonsiliasi.');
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
            btnGenerateBa.innerHTML = `
                <span class="animate-spin inline-block w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full mr-1.5"></span>
                <span>Sedang Membuat BA (Word & PDF)...</span>
            `;

            if (typeof Swal !== 'undefined') {
                Swal.fire({
                    html: `
                        <div class="shadcn-dialog-icon-wrapper loading">
                            <span class="animate-spin inline-block w-6 h-6 border-2 border-blue-600 border-t-transparent rounded-full"></span>
                        </div>
                        <h3 class="shadcn-dialog-title">Membuat Berita Acara...</h3>
                        <p class="shadcn-dialog-desc">Sedang merakit dokumen Microsoft Word (.docx) dan mengonversi ke PDF untuk <b>${selectedOlos.length || 'semua'} Mitra OLO</b>.</p>
                        <p style="font-size: 0.72rem; color: #94a3b8; margin: 0.5rem 0 0 0;">Proses konversi dokumen membutuhkan waktu beberapa saat. Mohon tunggu...</p>
                    `,
                    allowOutsideClick: false,
                    allowEscapeKey: false,
                    showConfirmButton: false,
                    customClass: {
                        container: 'shadcn-dialog-container',
                        popup: 'shadcn-dialog-popup',
                        htmlContainer: 'shadcn-dialog-html'
                    }
                });
            }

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
                        docgenSuccessMessage.textContent = result.message || 'Berita Acara siap diunduh!';
                    }
                    if (btnDownloadBaZip) {
                        btnDownloadBaZip.href = result.download_url;
                    }
                }

                if (typeof Swal !== 'undefined') {
                    // Pastikan loading state SweetAlert sebelumnya dibersihkan
                    try { Swal.hideLoading(); } catch (e) {}

                    Swal.fire({
                        html: `
                            <div style="text-align: left;">
                                <div style="display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 0.75rem;">
                                    <h3 style="font-family: var(--font-heading, sans-serif); font-size: 1.05rem; font-weight: 600; color: #0f172a; margin: 0;">Berita Acara Berhasil Dibuat</h3>
                                    <button type="button" id="btn-x-close-ba" style="background: transparent; border: none; color: #94a3b8; cursor: pointer; padding: 2px; border-radius: 4px; display: flex; transition: color 0.15s;" onmouseover="this.style.color='#475569'" onmouseout="this.style.color='#94a3b8'" aria-label="Tutup Dialog">
                                        <span class="material-symbols-outlined" style="font-size: 18px;">close</span>
                                    </button>
                                </div>
                                
                                <p style="font-size: 0.85rem; color: #475569; line-height: 1.5; margin: 0 0 1rem 0;">
                                    Paket bundling Berita Acara (Excel Hasil Olah, Word .docx & PDF) telah selesai dibuat dan dikompresi ke dalam berkas <code style="font-family: ui-monospace, monospace; font-size: 0.8rem; background: #f1f5f9; color: #0f172a; padding: 0.15rem 0.4rem; border-radius: 0.25rem; border: 1px solid #e2e8f0; font-weight: 500;">${escapeHtml(result.filename || 'BA_TIF4_Selected.zip')}</code>.
                                </p>

                                <div style="display: flex; justify-content: flex-end; gap: 0.5rem; border-top: 1px solid #f1f5f9; padding-top: 0.875rem;">
                                    <button type="button" id="btn-close-ba-modal" class="shadcn-btn-secondary" style="height: 34px; padding: 0 0.95rem; font-size: 0.8125rem; font-weight: 500; border-radius: 0.5rem;">Tutup</button>
                                    <a href="${escapeHtml(result.download_url || '#')}" id="btn-download-ba-modal" class="shadcn-btn-primary" download="${escapeHtml(result.filename || 'BA_TIF4_Selected.zip')}" style="height: 34px; padding: 0 0.95rem; font-size: 0.8125rem; font-weight: 500; border-radius: 0.5rem; text-decoration: none; display: inline-flex; align-items: center;">Unduh File ZIP</a>
                                </div>
                            </div>
                        `,
                        showConfirmButton: false,
                        showCancelButton: false,
                        allowOutsideClick: true,
                        allowEscapeKey: true,
                        customClass: {
                            container: 'shadcn-dialog-container',
                            popup: 'shadcn-dialog-popup',
                            htmlContainer: 'shadcn-dialog-html'
                        },
                        buttonsStyling: false,
                        didOpen: (popup) => {
                            const closeHandler = (e) => {
                                if (e) {
                                    e.preventDefault();
                                    e.stopPropagation();
                                }
                                Swal.close();
                                removeSwalLock();
                            };

                            const btnClose = popup.querySelector('#btn-close-ba-modal');
                            if (btnClose) btnClose.onclick = closeHandler;
                            const btnX = popup.querySelector('#btn-x-close-ba');
                            if (btnX) btnX.onclick = closeHandler;
                        },
                        didClose: () => {
                            removeSwalLock();
                        }
                    });
                }

                // Otomatis unduh file ZIP
                if (result.download_url) {
                    setTimeout(() => {
                        const tempDownload = document.createElement('a');
                        tempDownload.href = result.download_url;
                        tempDownload.download = result.filename || 'BA_TIF4_Selected.zip';
                        document.body.appendChild(tempDownload);
                        tempDownload.click();
                        document.body.removeChild(tempDownload);
                    }, 300);
                }
            } catch (err) {
                if (docgenLoadingCard) docgenLoadingCard.classList.add('hidden');
                showError(err.message);
                if (typeof Swal !== 'undefined') {
                    Swal.fire({
                        html: `
                            <div style="text-align: left;">
                                <div style="display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 0.5rem;">
                                    <h3 style="font-size: 0.95rem; font-weight: 600; color: #991b1b; margin: 0;">Gagal Membuat Berita Acara</h3>
                                    <button type="button" id="btn-err-ba-close" style="background: transparent; border: none; color: #94a3b8; cursor: pointer; padding: 2px;" aria-label="Tutup">
                                        <span class="material-symbols-outlined" style="font-size: 18px;">close</span>
                                    </button>
                                </div>
                                <p style="font-size: 0.82rem; color: #475569; margin: 0 0 1rem 0;">${escapeHtml(err.message)}</p>
                                <div style="display: flex; justify-content: flex-end;">
                                    <button type="button" id="btn-err-ba-ok" class="shadcn-btn-secondary" style="height: 32px; padding: 0 0.85rem; font-size: 0.8125rem;">Tutup</button>
                                </div>
                            </div>
                        `,
                        showConfirmButton: false,
                        customClass: {
                            container: 'shadcn-dialog-container',
                            popup: 'shadcn-dialog-popup',
                            htmlContainer: 'shadcn-dialog-html'
                        },
                        buttonsStyling: false,
                        didOpen: (popup) => {
                            const btnClose = popup.querySelector('#btn-err-ba-close');
                            if (btnClose) btnClose.onclick = () => { Swal.close(); removeSwalLock(); };
                            const btnOk = popup.querySelector('#btn-err-ba-ok');
                            if (btnOk) btnOk.onclick = () => { Swal.close(); removeSwalLock(); };
                        },
                        didClose: () => {
                            removeSwalLock();
                        }
                    });
                }
            } finally {
                btnGenerateBa.disabled = false;
                btnGenerateBa.innerHTML = `
                    <span class="material-symbols-outlined text-sm">description</span>
                    <span>Generate Berita Acara</span>
                `;
            }
        });
    }

    // Set initial view state
    [viewAutomation, viewDocgen, viewHistory, viewOloMaster, viewTemplateBa].forEach(v => {
        if (v) hideEl(v);
    });
    showEl(viewDashboard);
    if (menuDashboard) menuDashboard.classList.add('active', 'bg-[#2563eb]', 'text-white', 'font-bold', 'shadow-sm');
    console.log('[init] viewDashboard display=', viewDashboard ? viewDashboard.style.display : 'null');
});

// ==============================================================================
// MASTER DATA OLO MANAGEMENT (NON-IT FRIENDLY)
// ==============================================================================

let globalMasterOlos = [];

window.openOloMasterModal = function() {
    if (typeof switchInfranexiaView === 'function') {
        switchInfranexiaView('olo-master');
    }
};

window.closeOloMasterModal = function() {
    if (typeof switchInfranexiaView === 'function') {
        switchInfranexiaView('dashboard');
    }
};

window.handleResetOloForm = function() {
    const form = document.getElementById('form-add-olo');
    if (form) form.reset();
    const origNameEl = document.getElementById('olo-form-original-name');
    if (origNameEl) origNameEl.value = '';
    const nameEl = document.getElementById('olo-form-name');
    if (nameEl) nameEl.focus();
};

async function loadMasterOlos() {
    try {
        const res = await fetch('/api/olos');
        const data = await res.json();
        if (data.success) {
            globalMasterOlos = data.olos || [];
            
            // Check pending review OLOs (area = '-' or status = 'PENDING_REVIEW')
            const pendingOlos = globalMasterOlos.filter(o => o.area === '-' || o.status === 'PENDING_REVIEW');
            const alertBox = document.getElementById('olo-pending-alert');
            const countEl = document.getElementById('olo-pending-count');
            const statsPendingEl = document.getElementById('stats-olo-pending');
            
            if (pendingOlos.length > 0) {
                if (countEl) countEl.textContent = pendingOlos.length;
                if (alertBox) alertBox.classList.remove('hidden');
                if (statsPendingEl) statsPendingEl.textContent = pendingOlos.length;
            } else {
                if (alertBox) alertBox.classList.add('hidden');
                if (statsPendingEl) statsPendingEl.textContent = '0';
            }

            renderMasterOloTable(globalMasterOlos);
        }
    } catch (err) {
        console.error('Gagal mengambil master data OLO:', err);
    }
}

function renderMasterOloTable(olos) {
    const tbody = document.getElementById('olo-master-table-body');
    const countSpan = document.getElementById('olo-master-count');
    const countBadge = document.getElementById('olo-master-count-badge');
    if (countSpan) countSpan.textContent = olos.length;
    if (countBadge) countBadge.textContent = `${olos.length} Mitra Terdaftar`;
    if (!tbody) return;

    tbody.innerHTML = '';
    if (!olos || olos.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="py-8 text-center text-slate-400">Belum ada data OLO master.</td></tr>';
        return;
    }

    // Sort: Pending OLOs (area === '-') first, then KALIMANTAN, then KTI
    const sortedOlos = [...olos].sort((a, b) => {
        const isPenA = a.area === '-' || a.status === 'PENDING_REVIEW';
        const isPenB = b.area === '-' || b.status === 'PENDING_REVIEW';
        if (isPenA && !isPenB) return -1;
        if (!isPenA && isPenB) return 1;
        return (a.name || '').localeCompare(b.name || '');
    });

    sortedOlos.forEach(item => {
        const tr = document.createElement('tr');
        tr.className = 'hover:bg-slate-50/80 transition-colors';
        const areaVal = (item.area || '-').toUpperCase();
        const isPending = areaVal === '-' || item.status === 'PENDING_REVIEW';
        
        let areaPill = `<span class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-xs font-medium bg-amber-50 text-amber-800 border border-amber-200/70"><span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span> Pending</span>`;
        if (areaVal === 'KALIMANTAN') {
            areaPill = `<span class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-xs font-medium bg-slate-50 text-slate-700 border border-slate-200"><span class="w-1.5 h-1.5 rounded-full bg-[#2563eb]"></span> Kalimantan</span>`;
        } else if (areaVal === 'KTI') {
            areaPill = `<span class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-200/70"><span class="w-1.5 h-1.5 rounded-full bg-indigo-500"></span> KTI</span>`;
        }

        const editBtnClass = isPending
            ? 'px-3 py-1 bg-slate-900 text-white hover:bg-slate-800 text-xs font-medium rounded-md shadow-2xs transition-colors'
            : 'px-2.5 py-1 bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-medium rounded-md shadow-2xs transition-colors';
        
        tr.innerHTML = `
            <td class="py-3 px-4 font-semibold text-slate-900 text-xs">
                ${escapeHtml(item.name || '-')}
                ${isPending ? '<span class="inline-block ml-2 px-1.5 py-0.5 rounded text-[10px] font-semibold bg-amber-50 text-amber-800 border border-amber-300/80">Perlu Review</span>' : ''}
            </td>
            <td class="py-3 px-4 text-center">
                ${areaPill}
            </td>
            <td class="py-3 px-4 text-xs font-mono text-slate-600">${escapeHtml(item.kontrak || '-')}</td>
            <td class="py-3 px-4 text-xs font-mono text-slate-600">${escapeHtml(item.account || '-')}</td>
            <td class="py-3 px-4 text-center space-x-1.5">
                <button type="button" onclick="handleEditOlo(${jsArg(item.name)})" class="${editBtnClass}">${isPending ? 'Review & Edit' : 'Edit'}</button>
                <button type="button" onclick="handleDeleteOlo(${jsArg(item.name)})" class="px-2 py-1 text-xs font-medium text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-md transition-colors">Hapus</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

let _oloSearchTimer = null;
window.filterMasterOloTable = function() {
    clearTimeout(_oloSearchTimer);
    _oloSearchTimer = setTimeout(() => {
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
    }, 150);
};

window.handleSaveOlo = async function(event) {
    event.preventDefault();
    const nameEl = document.getElementById('olo-form-name');
    const areaEl = document.getElementById('olo-form-area');
    const kontrakEl = document.getElementById('olo-form-kontrak');
    const accountEl = document.getElementById('olo-form-account');
    
    const p2NamaEl = document.getElementById('olo-form-pihak2-nama');
    const p2JabatanEl = document.getElementById('olo-form-pihak2-jabatan');
    const p2PTEl = document.getElementById('olo-form-pihak2-perusahaan');
    const p2AlamatEl = document.getElementById('olo-form-pihak2-alamat');

    if (!nameEl || !nameEl.value.trim()) {
        alert('Nama OLO wajib diisi!');
        return;
    }

    const origNameEl = document.getElementById('olo-form-original-name');
    const payload = {
        original_name: origNameEl ? origNameEl.value.trim() : '',
        name: nameEl.value.trim(),
        area: areaEl ? areaEl.value : 'KALIMANTAN',
        kontrak: kontrakEl ? kontrakEl.value.trim() : '',
        account: accountEl ? accountEl.value.trim() : '',
        pihak2_nama: p2NamaEl ? p2NamaEl.value.trim() : '',
        pihak2_jabatan: p2JabatanEl ? p2JabatanEl.value.trim() : '',
        pihak2_perusahaan: p2PTEl ? p2PTEl.value.trim() : '',
        pihak2_alamat: p2AlamatEl ? p2AlamatEl.value.trim() : ''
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
            if (origNameEl) origNameEl.value = '';
            if (kontrakEl) kontrakEl.value = '';
            if (accountEl) accountEl.value = '';
            if (p2NamaEl) p2NamaEl.value = '';
            if (p2JabatanEl) p2JabatanEl.value = '';
            if (p2PTEl) p2PTEl.value = '';
            if (p2AlamatEl) p2AlamatEl.value = '';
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
    const origNameEl = document.getElementById('olo-form-original-name');
    const nameEl = document.getElementById('olo-form-name');
    const areaEl = document.getElementById('olo-form-area');
    const kontrakEl = document.getElementById('olo-form-kontrak');
    const accountEl = document.getElementById('olo-form-account');
    
    const p2NamaEl = document.getElementById('olo-form-pihak2-nama');
    const p2JabatanEl = document.getElementById('olo-form-pihak2-jabatan');
    const p2PTEl = document.getElementById('olo-form-pihak2-perusahaan');
    const p2AlamatEl = document.getElementById('olo-form-pihak2-alamat');

    if (origNameEl) origNameEl.value = item.name || '';
    if (nameEl) nameEl.value = item.name || '';
    if (areaEl) areaEl.value = item.area || '-';
    if (kontrakEl) kontrakEl.value = item.kontrak || '';
    if (accountEl) accountEl.value = item.account || '';
    
    if (p2NamaEl) p2NamaEl.value = item.pihak2_nama || '';
    if (p2JabatanEl) p2JabatanEl.value = item.pihak2_jabatan || '';
    if (p2PTEl) p2PTEl.value = item.pihak2_perusahaan || '';
    if (p2AlamatEl) p2AlamatEl.value = item.pihak2_alamat || '';

    nameEl.focus();
};

window.handleDeleteOlo = async function(oloName) {
    Swal.fire({
        html: `
            <div style="text-align: left;">
                <div style="display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 0.75rem;">
                    <h3 style="font-family: var(--font-heading, sans-serif); font-size: 1.05rem; font-weight: 600; color: #0f172a; margin: 0;">Hapus Data Mitra OLO</h3>
                    <button type="button" id="btn-x-close-del-olo" style="background: transparent; border: none; color: #94a3b8; cursor: pointer; padding: 2px; border-radius: 4px; display: flex; transition: color 0.15s;" onmouseover="this.style.color='#475569'" onmouseout="this.style.color='#94a3b8'" aria-label="Tutup Dialog">
                        <span class="material-symbols-outlined" style="font-size: 18px;">close</span>
                    </button>
                </div>
                
                <p style="font-size: 0.85rem; color: #475569; line-height: 1.5; margin: 0 0 1.25rem 0;">
                    Apakah Anda yakin ingin menghapus data mitra <span style="font-weight: 600; color: #0f172a;">${escapeHtml(oloName)}</span> dari master database?
                </p>

                <div style="display: flex; justify-content: flex-end; gap: 0.5rem; border-top: 1px solid #f1f5f9; padding-top: 0.875rem;">
                    <button type="button" id="btn-cancel-del-olo" class="shadcn-btn-secondary" style="height: 34px; padding: 0 0.95rem; font-size: 0.8125rem; font-weight: 500; border-radius: 0.5rem;">Batal</button>
                    <button type="button" id="btn-confirm-del-olo" class="shadcn-btn-destructive" style="height: 34px; padding: 0 0.95rem; font-size: 0.8125rem; font-weight: 500; border-radius: 0.5rem;">Hapus Mitra</button>
                </div>
            </div>
        `,
        showConfirmButton: false,
        showCancelButton: false,
        allowOutsideClick: true,
        allowEscapeKey: true,
        customClass: {
            container: 'shadcn-dialog-container',
            popup: 'shadcn-dialog-popup',
            htmlContainer: 'shadcn-dialog-html'
        },
        buttonsStyling: false,
        didOpen: (popup) => {
            const btnCancel = popup.querySelector('#btn-cancel-del-olo');
            if (btnCancel) btnCancel.onclick = () => { Swal.close(); removeSwalLock(); };
            const btnX = popup.querySelector('#btn-x-close-del-olo');
            if (btnX) btnX.onclick = () => { Swal.close(); removeSwalLock(); };
            const btnConfirm = popup.querySelector('#btn-confirm-del-olo');
            if (btnConfirm) {
                btnConfirm.onclick = async () => {
                    Swal.close();
                    try {
                        const res = await fetch(`/api/olos/${encodeURIComponent(oloName)}`, { method: 'DELETE' });
                        const data = await res.json();
                        if (data.success) {
                            await loadMasterOlos();
                        } else {
                            alert('Gagal: ' + (data.error || 'Terjadi kesalahan'));
                        }
                    } catch (err) {
                        alert('Terjadi kesalahan koneksi saat menghapus OLO.');
                    }
                };
            }
        },
        didClose: () => {
            removeSwalLock();
        }
    });
};

// ==============================================================================
// BA WORD (.DOCX) TEMPLATE MANAGEMENT (NON-IT FRIENDLY)
// ==============================================================================

let globalBaTemplates = [];

window.openBaTemplateModal = function() {
    if (typeof switchInfranexiaView === 'function') {
        switchInfranexiaView('template-ba');
    }
};

window.closeBaTemplateModal = function() {
    if (typeof switchInfranexiaView === 'function') {
        switchInfranexiaView('dashboard');
    }
};

async function populatePihak2QuickOloDropdown() {
    const selectEl = document.getElementById('pihak2-quick-olo-select');
    if (!selectEl) return;

    try {
        if (!globalMasterOlos || globalMasterOlos.length === 0) {
            const res = await fetch('/api/olos');
            const data = await res.json();
            if (data.success) globalMasterOlos = data.olos || [];
        }

        selectEl.innerHTML = '<option value="">-- Pilih Mitra OLO --</option>';
        globalMasterOlos.forEach(o => {
            const opt = document.createElement('option');
            opt.value = o.name;
            opt.textContent = `${o.name} (${o.area || '-'})`;
            selectEl.appendChild(opt);
        });
    } catch (err) {
        console.error('Error populating OLO dropdown for Pihak 2 quick edit:', err);
    }
}

window.onPihak2QuickOloChange = function() {
    const selectEl = document.getElementById('pihak2-quick-olo-select');
    const nameVal = selectEl ? selectEl.value : '';
    if (!nameVal) {
        document.getElementById('pihak2-quick-nama').value = '';
        document.getElementById('pihak2-quick-jabatan').value = '';
        document.getElementById('pihak2-quick-pt').value = '';
        if (document.getElementById('pihak2-quick-kontrak')) document.getElementById('pihak2-quick-kontrak').value = '';
        if (document.getElementById('pihak2-quick-account')) document.getElementById('pihak2-quick-account').value = '';
        document.getElementById('pihak2-quick-alamat').value = '';
        return;
    }

    const item = globalMasterOlos.find(o => o.name === nameVal);
    if (item) {
        document.getElementById('pihak2-quick-nama').value = item.pihak2_nama || '';
        document.getElementById('pihak2-quick-jabatan').value = item.pihak2_jabatan || '';
        document.getElementById('pihak2-quick-pt').value = item.pihak2_perusahaan || (item.name.toUpperCase().startsWith('PT') ? item.name : `PT ${item.name}`);
        if (document.getElementById('pihak2-quick-kontrak')) document.getElementById('pihak2-quick-kontrak').value = item.kontrak || '';
        if (document.getElementById('pihak2-quick-account')) document.getElementById('pihak2-quick-account').value = item.account || '';
        document.getElementById('pihak2-quick-alamat').value = item.pihak2_alamat || '';
    }
};

window.handleSavePihak2Quick = async function(event) {
    event.preventDefault();
    const selectEl = document.getElementById('pihak2-quick-olo-select');
    const oloName = selectEl ? selectEl.value : '';

    if (!oloName) {
        alert('Silakan pilih Mitra OLO terlebih dahulu!');
        return;
    }

    const item = globalMasterOlos.find(o => o.name === oloName);
    if (!item) return;

    const payload = {
        ...item,
        pihak2_nama: document.getElementById('pihak2-quick-nama').value.trim(),
        pihak2_jabatan: document.getElementById('pihak2-quick-jabatan').value.trim(),
        pihak2_perusahaan: document.getElementById('pihak2-quick-pt').value.trim(),
        kontrak: document.getElementById('pihak2-quick-kontrak') ? document.getElementById('pihak2-quick-kontrak').value.trim() : item.kontrak,
        account: document.getElementById('pihak2-quick-account') ? document.getElementById('pihak2-quick-account').value.trim() : item.account,
        pihak2_alamat: document.getElementById('pihak2-quick-alamat').value.trim()
    };

    try {
        const res = await fetch('/api/olos', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data.success) {
            alert(`Data Pejabat Pihak II, Kontrak, & Account untuk Mitra OLO "${oloName}" berhasil disimpan!`);
            await loadMasterOlos();
            await populatePihak2QuickOloDropdown();
        } else {
            alert('Gagal: ' + (data.error || 'Terjadi kesalahan'));
        }
    } catch (err) {
        alert('Terjadi kesalahan koneksi saat menyimpan Pejabat Pihak II.');
    }
};

async function loadPihak1Config() {
    try {
        const res = await fetch('/api/pihak1');
        const data = await res.json();
        if (data.success && data.pihak1) {
            const p1 = data.pihak1;
            const namaEl = document.getElementById('pihak1-form-nama');
            const jabatanEl = document.getElementById('pihak1-form-jabatan');
            const perusahaanEl = document.getElementById('pihak1-form-perusahaan');
            const alamatEl = document.getElementById('pihak1-form-alamat');

            if (namaEl) namaEl.value = p1.nama || '';
            if (jabatanEl) jabatanEl.value = p1.jabatan || '';
            if (perusahaanEl) perusahaanEl.value = p1.perusahaan || '';
            if (alamatEl) alamatEl.value = p1.alamat || '';
        }
    } catch (err) {
        console.error('Gagal membaca konfigurasi Pihak I:', err);
    }
}

window.handleSavePihak1 = async function(event) {
    event.preventDefault();
    const namaEl = document.getElementById('pihak1-form-nama');
    const jabatanEl = document.getElementById('pihak1-form-jabatan');
    const perusahaanEl = document.getElementById('pihak1-form-perusahaan');
    const alamatEl = document.getElementById('pihak1-form-alamat');

    if (!namaEl || !namaEl.value.trim() || !jabatanEl || !jabatanEl.value.trim()) {
        alert('Nama dan Jabatan Pejabat Telkom (Pihak I) wajib diisi!');
        return;
    }

    const payload = {
        nama: namaEl.value.trim(),
        jabatan: jabatanEl.value.trim(),
        perusahaan: perusahaanEl ? perusahaanEl.value.trim() : '',
        alamat: alamatEl ? alamatEl.value.trim() : ''
    };

    try {
        const res = await fetch('/api/pihak1', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data.success) {
            alert(data.message || 'Pengaturan Pejabat Telkom berhasil disimpan!');
        } else {
            alert('Gagal: ' + (data.error || 'Terjadi kesalahan'));
        }
    } catch (err) {
        alert('Terjadi kesalahan koneksi saat menyimpan Pihak I.');
    }
};

async function populateOloDropdownForTemplates() {
    const uploadSelectEl = document.getElementById('template-form-olo-select');
    const editorSelectEl = document.getElementById('template-editor-olo-select');

    try {
        if (!globalMasterOlos || globalMasterOlos.length === 0) {
            const res = await fetch('/api/olos');
            const data = await res.json();
            if (data.success) globalMasterOlos = data.olos || [];
        }

        if (uploadSelectEl) {
            uploadSelectEl.innerHTML = '<option value="">-- Pilih Mitra OLO Terdaftar --</option>';
            globalMasterOlos.forEach(o => {
                const opt = document.createElement('option');
                const aliasVal = (o.aliases && o.aliases.length > 0) ? o.aliases[o.aliases.length - 1] : o.name;
                opt.value = aliasVal;
                opt.textContent = `${o.name} (${o.area || '-'}) [Alias: ${aliasVal}]`;
                uploadSelectEl.appendChild(opt);
            });
        }

        if (editorSelectEl) {
            editorSelectEl.innerHTML = '<option value="">-- Pilih Mitra OLO untuk Diedit / Diset Template --</option>';
            globalMasterOlos.forEach(o => {
                const opt = document.createElement('option');
                opt.value = o.name;
                opt.textContent = `${o.name} (${o.area || 'KALIMANTAN'})`;
                editorSelectEl.appendChild(opt);
            });
        }
    } catch (err) {
        console.error('Error populating OLO dropdown for templates:', err);
    }
}

function resetOloTemplateForm() {
    const selectEl = document.getElementById('template-editor-olo-select');
    if (selectEl) selectEl.value = '';
    ['kontrak', 'account', 'p2-nama', 'p2-jabatan', 'p2-pt', 'p2-alamat'].forEach(key => {
        const el = document.getElementById(`template-editor-${key}`);
        if (el) el.value = '';
    });
    const areaEl = document.getElementById('template-editor-area');
    if (areaEl) areaEl.value = 'KALIMANTAN';
}

window.onTemplateEditorOloChange = function() {
    const selectEl = document.getElementById('template-editor-olo-select');
    if (!selectEl) return;
    const selectedName = selectEl.value;
    if (!selectedName) {
        resetOloTemplateForm();
        return;
    }

    const found = (globalMasterOlos || []).find(o => String(o.name).toUpperCase() === String(selectedName).toUpperCase());
    if (found) {
        document.getElementById('template-editor-area').value = found.area || 'KALIMANTAN';
        document.getElementById('template-editor-kontrak').value = (found.kontrak && found.kontrak !== '-') ? found.kontrak : '';
        document.getElementById('template-editor-account').value = (found.account && found.account !== '-') ? found.account : '';
        document.getElementById('template-editor-p2-nama').value = (found.pihak2_nama && found.pihak2_nama !== '-') ? found.pihak2_nama : 'Direktur';
        document.getElementById('template-editor-p2-jabatan').value = (found.pihak2_jabatan && found.pihak2_jabatan !== '-') ? found.pihak2_jabatan : 'Direktur';
        
        let ptName = found.pihak2_perusahaan || '';
        if (!ptName) {
            ptName = selectedName.startsWith('PT') ? selectedName : `PT ${selectedName}`;
        }
        document.getElementById('template-editor-p2-pt').value = ptName;
        document.getElementById('template-editor-p2-alamat').value = (found.pihak2_alamat && found.pihak2_alamat !== '-') ? found.pihak2_alamat : '';
    }
};

window.showMinimalModal = function({ title = 'Informasi', message = '', htmlContent = '', btnText = 'Selesai', type = 'info', onConfirm = null }) {
    let titleColor = '#0f172a';
    if (type === 'error') titleColor = '#991b1b';
    else if (type === 'warning') titleColor = '#92400e';
    else if (type === 'success') titleColor = '#0f172a';

    const modalId = 'min-modal-' + Math.random().toString(36).substring(2, 9);
    const content = htmlContent || (message ? `<p style="margin: 0;">${escapeHtml(message)}</p>` : '');

    Swal.fire({
        html: `
            <div style="text-align: left;">
                <div style="display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 0.75rem;">
                    <h3 style="font-size: 1rem; font-weight: 600; color: ${titleColor}; margin: 0; line-height: 1.3;">${title}</h3>
                    <button type="button" id="${modalId}-close" style="background: transparent; border: none; color: #94a3b8; cursor: pointer; padding: 2px; border-radius: 4px; display: flex; transition: color 0.15s;" onmouseover="this.style.color='#475569'" onmouseout="this.style.color='#94a3b8'" aria-label="Tutup Dialog">
                        <span class="material-symbols-outlined" style="font-size: 18px;">close</span>
                    </button>
                </div>
                
                <div style="font-size: 0.835rem; color: #475569; line-height: 1.5; margin: 0 0 1.25rem 0;">
                    ${content}
                </div>

                <div style="display: flex; justify-content: flex-end; gap: 0.5rem; border-top: 1px solid #f1f5f9; padding-top: 0.875rem;">
                    <button type="button" id="${modalId}-confirm" class="shadcn-btn-primary" style="height: 34px; padding: 0 1.15rem; font-size: 0.8125rem; font-weight: 500; border-radius: 0.5rem;">${btnText}</button>
                </div>
            </div>
        `,
        showConfirmButton: false,
        showCancelButton: false,
        allowOutsideClick: true,
        allowEscapeKey: true,
        customClass: {
            container: 'shadcn-dialog-container',
            popup: 'shadcn-dialog-popup',
            htmlContainer: 'shadcn-dialog-html'
        },
        buttonsStyling: false,
        didOpen: (popup) => {
            const btnClose = popup.querySelector(`#${modalId}-close`);
            if (btnClose) btnClose.onclick = () => { Swal.close(); removeSwalLock(); };
            const btnConfirm = popup.querySelector(`#${modalId}-confirm`);
            if (btnConfirm) {
                btnConfirm.onclick = () => {
                    Swal.close();
                    removeSwalLock();
                    if (onConfirm) onConfirm();
                };
            }
        },
        didClose: () => {
            removeSwalLock();
        }
    });
};

window.resetAllBaTemplateForms = function() {
    resetOloTemplateForm();
    loadPihak1Config();
};

window.handleSaveAllBaConfig = async function(event) {
    if (event) event.preventDefault();

    // 1. Get Pihak 1 (Telkom) fields
    const p1NamaEl = document.getElementById('pihak1-form-nama');
    const p1JabatanEl = document.getElementById('pihak1-form-jabatan');
    const p1PerusahaanEl = document.getElementById('pihak1-form-perusahaan');
    const p1AlamatEl = document.getElementById('pihak1-form-alamat');

    const p1Nama = p1NamaEl ? p1NamaEl.value.trim() : '';
    const p1Jabatan = p1JabatanEl ? p1JabatanEl.value.trim() : '';

    if (!p1Nama || !p1Jabatan) {
        showMinimalModal({
            title: 'Data Pihak 1 Belum Lengkap',
            message: 'Nama dan Jabatan Pejabat Telkom (Pihak 1) wajib diisi untuk kelengkapan administrasi Berita Acara.',
            btnText: 'Mengerti',
            type: 'warning'
        });
        return;
    }

    const pihak1Payload = {
        nama: p1Nama,
        jabatan: p1Jabatan,
        perusahaan: p1PerusahaanEl ? p1PerusahaanEl.value.trim() : '',
        alamat: p1AlamatEl ? p1AlamatEl.value.trim() : ''
    };

    // 2. Get OLO & Data Projek & Pihak 2 fields
    const oloSelectEl = document.getElementById('template-editor-olo-select');
    const areaEl = document.getElementById('template-editor-area');
    const kontrakEl = document.getElementById('template-editor-kontrak');
    const accountEl = document.getElementById('template-editor-account');
    const p2NamaEl = document.getElementById('template-editor-p2-nama');
    const p2JabatanEl = document.getElementById('template-editor-p2-jabatan');
    const p2PtEl = document.getElementById('template-editor-p2-pt');
    const p2AlamatEl = document.getElementById('template-editor-p2-alamat');

    const selectedOlo = oloSelectEl ? oloSelectEl.value : '';

    try {
        const p1Promise = fetch('/api/pihak1', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(pihak1Payload)
        });

        let oloPromise = null;
        let oloPayload = null;

        if (selectedOlo) {
            oloPayload = {
                olo: selectedOlo,
                area: areaEl ? areaEl.value : 'KALIMANTAN',
                kontrak: (kontrakEl && kontrakEl.value.trim()) ? kontrakEl.value.trim() : '-',
                account: (accountEl && accountEl.value.trim()) ? accountEl.value.trim() : '-',
                pihak2_nama: (p2NamaEl && p2NamaEl.value.trim()) ? p2NamaEl.value.trim() : 'Direktur',
                pihak2_jabatan: (p2JabatanEl && p2JabatanEl.value.trim()) ? p2JabatanEl.value.trim() : 'Direktur',
                pihak2_perusahaan: (p2PtEl && p2PtEl.value.trim()) ? p2PtEl.value.trim() : `PT ${selectedOlo}`,
                pihak2_alamat: (p2AlamatEl && p2AlamatEl.value.trim()) ? p2AlamatEl.value.trim() : '-'
            };
            oloPromise = fetch('/api/templates/save-config', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(oloPayload)
            });
        }

        const [p1Res, oloRes] = await Promise.all([
            p1Promise,
            oloPromise ? oloPromise : Promise.resolve(null)
        ]);

        const p1Data = await p1Res.json();
        let oloData = oloRes ? await oloRes.json() : null;

        if (p1Data.success && (!oloRes || (oloData && oloData.success))) {
            let msg = selectedOlo
                ? `Konfigurasi Berita Acara untuk <code style="font-family: ui-monospace, monospace; font-size: 0.8rem; background: #f1f5f9; color: #0f172a; padding: 0.15rem 0.4rem; border-radius: 0.25rem; border: 1px solid #e2e8f0; font-weight: 500;">${selectedOlo}</code> (Data Projek & Pihak 2) serta data <b>Pihak 1 (Telkom)</b> telah berhasil diperbarui di database.`
                : `Data <b>Pihak 1 (Telkom Indonesia)</b> berhasil disimpan ke database.`;

            showMinimalModal({
                title: 'Konfigurasi Tersimpan',
                htmlContent: msg,
                btnText: 'Selesai',
                type: 'success'
            });

            // Refresh master data & list
            const oloRefreshRes = await fetch('/api/olos');
            const refreshedOlos = await oloRefreshRes.json();
            if (refreshedOlos.success) globalMasterOlos = refreshedOlos.olos || [];
            await loadBaTemplates();
        } else {
            const errorMsg = (oloData && oloData.error) || (p1Data && p1Data.error) || 'Gagal menyimpan konfigurasi.';
            showMinimalModal({
                title: 'Gagal Menyimpan',
                message: errorMsg,
                btnText: 'Tutup',
                type: 'error'
            });
        }
    } catch (err) {
        console.error('Error saving all BA config:', err);
        showMinimalModal({
            title: 'Kesalahan Koneksi',
            message: 'Tidak dapat terhubung ke server saat menyimpan konfigurasi template.',
            btnText: 'Tutup',
            type: 'error'
        });
    }
};

window.handleSavePihak1 = window.handleSaveAllBaConfig;
window.handleSaveOloTemplateConfig = window.handleSaveAllBaConfig;

async function loadBaTemplates() {
    try {
        const res = await fetch('/api/templates');
        const data = await res.json();
        if (data.success) {
            globalBaTemplates = data.templates || [];
            renderBaTemplateTable(globalBaTemplates);
        }
    } catch (err) {
        console.error('Gagal mengambil daftar template BA:', err);
    }
}

function renderBaTemplateTable(templates) {
    const tbody = document.getElementById('ba-template-table-body');
    const countSpan = document.getElementById('ba-template-count');
    if (countSpan) countSpan.textContent = templates.length;
    if (!tbody) return;

    tbody.innerHTML = '';
    if (!templates || templates.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="py-8 text-center text-slate-400">Belum ada template Berita Acara yang terpasang.</td></tr>';
        return;
    }

    templates.forEach(item => {
        const tr = document.createElement('tr');
        const isMaster = item.is_master || item.filename === 'MASTER_BA_TEMPLATE.docx';
        tr.className = isMaster ? 'bg-slate-50/70 hover:bg-slate-100/70 transition-colors border-b border-slate-200/80' : 'hover:bg-slate-50/80 transition-colors';

        if (isMaster) {
            tr.innerHTML = `
                <td class="py-3 px-4">
                    <div>
                        <span class="font-semibold text-slate-900 text-xs tracking-tight">UNIVERSAL MASTER TEMPLATE</span>
                        <span class="block text-[11px] text-slate-500 font-normal mt-0.5">Standard template fallback untuk seluruh mitra</span>
                    </div>
                </td>
                <td class="py-3 px-4 text-xs text-slate-600">
                    <span class="font-medium text-slate-700">Dinamis</span>
                    <span class="block text-[10px] text-slate-400 font-mono">Auto-inject dari profil OLO</span>
                </td>
                <td class="py-3 px-4 text-xs text-slate-600">
                    <span class="font-medium text-slate-800">${escapeHtml(item.pihak1_nama || 'Telkom')}</span>
                    <span class="block text-[10px] text-slate-400">Pihak I (Telkom) ➔ Pihak II (OLO)</span>
                </td>
                <td class="py-3 px-4 text-center">
                    <div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-blue-50/80 border border-blue-200/70 text-blue-900">
                        <span class="w-1.5 h-1.5 rounded-full bg-blue-600"></span>
                        <span class="text-xs font-medium">Universal Master</span>
                        <span class="text-[9px] font-mono font-semibold uppercase text-blue-700 bg-white/80 border border-blue-200 px-1 py-0.2 rounded">DOCX</span>
                    </div>
                </td>
                <td class="py-3 px-4 text-center">
                    <a href="/api/templates/download/MASTER_BA_TEMPLATE.docx" download class="inline-flex items-center gap-1.5 px-3 py-1.5 bg-slate-900 text-white hover:bg-slate-800 text-xs font-medium rounded-md shadow-2xs transition-colors">
                        <span class="material-symbols-outlined text-[14px]">download</span> Unduh Master
                    </a>
                </td>
            `;
        } else {
            const isKti = (item.area || '').toUpperCase() === 'KTI';
            const areaBadge = isKti 
                ? `<span class="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-indigo-50 text-indigo-700 border border-indigo-200/70">KTI</span>`
                : `<span class="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-slate-100 text-slate-600 border border-slate-200">Kalimantan</span>`;

            const engineBadge = item.has_custom_file ? 
                `<div class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md bg-slate-50 border border-slate-200 text-slate-700">
                    <span class="text-[9px] font-mono font-bold uppercase tracking-wider text-slate-700 bg-white border border-slate-200 px-1.5 py-0.2 rounded shadow-2xs">DOCX</span>
                    <span class="text-xs font-mono text-slate-500">${item.size_kb} KB</span>
                 </div>` :
                `<div class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md bg-slate-50/60 border border-slate-200/60 text-slate-500">
                    <span class="w-1.5 h-1.5 rounded-full bg-slate-400"></span>
                    <span class="text-xs font-normal text-slate-600">Master Engine</span>
                 </div>`;

            tr.innerHTML = `
                <td class="py-3 px-4">
                    <div class="flex items-center gap-2">
                        <span class="font-semibold text-slate-900 text-xs">${escapeHtml(item.olo)}</span>
                        ${areaBadge}
                    </div>
                    <span class="block text-[11px] text-slate-500 truncate max-w-[220px] mt-0.5">${escapeHtml(item.pihak2_perusahaan || '-')}</span>
                </td>
                <td class="py-3 px-4 text-xs text-slate-700">
                    <span class="font-mono text-[11px] text-slate-900 block truncate max-w-[200px]" title="${escapeHtml(item.kontrak)}">${escapeHtml(item.kontrak || '-')}</span>
                    <span class="text-[10px] text-slate-400 font-mono">Acc: ${escapeHtml(item.account || '-')}</span>
                </td>
                <td class="py-3 px-4 text-xs text-slate-700">
                    <span class="font-medium text-slate-900">${escapeHtml(item.pihak2_nama || 'Direktur')}</span>
                    <span class="block text-[10px] text-slate-400">${escapeHtml(item.pihak2_jabatan || 'Direktur')}</span>
                </td>
                <td class="py-3 px-4 text-center">
                    ${engineBadge}
                </td>
                <td class="py-3 px-4 text-center">
                    <div class="inline-flex items-center gap-1.5 justify-center">
                        <button type="button" onclick="editOloTemplate(${jsArg(item.olo)})" class="p-1.5 rounded-md border border-slate-200 text-slate-600 hover:bg-slate-100 hover:text-slate-900 transition-colors" title="Edit Konfigurasi Template OLO">
                            <span class="material-symbols-outlined text-[15px] block">edit</span>
                        </button>
                        <button type="button" onclick="previewBaTemplate(${jsArg(item.olo)})" class="p-1.5 rounded-md border border-slate-200 text-slate-600 hover:bg-slate-100 hover:text-slate-900 transition-colors" title="Preview Format Berita Acara">
                            <span class="material-symbols-outlined text-[15px] block">visibility</span>
                        </button>
                        ${item.has_custom_file ? `
                            <a href="/api/templates/download/${encodeURIComponent(item.filename)}" download class="p-1.5 rounded-md border border-slate-200 text-slate-600 hover:bg-slate-100 hover:text-slate-900 transition-colors" title="Unduh File DOCX Khusus">
                                <span class="material-symbols-outlined text-[15px] block">download</span>
                            </a>
                            <button type="button" onclick="handleDeleteBaTemplate(${jsArg(item.filename)})" class="p-1.5 rounded-md border border-red-200 text-red-600 hover:bg-red-50 hover:text-red-700 transition-colors" title="Hapus Berkas DOCX Khusus">
                                <span class="material-symbols-outlined text-[15px] block">delete</span>
                            </button>
                        ` : ''}
                    </div>
                </td>
            `;
        }
        tbody.appendChild(tr);
    });
}

window.filterBaTemplateTable = function() {
    const input = document.getElementById('ba-template-search');
    if (!input) return;
    const query = input.value.toUpperCase();
    const filtered = (globalBaTemplates || []).filter(item => {
        return (item.olo && item.olo.toUpperCase().includes(query)) ||
               (item.kontrak && item.kontrak.toUpperCase().includes(query)) ||
               (item.account && item.account.toUpperCase().includes(query)) ||
               (item.pihak2_perusahaan && item.pihak2_perusahaan.toUpperCase().includes(query));
    });
    renderBaTemplateTable(filtered);
};

window.editOloTemplate = function(oloName) {
    const selectEl = document.getElementById('template-editor-olo-select');
    if (selectEl) {
        selectEl.value = oloName;
        onTemplateEditorOloChange();
        selectEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
};

window.previewBaTemplate = function(oloName) {
    const item = (globalBaTemplates || []).find(t => String(t.olo).toUpperCase() === String(oloName).toUpperCase());
    if (!item) return;

    Swal.fire({
        title: `Pratinjau Format BA: ${escapeHtml(item.olo)}`,
        width: '650px',
        html: `
            <div style="text-align: left; font-size: 0.8rem; color: #1e293b; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 0.75rem; padding: 1.25rem; max-height: 480px; overflow-y: auto;">
                <div style="text-align: center; border-bottom: 2px solid #0f172a; padding-bottom: 0.75rem; margin-bottom: 1rem;">
                    <p style="margin: 0; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.05em; color: #64748b;">BERITA ACARA REKONSILIASI</p>
                    <p style="margin: 3px 0 0 0; font-size: 0.85rem; font-weight: 800; color: #0f172a;">LAYANAN WHOLESALE INFRASTRUKTUR TIF-4</p>
                    <p style="margin: 3px 0 0 0; font-size: 0.72rem; color: #2563eb; font-family: monospace;">Nomor Kontrak: ${escapeHtml(item.kontrak || 'K.Tel.000/HK810/2026')}</p>
                </div>

                <div style="margin-bottom: 1rem; line-height: 1.5;">
                    <p style="margin: 0 0 0.5rem 0;">Pada hari ini, Senin minggu pertama periode tagihan, telah dilakukan rekonsiliasi antara:</p>
                    
                    <div style="background: white; border: 1px solid #e2e8f0; border-radius: 0.5rem; padding: 0.75rem; margin-bottom: 0.6rem;">
                        <p style="margin: 0; font-weight: 700; color: #0f172a;">1. PIHAK I (TELKOM INDONESIA):</p>
                        <p style="margin: 2px 0 0 0; color: #475569;">• Nama: <strong>${escapeHtml(item.pihak1_nama)}</strong></p>
                        <p style="margin: 2px 0 0 0; color: #475569;">• Jabatan: ${escapeHtml(item.pihak1_jabatan)}</p>
                        <p style="margin: 2px 0 0 0; color: #475569;">• Instansi: PT TELKOM INFRASTRUKTUR INDONESIA</p>
                    </div>

                    <div style="background: white; border: 1px solid #e2e8f0; border-radius: 0.5rem; padding: 0.75rem;">
                        <p style="margin: 0; font-weight: 700; color: #0f172a;">2. PIHAK II (MITRA OLO / ISP):</p>
                        <p style="margin: 2px 0 0 0; color: #475569;">• Nama: <strong>${escapeHtml(item.pihak2_nama)}</strong></p>
                        <p style="margin: 2px 0 0 0; color: #475569;">• Jabatan: ${escapeHtml(item.pihak2_jabatan)}</p>
                        <p style="margin: 2px 0 0 0; color: #475569;">• Badan Usaha: <strong>${escapeHtml(item.pihak2_perusahaan)}</strong></p>
                        <p style="margin: 2px 0 0 0; color: #475569;">• Customer Account: <strong>${escapeHtml(item.account)}</strong></p>
                        <p style="margin: 2px 0 0 0; color: #475569;">• Alamat: ${escapeHtml(item.pihak2_alamat)}</p>
                    </div>
                </div>

                <div style="background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 0.5rem; padding: 0.65rem 0.85rem; font-size: 0.72rem; color: #1e40af;">
                    <span style="font-weight: 700;">Status Engine:</span> ${item.has_custom_file ? 'Menggunakan Template Kustom (.docx)' : 'Menggunakan Master Engine Otomatis (Rekomendasi)'}
                </div>
            </div>
        `,
        confirmButtonText: 'Tutup Pratinjau',
        confirmButtonColor: '#2563eb',
        customClass: {
            popup: 'shadcn-dialog-popup'
        }
    });
};

window.handleUploadBaTemplate = async function(event) {
    event.preventDefault();
    const oloSelectEl = document.getElementById('template-form-olo-select');
    const fileInputEl = document.getElementById('template-form-file-input');

    if (!oloSelectEl || !oloSelectEl.value) {
        showMinimalModal({
            title: 'Mitra Belum Dipilih',
            message: 'Silakan pilih Mitra OLO terlebih dahulu sebelum mengunggah template.',
            btnText: 'Mengerti',
            type: 'warning'
        });
        return;
    }

    if (!fileInputEl || !fileInputEl.files || fileInputEl.files.length === 0) {
        showMinimalModal({
            title: 'Berkas Belum Dipilih',
            message: 'Silakan pilih berkas file template Word (.docx) dari perangkat Anda.',
            btnText: 'Mengerti',
            type: 'warning'
        });
        return;
    }

    const file = fileInputEl.files[0];
    if (!file.name.endsWith('.docx')) {
        showMinimalModal({
            title: 'Format Tidak Sesuai',
            message: 'Berkas template harus berformat dokumen Word (.docx).',
            btnText: 'Mengerti',
            type: 'warning'
        });
        return;
    }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('olo_alias', oloSelectEl.value);

    try {
        const res = await fetch('/api/templates/upload', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (data.success) {
            showMinimalModal({
                title: 'Template Berhasil Diunggah',
                message: data.message || `Berkas template BA untuk mitra ${oloSelectEl.value} telah terpasang.`,
                btnText: 'Selesai',
                type: 'success'
            });
            fileInputEl.value = '';
            await loadBaTemplates();
        } else {
            showMinimalModal({
                title: 'Gagal Mengunggah',
                message: data.error || 'Terjadi kesalahan saat memproses berkas template.',
                btnText: 'Tutup',
                type: 'error'
            });
        }
    } catch (err) {
        showMinimalModal({
            title: 'Kesalahan Koneksi',
            message: 'Terjadi kesalahan koneksi saat mengunggah template.',
            btnText: 'Tutup',
            type: 'error'
        });
    }
};

window.handleDeleteBaTemplate = async function(filename) {
    Swal.fire({
        html: `
            <div style="text-align: left;">
                <div style="display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 0.75rem;">
                    <h3 style="font-family: var(--font-heading, sans-serif); font-size: 1.05rem; font-weight: 600; color: #0f172a; margin: 0;">Hapus Berkas Template</h3>
                    <button type="button" id="btn-x-close-del-tpl" style="background: transparent; border: none; color: #94a3b8; cursor: pointer; padding: 2px; border-radius: 4px; display: flex; transition: color 0.15s;" onmouseover="this.style.color='#475569'" onmouseout="this.style.color='#94a3b8'" aria-label="Tutup Dialog">
                        <span class="material-symbols-outlined" style="font-size: 18px;">close</span>
                    </button>
                </div>
                
                <p style="font-size: 0.85rem; color: #475569; line-height: 1.5; margin: 0 0 1.25rem 0;">
                    Apakah Anda yakin ingin menghapus file template <code style="font-family: ui-monospace, monospace; font-size: 0.8rem; background: #f1f5f9; color: #0f172a; padding: 0.15rem 0.4rem; border-radius: 0.25rem; border: 1px solid #e2e8f0; font-weight: 500;">${escapeHtml(filename)}</code>? Dokumen akan kembali menggunakan Universal Master Template secara otomatis.
                </p>

                <div style="display: flex; justify-content: flex-end; gap: 0.5rem; border-top: 1px solid #f1f5f9; padding-top: 0.875rem;">
                    <button type="button" id="btn-cancel-del-tpl" class="shadcn-btn-secondary" style="height: 34px; padding: 0 0.95rem; font-size: 0.8125rem; font-weight: 500; border-radius: 0.5rem;">Batal</button>
                    <button type="button" id="btn-confirm-del-tpl" class="shadcn-btn-destructive" style="height: 34px; padding: 0 0.95rem; font-size: 0.8125rem; font-weight: 500; border-radius: 0.5rem;">Hapus Template</button>
                </div>
            </div>
        `,
        showConfirmButton: false,
        showCancelButton: false,
        allowOutsideClick: true,
        allowEscapeKey: true,
        customClass: {
            container: 'shadcn-dialog-container',
            popup: 'shadcn-dialog-popup',
            htmlContainer: 'shadcn-dialog-html'
        },
        buttonsStyling: false,
        didOpen: (popup) => {
            const btnCancel = popup.querySelector('#btn-cancel-del-tpl');
            if (btnCancel) btnCancel.onclick = () => { Swal.close(); removeSwalLock(); };
            const btnX = popup.querySelector('#btn-x-close-del-tpl');
            if (btnX) btnX.onclick = () => { Swal.close(); removeSwalLock(); };
            const btnConfirm = popup.querySelector('#btn-confirm-del-tpl');
            if (btnConfirm) {
                btnConfirm.onclick = async () => {
                    Swal.close();
                    try {
                        const res = await fetch(`/api/templates/${encodeURIComponent(filename)}`, { method: 'DELETE' });
                        const data = await res.json();
                        if (data.success) {
                            await loadBaTemplates();
                        } else {
                            alert(data.error || 'Gagal menghapus template');
                        }
                    } catch (err) {
                        alert('Terjadi kesalahan koneksi saat menghapus template.');
                    }
                };
            }
        },
        didClose: () => {
            removeSwalLock();
        }
    });
};

// ═══════════════════════════════════════════════════════════════════
// TOPBAR ACTION MODALS & HELP DOCUMENTATION SYSTEM
// ═══════════════════════════════════════════════════════════════════

window.openSystemHelpModal = function() {
    const modal = document.getElementById('modal-system-help');
    if (modal) {
        modal.classList.remove('hidden');
        document.body.style.overflow = 'hidden';
    }
};

window.closeSystemHelpModal = function() {
    const modal = document.getElementById('modal-system-help');
    if (modal) {
        modal.classList.add('hidden');
        document.body.style.overflow = '';
    }
};

window.switchHelpTab = function(tabKey) {
    const allPanes = ['prereq', 'run', 'auth', 'workflow'];
    allPanes.forEach(pane => {
        const paneEl = document.getElementById('help-pane-' + pane);
        const btnEl = document.getElementById('tab-btn-' + pane);
        if (paneEl) {
            if (pane === tabKey) {
                paneEl.classList.remove('hidden');
            } else {
                paneEl.classList.add('hidden');
            }
        }
        if (btnEl) {
            if (pane === tabKey) {
                btnEl.classList.remove('font-medium', 'border-transparent', 'text-slate-600', 'hover:bg-slate-50');
                btnEl.classList.add('font-bold', 'border-[#2563eb]', 'text-[#2563eb]', 'bg-blue-50/50');
            } else {
                btnEl.classList.remove('font-bold', 'border-[#2563eb]', 'text-[#2563eb]', 'bg-blue-50/50');
                btnEl.classList.add('font-medium', 'border-transparent', 'text-slate-600', 'hover:bg-slate-50');
            }
        }
    });
};

window.openSystemSettingsModal = function() {
    const modal = document.getElementById('modal-system-settings');
    if (modal) {
        modal.classList.remove('hidden');
        document.body.style.overflow = 'hidden';
    }
};

window.closeSystemSettingsModal = function() {
    const modal = document.getElementById('modal-system-settings');
    if (modal) {
        modal.classList.add('hidden');
        document.body.style.overflow = '';
    }
};

window.toggleNotificationDropdown = function() {
    const dropdown = document.getElementById('dropdown-notifications');
    if (dropdown) {
        dropdown.classList.toggle('hidden');
    }
};

// Close dropdown on outside click
document.addEventListener('click', function(event) {
    const notifBtn = document.getElementById('btn-topbar-notifications');
    const dropdown = document.getElementById('dropdown-notifications');
    if (dropdown && notifBtn && !notifBtn.contains(event.target) && !dropdown.contains(event.target)) {
        dropdown.classList.add('hidden');
    }
});

// Close modals on Escape key or backdrop click
document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
        window.closeSystemHelpModal();
        window.closeSystemSettingsModal();
    }
});

window.copyToClipboard = function(text) {
    navigator.clipboard.writeText(text).then(() => {
        Swal.fire({
            toast: true,
            position: 'top-end',
            icon: 'success',
            title: 'Tersalin ke clipboard!',
            showConfirmButton: false,
            timer: 1800,
            timerProgressBar: true
        });
    }).catch(() => {
        Swal.fire({
            toast: true,
            position: 'top-end',
            icon: 'info',
            title: 'Teks: ' + text,
            showConfirmButton: false,
            timer: 2000
        });
    });
};

// ==============================================================================
// MODUL: INTERACTIVE DATA RAPEL / ADJUSTMENT (TABEL C) MANAGER
// ==============================================================================
let _adjRows = [];
let _adjRowIdCounter = 1;
window._selectedAdjFile = null;
let _adjMode = 'form'; // 'form' or 'excel'

const ADJ_PACKAGES = [
    { name: "Bitstream Standard 10 Mbps",  layanan: "Bitstream Standard", bw: 10,  mrc: 160000, otc: 500000 },
    { name: "Bitstream Standard 20 Mbps",  layanan: "Bitstream Standard", bw: 20,  mrc: 175000, otc: 500000 },
    { name: "Bitstream Standard 30 Mbps",  layanan: "Bitstream Standard", bw: 30,  mrc: 200000, otc: 500000 },
    { name: "Bitstream Standard 40 Mbps",  layanan: "Bitstream Standard", bw: 40,  mrc: 220000, otc: 500000 },
    { name: "Bitstream Standard 50 Mbps",  layanan: "Bitstream Standard", bw: 50,  mrc: 290000, otc: 500000 },
    { name: "Bitstream Standard 100 Mbps", layanan: "Bitstream Standard", bw: 100, mrc: 400000, otc: 500000 },
    { name: "Bitstream Standard 200 Mbps", layanan: "Bitstream Standard", bw: 200, mrc: 600000, otc: 500000 },
    { name: "Bitstream Lite 50 Mbps",      layanan: "Bitstream Lite",     bw: 50,  mrc: 235000, otc: 500000 },
    { name: "Bitstream Lite 100 Mbps",     layanan: "Bitstream Lite",     bw: 100, mrc: 310000, otc: 500000 },
    { name: "Bitstream Lite 200 Mbps",     layanan: "Bitstream Lite",     bw: 200, mrc: 500000, otc: 500000 },
    { name: "VULA Lite (1G)",              layanan: "VULA Lite",          bw: 1000,mrc: 160000, otc: 350000 },
    { name: "VULA Standard (2.5G)",        layanan: "VULA Standard",      bw: 2500,mrc: 180000, otc: 350000 }
];

const ADJ_OLOS = [
    "AULIANET", "BAGUSNET", "COMTEL", "CYBERNET", "JEFFNET", 
    "KHAMSANET", "LINTASMAYA", "NEXPLUS", "TEENNET", "TIGAPILAR", "UWAIS",
    "ASTRAKOM", "BNET", "BOMMAKSES", "BURAQ", "CPM", "GLOBALLINK", 
    "JARTEL", "KARSANET", "KOTANET", "SATUNOL", "SBJNET", "SPEEDNET", "YADICA"
];

window.toggleAdjustmentAccordion = function() {
    const body = document.getElementById('adj-accordion-body');
    const icon = document.getElementById('adj-toggle-icon');
    const text = document.getElementById('adj-toggle-text');
    if (!body) return;

    const isHidden = body.classList.toggle('hidden');
    if (icon) icon.textContent = isHidden ? 'expand_more' : 'expand_less';
    if (text) text.textContent = isHidden ? 'Buka Pengaturan' : 'Tutup Pengaturan';

    if (!isHidden && _adjRows.length === 0 && !window._selectedAdjFile) {
        window.addNewAdjustmentRow();
    }
};

window.switchAdjMode = function(mode) {
    _adjMode = mode;
    const formDiv = document.getElementById('adj-mode-form');
    const excelDiv = document.getElementById('adj-mode-excel');
    const btnForm = document.getElementById('btn-adj-tab-form');
    const btnExcel = document.getElementById('btn-adj-tab-excel');

    if (mode === 'form') {
        if (formDiv) formDiv.classList.remove('hidden');
        if (excelDiv) excelDiv.classList.add('hidden');
        if (btnForm) {
            btnForm.className = 'px-3 py-1.5 rounded-lg font-semibold bg-white text-slate-900 shadow-2xs transition-all flex items-center gap-1.5';
        }
        if (btnExcel) {
            btnExcel.className = 'px-3 py-1.5 rounded-lg font-medium text-slate-600 hover:text-slate-900 transition-all flex items-center gap-1.5';
        }
    } else {
        if (formDiv) formDiv.classList.add('hidden');
        if (excelDiv) excelDiv.classList.remove('hidden');
        if (btnForm) {
            btnForm.className = 'px-3 py-1.5 rounded-lg font-medium text-slate-600 hover:text-slate-900 transition-all flex items-center gap-1.5';
        }
        if (btnExcel) {
            btnExcel.className = 'px-3 py-1.5 rounded-lg font-semibold bg-white text-slate-900 shadow-2xs transition-all flex items-center gap-1.5';
        }
    }
    window.recalcAdjSummary();
};

window.addNewAdjustmentRow = function() {
    const tbody = document.getElementById('adj-table-body');
    if (!tbody) return;

    const rowId = _adjRowIdCounter++;
    const defaultPkg = ADJ_PACKAGES[4]; // Bitstream Std 50M default

    const oloOptions = ADJ_OLOS.map(o => `<option value="${o}">${o}</option>`).join('');
    const pkgOptions = ADJ_PACKAGES.map((p, idx) => `<option value="${idx}" ${idx === 4 ? 'selected' : ''}>${escapeHtml(p.name)}</option>`).join('');

    const tr = document.createElement('tr');
    tr.id = `adj-row-${rowId}`;
    tr.className = 'hover:bg-slate-50/80 transition-colors';
    tr.innerHTML = `
        <td class="py-2.5 px-3 text-center font-mono text-slate-400 text-[11px] adj-row-num">${_adjRows.length + 1}</td>
        <td class="py-2 px-2">
            <select id="adj-olo-${rowId}" class="w-full text-xs font-semibold text-slate-800 bg-slate-50 border border-slate-200 rounded-md px-2 py-1 outline-none focus:border-[#2563eb]">
                ${oloOptions}
            </select>
        </td>
        <td class="py-2 px-2">
            <select id="adj-pkg-${rowId}" onchange="onAdjPlanChange(${rowId})" class="w-full text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-md px-2 py-1 outline-none focus:border-[#2563eb]">
                ${pkgOptions}
            </select>
        </td>
        <td class="py-2 px-2">
            <input type="text" id="adj-inet-${rowId}" placeholder="1223344556" class="w-full text-xs font-mono text-slate-800 bg-white border border-slate-200 rounded-md px-2 py-1 outline-none focus:border-[#2563eb]">
        </td>
        <td class="py-2 px-2">
            <input type="text" id="adj-sid-${rowId}" placeholder="1029381" class="w-full text-xs font-mono text-slate-800 bg-white border border-slate-200 rounded-md px-2 py-1 outline-none focus:border-[#2563eb]">
        </td>
        <td class="py-2 px-2">
            <input type="text" id="adj-ord-${rowId}" placeholder="ORD-2026-X" class="w-full text-xs font-mono text-slate-700 bg-white border border-slate-200 rounded-md px-2 py-1 outline-none focus:border-[#2563eb]">
        </td>
        <td class="py-2 px-2 text-right">
            <input type="number" id="adj-mrc-${rowId}" value="${defaultPkg.mrc}" oninput="onAdjNumberChange(${rowId})" class="w-full text-xs text-right font-mono text-slate-900 bg-white border border-slate-200 rounded-md px-2 py-1 outline-none focus:border-[#2563eb]">
        </td>
        <td class="py-2 px-2 text-right">
            <input type="number" id="adj-otc-${rowId}" value="0" oninput="onAdjNumberChange(${rowId})" class="w-full text-xs text-right font-mono text-slate-600 bg-white border border-slate-200 rounded-md px-2 py-1 outline-none focus:border-[#2563eb]">
        </td>
        <td class="py-2 px-2 text-right">
            <input type="number" id="adj-addon-${rowId}" value="0" oninput="onAdjNumberChange(${rowId})" class="w-full text-xs text-right font-mono text-slate-600 bg-white border border-slate-200 rounded-md px-2 py-1 outline-none focus:border-[#2563eb]">
        </td>
        <td class="py-2 px-2">
            <input type="text" id="adj-bln-${rowId}" placeholder="Januari 2026" class="w-full text-xs text-slate-700 bg-white border border-slate-200 rounded-md px-2 py-1 outline-none focus:border-[#2563eb]">
        </td>
        <td class="py-2 px-2 text-center">
            <button type="button" onclick="removeAdjustmentRow(${rowId})" class="p-1 rounded text-slate-400 hover:text-red-600 hover:bg-red-50 transition-colors" title="Hapus Baris">
                <span class="material-symbols-outlined text-sm block">delete</span>
            </button>
        </td>
    `;

    tbody.appendChild(tr);
    _adjRows.push(rowId);
    window.recalcAdjSummary();
};

window.onAdjPlanChange = function(rowId) {
    const pkgSelect = document.getElementById(`adj-pkg-${rowId}`);
    const mrcInput = document.getElementById(`adj-mrc-${rowId}`);
    if (!pkgSelect || !mrcInput) return;

    const pkgIdx = parseInt(pkgSelect.value, 10);
    const pkg = ADJ_PACKAGES[pkgIdx] || ADJ_PACKAGES[4];
    mrcInput.value = pkg.mrc;
    window.recalcAdjSummary();
};

window.onAdjNumberChange = function(rowId) {
    window.recalcAdjSummary();
};

window.removeAdjustmentRow = function(rowId) {
    const tr = document.getElementById(`adj-row-${rowId}`);
    if (tr) tr.remove();
    _adjRows = _adjRows.filter(id => id !== rowId);

    // Update row numbers
    const numEls = document.querySelectorAll('.adj-row-num');
    numEls.forEach((el, idx) => {
        el.textContent = idx + 1;
    });

    window.recalcAdjSummary();
};

window.clearAllAdjustmentRows = function() {
    const tbody = document.getElementById('adj-table-body');
    if (tbody) tbody.innerHTML = '';
    _adjRows = [];
    window.removeAdjFile();
    window.recalcAdjSummary();
};

window.recalcAdjSummary = function() {
    let totalRp = 0;
    let count = 0;

    if (_adjMode === 'form') {
        _adjRows.forEach(rowId => {
            const mrc = parseFloat(document.getElementById(`adj-mrc-${rowId}`)?.value || 0);
            const otc = parseFloat(document.getElementById(`adj-otc-${rowId}`)?.value || 0);
            const add = parseFloat(document.getElementById(`adj-addon-${rowId}`)?.value || 0);
            totalRp += (mrc + otc + add);
            count++;
        });
    } else if (window._selectedAdjFile) {
        count = 1;
    }

    const summaryEl = document.getElementById('adj-total-summary');
    const fmt = new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }).format(totalRp);

    if (summaryEl) {
        summaryEl.innerHTML = `Total Adjustment: <span class="font-bold text-slate-900">${fmt}</span>`;
    }
};

window.handleAdjFileSelected = function(input) {
    if (input.files && input.files[0]) {
        const file = input.files[0];
        window._selectedAdjFile = file;
        
        const dropzone = document.getElementById('adj-file-dropzone');
        const info = document.getElementById('adj-file-info');
        const nameEl = document.getElementById('adj-file-name');
        const sizeEl = document.getElementById('adj-file-size');

        if (dropzone) dropzone.classList.add('hidden');
        if (info) info.classList.remove('hidden');
        if (nameEl) nameEl.textContent = file.name;
        if (sizeEl) sizeEl.textContent = `${(file.size / 1024).toFixed(1)} KB`;

        window.recalcAdjSummary();
    }
};

window.removeAdjFile = function() {
    window._selectedAdjFile = null;
    const input = document.getElementById('adj-file-input');
    if (input) input.value = '';

    const dropzone = document.getElementById('adj-file-dropzone');
    const info = document.getElementById('adj-file-info');
    if (dropzone) dropzone.classList.remove('hidden');
    if (info) info.classList.add('hidden');

    window.recalcAdjSummary();
};

window.getAdjustmentPayload = function() {
    if (_adjMode !== 'form' || _adjRows.length === 0) return [];

    const payload = [];
    _adjRows.forEach(rowId => {
        const olo = document.getElementById(`adj-olo-${rowId}`)?.value || '';
        const pkgIdx = parseInt(document.getElementById(`adj-pkg-${rowId}`)?.value || '4', 10);
        const pkg = ADJ_PACKAGES[pkgIdx] || ADJ_PACKAGES[4];

        const inet = document.getElementById(`adj-inet-${rowId}`)?.value?.trim() || '';
        const sid = document.getElementById(`adj-sid-${rowId}`)?.value?.trim() || '';
        const ord = document.getElementById(`adj-ord-${rowId}`)?.value?.trim() || '';
        const mrc = parseFloat(document.getElementById(`adj-mrc-${rowId}`)?.value || pkg.mrc);
        const otc = parseFloat(document.getElementById(`adj-otc-${rowId}`)?.value || 0);
        const add = parseFloat(document.getElementById(`adj-addon-${rowId}`)?.value || 0);
        const bln = document.getElementById(`adj-bln-${rowId}`)?.value?.trim() || '';

        // Abaikan baris kosong tanpa nomor internet atau sid
        if (inet || sid || ord) {
            payload.push({
                OLO: olo,
                LAYANAN: pkg.layanan,
                BW_MBPS: pkg.bw,
                OTC: pkg.otc,
                MRC: mrc,
                SID: sid,
                NO_INTERNET: inet,
                NO_ORDER: ord,
                TAGIHAN_OTC: otc,
                TAGIHAN_MRC: mrc,
                ADD_ON: add,
                SUB_TOTAL: (otc + mrc + add),
                BULAN: bln || 'Adjustment',
                KETERANGAN: `Tabel C - Rapel Adjustment ${bln || 'Invoice'}`
            });
        }
    });

    return payload;
};

