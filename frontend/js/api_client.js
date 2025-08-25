class ApiClient {
    constructor(baseUrl = '') { this.baseUrl = baseUrl; }
    async request(method, path, body = null) {
        const url = `${this.baseUrl}${path}`;
        const options = { method, headers: { 'Content-Type': 'application/json' } };
        if (body) options.body = JSON.stringify(body);
        try {
            const response = await fetch(url, options);
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ detail: `HTTP error! status: ${response.status}` }));
                throw new Error(errorData.detail);
            }
            return response.status === 204 ? null : response.json();
        } catch (error) {
            console.error(`API Client Error (${method} ${path}):`, error);
            alert(`Fehler bei der Kommunikation mit dem Server: ${error.message}`);
            throw error;
        }
    }

    // Hardware & Einstellungen
    async getSettings() { return this.request('GET', '/api/settings/'); }
    async saveSettings(settingsData) { return this.request('POST', '/api/settings/', settingsData); }
    async getHardwareSettings() { return this.request('GET', '/api/hardware/settings'); }
    async saveHardwareSettings(hwSettingsData) { return this.request('POST', '/api/hardware/settings', hwSettingsData); }
    async getHardwareStatus() { return this.request('GET', '/api/hardware/status'); }
    async getHardwareLog() { return this.request('GET', '/api/hardware/log'); }
    async getIoStatus() { return this.request('GET', '/api/hardware/io-status'); }

    // Testvorlagen (Dauertest)
    async getTemplates() { return this.request('GET', '/api/templates/'); }
    async getTemplate(id) { return this.request('GET', `/api/templates/${id}`); }
    async createTemplate(templateData) { return this.request('POST', '/api/templates/', templateData); }
    async updateTemplate(id, templateData) { return this.request('PUT', `/api/templates/${id}`, templateData); }
    async deleteTemplate(id) { return this.request('DELETE', `/api/templates/${id}`); }

    // Kraftmess-Vorlagen (NEU)
    async getForceTemplates() { return this.request('GET', '/api/force-templates/'); }
    async createForceTemplate(templateData) { return this.request('POST', '/api/force-templates/', templateData); }
    async updateForceTemplate(id, templateData) { return this.request('PUT', `/api/force-templates/${id}`, templateData); }

    // Komponenten
    async getComponents() { return this.request('GET', '/api/components/'); }
    async createComponent(componentData) { return this.request('POST', '/api/components/', componentData); }
    async getComponentDetails(id) { return this.request('GET', `/api/components/${id}/details`); }

    // Testläufe
    async getTestRuns(searchQuery = '') { return this.request('GET', `/api/test-runs/?search=${encodeURIComponent(searchQuery)}`); }
    async getTestRunDetails(id) { return this.request('GET', `/api/test-runs/${id}`); }
    async getTestRunData(id) { return this.request('GET', `/api/test-runs/${id}/data`); }
    async getTestRunStatistics(id) { return this.request('GET', `/api/test-runs/${id}/statistics`); }
    async startTestRun(testRunData) { return this.request('POST', '/api/test-runs/', testRunData); }
    async stopTestRun(testRunId) { return this.request('POST', `/api/test-runs/${testRunId}/stop`); }
    async getTestRunStatus(testRunId) { return this.request('GET', `/api/test-runs/${testRunId}/status`); }
    async getTestRunAnomalies(id) { return this.request('GET', `/api/test-runs/${id}/anomalies`); }

    // Kraftmessung
    async startForceMeasurement(testRunId) { return this.request('POST', `/api/force-measurement/start/${testRunId}`); }
    async stopForceMeasurement() { return this.request('POST', '/api/force-measurement/stop'); }
    async getLiveForceData() { return this.request('GET', '/api/force-measurement/live-data'); }

    // Berichte
    async exportReport(testRunId, format) { return this.request('POST', `/api/reports/${format}/${testRunId}`); }
}
