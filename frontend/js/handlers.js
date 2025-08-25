// This file contains all event handler functions for the application.
function initializeHandlers(apiClient, ui, state, loadActions) {
    
    function handleNavClick(e) {
        e.preventDefault();
        const viewId = e.currentTarget.getAttribute('href').substring(1);
        
        clearInterval(state.hardwareLogInterval);
        clearInterval(state.forceMeasurementInterval);

        ui.views.forEach(v => v.classList.remove('active'));
        const targetView = document.getElementById(`${viewId}-view`);
        if (targetView) targetView.classList.add('active');
        
        ui.navLinks.forEach(l => l.classList.remove('active'));
        const targetLink = document.querySelector(`a[href="#${viewId}"]`);
        if (targetLink) targetLink.classList.add('active');
        
        loadActions[viewId]?.();
    }

    async function handleCreateComponent(e) {
        e.preventDefault();
        const componentData = { 
            name: document.getElementById('component-name').value, 
            serial_number: document.getElementById('serial-number').value, 
            article_number: document.getElementById('article-number').value, 
            manufacturer: document.getElementById('manufacturer').value, 
            voltage: document.getElementById('voltage').value, 
            current: document.getElementById('current').value, 
            operating_pressure: document.getElementById('operating-pressure').value, 
            target_lifetime_cycles: parseInt(document.getElementById('target-lifetime').value) || null 
        };
        await apiClient.createComponent(componentData);
        alert('Komponente erstellt!'); 
        e.target.reset(); 
        loadActions.components();
    }

    async function handleSaveTemplate(e) {
        e.preventDefault();
        const channels = [];
        document.querySelectorAll('#template-channels-container .channel-row').forEach(row => {
            const measurementType = row.querySelector('[name="measurement-type"]').value;
            const channelData = {
                measurement_type: measurementType,
                actuator_pin: parseInt(row.querySelector('[name="actuator-pin"]').value),
                sensor_pin: parseInt(row.querySelector('[name="sensor-pin"]').value),
            };

            if (measurementType === 'CYCLE_TIME') {
                channelData.time_high_ms = parseInt(row.querySelector('[name="time-high"]').value);
                channelData.time_low_ms = parseInt(row.querySelector('[name="time-low"]').value);
            } else if (measurementType === 'REACTION_TIME') {
                channelData.actuator_start_state = parseInt(row.querySelector('[name="actuator-start-state"]').value);
                channelData.sensor_target_state = parseInt(row.querySelector('[name="sensor-target-state"]').value);
            }
            channels.push(channelData);
        });

        const templateData = { 
            name: document.getElementById('template-name').value, 
            total_cycles: parseInt(document.getElementById('template-cycles').value), 
            channel_config: channels 
        };
        const templateId = document.getElementById('template-id').value;

        if (templateId) {
            await apiClient.updateTemplate(templateId, templateData);
        } else {
            await apiClient.createTemplate(templateData);
        }
        ui.templateModal.style.display = 'none';
        loadActions.templates();
    }

    async function handleSaveForceTemplate(e) {
        e.preventDefault();
        const templateData = {
            name: document.getElementById('force-template-name').value,
            duration_sec: parseInt(document.getElementById('force-template-duration').value),
            interval_ms: parseInt(document.getElementById('force-template-interval').value),
            high_threshold: parseFloat(document.getElementById('force-template-high').value) || null,
            low_threshold: parseFloat(document.getElementById('force-template-low').value) || null,
        };
        const templateId = document.getElementById('force-template-id').value;

        if (templateId) {
            await apiClient.updateForceTemplate(templateId, templateData);
        } else {
            await apiClient.createForceTemplate(templateData);
        }
        ui.forceTemplateModal.style.display = 'none';
        loadActions["force-measurement"]();
    }

    function handleHardwareModeChange(e) {
        const mode = e.target.value;
        ui.arduinoConfigCard.style.display = mode === 'arduino' ? 'block' : 'none';
        ui.forceGaugeConfigCard.style.display = mode === 'force_gauge' ? 'block' : 'none';
    }

    async function handleSaveHardwareConfig(e) {
        e.preventDefault();
        const mode = document.querySelector('input[name="hardware-mode"]:checked').value;
        let hwSettingsData = { 
            ...state.hardwareSettings,
            mode: mode 
        };

        if (mode === 'arduino') {
            const ioPairs = [];
            document.querySelectorAll('#io-pairs-container .io-pair-row').forEach(row => {
                const actuatorPin = row.querySelector('input[name="actuator-pin"]').value;
                const sensorPin = row.querySelector('input[name="sensor-pin"]').value;
                if (actuatorPin && sensorPin) { ioPairs.push({ actuator_pin: parseInt(actuatorPin), sensor_pin: parseInt(sensorPin) }); }
            });
            hwSettingsData.arduino_config = { 
                port: document.getElementById('arduino-port').value, 
                baudrate: parseInt(document.getElementById('arduino-baudrate').value), 
                io_pairs: ioPairs 
            };
        } else if (mode === 'force_gauge') {
            hwSettingsData.force_gauge_config = {
                port: document.getElementById('force-gauge-port').value,
                baudrate: parseInt(document.getElementById('force-gauge-baudrate').value)
            };
        }
        
        state.hardwareSettings = await apiClient.saveHardwareSettings(hwSettingsData);
        alert('Hardware-Einstellungen gespeichert! Die Hardware wird neu initialisiert.');
        loadActions.hardware();
    }

    // Attach handlers to UI elements
    ui.navLinks.forEach(link => link.addEventListener('click', handleNavClick));
    document.getElementById('create-component-form').addEventListener('submit', handleCreateComponent);
    ui.templateForm.addEventListener('submit', handleSaveTemplate);
    ui.hardwareModeForm.addEventListener('change', handleHardwareModeChange);
    document.getElementById('arduino-config-form').addEventListener('submit', handleSaveHardwareConfig);
    document.getElementById('force-gauge-config-form').addEventListener('submit', handleSaveHardwareConfig);
    ui.forceTemplateForm.addEventListener('submit', handleSaveForceTemplate);
}
