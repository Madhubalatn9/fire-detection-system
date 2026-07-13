/**
 * Fire Detection System Dashboard
 * Real-time UI updates and system monitoring
 */

class Dashboard {
    constructor() {
        this.updateInterval = 500; // Update every 500ms
        this.alertHistoryLimit = 20;
        this.startTime = null;
        this.isMonitoring = false;
        
        // NEW: Chart and Analytics data
        this.chart = null;
        this.historyLimit = 30; // Last 30 points
        this.sensorHistory = {
            labels: [],
            gas: [],
            fire: []
        };
        this.lastSnapshotTime = 0;
    }

    // Initialize dashboard
    async init() {
        console.log('Initializing dashboard...');
        this.initChart();
        this.startMonitoring();
        await this.updateStatus();
    }

    // Initialize Chart.js
    initChart() {
        const ctx = document.getElementById('sensorChart').getContext('2d');
        const gradientGas = ctx.createLinearGradient(0, 0, 0, 200);
        gradientGas.addColorStop(0, 'rgba(46, 140, 255, 0.3)');
        gradientGas.addColorStop(1, 'rgba(46, 140, 255, 0.0)');

        const gradientFire = ctx.createLinearGradient(0, 0, 0, 200);
        gradientFire.addColorStop(0, 'rgba(255, 46, 46, 0.3)');
        gradientFire.addColorStop(1, 'rgba(255, 46, 46, 0.0)');

        this.chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Gas Intensity',
                        data: [],
                        borderColor: '#2e8cff',
                        backgroundColor: gradientGas,
                        fill: true,
                        tension: 0.4,
                        borderWidth: 2,
                        pointRadius: 0
                    },
                    {
                        label: 'Fire Confidence',
                        data: [],
                        borderColor: '#ff2e2e',
                        backgroundColor: gradientFire,
                        fill: true,
                        tension: 0.4,
                        borderWidth: 2,
                        pointRadius: 0
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { display: false },
                    y: {
                        beginAtZero: true,
                        max: 1.0,
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8', font: { size: 10 } }
                    }
                },
                animation: false
            }
        });
    }

    // Start monitoring loop
    startMonitoring() {
        if (this.isMonitoring) return;
        
        this.isMonitoring = true;
        this.monitoringInterval = setInterval(() => this.updateDashboard(), this.updateInterval);
        console.log('Monitoring started');
    }

    // Stop monitoring loop
    stopMonitoring() {
        if (this.monitoringInterval) {
            clearInterval(this.monitoringInterval);
            this.isMonitoring = false;
            console.log('Monitoring stopped');
        }
    }

    // Main update loop
    async updateDashboard() {
        const status = await api.getStatus();
        if (!status || status._error) return;

        this.updateAlert(status);
        this.updateMetrics(status);
        this.updateModules(status);
        this.updateSystemInfo(status);
        
        // NEW: Update Analytics Chart
        this.updateChart(status);
        
        // Update other panels
        this.updateDetections();
        this.updateFusionData();
        this.updateHardware();
    }

    // Update the real-time sensor chart
    updateChart(status) {
        if (!this.chart) return;

        const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        const gasVal = status.hardware_data?.gas_sensor_intensity || 0;
        const fireVal = status.fused_probability || 0;

        this.sensorHistory.labels.push(now);
        this.sensorHistory.gas.push(gasVal);
        this.sensorHistory.fire.push(fireVal);

        if (this.sensorHistory.labels.length > this.historyLimit) {
            this.sensorHistory.labels.shift();
            this.sensorHistory.gas.shift();
            this.sensorHistory.fire.shift();
        }

        this.chart.data.labels = this.sensorHistory.labels;
        this.chart.data.datasets[0].data = this.sensorHistory.gas;
        this.chart.data.datasets[1].data = this.sensorHistory.fire;
        this.chart.update();

        // Check for snapshot trigger (if detection > 0.1 and cooled down)
        if (fireVal > 0.1 && Date.now() - this.lastSnapshotTime > 10000) {
            this.takeSnapshot();
        }
    }

    // Capture a snapshot of the current stream
    async takeSnapshot() {
        const video = document.getElementById('videoStream');
        if (!video || video.style.display === 'none' || !video.src) return;

        this.lastSnapshotTime = Date.now();
        const timeStr = new Date().toLocaleTimeString();
        
        const gallery = document.getElementById('snapshotGallery');
        const emptyMsg = gallery.querySelector('.empty-gallery-msg');
        if (emptyMsg) emptyMsg.remove();

        // Use the consolidated snapshot API
        const snapshotUrl = '/api/snapshot?t=' + Date.now();
        
        const item = document.createElement('div');
        item.className = 'snapshot-item';
        
        // Add loading state
        item.innerHTML = `
            <div class="snapshot-loading">📷</div>
            <div class="snapshot-time">${timeStr}</div>
        `;
        
        // Set background image
        const img = new Image();
        img.onload = () => {
            item.style.backgroundImage = `url(${snapshotUrl})`;
            item.innerHTML = `<div class="snapshot-time">${timeStr}</div>`;
        };
        img.onerror = () => {
            item.style.background = '#222';
            item.innerHTML = `<div class="snapshot-time" style="color:#f55">Error</div>`;
        };
        img.src = snapshotUrl;

        item.onclick = () => window.open(snapshotUrl, '_blank');
        
        gallery.prepend(item);
        if (gallery.children.length > 8) gallery.lastElementChild.remove();
    }

    // Update alert panel
    updateAlert(status) {
        const alertPanel = document.getElementById('alertPanel');
        const alertLevel = document.getElementById('alertLevel');
        const alertProb = document.getElementById('alertProbability');
        const statusDot = document.querySelector('.status-dot');

        // Update alert level
        const level = status.alert_level || 'NORMAL';
        alertLevel.textContent = level;
        alertLevel.className = `alert-level ${level}`;

        // Update probability
        const prob = status.fused_probability || 0;
        alertProb.innerHTML = `Confidence: <span>${prob.toFixed(2)}</span>`;

        // Update status dot
        statusDot.className = 'status-dot';
        if (level === 'CRITICAL') {
            statusDot.classList.add('critical');
        }

        // Update status text
        const statusText = document.querySelector('.status-text');
        statusText.textContent = level;
    }

    // Update metrics
    updateMetrics(status) {
        document.getElementById('fpsValue').textContent = (status.fps || 0).toFixed(1);
        document.getElementById('inferenceTime').textContent = `${(status.inference_time_ms || 0).toFixed(1)} ms`;
        document.getElementById('conditionValue').textContent = status.condition || '--';
        document.getElementById('tempValue').textContent = `${(status.temperature_c || 0).toFixed(1)} °C`;
    }

    // Update active modules
    updateModules(status) {
        const modulesList = document.getElementById('modulesList');
        const modules = status.active_modules || [];

        modulesList.innerHTML = modules.length > 0
            ? modules.map(m => `<span class="module-badge active">${m}</span>`).join('')
            : '<span class="module-badge">None</span>';
    }

    // Update system info
    updateSystemInfo(status) {
        // Uptime
        const uptime = Math.floor((Date.now() / 1000) - this.startTime);
        document.getElementById('uptimeValue').textContent = this.formatUptime(uptime);

        // Frame count
        document.getElementById('frameCountValue').textContent = status.frame_count || 0;

        // Scenario
        document.getElementById('scenarioValue').textContent = status.scenario_active ? '🔥 Fire/Spark Test' : 'None';

        // Last update
        document.getElementById('lastUpdate').textContent = new Date().toLocaleTimeString();
    }

    // Update detections panel
    async updateDetections() {
        const data = await api.getDetections();
        if (!data || data._error) return;

        const detectionsList = document.getElementById('detectionsList');
        const detections = data.detections || [];

        if (detections.length === 0) {
            detectionsList.innerHTML = '<p class="empty-message">No detections</p>';
        } else {
            detectionsList.innerHTML = detections.map(det => `
                <div class="detection-item ${det.label}">
                    <div class="detection-label">🔹 ${this.capitalizeLabel(det.label)}</div>
                    <div class="detection-confidence">
                        Confidence: ${(det.confidence * 100).toFixed(1)}% | Area: ${det.area} px²
                    </div>
                </div>
            `).join('');
        }

        // Update confidence breakdown
        const breakdown = data.confidence_breakdown || {};
        this.updateConfidenceBars(breakdown);
    }

    // Update confidence bars
    updateConfidenceBars(breakdown) {
        const configs = [
            { key: 'visual_fire', barId: 'fireConfidenceBar', valId: 'fireConfValue' },
            { key: 'smoke',       barId: 'smokeConfidenceBar', valId: 'smokeConfValue' },
            { key: 'spark',       barId: 'sparkConfidenceBar', valId: 'sparkConfValue' },

            { key: 'hw_gas',      barId: 'hwGasConfidenceBar', valId: 'hwGasConfValue' }
        ];

        configs.forEach(config => {
            const value = breakdown[config.key] || 0;
            const percent = Math.round(value * 100);
            
            const barEl = document.getElementById(config.barId);
            const valEl = document.getElementById(config.valId);
            
            if (barEl) barEl.style.width = `${percent}%`;
            if (valEl) valEl.textContent = value.toFixed(2);
        });
    }

    // Update fusion data
    async updateFusionData() {
        const data = await api.getFusionData();
        if (!data || data._error) return;

        const weights = data.fusion_weights || {};
        
        const visualWeight = (weights.visual || 0.5) * 100;
        const hwWeight = (weights.hardware || 0.5) * 100;

        document.getElementById('visualWeightBar').style.width = `${visualWeight}%`;
        document.getElementById('visualWeightValue').textContent = `${Math.round(visualWeight)}%`;

        document.getElementById('hardwareWeightBar').style.width = `${hwWeight}%`;
        document.getElementById('hardwareWeightValue').textContent = `${Math.round(hwWeight)}%`;
    }

    // Update hardware panel
    async updateHardware() {
        const data = await api.getHardwareData();
        if (!data || data._error) return;


        const gasValue = (data.gas_sensor_intensity || 0).toFixed(2);
        const humidity = (data.humidity_percent || 0).toFixed(1);


        document.getElementById('gasSensorValue').textContent = gasValue;
        document.getElementById('humidityValue').textContent = `${humidity}%`;

        // Update alert history
        await this.updateAlertHistory();
    }

    // Update alert history
    async updateAlertHistory() {
        const data = await api.getAlerts(this.alertHistoryLimit);
        if (!data || data._error) return;

        const historyList = document.getElementById('historyList');
        const alerts = data.alerts || [];

        if (alerts.length === 0) {
            historyList.innerHTML = '<p class="empty-message">No alerts</p>';
        } else {
            historyList.innerHTML = alerts.reverse().map(alert => {
                const time = new Date(alert.timestamp * 1000).toLocaleTimeString();
                return `
                    <div class="history-item ${alert.alert_level}">
                        <span class="history-time">${time}</span>
                        <span class="history-level">${alert.alert_level}</span>
                        <span class="history-prob">
                            Probability: ${(alert.fused_probability * 100).toFixed(1)}% | Condition: ${alert.condition}
                        </span>
                    </div>
                `;
            }).join('');
        }
    }

    // Utility: capitalize label
    capitalizeLabel(label) {
        return label.charAt(0).toUpperCase() + label.slice(1);
    }

    // Utility: format uptime
    formatUptime(seconds) {
        const hrs = Math.floor(seconds / 3600);
        const mins = Math.floor((seconds % 3600) / 60);
        const secs = seconds % 60;
        return `${hrs}h ${mins}m ${secs}s`;
    }

    // Update status immediately
    async updateStatus() {
        const status = await api.getStatus();
        if (status && !status._error) {
            if (!this.startTime) {
                this.startTime = Date.now() / 1000;
            }
            this.updateAlert(status);
            this.updateMetrics(status);
        }
    }
}

