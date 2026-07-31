/**
 * ==========================================================================
 * SHOOTING STARS GRID - VANILLA JAVASCRIPT IMPLEMENTATION
 * Pure Vanilla JS version of ShootingStarsGrid (no React, no npm required)
 * Configured for full-page background interactive glow & animation
 * ==========================================================================
 */

class VanillaShootingStarsGrid {
    constructor(containerSelector, options = {}) {
        this.container = typeof containerSelector === 'string'
            ? document.querySelector(containerSelector)
            : containerSelector;

        if (!this.container) return;

        this.options = {
            starCount: options.starCount || 65,
            shootingStarCount: options.shootingStarCount || 10,
            gridSize: options.gridSize || 44,
            speed: options.speed || 'normal', // 'slow', 'normal', 'fast'
            glow: options.glow !== undefined ? options.glow : true,
            showGrid: options.showGrid !== undefined ? options.showGrid : true,
            showStaticStars: options.showStaticStars !== undefined ? options.showStaticStars : true,
            interactive: options.interactive !== undefined ? options.interactive : true
        };

        this.speedScales = {
            slow: 1.35,
            normal: 1.0,
            fast: 0.72
        };

        this.init();
    }

    seededRandom(index, salt) {
        const value = Math.sin(index * 91.73 + salt * 37.11) * 10000;
        return value - Math.floor(value);
    }

    init() {
        this.container.classList.add('shooting-stars-page-bg');
        this.container.style.setProperty('--shooting-stars-grid-size', `${this.options.gridSize}px`);

        // 1. Add Geometric Grid Layer
        if (this.options.showGrid) {
            const gridLayer = document.createElement('div');
            gridLayer.className = 'shooting-stars-grid-pattern';
            gridLayer.setAttribute('aria-hidden', 'true');
            this.container.appendChild(gridLayer);
        }

        // 2. Add Depth Overlay Layer
        const depthLayer = document.createElement('div');
        depthLayer.className = 'shooting-stars-depth-overlay';
        depthLayer.setAttribute('aria-hidden', 'true');
        this.container.appendChild(depthLayer);

        // 3. Add Interactive Glow Layer
        if (this.options.glow) {
            const glowLayer = document.createElement('div');
            glowLayer.className = 'shooting-stars-interactive-glow';
            glowLayer.setAttribute('aria-hidden', 'true');
            this.container.appendChild(glowLayer);
        }

        // 4. Add Static Stars
        if (this.options.showStaticStars) {
            this.createStaticStars();
        }

        // 5. Add Shooting Stars
        this.createShootingStars();

        // 6. Interactive Mouse Glow Tracker on full Window
        if (this.options.interactive) {
            window.addEventListener('pointermove', (e) => this.handlePointerMove(e), { passive: true });
        }
    }

