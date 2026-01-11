/**
 * 高级但克制的 3D WebGL Shader 背景
 * 优雅的波面/网格/流体感效果，低透明度，慢动画
 * 支持性能降级和 prefers-reduced-motion
 */

class ShaderBackground {
    constructor(containerId = 'particles-canvas') {
        // 检查 THREE.js 是否已加载
        if (typeof THREE === 'undefined') {
            console.warn('[Shader背景] THREE.js 未加载，使用降级方案');
            this.fallbackToGradient();
            return;
        }

        this.container = document.getElementById(containerId);
        if (!this.container) {
            console.warn('[Shader背景] 找不到容器元素，使用降级方案');
            this.fallbackToGradient();
            return;
        }

        // 性能检测和降级策略
        this.shouldUseShader = this.checkPerformance();
        
        if (!this.shouldUseShader) {
            this.fallbackToGradient();
            return;
        }

        // Three.js 核心对象
        this.scene = null;
        this.camera = null;
        this.renderer = null;
        this.mesh = null;
        this.material = null;
        
        // 动画控制
        this.animationId = null;
        this.startTime = performance.now();
        this.lastTime = 0;
        
        // 性能监控
        this.frameCount = 0;
        this.lastFPS = 60;
        this.lastFPSCheckTime = 0;
        this.fpsCheckInterval = 60; // 每60帧检查一次FPS
        
        this.init();
    }

    /**
     * 性能检测：判断是否应该使用shader
     */
    checkPerformance() {
        // 1. 检查 prefers-reduced-motion
        if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            console.log('[Shader背景] 检测到 prefers-reduced-motion，使用降级方案');
            return false;
        }

        // 2. 检查设备性能指标
        const hardwareConcurrency = navigator.hardwareConcurrency || 2;
        const deviceMemory = navigator.deviceMemory || 4; // GB
        
        // 低端设备检测
        if (hardwareConcurrency < 4 || deviceMemory < 4) {
            console.log('[Shader背景] 检测到低端设备，使用降级方案');
            return false;
        }

        // 3. 检查 WebGL 支持
        try {
            const canvas = document.createElement('canvas');
            const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
            if (!gl) {
                console.log('[Shader背景] WebGL 不支持，使用降级方案');
                return false;
            }
        } catch (e) {
            console.log('[Shader背景] WebGL 检测失败，使用降级方案');
            return false;
        }