// Initialize dashboard on page load
let dashboard;

document.addEventListener('DOMContentLoaded', () => {
    dashboard = new Dashboard();
    dashboard.init();
});

// System control functions
async function startSystem() {
    const result = await api.startSystem();
    if (result) {
        console.log('System started');
        dashboard.updateStatus();
    }
}

async function stopSystem() {
    const result = await api.stopSystem();
    if (result) {
        console.log('System stopped');
        dashboard.stopMonitoring();
    }
}

async function resetSystem() {
    if (confirm('Reset system state? This will clear all alerts and detections.')) {
        const result = await api.resetSystem();
        if (result) {
            console.log('System reset');
            dashboard.init();
        }
    }
}

// Scenario functions
async function startFireScenario() {
    const result = await api.startScenario('fire', 30);
    if (result) {
        console.log('Fire scenario started');
    }
}

async function startSparkScenario() {
    const result = await api.startScenario('spark', 30);
    if (result) {
        console.log('Spark scenario started');
    }
}

async function stopScenario() {
    const result = await api.stopScenario();
    if (result) {
        console.log('Scenario stopped');
    }
}

// Camera control functions
async function initializeCamera() {
    const btn = document.getElementById('initCameraBtn');
    const originalText = btn.textContent;
    btn.disabled = true;
    btn.textContent = 'Initializing...';
    
    try {
        const result = await api.initCamera();
        
        // _error means network/server error with a real message
        if (!result || result._error) {
            throw new Error(result?.message || 'No response from server');
        }
        
        // Handle initializing status by polling
        if (result.status === 'camera_initializing') {
            console.log('Camera initialization started, polling for completion...');
            
            // Poll for camera readiness
            let isReady = false;
            const maxAttempts = 20;  // Try for up to 20 seconds
            
            for (let attempt = 0; attempt < maxAttempts; attempt++) {
                await new Promise(resolve => setTimeout(resolve, 1000));
                
                const statusResult = await api.getCameraStatus();
                
                // If backend reported a specific error, stop polling and show it
                if (statusResult && statusResult.error) {
                    throw new Error(statusResult.error);
                }
                
                if (statusResult && !statusResult._error && statusResult.is_running) {
                    isReady = true;
                    // Show video stream
                    const placeholder = document.getElementById('videoPlaceholder');
                    const stream = document.getElementById('videoStream');
                    if (placeholder) placeholder.style.display = 'none';
                    if (stream) {
                        stream.style.display = 'block';
                        stream.src = api.getVideoStreamURL() + '?' + new Date().getTime();
                    }
                    const toggleBtn = document.getElementById('toggleCameraBtn');
                    if (toggleBtn) toggleBtn.disabled = false;
                    alert('✓ Camera ready!\nFPS: ' + (statusResult.fps || 0).toFixed(1));
                    updateCameraStatus();
                    break;
                }
            }
            
            if (!isReady) {
                throw new Error('Camera initialization timed out after 20 seconds.\nNo webcam found or webcam is in use by another app.');
            }
        } else if (result.status === 'camera_initialized' || 
                   result.status === 'camera_already_initialized' ||
                   result.status === 'camera_restarted') {
            
            console.log('✓ Camera initialized successfully');
            
            // Show video stream
            const placeholder = document.getElementById('videoPlaceholder');
            const stream = document.getElementById('videoStream');
            if (placeholder) placeholder.style.display = 'none';
            if (stream) {
                stream.style.display = 'block';
                stream.src = api.getVideoStreamURL() + '?' + new Date().getTime();
            }
            
            // Enable toggle button
            const toggleBtn = document.getElementById('toggleCameraBtn');
            if (toggleBtn) toggleBtn.disabled = false;
            
            alert('✓ Camera initialized!\nFPS: ' + (result.fps || 0).toFixed(1));
            updateCameraStatus();
        } else {
            throw new Error(result.message || 'Unknown initialization error');
        }
    } catch (error) {
        console.error('Camera initialization error:', error);
        alert('❌ Camera Error:\n\n' + error.message + '\n\nThe dashboard will continue in Mock/Sensor mode.');
    } finally {
        btn.disabled = false;
        btn.textContent = originalText;
    }
}

