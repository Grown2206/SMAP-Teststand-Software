document.addEventListener('DOMContentLoaded', () => {
    const apiClient = new ApiClient();
    const ui = getUiElements();

    // Globaler State für die Anwendung
    const state = {
        templates: [],
        components: [],
        forceTemplates: [],
        hardwareSettings: null,
        liveTestRunId: null,
        liveUpdateInterval: null,
        hardwareLogInterval: null,
        forceMeasurementInterval: null,
        liveChart: null,
        modalChart: null,
        forceChart: null,
        currentModalData: [],
        currentModalRun: null,
        currentModalAnomalies: [],
        currentModalStats: [],
    };

    // Ladeaktionen für die Navigation
    const loadActions = {
        dashboard: loadDashboardData,
        "force-measurement": loadForceMeasurementData,
        components: loadComponentsData,
        templates: loadTemplatesData,
        archive: loadArchiveData,
        settings: loadSettingsData,
        hardware: loadHardwareData,
    };

    // Initialisiere die Event-Handler
    initializeHandlers(apiClient, ui, state, loadActions);

    // Start-Logik
    loadActions.dashboard(); // Dashboard als erste Ansicht laden
    
    // --- DATENLADE-FUNKTIONEN ---
    async function loadDashboardData() {
        state.components = await apiClient.getComponents();
        ui.componentSelect.innerHTML = state.components.map(c => `<option value="${c.id}">${c.name} (SN: ${c.serial_number})</option>`).join('');
        
        state.templates = await apiClient.getTemplates();
        ui.templateSelect.innerHTML = '<option value="">Manuelle Eingabe</option>' + state.templates.map(t => `<option value="${t.id}">${t.name}</option>`).join('');
        
        digitalTwin.init(ui.digitalTwinCanvas);
        try {
            state.hardwareSettings = await apiClient.getHardwareSettings();
            const pairs = (state.hardwareSettings.mode === 'arduino' && state.hardwareSettings.arduino_config && state.hardwareSettings.arduino_config.io_pairs.length > 0) ? state.hardwareSettings.arduino_config.io_pairs : [{ actuator_pin: 8, sensor_pin: 2 }];
            digitalTwin.setupActuators(pairs);
            
            if (window.digitalTwinInterval) clearInterval(window.digitalTwinInterval);
            window.digitalTwinInterval = setInterval(updateLiveDigitalTwin, 1000);
        } catch (error) {
            console.error("Hardware-Einstellungen konnten nicht geladen werden:", error);
        }
    }
    
    async function loadForceMeasurementData() {
        state.forceTemplates = await apiClient.getForceTemplates();
        ui.forceTemplateSelect.innerHTML = '<option value="">Manuelle Eingabe</option>' + 
            state.forceTemplates.map(t => `<option value="${t.id}">${t.name}</option>`).join('');

        if (state.forceChart) state.forceChart.destroy();
        state.forceChart = createForceChart();
        
        ui.startForceBtn.disabled = false;
        ui.stopForceBtn.disabled = true;
    }
    
    async function updateLiveDigitalTwin() {
        try {
            if (!state.hardwareSettings) {
                state.hardwareSettings = await apiClient.getHardwareSettings();
            }
            const statuses = await apiClient.getIoStatus();
            if(statuses && statuses.length > 0) {
                const configuredPins = new Set();
                if (state.hardwareSettings.mode === 'arduino' && state.hardwareSettings.arduino_config && state.hardwareSettings.arduino_config.io_pairs) {
                    state.hardwareSettings.arduino_config.io_pairs.forEach(p => {
                        configuredPins.add(p.actuator_pin);
                        configuredPins.add(p.sensor_pin);
                    });
                } else {
                    configuredPins.add(8);
                }
                
                statuses.forEach(s => {
                    if(configuredPins.has(s.pin)) {
                       digitalTwin.updateActuatorState(s.pin, s.state === 1);
                    }
                });
            }
        } catch (error) {
            // silent fail
        }
    }

    async function loadComponentsData() {
        state.components = await apiClient.getComponents();
        ui.componentsTableBody.innerHTML = state.components.map(c => `<tr><td>${c.id}</td><td>${c.name}</td><td>${c.serial_number || ''}</td><td>${c.lifetime_cycles} / ${c.target_lifetime_cycles || 'N/A'}</td><td><button class="action-btn view-component-details-btn" data-id="${c.id}"><i class="fas fa-eye"></i></button></td></tr>`).join('');
        document.querySelectorAll('.view-component-details-btn').forEach(btn => btn.addEventListener('click', (e) => showComponentDetailsModal(e.currentTarget.dataset.id)));
    }

    async function loadTemplatesData() {
        state.templates = await apiClient.getTemplates();
        ui.templatesTableBody.innerHTML = state.templates.map(t => `<tr><td>${t.name}</td><td>${t.total_cycles}</td><td>${t.channel_config.length}</td><td><button class="action-btn edit-template-btn" data-id="${t.id}"><i class="fas fa-edit"></i></button><button class="action-btn delete-template-btn" data-id="${t.id}"><i class="fas fa-trash"></i></button></td></tr>`).join('');
        document.querySelectorAll('.delete-template-btn').forEach(btn => btn.addEventListener('click', (e) => handleDeleteTemplate(e.currentTarget.dataset.id)));
        document.querySelectorAll('.edit-template-btn').forEach(btn => btn.addEventListener('click', (e) => showTemplateModal(e.currentTarget.dataset.id)));
    }
    
    async function loadArchiveData() {
        const runs = await apiClient.getTestRuns(ui.searchInput.value);
        ui.archiveTableBody.innerHTML = runs.map(run => `<tr><td>${run.id}</td><td>${run.component.name} (SN: ${run.component.serial_number})</td><td>${new Date(run.start_time).toLocaleString()}</td><td>${run.status}</td><td>${run.current_cycle||0}/${run.total_cycles}</td><td><button class="action-btn view-details-btn" data-id="${run.id}"><i class="fas fa-eye"></i></button></td></tr>`).join('');
        document.querySelectorAll('.view-details-btn').forEach(btn => btn.addEventListener('click', (e) => showDetailsModal(e.currentTarget.dataset.id)));
    }

    async function loadSettingsData() {
        const settings = await apiClient.getSettings();
        document.getElementById('setting-upper-threshold').value = settings.ANOMALY_UPPER_THRESHOLD_MS;
        document.getElementById('setting-min-cycles').value = settings.ANOMALY_MIN_CYCLES_FOR_STATS;
        document.getElementById('setting-std-dev').value = settings.ANOMALY_STD_DEV_FACTOR;
    }

    async function loadHardwareData() {
        state.hardwareSettings = await apiClient.getHardwareSettings();
        const mode = state.hardwareSettings.mode;
        document.getElementById(`mode-${mode}`).checked = true;
        
        ui.arduinoConfigCard.style.display = mode === 'arduino' ? 'block' : 'none';
        ui.forceGaugeConfigCard.style.display = mode === 'force_gauge' ? 'block' : 'none';

        if(mode === 'arduino' && state.hardwareSettings.arduino_config){
            const config = state.hardwareSettings.arduino_config;
            document.getElementById('arduino-port').value = config.port;
            document.getElementById('arduino-baudrate').value = config.baudrate;
            document.getElementById('io-pairs-container').innerHTML = '';
            if (config.io_pairs && config.io_pairs.length > 0) {
                config.io_pairs.forEach(pair => addIoPairRow(document.getElementById('io-pairs-container'), pair.actuator_pin, pair.sensor_pin));
            } else {
                addIoPairRow(document.getElementById('io-pairs-container'), 8, 2);
            }
        }
        
        if(mode === 'force_gauge' && state.hardwareSettings.force_gauge_config){
             const config = state.hardwareSettings.force_gauge_config;
             document.getElementById('force-gauge-port').value = config.port;
             document.getElementById('force-gauge-baudrate').value = config.baudrate;
        }

        const devices = await apiClient.getHardwareStatus();
        document.getElementById('hardware-list').innerHTML = devices.map(dev => `<li><span>${dev.name}</span><span class="status-indicator status-ok">${dev.status}</span></li>`).join('');
        state.hardwareLogInterval = setInterval(updateHardwareLog, 2000);
        updateHardwareLog();
    }

    async function updateHardwareLog() {
        const logs = await apiClient.getHardwareLog();
        const logContainer = document.getElementById('hardware-log').parentElement;
        const isScrolledToBottom = logContainer.scrollHeight - logContainer.clientHeight <= logContainer.scrollTop + 1;
        document.getElementById('hardware-log').textContent = logs.join('\n');
        if(isScrolledToBottom) { logContainer.scrollTop = logContainer.scrollHeight; }
    }

    function createForceChart() {
        const ctx = ui.forceChartCanvas.getContext('2d');
        return new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Kraftverlauf',
                    data: [],
                    borderColor: '#C0504D',
                    backgroundColor: 'rgba(192, 80, 77, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.2,
                    pointRadius: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { title: { display: true, text: 'Kraft (N)' } },
                    x: { title: { display: true, text: 'Zeit' }, ticks: { display: false } }
                }
            }
        });
    }

    function updateForceChart(newValue) {
        if (!state.forceChart) return;

        const labels = state.forceChart.data.labels;
        const data = state.forceChart.data.datasets[0].data;

        labels.push(new Date().toLocaleTimeString());
        data.push(newValue);

        const maxDataPoints = 100;
        if (labels.length > maxDataPoints) {
            labels.shift();
            data.shift();
        }

        state.forceChart.update('none');
    }
});