        return true;
    }

    /**
     * 降级到静态渐变背景
     */
    fallbackToGradient() {
        if (this.container) {
            this.container.setAttribute('data-fallback', 'true');
            this.container.style.background = `
                radial-gradient(ellipse at top right, rgba(135, 206, 250, 0.15) 0%, transparent 50%),
                radial-gradient(ellipse at bottom left, rgba(176, 224, 230, 0.12) 0%, transparent 50%),
                linear-gradient(135deg, #f0f2f5 0%, #e8eaf0 100%)
            `;
            this.container.style.opacity = '1';
        }
    }

    /**
     * 初始化 Three.js 场景
     */
    init() {
        this.createScene();
        this.createCamera();
        this.createRenderer();
        this.createShaderMaterial();
        this.createMesh();
        this.animate();
        this.handleResize();
        
        // 监听性能变化
        this.monitorPerformance();
    }

    createScene() {
        this.scene = new THREE.Scene();
    }

    createCamera() {
        this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    }

    createRenderer() {
        this.renderer = new THREE.WebGLRenderer({
            canvas: this.container,
            alpha: true,
            antialias: true,
            powerPreference: 'low-power' // 低功耗模式
        });
        this.renderer.setSize(window.innerWidth, window.innerHeight);
        this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2)); // 限制像素比
    }

    /**
     * 创建优雅的 shader 材质
     * 结合波面、网格和流体感
     */
    createShaderMaterial() {
        const vertexShader = `
            varying vec2 vUv;
            void main() {
                vUv = uv;
                gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
            }
        `;

        const fragmentShader = `
            uniform float uTime;
            uniform vec2 uResolution;
            varying vec2 vUv;

            // 平滑噪声函数
            float noise(vec2 p) {
                return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
            }

            // 平滑插值
            float smoothNoise(vec2 p) {
                vec2 i = floor(p);
                vec2 f = fract(p);
                f = f * f * (3.0 - 2.0 * f);
                
                float a = noise(i);
                float b = noise(i + vec2(1.0, 0.0));
                float c = noise(i + vec2(0.0, 1.0));
                float d = noise(i + vec2(1.0, 1.0));
                
                return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
            }

            // 分形布朗运动（fBm）
            float fbm(vec2 p) {
                float value = 0.0;
                float amplitude = 0.5;
                float frequency = 0.0;
                
                for (int i = 0; i < 4; i++) {
                    value += amplitude * smoothNoise(p * frequency + uTime * 0.05);
                    frequency *= 2.0;
                    amplitude *= 0.5;
                }
                
                return value;
            }

            // 波面效果
            float wavePattern(vec2 uv) {
                vec2 p = uv * 8.0;
                float wave = sin(p.x * 2.0 + uTime * 0.3) * 
                            cos(p.y * 2.0 + uTime * 0.25) * 0.5 + 0.5;
                return wave;
            }

            // 网格效果
            float gridPattern(vec2 uv) {
                vec2 grid = abs(fract(uv * 12.0 - 0.5) - 0.5) / fwidth(uv * 12.0);
                float line = min(grid.x, grid.y);
                return 1.0 - min(line, 1.0);
            }

            // 流体感效果
            float fluidPattern(vec2 uv) {
                vec2 p = uv * 4.0;
                float f = fbm(p + vec2(uTime * 0.1, uTime * 0.08));
                return f;
            }

            void main() {
                vec2 uv = vUv;
                
                // 组合多种效果
                float wave = wavePattern(uv);
                float grid = gridPattern(uv) * 0.3; // 网格很淡
                float fluid = fluidPattern(uv);
                
                // 混合效果（主要使用波面和流体感）
                float pattern = mix(wave, fluid, 0.6) + grid * 0.2;
                
                // 创建柔和的渐变
                vec2 center = vec2(0.5, 0.5);
                float dist = distance(uv, center);
                float radialGradient = 1.0 - smoothstep(0.0, 0.7, dist);
                
                // 淡蓝色调（非常淡）
                vec3 color1 = vec3(0.85, 0.92, 0.98); // 非常淡的蓝色
                vec3 color2 = vec3(0.90, 0.95, 1.0);  // 接近白色
                
                // 根据pattern调整颜色
                vec3 color = mix(color2, color1, pattern * 0.3); // 只使用30%的pattern影响
                
                // 应用径向渐变，中心更明显，边缘更淡
                color = mix(vec3(0.94, 0.96, 0.98), color, radialGradient * 0.4);
                
                // 极低的透明度（只做氛围）
                float alpha = 0.15 * radialGradient; // 最大透明度只有15%
                
                gl_FragColor = vec4(color, alpha);
            }
        `;

        this.material = new THREE.ShaderMaterial({
            vertexShader,
            fragmentShader,
            uniforms: {
                uTime: { value: 0 },
                uResolution: { value: new THREE.Vector2(window.innerWidth, window.innerHeight) }
            },
            transparent: true,
            depthWrite: false,
            blending: THREE.NormalBlending
        });
    }

    createMesh() {
        const geometry = new THREE.PlaneGeometry(2, 2);
        this.mesh = new THREE.Mesh(geometry, this.material);
        this.scene.add(this.mesh);
    }

    /**
     * 动画循环（非常慢的动画）
     */
    animate() {
        this.animationId = requestAnimationFrame(() => this.animate());
        
        const currentTime = performance.now();
        const deltaTime = (currentTime - this.lastTime) / 1000;
        this.lastTime = currentTime;
        
        // 非常慢的时间更新（实际时间 * 0.3，让动画更慢）
        const elapsed = (currentTime - this.startTime) * 0.3;
        
        if (this.material && this.material.uniforms) {
            this.material.uniforms.uTime.value = elapsed;
        }
        
        if (this.renderer && this.scene && this.camera) {
            this.renderer.render(this.scene, this.camera);
        }
        
        // 性能监控
        this.frameCount++;
        if (this.frameCount % this.fpsCheckInterval === 0) {
            this.checkFPS(currentTime);
        }
    }

    /**
     * 性能监控：如果FPS过低，降级到静态背景
     */
    checkFPS(currentTime) {
        if (!this.lastFPSCheckTime) {
            this.lastFPSCheckTime = currentTime;
            return;
        }
        
        const elapsed = (currentTime - this.lastFPSCheckTime) / 1000;
        const fps = this.fpsCheckInterval / elapsed;
        this.lastFPS = fps;
        this.lastFPSCheckTime = currentTime;
        
        // 如果FPS低于30，降级到静态背景
        if (fps < 30 && this.shouldUseShader) {
            console.warn('[Shader背景] FPS过低 (' + fps.toFixed(1) + ')，降级到静态背景');
            this.shouldUseShader = false;
            this.destroy();
            this.fallbackToGradient();
        }
    }

    /**
     * 性能监控（定期检查）
     */
    monitorPerformance() {
        // 监听 prefers-reduced-motion 变化
        if (window.matchMedia) {
            const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
            mediaQuery.addEventListener('change', (e) => {
                if (e.matches && this.shouldUseShader) {
                    console.log('[Shader背景] prefers-reduced-motion 已启用，降级到静态背景');
                    this.shouldUseShader = false;
                    this.destroy();
                    this.fallbackToGradient();
                }
            });
        }
    }

    handleResize() {
        const resizeHandler = () => {
            if (this.renderer && this.camera) {
                this.renderer.setSize(window.innerWidth, window.innerHeight);
                if (this.material && this.material.uniforms) {
                    this.material.uniforms.uResolution.value.set(window.innerWidth, window.innerHeight);
                }
            }
        };
        
        window.addEventListener('resize', resizeHandler);
        this.resizeHandler = resizeHandler;
    }

    destroy() {
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
            this.animationId = null;
        }
        
        if (this.resizeHandler) {
            window.removeEventListener('resize', this.resizeHandler);
            this.resizeHandler = null;
        }
        
        if (this.renderer) {
            this.renderer.dispose();
            this.renderer = null;
        }
        
        if (this.material) {
            this.material.dispose();
            this.material = null;
        }
        
        if (this.scene) {
            while (this.scene.children.length > 0) {
                this.scene.remove(this.scene.children[0]);
            }
            this.scene = null;
        }
    }
}