async function toggleRealCamera() {
    const btn = document.getElementById('toggleCameraBtn');
    const currentText = btn.textContent;
    const isCurrentlyMock = currentText === 'Use Real Camera';
    
    btn.disabled = true;
    btn.textContent = isCurrentlyMock ? 'Switching...' : 'Switching...';
    
    try {
        const result = await api.toggleCamera(isCurrentlyMock);
        
        if (!result) {
            throw new Error('No response from server');
        }
        
        if (result.status === 'switched') {
            // Update button text
            btn.textContent = isCurrentlyMock ? 'Use Mock Sensors' : 'Use Real Camera';
            
            console.log('✓ Switched to: ' + result.now_using);
            alert('✓ Switched to ' + result.now_using + '!');
            
            // Restart stream if switching to real camera
            if (isCurrentlyMock) {
                const stream = document.getElementById('videoStream');
                if (stream && stream.src) {
                    stream.src = api.getVideoStreamURL() + '?' + new Date().getTime();
                }
            }
        } else {
            throw new Error(result.message || 'Unknown error');
        }
    } catch (error) {
        console.error('Toggle camera error:', error);
        alert('❌ Failed to toggle camera:\n' + error.message);
    } finally {
        btn.disabled = false;
    }
}

async function resetCamera() {
    if (!confirm('Reset camera? This will stop and reinitialize it.')) {
        return;
    }
    
    const btn = document.getElementById('initCameraBtn');
    btn.disabled = true;
    btn.textContent = 'Resetting...';
    
    try {
        // Request camera reset
        const response = await fetch('/api/camera/reset', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        
        const result = await response.json();
        
        if (result.status === 'camera_initialized') {
            console.log('✓ Camera reset successfully');
            
            // Restart stream
            const stream = document.getElementById('videoStream');
            if (stream) {
                stream.src = api.getVideoStreamURL() + '?' + new Date().getTime();
            }
            
            alert('✓ Camera reset successfully!');
            updateCameraStatus();
        } else {
            throw new Error(result.message || 'Reset failed');
        }
    } catch (error) {
        console.error('Camera reset error:', error);
        alert('❌ Reset failed:\n' + error.message);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Initialize Camera';
    }
}

async function updateCameraStatus() {
    const status = await api.getCameraStatus();
    if (status && !status._error) {
        const statusEl = document.getElementById('cameraStatus');
        const fpsEl = document.getElementById('cameraFps');
        const toggleBtn = document.getElementById('toggleCameraBtn');
        
        if (status.is_running) {
            statusEl.textContent = `Camera: ${status.detector_type.toUpperCase()} Running`;
            statusEl.style.color = '#66ff66';
            fpsEl.textContent = `FPS: ${status.fps.toFixed(1)}`;
            
            if (toggleBtn) {
                toggleBtn.disabled = false;
                // If we are already running real camera, update text
                api.getStatus().then(sysStatus => {
                    if (sysStatus && sysStatus.use_real_camera) {
                        toggleBtn.textContent = 'Use Mock Sensors';
                    } else {
                        toggleBtn.textContent = 'Use Real Camera';
                    }
                });
            }
        } else {
            statusEl.textContent = 'Camera: Not Running';
            statusEl.style.color = '#ff6666';
            if (toggleBtn) {
                toggleBtn.disabled = true;
                toggleBtn.textContent = 'Use Real Camera';
            }
        }
    }
}

// ==================== VIDEO ANALYSIS ====================

let _vaFile = null;
let _vaResults = null;
let _vaBlobUrl = null;
let _vaOverlayCtx = null;
let _vaRafId = null;

// Wire up file input and drag-and-drop on page load
document.addEventListener('DOMContentLoaded', () => {
    const dropzone  = document.getElementById('vaDropzone');
    const fileInput = document.getElementById('vaFileInput');

    // Canvas context
    const canvas = document.getElementById('vaOverlay');
    if (canvas) _vaOverlayCtx = canvas.getContext('2d');

    // Click on dropzone opens file picker
    if (dropzone) {
        dropzone.addEventListener('click', (e) => {
            if (e.target.id !== 'vaBrowseBtn') fileInput.click();
        });

        // Drag events
        dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
        dropzone.addEventListener('dragleave', ()  => dropzone.classList.remove('dragover'));
        dropzone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropzone.classList.remove('dragover');
            const file = e.dataTransfer.files[0];
            if (file) vaSetFile(file);
        });
    }

    // File input change
    if (fileInput) {
        fileInput.addEventListener('change', () => {
            if (fileInput.files[0]) vaSetFile(fileInput.files[0]);
        });
    }

    // Playback button
    const playBtn = document.getElementById('vaPlayBtn');
    if (playBtn) {
        playBtn.addEventListener('click', () => {
            const player = document.getElementById('vaPlayer');
            if (player.paused) {
                player.play();
                playBtn.textContent = '⏸ Pause Video';
                startAnalysisOverlay();
            } else {
                player.pause();
                playBtn.textContent = '▶ Play Analyzed Video';
                cancelAnimationFrame(_vaRafId);
            }
        });
    }
});

