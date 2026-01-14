// --- 星空银河背景配置 ---
const CONFIG = {
    count: 150000,          // 粒子数量
    radius: 7,              // 银河半径
    branches: 5,            // 旋臂数量
    spin: 1.2,              // 旋转扭曲度
    randomness: 0.35,       // 散射程度
    randomnessPower: 3.5,   // 聚集指数

    // 冰蓝色星空配色
    insideColor: '#ffffff',
    middleColor: '#84d9f5',
    outsideColor: '#1565c0'
};

class GalaxyBackground {
    constructor(canvasId = 'particles-canvas') {
        if (typeof THREE === 'undefined') {
            console.warn('Three.js is not loaded, waiting...');
            setTimeout(() => this.init(), 100);
            return;
        }

        this.canvas = document.getElementById(canvasId);
        if (!this.canvas) {
            console.warn('Particles canvas not found');
            return;
        }

        this.scene = null;
        this.camera = null;
        this.renderer = null;
        this.points = null;
        this.bgStars = null;
        this.animationId = null;
        this.clock = new THREE.Clock();
        this.mouseX = 0;
        this.mouseY = 0;
        this.targetX = 0;
        this.targetY = 0;
        this.zoomDistance = 8;

        this.init();
    }

    init() {
        if (typeof THREE === 'undefined') return;

        this.scene = new THREE.Scene();
        this.scene.fog = new THREE.FogExp2(0x000000, 0.03);

        this.camera = new THREE.PerspectiveCamera(
            75,
            window.innerWidth / window.innerHeight,
            0.1,
            100
        );
        this.camera.position.set(0, 4, 8);

        this.renderer = new THREE.WebGLRenderer({
            canvas: this.canvas,
            antialias: false,
            powerPreference: 'high-performance',
            alpha: true
        });
        this.renderer.setSize(window.innerWidth, window.innerHeight);
        this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

        const particleTexture = this.createGlowingParticleTexture();
        this.generateGalaxy(particleTexture);
        this.generateBackgroundStars();
        this.bindEvents();
        this.animate();
    }

    createGlowingParticleTexture() {
        const tempCanvas = document.createElement('canvas');
        tempCanvas.width = 64;
        tempCanvas.height = 64;
        const ctx = tempCanvas.getContext('2d');

        const gradient = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
        gradient.addColorStop(0, 'rgba(255, 255, 255, 1)');
        gradient.addColorStop(0.1, 'rgba(255, 255, 255, 0.8)');
        gradient.addColorStop(0.3, 'rgba(255, 255, 255, 0.2)');
        gradient.addColorStop(1, 'rgba(0, 0, 0, 0)');

        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, 64, 64);

