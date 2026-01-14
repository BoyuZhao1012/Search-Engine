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
        // AI 搜索页默认使用最近距离（最大缩放），其他页面保持默认距离
        const isAiSearchPage = document.body.classList.contains('ai-search-page');
        this.zoomDistance = isAiSearchPage ? 3 : 8;
        this._lastW = 0;
        this._lastH = 0;

        this.init();
    }

    resizeToCanvas() {
        if (!this.canvas || !this.renderer || !this.camera) return;

        // 以 canvas 的实际展示尺寸为准（避免某些页面布局/缩放导致 window.innerHeight 不一致）
        const rect = this.canvas.getBoundingClientRect();
        const w = Math.max(1, Math.round(rect.width));
        const h = Math.max(1, Math.round(rect.height));

        if (w === this._lastW && h === this._lastH) return;
        this._lastW = w;
        this._lastH = h;

        this.camera.aspect = w / h;
        this.camera.updateProjectionMatrix();

        this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        // 第三个参数 false：不改 style，只改 drawing buffer，避免抖动
        this.renderer.setSize(w, h, false);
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
        // 相机初始位置根据 zoomDistance 设置，AI 搜索页默认最近距离
        this.camera.position.set(0, this.zoomDistance * 0.4, this.zoomDistance);

        this.renderer = new THREE.WebGLRenderer({
            canvas: this.canvas,
            antialias: false,
            powerPreference: 'high-performance',
            alpha: true
        });
        // 先用 viewport 初始化一次，随后立刻按 canvas 实际尺寸校准
        this.renderer.setSize(window.innerWidth, window.innerHeight, false);
        this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        // 下一帧再校准一次，确保 CSS 布局完成后尺寸正确
        requestAnimationFrame(() => this.resizeToCanvas());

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
        // 远景背景星：用于“铺满全屏”，避免上下区域显得空/黑
        const bgCount = 45000;
        const bgPos = new Float32Array(bgCount * 3);

        // 更均匀的球壳分布：让星点在视野内更“铺开”
        for (let i = 0; i < bgCount; i++) {
            const i3 = i * 3;
            const u = Math.random();
            const v = Math.random();
            const theta = 2 * Math.PI * u;
            const phi = Math.acos(2 * v - 1);
            // 半径范围：包住整个相机视野
            const r = 35 + Math.random() * 85;

            bgPos[i3] = r * Math.sin(phi) * Math.cos(theta);
            bgPos[i3 + 1] = r * Math.cos(phi);
            bgPos[i3 + 2] = r * Math.sin(phi) * Math.sin(theta);
        }

        bgStarsGeo.setAttribute(
            'position',
            new THREE.BufferAttribute(bgPos, 3)
        );

        const bgStarsMat = new THREE.PointsMaterial({
            size: 0.06,
            color: 0x88ccff,
            transparent: true,
            opacity: 0.38,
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
                // 如果滚轮发生在 AI 对话区域/滚动容器内，交给页面本身处理滚动，不做星空缩放
                const target = e.target;
                if (
                    target &&
                    target.closest &&
                    target.closest(
                        '.ai-chat-container, .chat-messages, .chat-input-container'
                    )
                ) {
                    return;
                }

                // 其他区域（纯背景上）才作为星空缩放交互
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
            this.resizeToCanvas();
        });
    }

    animate() {
        // 防止某些页面出现“上下黑边”：每帧都检查一次尺寸变化
        this.resizeToCanvas();

        const elapsedTime = this.clock.getElapsedTime();

        if (this.points) {
            // 提高旋转与轻微摆动频率，让星空动感更强
            this.points.rotation.y = elapsedTime * 0.18;
            this.points.rotation.z = Math.sin(elapsedTime * 0.22) * 0.08;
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