function vaSetFile(file) {
    _vaFile = file;
    if (_vaBlobUrl) URL.revokeObjectURL(_vaBlobUrl);
    _vaBlobUrl = URL.createObjectURL(file);
    
    document.getElementById('vaDropzone').style.display = 'none';
    document.getElementById('vaFilename').textContent = `📹 ${file.name}  (${(file.size / 1024 / 1024).toFixed(1)} MB)`;
    document.getElementById('vaFileRow').style.display = 'flex';
    document.getElementById('vaResults').style.display = 'none';
    document.getElementById('vaPlayerWrap').style.display = 'none';
    document.getElementById('vaBadge').className = 'va-badge';
    document.getElementById('vaBadge').textContent = '';
}

function vaReset() {
    _vaFile = null;
    _vaResults = null;
    if (_vaBlobUrl) URL.revokeObjectURL(_vaBlobUrl);
    _vaBlobUrl = null;
    
    document.getElementById('vaFileInput').value = '';
    document.getElementById('vaDropzone').style.display = 'block';
    document.getElementById('vaFileRow').style.display = 'none';
    document.getElementById('vaProgressWrap').style.display = 'none';
    document.getElementById('vaResults').style.display = 'none';
    document.getElementById('vaPlayerWrap').style.display = 'none';
    
    const player = document.getElementById('vaPlayer');
    player.pause();
    player.src = '';
    
    cancelAnimationFrame(_vaRafId);
}

