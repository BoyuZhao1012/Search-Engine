/**
 * 3D 动态粒子效果 - 增强版
 * 创建极其炫酷的3D粒子背景动画
 */
class Particles3D {
    constructor(canvasId = 'particles-canvas') {
        this.canvas = document.getElementById(canvasId);
        if (!this.canvas) {
            console.warn('Particles canvas not found');
            return;
        }
        
        this.ctx = this.canvas.getContext('2d');
        this.particles = [];
        this.particleCount = 150; // 增加粒子数量
        this.maxDistance = 180; // 增加连线距离
        this.mouse = { x: window.innerWidth / 2, y: window.innerHeight / 2 };
        this.animationId = null;
        this.time = 0;
        this.centerX = window.innerWidth / 2;
        this.centerY = window.innerHeight / 2;
        
        this.init();
    }
    
    init() {
        this.resize();
        this.createParticles();
        this.bindEvents();
        this.animate();
    }
    
    resize() {
        this.canvas.width = window.innerWidth;
        this.canvas.height = window.innerHeight;
        this.centerX = window.innerWidth / 2;
        this.centerY = window.innerHeight / 2;
    }
    
    createParticles() {
        this.particles = [];
        for (let i = 0; i < this.particleCount; i++) {
            const angle = (Math.PI * 2 * i) / this.particleCount;
            const radius = Math.random() * Math.min(this.canvas.width, this.canvas.height) * 0.4;
            this.particles.push({
                x: this.centerX + Math.cos(angle) * radius + (Math.random() - 0.5) * 200,
                y: this.centerY + Math.sin(angle) * radius + (Math.random() - 0.5) * 200,
                z: Math.random() * 1500,
                vx: (Math.random() - 0.5) * 0.8,
                vy: (Math.random() - 0.5) * 0.8,
                vz: (Math.random() - 0.5) * 3,
                radius: Math.random() * 3 + 1.5,
                opacity: Math.random() * 0.6 + 0.3,
                baseX: 0,
                baseY: 0,
                baseZ: 0,
                phase: Math.random() * Math.PI * 2
            });
            // 保存初始位置用于波动效果
            this.particles[i].baseX = this.particles[i].x;
            this.particles[i].baseY = this.particles[i].y;
            this.particles[i].baseZ = this.particles[i].z;
        }
    }
    
    bindEvents() {
        window.addEventListener('resize', () => {
            this.resize();
        });
        
        window.addEventListener('mousemove', (e) => {
            this.mouse.x = e.clientX;
            this.mouse.y = e.clientY;
        });
    }
    
    updateParticles() {
        this.time += 0.01;
        
        for (let particle of this.particles) {
            // 添加波动效果
            const waveX = Math.sin(this.time + particle.phase) * 20;
            const waveY = Math.cos(this.time + particle.phase * 0.7) * 20;
            const waveZ = Math.sin(this.time * 0.5 + particle.phase) * 100;
            
            // 更新位置（包含波动）
            particle.x = particle.baseX + waveX + particle.vx * this.time * 10;
            particle.y = particle.baseY + waveY + particle.vy * this.time * 10;
            particle.z = particle.baseZ + waveZ;
            
            // 边界检测和重置
            if (particle.x < -100 || particle.x > this.canvas.width + 100) {
                particle.vx *= -1;
                particle.baseX = Math.max(0, Math.min(particle.baseX, this.canvas.width));
            }
            if (particle.y < -100 || particle.y > this.canvas.height + 100) {
                particle.vy *= -1;
                particle.baseY = Math.max(0, Math.min(particle.baseY, this.canvas.height));
            }
            if (particle.z < -500 || particle.z > 2000) {
                particle.vz *= -1;
                particle.baseZ = Math.max(0, Math.min(particle.baseZ, 1500));
            }
            
            // 增强的鼠标交互
            const dx = particle.x - this.mouse.x;
            const dy = particle.y - this.mouse.y;
            const distance = Math.sqrt(dx * dx + dy * dy);
            
            if (distance < 150) {
                const force = (150 - distance) / 150;
                const angle = Math.atan2(dy, dx);
                particle.vx += Math.cos(angle) * force * 0.05;
                particle.vy += Math.sin(angle) * force * 0.05;
            }
            
            // 添加向心力效果（可选）
            const centerDx = particle.x - this.centerX;
            const centerDy = particle.y - this.centerY;
            const centerDist = Math.sqrt(centerDx * centerDx + centerDy * centerDy);
            if (centerDist > Math.min(this.canvas.width, this.canvas.height) * 0.6) {
                particle.vx -= centerDx * 0.0001;
                particle.vy -= centerDy * 0.0001;
            }
        }
    }
    