// 初始化函数
function initShaderBackground() {
    // 检查 THREE.js 是否已加载
    if (typeof THREE === 'undefined') {
        console.warn('[Shader背景] THREE.js 尚未加载，等待中...');
        setTimeout(initShaderBackground, 100);
        return;
    }
    
    console.log('[Shader背景] 开始初始化...');
    
    try {
        const container = document.getElementById('particles-canvas');
        if (!container) {
            console.error('[Shader背景] 找不到容器元素');
            return;
        }
        
        shaderBackgroundInstance = new ShaderBackground('particles-canvas');
        console.log('[Shader背景] ✅ 初始化完成');
    } catch (error) {
        console.error('[Shader背景] ❌ 初始化失败:', error);
        // 失败时使用降级方案
        const container = document.getElementById('particles-canvas');
        if (container) {
            container.setAttribute('data-fallback', 'true');
            container.style.background = `
                radial-gradient(ellipse at top right, rgba(135, 206, 250, 0.15) 0%, transparent 50%),
                radial-gradient(ellipse at bottom left, rgba(176, 224, 230, 0.12) 0%, transparent 50%),
                linear-gradient(135deg, #f0f2f5 0%, #e8eaf0 100%)
            `;
        }
    }
}

// 等待 DOM 和依赖加载
let shaderBackgroundInstance = null;

function waitForDependencies() {
    if (typeof THREE === 'undefined') {
        setTimeout(waitForDependencies, 100);
        return;
    }
    
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            setTimeout(initShaderBackground, 50);
        });
    } else {
        setTimeout(initShaderBackground, 50);
    }
}

// 立即尝试初始化
if (typeof THREE !== 'undefined') {
    if (document.readyState === 'complete' || document.readyState === 'interactive') {
        initShaderBackground();
    } else {
        document.addEventListener('DOMContentLoaded', initShaderBackground);
    }
} else {
    window.addEventListener('load', () => {
        setTimeout(initShaderBackground, 50);
    });
    waitForDependencies();
}