async function analyzeVideo() {
    if (!_vaFile) return;

    const analyzeBtn = document.getElementById('vaAnalyzeBtn');
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = '⏳ Analyzing...';

    const progressWrap = document.getElementById('vaProgressWrap');
    const progressBar  = document.getElementById('vaProgressBar');
    const progressLabel = document.getElementById('vaProgressLabel');
    progressWrap.style.display = 'block';
    progressBar.style.width = '0%';

    let pct = 0;
    const ticker = setInterval(() => {
        pct = pct < 85 ? pct + (85 - pct) * 0.08 : Math.min(pct + 0.3, 95);
        progressBar.style.width = pct.toFixed(1) + '%';
        progressLabel.textContent = `Analyzing frames with YOLO AI… ${pct.toFixed(0)}%`;
    }, 200);

    try {
        const formData = new FormData();
        formData.append('video', _vaFile);

        const res = await fetch('/api/video/analyze', {
            method: 'POST',
            body: formData
        });

        clearInterval(ticker);
        progressBar.style.width = '100%';
        progressLabel.textContent = 'Complete!';

        const data = await res.json();
        setTimeout(() => { progressWrap.style.display = 'none'; }, 600);

        if (!res.ok || data.error) {
            alert('❌ Analysis failed:\n' + (data.error || `HTTP ${res.status}`));
            return;
        }

        _vaResults = data;
        vaShowResults(data);

    } catch (err) {
        clearInterval(ticker);
        progressWrap.style.display = 'none';
        alert('❌ Upload failed:\n' + err.message);
    } finally {
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = '🔍 Analyze for Fire';
    }
}

