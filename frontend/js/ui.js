// This file centralizes all UI element selections for easy management.
function getUiElements() {
    return {
        navLinks: document.querySelectorAll('.nav-link'),
        views: document.querySelectorAll('.view'),
        startTestForm: document.getElementById('start-test-form'),
        componentSelect: document.getElementById('component-id'),
        templateSelect: document.getElementById('template-select'),
        liveViewCard: document.getElementById('live-view-card'),
        stopTestBtn: document.getElementById('stop-test-btn'),
        componentsTableBody: document.querySelector('#components-table tbody'),
        templatesTableBody: document.querySelector('#templates-table tbody'),
        archiveTableBody: document.querySelector('#archive-table tbody'),
        searchInput: document.getElementById('search-input'),
        hardwareModeForm: document.getElementById('hardware-mode-form'),
        arduinoConfigCard: document.getElementById('arduino-config-card'),
        forceGaugeConfigCard: document.getElementById('force-gauge-config-card'),
        hardwareLog: document.getElementById('hardware-log'),
        detailsModal: document.getElementById('details-modal'),
        templateModal: document.getElementById('template-modal'),
        templateForm: document.getElementById('template-form'),
        digitalTwinCanvas: document.getElementById('digital-twin-canvas'),
        anomaliesTableBody: document.querySelector('#anomalies-table tbody'),
        
        // Kraftmessung UI
        forceTemplateSelect: document.getElementById('force-template-select'),
        startForceBtn: document.getElementById('start-force-measurement-btn'),
        stopForceBtn: document.getElementById('stop-force-measurement-btn'),
        forceLiveValue: document.getElementById('force-live-value'),
        forceLiveUnit: document.getElementById('force-live-unit'),
        forceChartCanvas: document.getElementById('force-chart'),
        showCreateForceTemplateBtn: document.getElementById('show-create-force-template-modal-btn'),
        forceTemplateModal: document.getElementById('force-template-modal'),
        forceTemplateForm: document.getElementById('force-template-form'),
        closeForceTemplateModalBtn: document.querySelector('#force-template-modal .close-button'),
    };
}
