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

    // Sidebar toggle functionality
    const menuToggle = document.getElementById('menu-toggle');
    const sidebar = document.querySelector('.sidebar');
    if (menuToggle && sidebar) {
        menuToggle.addEventListener('click', (e) => {
            e.stopPropagation();
            if (window.innerWidth <= 768) {
                sidebar.classList.toggle('active');
            } else {
                sidebar.classList.toggle('collapsed');
            }
        });
        
        document.addEventListener('click', (e) => {
            if (window.innerWidth <= 768 && sidebar.classList.contains('active') && !sidebar.contains(e.target) && e.target !== menuToggle) {
                sidebar.classList.remove('active');
            }
        });
    }

    // Trigger file selection on click
    dropZone.addEventListener('click', (e) => {
        // Prevent click trigger if clicking the remove button
        if (e.target !== btnRemove) {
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
            handleFileSelection(files[0]);
        }
    });

    // Handle input selection
    fileInput.addEventListener('change', (e) => {
        if (fileInput.files.length > 0) {
            handleFileSelection(fileInput.files[0]);
        }
    });

    // Remove selected file
    btnRemove.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        resetFileInput();
    });

    // Reset whole UI
    btnReset.addEventListener('click', () => {
        resetFileInput();
        successCard.classList.add('hidden');
        mainCard.classList.remove('hidden');
    });

    // Close error banner
    btnCloseError.addEventListener('click', () => {
        hideError();
    });

    // Submit and process file
    btnSubmit.addEventListener('click', () => {
        if (!selectedFile) return;
        
        hideError();
        mainCard.classList.add('hidden');
        loadingCard.classList.remove('hidden');
        
        const formData = new FormData();
        formData.append('file', selectedFile);
        
        fetch('/upload', {
            method: 'POST',
            body: formData
        })
        .then(async (response) => {
            if (!response.ok) {
                const errData = await response.json().catch(() => ({}));
                throw new Error(errData.error || 'Terjadi kesalahan sistem saat memproses file.');
            }
            
            // Get content disposition header for output filename
            let filename = 'Hasil_TIF4_Processed.xlsx';
            const disposition = response.headers.get('Content-Disposition');
            if (disposition && disposition.indexOf('attachment') !== -1) {
                const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
                const matches = filenameRegex.exec(disposition);
                if (matches != null && matches[1]) { 
                    filename = matches[1].replace(/['"]/g, '');
                }
            }
            
            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            
            // Setup download link
            btnDownload.href = downloadUrl;
            btnDownload.setAttribute('download', filename);
            outFileName.textContent = filename;
            
            // Show Success
            loadingCard.classList.add('hidden');
            successCard.classList.remove('hidden');
        })
        .catch(err => {
            console.error(err);
            showError(err.message);
            loadingCard.classList.add('hidden');
            mainCard.classList.remove('hidden');
        });
    });

    // Core handlers
    function handleFileSelection(file) {
        // Validation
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

        selectedFile = file;
        hideError();

        // Update UI
        selectedFileName.textContent = file.name;
        selectedFileSize.textContent = formatBytes(file.size);
        
        dzDefault.classList.add('hidden');
        dzSelected.classList.remove('hidden');
        
        btnSubmit.classList.remove('disabled');
        btnSubmit.removeAttribute('disabled');
    }

    function resetFileInput() {
        selectedFile = null;
        fileInput.value = '';
        
        dzSelected.classList.add('hidden');
        dzDefault.classList.remove('hidden');
        
        btnSubmit.classList.add('disabled');
        btnSubmit.setAttribute('disabled', 'true');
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
        errorMessageText.textContent = message;
        errorBanner.classList.remove('hidden');
    }

    function hideError() {
        errorBanner.classList.add('hidden');
    }

    // SPA Tabs Navigation
    const menuDashboard = document.getElementById('menu-dashboard');
    const menuHistory = document.getElementById('menu-history');
    const menuAnalytics = document.getElementById('menu-analytics');
    const viewDashboard = document.getElementById('view-dashboard');
    const viewHistory = document.getElementById('view-history');
    const viewAnalytics = document.getElementById('view-analytics');
    const historyTableBody = document.getElementById('history-table-body');
    const historyEmptyState = document.getElementById('history-empty-state');

    if (menuDashboard && menuHistory && menuAnalytics) {
        function resetTabs() {
            menuDashboard.classList.remove('active');
            menuHistory.classList.remove('active');
            menuAnalytics.classList.remove('active');
            viewDashboard.classList.add('hidden');
            viewHistory.classList.add('hidden');
            viewAnalytics.classList.add('hidden');
            
            // Remove wide-mode so other views stay compact
            const dashboardBody = document.querySelector('.dashboard-body');
            if (dashboardBody) dashboardBody.classList.remove('wide-mode');
            
            if (window.innerWidth <= 768) sidebar.classList.remove('active');
        }

        menuDashboard.addEventListener('click', () => {
            resetTabs();
            menuDashboard.classList.add('active');
            viewDashboard.classList.remove('hidden');
        });

        menuHistory.addEventListener('click', () => {
            resetTabs();
            menuHistory.classList.add('active');
            viewHistory.classList.remove('hidden');
            loadHistory();
        });

        menuAnalytics.addEventListener('click', () => {
            resetTabs();
            menuAnalytics.classList.add('active');
            viewAnalytics.classList.remove('hidden');
            
            // Add wide-mode for Analytics to use full screen width
            const dashboardBody = document.querySelector('.dashboard-body');
            if (dashboardBody) dashboardBody.classList.add('wide-mode');
        });
    }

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
                historyTableBody.innerHTML = '';
                if (data.length === 0) {
                    historyEmptyState.classList.remove('hidden');
                    return;
                }

                data.forEach((file, index) => {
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

                    // Build Row HTML
                    row.innerHTML = `
                        <td style="font-weight: 600; color: var(--text-muted);">${index + 1}</td>
                        <td style="font-weight: 500; color: var(--text-title);">${file.filename}</td>
                        <td>${dateStr}</td>
                        <td>${formatBytes(file.size)}</td>
                        <td>
                            <div class="history-actions">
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
            })
            .catch(err => {
                console.error(err);
                historyTableBody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--danger-color); padding: 2rem;">Error: ${err.message}</td></tr>`;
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
});