        const texture = new THREE.Texture(tempCanvas);
        texture.needsUpdate = true;
        return texture;
    }

    generateGalaxy(particleTexture) {
        if (this.points !== null) {
            this.points.geometry.dispose();
            this.points.material.dispose();
            this.scene.remove(this.points);
        }

        const geometry = new THREE.BufferGeometry();
        const positions = new Float32Array(CONFIG.count * 3);
        const colors = new Float32Array(CONFIG.count * 3);
        const scales = new Float32Array(CONFIG.count);
        const randoms = new Float32Array(CONFIG.count * 3);

        const colorInside = new THREE.Color(CONFIG.insideColor);
        const colorMiddle = new THREE.Color(CONFIG.middleColor);
        const colorOutside = new THREE.Color(CONFIG.outsideColor);

        for (let i = 0; i < CONFIG.count; i++) {
            const i3 = i * 3;

            const radius = Math.random() * CONFIG.radius;
            const spinAngle = radius * CONFIG.spin;
            const branchAngle =
                ((i % CONFIG.branches) / CONFIG.branches) * Math.PI * 2;

            const randomX =
                Math.pow(Math.random(), CONFIG.randomnessPower) *
                (Math.random() < 0.5 ? 1 : -1) *
                CONFIG.randomness *
                radius;
            const randomY =
                Math.pow(Math.random(), CONFIG.randomnessPower) *
                (Math.random() < 0.5 ? 1 : -1) *
                CONFIG.randomness *
                radius;
            const randomZ =
                Math.pow(Math.random(), CONFIG.randomnessPower) *
                (Math.random() < 0.5 ? 1 : -1) *
                CONFIG.randomness *
                radius;

            positions[i3] =
                Math.cos(branchAngle + spinAngle) * radius + randomX;
            positions[i3 + 1] = randomY * 0.8 + (Math.random() - 0.5) * 0.2;
            positions[i3 + 2] =
                Math.sin(branchAngle + spinAngle) * radius + randomZ;

            const mixedColor = colorInside.clone();
            if (radius < CONFIG.radius * 0.4) {
                mixedColor.lerp(colorMiddle, radius / (CONFIG.radius * 0.4));
            } else {
                mixedColor.set(colorMiddle);
                mixedColor.lerp(
                    colorOutside,
                    (radius - CONFIG.radius * 0.4) / (CONFIG.radius * 0.6)
                );
            }

            colors[i3] = mixedColor.r;
            colors[i3 + 1] = mixedColor.g;
            colors[i3 + 2] = mixedColor.b;

            scales[i] = Math.random();

            randoms[i3] = Math.random();
            randoms[i3 + 1] = Math.random();
            randoms[i3 + 2] = Math.random();
        }

        geometry.setAttribute(
            'position',
            new THREE.BufferAttribute(positions, 3)
        );
        geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
        geometry.setAttribute('aScale', new THREE.BufferAttribute(scales, 1));
        geometry.setAttribute(
            'aRandom',
            new THREE.BufferAttribute(randoms, 3)
        );

        const material = new THREE.PointsMaterial({
            size: 0.03,
            sizeAttenuation: true,
            depthWrite: false,
            blending: THREE.AdditiveBlending,
            vertexColors: true,
            map: particleTexture,
            transparent: true,
            opacity: 0.9
        });

        // 自定义顶点着色器，支持 aScale
        material.onBeforeCompile = shader => {
            shader.vertexShader = shader.vertexShader.replace(
                'uniform float size;',
                'uniform float size;\nattribute float aScale;'
            );
            shader.vertexShader = shader.vertexShader.replace(
                'gl_PointSize = size * ( scale / - mvPosition.z );',
                'gl_PointSize = size * aScale * 2.5 * ( scale / - mvPosition.z );'
            );
        };

        this.points = new THREE.Points(geometry, material);
        this.scene.add(this.points);
    }

    generateBackgroundStars() {
        const bgStarsGeo = new THREE.BufferGeometry();
        const bgCount = 5000;
        const bgPos = new Float32Array(bgCount * 3);

        for (let i = 0; i < bgCount * 3; i++) {
            bgPos[i] = (Math.random() - 0.5) * 100;
        }

        bgStarsGeo.setAttribute(
            'position',
            new THREE.BufferAttribute(bgPos, 3)
        );

        const bgStarsMat = new THREE.PointsMaterial({
            size: 0.08,
            color: 0x88ccff,
            transparent: true,
            opacity: 0.2,
            sizeAttenuation: true,
            depthWrite: false
        });

        this.bgStars = new THREE.Points(bgStarsGeo, bgStarsMat);
        this.scene.add(this.bgStars);
    }

    bindEvents() {
        window.addEventListener('mousemove', e => {
            this.mouseX = e.clientX - window.innerWidth / 2;
            this.mouseY = e.clientY - window.innerHeight / 2;
        });

        window.addEventListener(
            'wheel',
            e => {
                e.preventDefault();
                this.zoomDistance += e.deltaY * 0.005;
                this.zoomDistance = Math.max(
                    3,
                    Math.min(this.zoomDistance, 15)
                );
            },
            { passive: false }
        );

        window.addEventListener('resize', () => {
            this.camera.aspect = window.innerWidth / window.innerHeight;
            this.camera.updateProjectionMatrix();
            this.renderer.setSize(window.innerWidth, window.innerHeight);
        });
    }

    animate() {
        const elapsedTime = this.clock.getElapsedTime();

        if (this.points) {
            this.points.rotation.y = elapsedTime * 0.08;
            this.points.rotation.z = Math.sin(elapsedTime * 0.1) * 0.05;
        }

        this.targetX = this.mouseX * 0.0005;
        this.targetY = this.mouseY * 0.0005;

        this.camera.position.x +=
            (this.targetX - this.camera.position.x) * 0.03;
        this.camera.position.y +=
            (-this.targetY + this.zoomDistance * 0.4 - this.camera.position.y) *
            0.03;
        this.camera.position.z +=
            (this.zoomDistance - this.camera.position.z) * 0.05;

        this.camera.lookAt(new THREE.Vector3(0, 0, 0));
        this.renderer.render(this.scene, this.camera);

        this.animationId = requestAnimationFrame(() => this.animate());
    }

    destroy() {
        if (this.animationId) cancelAnimationFrame(this.animationId);

        if (this.points) {
            this.points.geometry.dispose();
            this.points.material.dispose();
            this.scene.remove(this.points);
        }

        if (this.bgStars) {
            this.bgStars.geometry.dispose();
            this.bgStars.material.dispose();
            this.scene.remove(this.bgStars);
        }

        if (this.renderer) {
            this.renderer.dispose();
            this.renderer = null;
        }
    }
}

let galaxyInstance = null;

function initGalaxyBackground() {
    if (typeof THREE === 'undefined') {
        console.warn('[Galaxy Background] Three.js not loaded, waiting...');
        setTimeout(initGalaxyBackground, 100);
        return;
    }

    const canvas = document.getElementById('particles-canvas');
    if (!canvas) {
        console.warn('[Galaxy Background] Canvas not found');
        return;
    }

    if (galaxyInstance) galaxyInstance.destroy();

    galaxyInstance = new GalaxyBackground('particles-canvas');
    console.log('[Galaxy Background] ✅ Initialized');
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        setTimeout(initGalaxyBackground, 100);
    });
} else {
    setTimeout(initGalaxyBackground, 100);
}

export { GalaxyBackground, initGalaxyBackground };

