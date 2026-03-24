/**
 * Image Convert Pro - Frontend Application
 * Handles file uploads, conversion requests, and UI interactions.
 */

const API_BASE = 'http://localhost:5000/api';

// ============================================================
// Utility Functions
// ============================================================

function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;

    const icons = {
        success: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#43e97b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
        error: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#f43f5e" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>',
        info: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#4facfe" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>',
    };

    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || icons.info}</span>
        <span>${message}</span>
    `;

    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
}


// ============================================================
// Navigation
// ============================================================

const navbar = document.getElementById('navbar');
const navToggle = document.getElementById('nav-toggle');
const navLinks = document.getElementById('nav-links');
const backToTop = document.getElementById('back-to-top');

// Scroll effects
window.addEventListener('scroll', () => {
    const scrollY = window.scrollY;

    // Navbar background
    navbar.classList.toggle('scrolled', scrollY > 50);

    // Back to top
    backToTop.classList.toggle('visible', scrollY > 400);

    // Active nav link
    const sections = document.querySelectorAll('.section');
    let currentSection = 'converter';
    sections.forEach(section => {
        const top = section.offsetTop - 150;
        if (scrollY >= top) {
            currentSection = section.id;
        }
    });

    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.toggle('active', link.dataset.section === currentSection);
    });
});

// Mobile menu toggle
navToggle.addEventListener('click', () => {
    navLinks.classList.toggle('open');
});

// Close mobile menu on link click
navLinks.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', () => {
        navLinks.classList.remove('open');
    });
});

// Back to top
backToTop.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
});


// ============================================================
// Image Converter
// ============================================================

class ImageConverter {
    constructor(sectionId, options = {}) {
        this.sectionId = sectionId;
        this.files = [];
        this.options = Object.assign({
            multiple: true,
            endpoint: '/convert',
            buttonId: 'convert-btn',
        }, options);

        this.uploadZone = document.getElementById(`upload-zone-${sectionId}`);
        this.fileInput = document.getElementById(`file-input-${sectionId}`);
        this.previewArea = document.getElementById(`file-preview-${sectionId}`);
        this.previewGrid = document.getElementById(`preview-grid-${sectionId}`);
        this.optionsPanel = document.getElementById(`options-panel-${sectionId}`);
        this.progressPanel = document.getElementById(`progress-${sectionId}`);
        this.resultPanel = document.getElementById(`result-${sectionId}`);
        this.clearBtn = document.getElementById(`clear-files-${sectionId}`);

        this.setupEventListeners();
    }

    setupEventListeners() {
        // Upload zone click
        this.uploadZone.addEventListener('click', () => this.fileInput.click());

        // File input change
        this.fileInput.addEventListener('change', (e) => this.handleFiles(e.target.files));

        // Drag & Drop
        this.uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            this.uploadZone.classList.add('drag-over');
        });

        this.uploadZone.addEventListener('dragleave', () => {
            this.uploadZone.classList.remove('drag-over');
        });

        this.uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            this.uploadZone.classList.remove('drag-over');
            this.handleFiles(e.dataTransfer.files);
        });

        // Clear files
        if (this.clearBtn) {
            this.clearBtn.addEventListener('click', () => this.clearFiles());
        }
    }

    handleFiles(fileList) {
        const newFiles = Array.from(fileList);

        if (!this.options.multiple) {
            this.files = [newFiles[0]];
        } else {
            this.files = [...this.files, ...newFiles];
        }

        this.renderPreviews();
        this.showOptions();
    }

    renderPreviews() {
        this.previewGrid.innerHTML = '';

        this.files.forEach((file, index) => {
            const item = document.createElement('div');
            item.className = 'preview-item';

            // Try to show image preview
            if (file.type.startsWith('image/')) {
                const img = document.createElement('img');
                img.src = URL.createObjectURL(file);
                img.onload = () => URL.revokeObjectURL(img.src);
                item.appendChild(img);
            } else {
                const placeholder = document.createElement('div');
                placeholder.style.cssText = 'width:100%;height:100%;display:flex;align-items:center;justify-content:center;background:var(--bg-input);color:var(--text-muted);font-size:0.8rem;font-weight:600;text-transform:uppercase;';
                const ext = file.name.split('.').pop();
                placeholder.textContent = ext;
                item.appendChild(placeholder);
            }

            // Info bar
            const info = document.createElement('div');
            info.className = 'preview-item-info';
            info.textContent = `${file.name} (${formatFileSize(file.size)})`;
            item.appendChild(info);

            // Remove button
            const removeBtn = document.createElement('button');
            removeBtn.className = 'preview-item-remove';
            removeBtn.innerHTML = '✕';
            removeBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                this.removeFile(index);
            });
            item.appendChild(removeBtn);

            this.previewGrid.appendChild(item);
        });

        this.previewArea.style.display = this.files.length > 0 ? 'block' : 'none';
        this.uploadZone.style.display = this.files.length > 0 ? 'none' : 'block';
    }

    showOptions() {
        if (this.optionsPanel) {
            this.optionsPanel.style.display = this.files.length > 0 ? 'block' : 'none';
        }
    }

    removeFile(index) {
        this.files.splice(index, 1);
        if (this.files.length === 0) {
            this.clearFiles();
        } else {
            this.renderPreviews();
        }
    }

    clearFiles() {
        this.files = [];
        this.fileInput.value = '';
        this.previewArea.style.display = 'none';
        this.uploadZone.style.display = 'block';
        if (this.optionsPanel) this.optionsPanel.style.display = 'none';
        if (this.resultPanel) this.resultPanel.style.display = 'none';
        if (this.progressPanel) this.progressPanel.style.display = 'none';
    }

    showProgress(message) {
        if (this.progressPanel) {
            this.progressPanel.style.display = 'block';
            const textEl = this.progressPanel.querySelector('.progress-text');
            if (textEl) textEl.textContent = message || 'Processing...';
        }
        if (this.resultPanel) this.resultPanel.style.display = 'none';
    }

    hideProgress() {
        if (this.progressPanel) this.progressPanel.style.display = 'none';
    }

    showResult(html) {
        if (this.resultPanel) {
            this.resultPanel.innerHTML = html;
            this.resultPanel.style.display = 'block';
        }
    }
}


// ============================================================
// Initialize Converters
// ============================================================

// --- Image Format Converter ---
const converter = new ImageConverter('convert', { multiple: true });

// Format selector
let selectedFormat = 'jpg';
const formatSelector = document.getElementById('format-selector');
formatSelector.addEventListener('click', (e) => {
    const btn = e.target.closest('.format-btn');
    if (!btn) return;
    formatSelector.querySelectorAll('.format-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    selectedFormat = btn.dataset.format;
});

// Quality selector
let selectedQuality = 'high';
const qualitySelector = document.getElementById('quality-selector');
qualitySelector.addEventListener('click', (e) => {
    const btn = e.target.closest('.quality-btn');
    if (!btn) return;
    qualitySelector.querySelectorAll('.quality-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    selectedQuality = btn.dataset.quality;
});

// Quick convert cards
document.querySelectorAll('.quick-card').forEach(card => {
    card.addEventListener('click', () => {
        const format = card.dataset.to;
        // Update format selector
        formatSelector.querySelectorAll('.format-btn').forEach(b => {
            b.classList.toggle('active', b.dataset.format === format);
        });
        selectedFormat = format;
        // Scroll to upload area
        document.getElementById('upload-zone-convert').scrollIntoView({ behavior: 'smooth', block: 'center' });
        showToast(`Selected: Convert to ${format.toUpperCase()}`, 'info');
    });
});

// Convert button
document.getElementById('convert-btn').addEventListener('click', async () => {
    if (converter.files.length === 0) {
        showToast('Please select files to convert', 'error');
        return;
    }

    converter.showProgress('Converting your images...');

    try {
        if (converter.files.length === 1) {
            // Single file conversion
            const formData = new FormData();
            formData.append('file', converter.files[0]);
            formData.append('format', selectedFormat);
            formData.append('quality', selectedQuality);

            const response = await fetch(`${API_BASE}/convert`, { method: 'POST', body: formData });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Conversion failed');
            }

            const blob = await response.blob();
            const url = URL.createObjectURL(blob);
            const filename = response.headers.get('Content-Disposition')?.split('filename=')[1]?.replace(/"/g, '') ||
                `converted.${selectedFormat}`;

            converter.hideProgress();
            converter.showResult(`
                <div class="result-header">
                    <h3>
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#43e97b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
                        Conversion Complete!
                    </h3>
                </div>
                <div class="result-download">
                    <div class="result-download-icon">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                    </div>
                    <div class="result-download-info">
                        <div class="result-download-name">${filename}</div>
                        <div class="result-download-size">${formatFileSize(blob.size)} • ${selectedFormat.toUpperCase()}</div>
                    </div>
                    <a href="${url}" download="${filename}" class="btn btn-green btn-sm">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                        Download
                    </a>
                </div>
            `);

            showToast('Image converted successfully!', 'success');
        } else {
            // Batch conversion
            const formData = new FormData();
            converter.files.forEach(file => formData.append('files', file));
            formData.append('format', selectedFormat);
            formData.append('quality', selectedQuality);

            const response = await fetch(`${API_BASE}/batch-convert`, { method: 'POST', body: formData });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Batch conversion failed');
            }

            const blob = await response.blob();
            const url = URL.createObjectURL(blob);

            converter.hideProgress();
            converter.showResult(`
                <div class="result-header">
                    <h3>
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#43e97b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
                        ${converter.files.length} Images Converted!
                    </h3>
                </div>
                <div class="result-download">
                    <div class="result-download-icon">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                    </div>
                    <div class="result-download-info">
                        <div class="result-download-name">converted_images.zip</div>
                        <div class="result-download-size">${formatFileSize(blob.size)} • ZIP archive</div>
                    </div>
                    <a href="${url}" download="converted_images.zip" class="btn btn-green btn-sm">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                        Download ZIP
                    </a>
                </div>
            `);

            showToast(`${converter.files.length} images converted!`, 'success');
        }
    } catch (error) {
        converter.hideProgress();
        showToast(error.message || 'Conversion failed. Please check the server.', 'error');
    }
});


// --- OCR (Image to Text) ---
const ocrConverter = new ImageConverter('ocr', { multiple: false });

document.getElementById('ocr-btn').addEventListener('click', async () => {
    if (ocrConverter.files.length === 0) {
        showToast('Please select an image', 'error');
        return;
    }

    ocrConverter.showProgress('Extracting text from image...');
    const resultPanel = document.getElementById('result-ocr');

    try {
        const formData = new FormData();
        formData.append('file', ocrConverter.files[0]);
        formData.append('language', document.getElementById('ocr-language').value);

        const response = await fetch(`${API_BASE}/image-to-text`, { method: 'POST', body: formData });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'OCR failed');
        }

        const data = await response.json();

        ocrConverter.hideProgress();
        resultPanel.style.display = 'block';

        document.getElementById('ocr-stats').innerHTML = `
            <div class="ocr-stat"><strong>${data.word_count}</strong> words</div>
            <div class="ocr-stat"><strong>${data.char_count}</strong> characters</div>
        `;

        document.getElementById('ocr-output').value = data.text;

        showToast('Text extracted successfully!', 'success');
    } catch (error) {
        ocrConverter.hideProgress();
        showToast(error.message || 'Text extraction failed', 'error');
    }
});

// Copy text button
document.getElementById('copy-text-btn').addEventListener('click', () => {
    const textArea = document.getElementById('ocr-output');
    navigator.clipboard.writeText(textArea.value)
        .then(() => showToast('Text copied to clipboard!', 'success'))
        .catch(() => {
            textArea.select();
            document.execCommand('copy');
            showToast('Text copied!', 'success');
        });
});


// --- Image to Word ---
const wordConverter = new ImageConverter('word', { multiple: false });

document.getElementById('word-btn').addEventListener('click', async () => {
    if (wordConverter.files.length === 0) {
        showToast('Please select an image', 'error');
        return;
    }

    wordConverter.showProgress('Creating Word document...');

    try {
        const formData = new FormData();
        formData.append('file', wordConverter.files[0]);
        formData.append('language', document.getElementById('word-language').value);
        formData.append('include_image', document.getElementById('include-image-word').checked ? 'true' : 'false');

        const response = await fetch(`${API_BASE}/image-to-word`, { method: 'POST', body: formData });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Word export failed');
        }

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const filename = response.headers.get('Content-Disposition')?.split('filename=')[1]?.replace(/"/g, '') || 'extracted.docx';

        wordConverter.hideProgress();

        const resultPanel = document.getElementById('result-word');
        resultPanel.style.display = 'block';
        resultPanel.innerHTML = `
            <div class="result-header">
                <h3>
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#a855f7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
                    Word Document Created!
                </h3>
            </div>
            <div class="result-download">
                <div class="result-download-icon" style="background:var(--purple-bg);color:var(--purple);">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
                </div>
                <div class="result-download-info">
                    <div class="result-download-name">${filename}</div>
                    <div class="result-download-size">${formatFileSize(blob.size)} • DOCX</div>
                </div>
                <a href="${url}" download="${filename}" class="btn btn-purple btn-sm">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                    Download
                </a>
            </div>
        `;

        showToast('Word document created!', 'success');
    } catch (error) {
        wordConverter.hideProgress();
        showToast(error.message || 'Word export failed', 'error');
    }
});


// --- Image to Excel ---
const excelConverter = new ImageConverter('excel', { multiple: false });

document.getElementById('excel-btn').addEventListener('click', async () => {
    if (excelConverter.files.length === 0) {
        showToast('Please select an image', 'error');
        return;
    }

    excelConverter.showProgress('Creating Excel spreadsheet...');

    try {
        const formData = new FormData();
        formData.append('file', excelConverter.files[0]);
        formData.append('language', document.getElementById('excel-language').value);

        const response = await fetch(`${API_BASE}/image-to-excel`, { method: 'POST', body: formData });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Excel export failed');
        }

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const filename = response.headers.get('Content-Disposition')?.split('filename=')[1]?.replace(/"/g, '') || 'extracted.xlsx';

        excelConverter.hideProgress();

        const resultPanel = document.getElementById('result-excel');
        resultPanel.style.display = 'block';
        resultPanel.innerHTML = `
            <div class="result-header">
                <h3>
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#43e97b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
                    Excel File Created!
                </h3>
            </div>
            <div class="result-download">
                <div class="result-download-icon">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><rect x="8" y="12" width="8" height="6" rx="1"/></svg>
                </div>
                <div class="result-download-info">
                    <div class="result-download-name">${filename}</div>
                    <div class="result-download-size">${formatFileSize(blob.size)} • XLSX</div>
                </div>
                <a href="${url}" download="${filename}" class="btn btn-green btn-sm">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                    Download
                </a>
            </div>
        `;

        showToast('Excel file created!', 'success');
    } catch (error) {
        excelConverter.hideProgress();
        showToast(error.message || 'Excel export failed', 'error');
    }
});


// ============================================================
// Initialize Lucide Icons
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
    if (window.lucide) {
        lucide.createIcons();
    }
});


// ============================================================
// Intersection Observer for Scroll Animations
// ============================================================
const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.opacity = '1';
            entry.target.style.transform = 'translateY(0)';
        }
    });
}, observerOptions);

document.querySelectorAll('.section-header, .converter-panel, .feature-card, .about-card, .format-item').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
    observer.observe(el);
});


// ============================================================
// Health Check - Verify Backend Connection
// ============================================================
async function checkBackend() {
    try {
        const response = await fetch(`${API_BASE}/health`, { signal: AbortSignal.timeout(3000) });
        if (response.ok) {
            const data = await response.json();
            console.log('Backend connected:', data);
            return true;
        }
    } catch (e) {
        console.warn('Backend not available. Make sure to run: python app.py');
        showToast('Backend server not running. Start with: python app.py', 'error');
        return false;
    }
}

// Check backend on load
setTimeout(checkBackend, 1500);
