/**
 * API Client for Fire Detection System
 * Handles all communication with Flask backend
 */

class FireDetectionAPI {
    constructor(baseURL = 'http://localhost:5000') {
        this.baseURL = baseURL;
        this.timeout = 5000;
    }

    // Helper method for API calls
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        
        try {
            const response = await Promise.race([
                fetch(url, {
                    ...options,
                    headers: {
                        // Only set JSON content-type when we actually have a body
                        // (empty POST + Content-Type: application/json causes Flask 400)
                        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
                        ...options.headers
                    }
                }),
                new Promise((_, reject) =>
                    setTimeout(() => reject(new Error('Request timeout')), this.timeout)
                )
            ]);

            // Parse JSON body regardless of status so we can surface real error messages
            let data = null;
            try { data = await response.json(); } catch (_) {}

            if (!response.ok) {
                // Throw with the server's own message if available
                const msg = data?.message || data?.error || `HTTP ${response.status}`;
                throw new Error(msg);
            }

            return data;
        } catch (error) {
            console.error(`API request failed [${endpoint}]: ${error.message}`);
            // Return a structured error object so callers can distinguish null (no data)
            // from an actual error response
            return { _error: true, message: error.message };
        }
    }

    // System Status
    async getStatus() {
        return this.request('/api/status');
    }

    // Detections
    async getDetections() {
        return this.request('/api/detections');
    }

    // Fusion Data
    async getFusionData() {
        return this.request('/api/fusion-data');
    }

    // Hardware Data
    async getHardwareData() {
        return this.request('/api/hardware');
    }

    // Alerts
    async getAlerts(limit = 20) {
        return this.request(`/api/alerts?limit=${limit}`);
    }

    // Control
    async startSystem() {
        return this.request('/api/control/start', { method: 'POST' });
    }

    async stopSystem() {
        return this.request('/api/control/stop', { method: 'POST' });
    }

    async resetSystem() {
        return this.request('/api/control/reset', { method: 'POST' });
    }

    // Scenarios
    async startScenario(scenario, duration = 30) {
        return this.request('/api/scenario/start', {
            method: 'POST',
            body: JSON.stringify({ scenario, duration })
        });
    }

    async stopScenario() {
        return this.request('/api/scenario/stop', { method: 'POST' });
    }

    // Camera Controls
    async initCamera() {
        return this.request('/api/camera/init', { method: 'POST' });
    }

    async getCameraStatus() {
        return this.request('/api/camera/status');
    }

    async toggleCamera(useRealCamera) {
        return this.request('/api/camera/toggle', {
            method: 'POST',
            body: JSON.stringify({ use_real_camera: useRealCamera })
        });
    }

    async stopCamera() {
        return this.request('/api/camera/stop', { method: 'POST' });
    }

    async resetCamera() {
        return this.request('/api/camera/reset', { method: 'POST' });
    }

    getVideoStreamURL() {
        return `${this.baseURL}/api/stream`;
    }
}

// Global API instance
const api = new FireDetectionAPI();