    drawParticles() {
        // 使用半透明清除，创建拖尾效果（更透明）
        this.ctx.fillStyle = 'rgba(245, 246, 248, 0.05)';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
        
        // 按z轴排序，先绘制远的
        const sortedParticles = [...this.particles].sort((a, b) => b.z - a.z);
        
        // 先绘制所有连线（在粒子下方）
        for (let i = 0; i < sortedParticles.length; i++) {
            const p1 = sortedParticles[i];
            for (let j = i + 1; j < sortedParticles.length; j++) {
                const p2 = sortedParticles[j];
                const dx = p1.x - p2.x;
                const dy = p1.y - p2.y;
                const dz = p1.z - p2.z;
                const distance2D = Math.sqrt(dx * dx + dy * dy);
                const distance3D = Math.sqrt(dx * dx + dy * dy + dz * dz);
                
                if (distance2D < this.maxDistance && distance3D < 2000) {
                    // 根据3D距离计算透明度
                    const opacity = (1 - distance2D / this.maxDistance) * (1 - distance3D / 2000) * 0.4;
                    const zFactor = 1 - Math.abs(dz) / 2000;
                    const finalOpacity = opacity * zFactor;
                    
                    if (finalOpacity > 0.01) {
                        // 根据z轴位置调整颜色
                        const avgZ = (p1.z + p2.z) / 2;
                        const zColor = Math.min(255, 45 + (avgZ / 1500) * 50);
                        const r = Math.floor(zColor);
                        const g = Math.floor(127 + (avgZ / 1500) * 30);
                        const b = Math.floor(249);
                        
                        const lineGradient = this.ctx.createLinearGradient(p1.x, p1.y, p2.x, p2.y);
                        lineGradient.addColorStop(0, `rgba(${r}, ${g}, ${b}, ${finalOpacity})`);
                        lineGradient.addColorStop(1, `rgba(${r}, ${g}, ${b}, ${finalOpacity * 0.3})`);
                        
                        this.ctx.beginPath();
                        this.ctx.moveTo(p1.x, p1.y);
                        this.ctx.lineTo(p2.x, p2.y);
                        this.ctx.strokeStyle = lineGradient;
                        this.ctx.lineWidth = 1.5 * (1 - distance2D / this.maxDistance);
                        this.ctx.stroke();
                    }
                }
            }
        }
        
        // 绘制粒子（在连线上方）
        for (let i = 0; i < sortedParticles.length; i++) {
            const p1 = sortedParticles[i];
            
            // 计算3D投影和深度
            const depth = p1.z / 1500;
            const scale = 0.3 + depth * 0.7;
            const x = p1.x;
            const y = p1.y;
            const radius = p1.radius * scale;
            
            // 根据深度调整颜色和亮度
            const brightness = 0.5 + depth * 0.5;
            const r = Math.floor(45 * brightness);
            const g = Math.floor((127 + depth * 50) * brightness);
            const b = Math.floor(249 * brightness);
            
            // 绘制粒子光晕
            const gradient = this.ctx.createRadialGradient(x, y, 0, x, y, radius * 2);
            gradient.addColorStop(0, `rgba(${r}, ${g}, ${b}, ${p1.opacity * brightness})`);
            gradient.addColorStop(0.5, `rgba(${r}, ${g}, ${b}, ${p1.opacity * brightness * 0.5})`);
            gradient.addColorStop(1, `rgba(${r}, ${g}, ${b}, 0)`);
            
            this.ctx.beginPath();
            this.ctx.arc(x, y, radius * 2, 0, Math.PI * 2);
            this.ctx.fillStyle = gradient;
            this.ctx.fill();
            
            // 绘制粒子核心
            this.ctx.beginPath();
            this.ctx.arc(x, y, radius * 0.6, 0, Math.PI * 2);
            this.ctx.fillStyle = `rgba(${r}, ${g}, ${b}, ${p1.opacity * brightness * 1.2})`;
            this.ctx.fill();
            
            // 添加高光效果
            if (depth > 0.5) {
                this.ctx.beginPath();
                this.ctx.arc(x - radius * 0.3, y - radius * 0.3, radius * 0.3, 0, Math.PI * 2);
                this.ctx.fillStyle = `rgba(255, 255, 255, ${p1.opacity * 0.3})`;
                this.ctx.fill();
            }
        }
    }
    
    animate() {
        this.updateParticles();
        this.drawParticles();
        this.animationId = requestAnimationFrame(() => this.animate());
    }
    
    destroy() {
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
        }
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('particles-canvas')) {
        window.particles3D = new Particles3D('particles-canvas');
    }
});


