document.addEventListener('DOMContentLoaded', () => {
    // UI Elements
    const tabYoutube  = document.getElementById('tab-youtube');
    const tabUpload   = document.getElementById('tab-upload');
    const ytContainer = document.getElementById('youtube-input-container');
    const upContainer = document.getElementById('upload-input-container');
    
    const urlInput      = document.getElementById('youtube-url');
    const generateBtnYt = document.getElementById('generate-btn-yt');
    
    const fileInput     = document.getElementById('local-file');
    const fileNameDisp  = document.getElementById('file-name-display');
    const generateBtnUp = document.getElementById('generate-btn-upload');

    const dashboard     = document.getElementById('processing-dashboard');
    const progressBar   = document.getElementById('progress-bar');
    const steps         = document.querySelectorAll('.pipeline-step');
    const previewIcon   = document.getElementById('preview-icon');
    const previewText   = document.getElementById('preview-text');
    const finalVideo    = document.getElementById('final-video');
    const actionButtons = document.getElementById('action-buttons');
    const shortsGrid    = document.getElementById('shorts-grid');

    let currentShortsData = [];

    // ── Tab Switching ────────────────────────────────────────────────────────
    tabYoutube.addEventListener('click', () => {
        tabYoutube.className = "px-6 py-2 rounded-full text-sm font-semibold transition-all bg-white/10 text-white border border-white/20 shadow-[0_0_15px_rgba(255,255,255,0.1)]";
        tabUpload.className  = "px-6 py-2 rounded-full text-sm font-semibold transition-all bg-transparent text-gray-400 hover:text-white border border-transparent hover:bg-white/5";
        ytContainer.classList.remove('hidden');
        upContainer.classList.add('hidden');
    });

    tabUpload.addEventListener('click', () => {
        tabUpload.className  = "px-6 py-2 rounded-full text-sm font-semibold transition-all bg-white/10 text-white border border-white/20 shadow-[0_0_15px_rgba(255,255,255,0.1)]";
        tabYoutube.className = "px-6 py-2 rounded-full text-sm font-semibold transition-all bg-transparent text-gray-400 hover:text-white border border-transparent hover:bg-white/5";
        upContainer.classList.remove('hidden');
        ytContainer.classList.add('hidden');
    });

    // ── File Selection ───────────────────────────────────────────────────────
    upContainer.addEventListener('click', (e) => {
        if (e.target !== generateBtnUp && !generateBtnUp.contains(e.target)) {
            fileInput.click();
        }
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            fileNameDisp.innerText = fileInput.files[0].name;
            fileNameDisp.classList.remove('hidden');
            generateBtnUp.classList.remove('hidden');
        }
    });

    // ── Stage → step index mapping ───────────────────────────────────────────
    const STAGE_MAP = {
        uploading    : 0,
        downloading  : 0,
        detecting    : 1,
        cropping     : 2,
        transcribing : 2,
        rendering    : 3,
        short_ready  : 3,
        done         : 3,
    };

    function activateStep(stepIdx) {
        steps.forEach((s, i) => {
            const iconEl = s.querySelector('.step-icon');
            if (i < stepIdx) {
                s.classList.remove('opacity-50', 'border-transparent', 'bg-transparent');
                s.classList.add('bg-green-500/10', 'border-green-500/30');
                if (iconEl) iconEl.innerHTML = '<i class="ph ph-check text-green-400"></i>';
            } else if (i === stepIdx) {
                s.classList.remove('opacity-50', 'border-transparent');
                s.classList.add('bg-white/5', 'border-white/10');
                if (iconEl) iconEl.innerHTML = '<i class="ph ph-spinner-gap animate-spin text-brand-blue"></i>';
            } else {
                s.classList.remove('bg-white/5', 'border-white/10', 'bg-green-500/10', 'border-green-500/30');
                s.classList.add('opacity-50', 'border-transparent');
            }
        });
    }

    function setProgress(pct) {
        progressBar.style.width = `${Math.min(pct, 100)}%`;
    }

    function resetButtonUI(btn, originalHTML) {
        btn.disabled = false;
        btn.innerHTML = originalHTML;
    }

    function resetDashboard() {
        currentShortsData = [];
        if (shortsGrid) { shortsGrid.innerHTML = ''; shortsGrid.classList.add('hidden'); }
        progressBar.style.width = '0%';
        progressBar.classList.remove('bg-green-500');
        if (finalVideo)  finalVideo.classList.add('hidden');
        if (actionButtons) actionButtons.classList.add('hidden');
        if (previewText) { previewText.classList.remove('hidden'); previewText.innerText = 'Connecting to AI pipeline...'; }
        if (previewIcon) { previewIcon.classList.remove('hidden'); previewIcon.innerHTML = '<i class="ph ph-spinner-gap animate-spin text-5xl text-brand-neon mb-4"></i>'; }
        
        steps.forEach((s, i) => {
            s.classList.remove('bg-white/5', 'border-white/10', 'bg-green-500/10', 'border-green-500/30');
            s.classList.add('opacity-50', 'border-transparent');
            const iconEl = s.querySelector('.step-icon');
            if (iconEl) {
                const icons = ['ph-download-simple', 'ph-brain', 'ph-subtitles', 'ph-film-strip'];
                iconEl.innerHTML = `<i class="ph ${icons[i]}"></i>`;
            }
        });
        
        dashboard.classList.remove('hidden');
        setTimeout(() => dashboard.scrollIntoView({ behavior: 'smooth', block: 'center' }), 100);
    }

    // ── WebSocket Processing ────────────────────────────────────────────────
    function startWebsocketProcessing(payload, btn, originalHTML) {
        const wsProtocol = location.protocol === 'https:' ? 'wss' : 'ws';
        const ws = new WebSocket(`${wsProtocol}://${location.host}/ws/process`);

        ws.onopen = () => {
            ws.send(JSON.stringify(payload));
        };

        ws.onmessage = (evt) => {
            try {
                const data = JSON.parse(evt.data);
                const { stage, pct, message, shorts, short } = data;

                activateStep(STAGE_MAP[stage] ?? 0);
                if (previewText) previewText.innerText = message;

                const stageOffsets = { uploading: 0, downloading: 0, detecting: 20, cropping: 35, transcribing: 55, rendering: 70, short_ready: 90, done: 100 };
                const baseProgress = stageOffsets[stage] ?? 0;
                const stageSpan    = 20;
                setProgress(Math.min(baseProgress + (pct / 100) * stageSpan, 100));

                if (stage === 'short_ready' && short) {
                    currentShortsData.push(short);
                    appendShortCard(short);
                }

                if (stage === 'done') {
                    setProgress(100);
                    progressBar.classList.add('bg-green-500');
                    if (previewIcon) previewIcon.classList.add('hidden');
                    if (previewText) previewText.classList.add('hidden');
                    if (finalVideo)  finalVideo.classList.remove('hidden', 'animate-fade-in-up');
                    if (actionButtons) actionButtons.classList.remove('hidden', 'animate-fade-in-up');
                    activateStep(4); // Mark all done
                    resetButtonUI(btn, originalHTML);
                }

                if (stage === 'error') {
                    previewText.innerText = `❌ Error: ${message}`;
                    previewIcon.classList.remove('hidden');
                    previewIcon.innerHTML = '<i class="ph ph-warning text-red-500 text-5xl mb-4"></i>';
                    resetButtonUI(btn, originalHTML);
                }
            } catch (e) {
                console.error('WS parse error:', e);
            }
        };

        ws.onerror = (err) => {
            console.error('WebSocket error:', err);
            if (previewText) previewText.innerText = '❌ Connection error. Is the server running?';
            resetButtonUI(btn, originalHTML);
        };
    }

    function appendShortCard(short) {
        if (!shortsGrid) return;
        shortsGrid.classList.remove('hidden');
        const card = document.createElement('div');
        card.className = 'glass-card rounded-2xl border border-white/10 p-4 flex flex-col items-center gap-4 animate-fade-in-up';
        card.innerHTML = `
            <div class="w-full aspect-[9/16] max-h-64 bg-black/40 rounded-xl flex items-center justify-center text-gray-500 relative overflow-hidden border border-white/5">
                <i class="ph ph-film-strip text-4xl"></i>
                <span class="absolute bottom-2 text-xs text-gray-400">Short ${short.index}</span>
            </div>
            <a href="${short.download}" download class="w-full py-2.5 px-4 bg-gradient-to-r from-brand-purple to-brand-blue rounded-xl text-white font-semibold text-sm text-center flex items-center justify-center gap-2 hover:opacity-90 transition-opacity">
                <i class="ph ph-download-simple"></i> Download Short ${short.index}
            </a>
        `;
        shortsGrid.appendChild(card);
    }

    // ── Generate Events ─────────────────────────────────────────────────────
    generateBtnYt.addEventListener('click', () => {
        const url = urlInput.value.trim();
        if (!url) {
            urlInput.focus();
            urlInput.parentElement.classList.add('ring-2', 'ring-red-500/70');
            setTimeout(() => urlInput.parentElement.classList.remove('ring-2', 'ring-red-500/70'), 1200);
            return;
        }

        const originalHTML = generateBtnYt.innerHTML;
        generateBtnYt.disabled = true;
        generateBtnYt.innerHTML = '<i class="ph ph-spinner-gap animate-spin mr-2"></i> Processing...';
        
        resetDashboard();
        startWebsocketProcessing({ url }, generateBtnYt, originalHTML);
    });

    generateBtnUp.addEventListener('click', async (e) => {
        e.stopPropagation();
        if (!fileInput.files.length) return;

        const originalHTML = generateBtnUp.innerHTML;
        generateBtnUp.disabled = true;
        generateBtnUp.innerHTML = '<i class="ph ph-spinner-gap animate-spin mr-2"></i> Uploading...';
        
        resetDashboard();
        activateStep(0);
        if (previewText) previewText.innerText = 'Uploading video to server...';
        setProgress(5);

        const formData = new FormData();
        formData.append("file", fileInput.files[0]);

        try {
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error('Upload failed');
            
            const data = await response.json();
            
            if (previewText) previewText.innerText = 'Upload complete! Starting AI Engine...';
            setProgress(15);
            
            // Start pipeline
            startWebsocketProcessing(data, generateBtnUp, originalHTML);

        } catch (err) {
            console.error(err);
            if (previewText) previewText.innerText = '❌ Error uploading file.';
            resetButtonUI(generateBtnUp, originalHTML);
        }
    });
});