function vaShowResults(data) {
    const { video_info: vi, analysis: an, fire_timeline, peak_thumbnail } = data;

    const verdictLabels = {
        FIRE_DETECTED: '🔥 Fire Detected!',
        SUSPICIOUS:    '⚠️ Suspicious',
        CLEAR:         '✅ Clear'
    };
    const badge = document.getElementById('vaBadge');
    badge.className = `va-badge ${an.verdict}`;
    badge.textContent = verdictLabels[an.verdict] || an.verdict;

    // Setup Video Player
    const player = document.getElementById('vaPlayer');
    const playerWrap = document.getElementById('vaPlayerWrap');
    player.src = _vaBlobUrl;
    playerWrap.style.display = 'block';
    
    // Reset Play button
    document.getElementById('vaPlayBtn').textContent = '▶ Play Analyzed Video';

    // Peak thumbnail
    const thumb = document.getElementById('vaPeakThumb');
    if (peak_thumbnail) {
        thumb.src = peak_thumbnail;
        thumb.style.display = 'block';
        document.getElementById('vaPeakLabel').textContent =
            `Peak fire frame @ ${an.peak_timestamp_fmt}`;
    } else {
        thumb.style.display = 'none';
    }

    // Stats
    document.getElementById('vsFilename').textContent   = vi.filename;
    document.getElementById('vsDuration').textContent   = vi.duration_fmt;
    document.getElementById('vsResolution').textContent = vi.resolution;
    document.getElementById('vsFps').textContent        = vi.fps;
    document.getElementById('vsFrames').textContent     = an.frames_checked;
    document.getElementById('vsFireCount').textContent  = an.fire_frames_count;
    document.getElementById('vsPeakConf').textContent   = (an.peak_confidence * 100).toFixed(1) + '%';
    document.getElementById('vsPeakTime').textContent   = an.peak_timestamp_fmt;

    // Timeline
    const timelineWrap = document.getElementById('vaTimelineWrap');
    const timeline     = document.getElementById('vaTimeline');
    if (fire_timeline && fire_timeline.length > 0) {
        timeline.innerHTML = fire_timeline.map(ev =>
            `<div class="va-timeline-event" onclick="vaSeekTo(${ev.timestamp_s})">
                🔥 ${ev.timestamp_fmt} &nbsp;<small>${(ev.confidence*100).toFixed(0)}%</small>
            </div>`
        ).join('');
        timelineWrap.style.display = 'block';
    } else {
        timelineWrap.style.display = 'none';
    }

    document.getElementById('vaResults').style.display = 'block';
}

