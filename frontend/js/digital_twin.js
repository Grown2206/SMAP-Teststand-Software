const digitalTwin = {
    scene: null,
    camera: null,
    renderer: null,
    actuators: [], // Array für mehrere Aktoren

    init(canvas) {
        this.scene = new THREE.Scene();
        this.scene.background = new THREE.Color(0xf0f0f0);

        const container = canvas.parentElement;
        const aspect = container.clientWidth / container.clientHeight;
        this.camera = new THREE.PerspectiveCamera(50, aspect, 0.1, 1000);
        this.camera.position.set(0, 4, 12);
        this.camera.lookAt(0, 0, 0);

        this.renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true });
        this.renderer.setSize(container.clientWidth, container.clientHeight);

        const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
        this.scene.add(ambientLight);
        const directionalLight = new THREE.DirectionalLight(0xffffff, 0.9);
        directionalLight.position.set(10, 15, 10);
        this.scene.add(directionalLight);

        this.animate();
        window.addEventListener('resize', () => this.onWindowResize(), false);
    },

    // ERWEITERUNG: Erstellt die 3D-Modelle basierend auf der HW-Konfiguration
    setupActuators(ioPairs) {
        // Alte Aktoren entfernen
        this.actuators.forEach(actuator => this.scene.remove(actuator.group));
        this.actuators = [];

        const totalWidth = ioPairs.length * 2.5;
        const startX = -totalWidth / 2 + 1.25;

        ioPairs.forEach((pair, index) => {
            const group = new THREE.Group();
            
            const housingGeometry = new THREE.BoxGeometry(2, 3, 2);
            const housingMaterial = new THREE.MeshStandardMaterial({ color: 0x6c757d, metalness: 0.2, roughness: 0.8 });
            const housing = new THREE.Mesh(housingGeometry, housingMaterial);
            group.add(housing);

            const pistonGeometry = new THREE.CylinderGeometry(0.4, 0.4, 2.5, 32);
            const pistonMaterial = new THREE.MeshStandardMaterial({ color: 0x007bff, metalness: 0.6, roughness: 0.4 });
            const piston = new THREE.Mesh(pistonGeometry, pistonMaterial);
            piston.position.y = -1.25; // Startposition (eingefahren)
            group.add(piston);
            
            group.position.x = startX + index * 2.5;
            this.scene.add(group);
            this.actuators.push({ group: group, piston: piston, pin: pair.actuator_pin });
        });
    },

    // ERWEITERUNG: Aktualisiert den Zustand eines einzelnen Aktors
    updateActuatorState(pin, active) {
        const actuator = this.actuators.find(a => a.pin === pin);
        if (!actuator) return;

        const piston = actuator.piston;
        const targetY = active ? 0.5 : -1.25;
        const targetColor = active ? 0xC0504D : 0x4BACC6; // Rot für aktiv, Blau für inaktiv

        // Simple Animation (Tweening wäre für sanftere Übergänge besser)
        piston.position.y = targetY;
        piston.material.color.setHex(targetColor);
    },

    onWindowResize() {
        const container = this.renderer.domElement.parentElement;
        if (!container) return;
        this.camera.aspect = container.clientWidth / container.clientHeight;
        this.camera.updateProjectionMatrix();
        this.renderer.setSize(container.clientWidth, container.clientHeight);
    },

    animate() {
        requestAnimationFrame(this.animate.bind(this));
        this.renderer.render(this.scene, this.camera);
    }
};