    handlePointerMove(e) {
        const rect = this.container.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) return;
        const x = ((e.clientX - rect.left) / rect.width) * 100;
        const y = ((e.clientY - rect.top) / rect.height) * 100;
        this.container.style.setProperty('--shooting-stars-glow-x', `${Math.max(0, Math.min(100, x)).toFixed(1)}%`);
        this.container.style.setProperty('--shooting-stars-glow-y', `${Math.max(0, Math.min(100, y)).toFixed(1)}%`);
    }

    createStaticStars() {
        const container = document.createElement('div');
        container.className = 'shooting-stars-static-container';
        container.setAttribute('aria-hidden', 'true');

        const count = Math.min(this.options.starCount, 90);
        for (let i = 0; i < count; i++) {
            const star = document.createElement('span');
            star.className = 'static-star';

            const x = this.seededRandom(i, 1) * 96 + 2; // 2% - 98%
            const y = this.seededRandom(i, 2) * 96 + 2;
            const size = 1.2 + this.seededRandom(i, 3) * 2.5;
            const opacity = 0.2 + this.seededRandom(i, 4) * 0.55;
            const delay = this.seededRandom(i, 5) * 5;
            const duration = 2.4 + this.seededRandom(i, 6) * 3.5;

            star.style.left = `${x}%`;
            star.style.top = `${y}%`;
            star.style.width = `${size}px`;
            star.style.height = `${size}px`;
            star.style.opacity = opacity.toFixed(2);
            star.style.animationDelay = `${delay.toFixed(2)}s`;
            star.style.animationDuration = `${duration.toFixed(2)}s`;

            container.appendChild(star);
        }

        this.container.appendChild(container);
    }

    createShootingStars() {
        const container = document.createElement('div');
        container.className = 'shooting-stars-runners-container';
        container.setAttribute('aria-hidden', 'true');

        const horizontalLines = [2, 4, 7, 10, 14, 18, 22, 27, 32];
        const verticalLines = [2, 5, 9, 13, 17, 21, 26, 31, 36];
        const count = Math.min(this.options.shootingStarCount, 12);
        const speedScale = this.speedScales[this.options.speed] || 1.0;

        for (let i = 0; i < count; i++) {
            const runner = document.createElement('span');
            const isHorizontal = i % 3 !== 1; // 2/3 horizontal, 1/3 vertical
            const direction = i % 2 === 0 ? 1 : -1;
            const lanes = isHorizontal ? horizontalLines : verticalLines;
            const line = lanes[i % lanes.length];
            const length = 110 + this.seededRandom(i, 15) * 160;
            const delay = (this.seededRandom(i, 16) * 7 + i * 0.6).toFixed(2);
            const duration = ((1.8 + this.seededRandom(i, 17) * 1.6) * speedScale).toFixed(2);

            const gradientDir = isHorizontal
                ? (direction === 1 ? '90deg' : '270deg')
                : (direction === 1 ? '180deg' : '0deg');

            runner.className = `shooting-star-runner ${isHorizontal ? 'shooting-star-horizontal' : 'shooting-star-vertical'}`;
            runner.style.background = `linear-gradient(${gradientDir}, transparent 0%, rgba(8,145,178,0.18) 20%, rgba(14,165,233,0.95) 55%, rgba(255,255,255,0.98) 60%, transparent 100%)`;

            const linePos = `calc(var(--shooting-stars-grid-size) * ${line})`;
            if (isHorizontal) {
                runner.style.top = linePos;
                runner.style.left = '0';
                runner.style.width = `${length}px`;
                runner.style.animation = `shoot-horizontal-${direction === 1 ? 'right' : 'left'} ${duration}s infinite ease-out`;
            } else {
                runner.style.left = linePos;
                runner.style.top = '0';
                runner.style.height = `${length}px`;
                runner.style.animation = `shoot-vertical-${direction === 1 ? 'down' : 'up'} ${duration}s infinite ease-out`;
            }

            runner.style.animationDelay = `${delay}s`;
            container.appendChild(runner);
        }

        this.container.appendChild(container);
    }
}

// Automatically initialize full page background when DOM loads
document.addEventListener('DOMContentLoaded', () => {
    let bgContainer = document.getElementById('shooting-stars-page-bg');
    if (!bgContainer) {
        // Create full page background layer inside .infranexia-main-wrapper if not present
        const mainWrapper = document.getElementById('infranexia-main-wrapper') || document.body;
        bgContainer = document.createElement('div');
        bgContainer.id = 'shooting-stars-page-bg';
        bgContainer.className = 'shooting-stars-page-bg';
        bgContainer.setAttribute('aria-hidden', 'true');
        mainWrapper.insertBefore(bgContainer, mainWrapper.firstChild);
    }

    new VanillaShootingStarsGrid(bgContainer, {
        starCount: 65,
        shootingStarCount: 10,
        gridSize: 44,
        speed: 'normal',
        glow: true,
        interactive: true
    });
});

// Export globally for manual initialization if needed
window.VanillaShootingStarsGrid = VanillaShootingStarsGrid;