function vaSeekTo(seconds) {
    const player = document.getElementById('vaPlayer');
    player.currentTime = seconds;
    player.play();
    document.getElementById('vaPlayBtn').textContent = '⏸ Pause Video';
    startAnalysisOverlay();
}

function startAnalysisOverlay() {
    if (_vaRafId) cancelAnimationFrame(_vaRafId);
    
    const player = document.getElementById('vaPlayer');
    const canvas = document.getElementById('vaOverlay');
    
    function update() {
        if (!player.paused && !player.ended) {
            drawAnalysisFrame(player, canvas);
            _vaRafId = requestAnimationFrame(update);
        }
    }
    update();
}

function drawAnalysisFrame(player, canvas) {
    if (!_vaResults || !_vaOverlayCtx) return;
    
    // Sync canvas size with video visual size
    canvas.width = player.clientWidth;
    canvas.height = player.clientHeight;
    
    _vaOverlayCtx.clearRect(0, 0, canvas.width, canvas.height);
    
    const currentTime = player.currentTime;
    const fps = _vaResults.video_info.fps || 25;
    const currentFrame = Math.round(currentTime * fps);
    
    // Find closest recorded detection frame (within 0.5s)
    const event = _vaResults.fire_timeline.find(ev => Math.abs(ev.frame - currentFrame) < (fps / 2));
    
    if (event && event.detections) {
        // Source video resolution for coordinate scaling
        const resParts = _vaResults.video_info.resolution.split('x');
        const srcW = parseInt(resParts[0]);
        const srcH = parseInt(resParts[1]);
        
        const scaleX = canvas.width / srcW;
        const scaleY = canvas.height / srcH;
        
        event.detections.forEach(det => {
            const [x1, y1, x2, y2] = det.bbox;
            const label = det.label || 'fire';
            const conf = det.confidence || 0;
            
            // Draw box
            const bx = x1 * scaleX;
            const by = y1 * scaleY;
            const bw = (x2 - x1) * scaleX;
            const bh = (y2 - y1) * scaleY;
            
            _vaOverlayCtx.strokeStyle = label === 'fire' ? '#ff4444' : (label === 'smoke' ? '#888888' : '#ffff44');
            _vaOverlayCtx.lineWidth = 3;
            _vaOverlayCtx.strokeRect(bx, by, bw, bh);
            
            // Label
            _vaOverlayCtx.fillStyle = _vaOverlayCtx.strokeStyle;
            _vaOverlayCtx.font = 'bold 14px Outfit';
            _vaOverlayCtx.fillText(`${label.toUpperCase()} ${(conf*100).toFixed(0)}%`, bx, by > 20 ? by - 5 : by + 15);
        });
    }
}

// Attach camera button listeners
document.addEventListener('DOMContentLoaded', () => {
    const initBtn = document.getElementById('initCameraBtn');
    const toggleBtn = document.getElementById('toggleCameraBtn');
    
    if (initBtn) {
        initBtn.addEventListener('click', initializeCamera);
    }
    
    if (toggleBtn) {
        toggleBtn.addEventListener('click', toggleRealCamera);
    }
    
    // Update camera status every 2 seconds
    setInterval(updateCameraStatus, 2000);
});

// Auto-refresh window title with alerts
setInterval(() => {
    api.getStatus().then(status => {
        if (status) {
            document.title = `🔥 ${status.alert_level} - Fire Detection`;
        }
    });
}, 1000);
