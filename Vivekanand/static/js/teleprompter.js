/**
 * Mobile Teleprompter Mode Controller.
 * Allows creators to record high-impact reels on their front camera
 * with smooth variable-speed scrolling, mirror mode, and pacing guidance.
 */

class TeleprompterController {
  constructor() {
    this.modal = document.getElementById('teleprompterModal');
    this.viewport = document.getElementById('teleprompterViewport');
    this.content = document.getElementById('teleprompterContent');
    this.wpmDisplay = document.getElementById('prompterWpmDisplay');
    this.btnToggleScroll = document.getElementById('btnPrompterToggleScroll');
    
    this.isScrolling = false;
    this.scrollSpeed = 1.6; // pixels per frame
    this.animationFrameId = null;
    this.fontSizeIndex = 1;
    this.fontSizes = ['24px', '32px', '42px', '52px'];
    this.isMirrored = false;

    this.initEvents();
  }

  initEvents() {
    document.getElementById('btnOpenTeleprompter').addEventListener('click', () => this.open());
    document.getElementById('btnCloseTeleprompter').addEventListener('click', () => this.close());
    
    this.btnToggleScroll.addEventListener('click', () => this.toggleScroll());
    document.getElementById('btnPrompterSlower').addEventListener('click', () => this.adjustSpeed(-0.4));
    document.getElementById('btnPrompterFaster').addEventListener('click', () => this.adjustSpeed(0.4));
    document.getElementById('btnPrompterFontSize').addEventListener('click', () => this.cycleFontSize());
    document.getElementById('btnPrompterMirror').addEventListener('click', () => this.toggleMirror());

    // Keyboard shortcuts
    window.addEventListener('keydown', (e) => {
      if (this.modal.style.display !== 'none') {
        if (e.code === 'Space') {
          e.preventDefault();
          this.toggleScroll();
        } else if (e.code === 'Escape') {
          this.close();
        } else if (e.code === 'ArrowUp') {
          this.adjustSpeed(-0.4);
        } else if (e.code === 'ArrowDown') {
          this.adjustSpeed(0.4);
        }
      }
    });
  }

  open() {
    if (!window.currentReelData) return;
    this.renderText(window.currentReelData.teleprompter_text);
    this.modal.style.display = 'flex';
    this.viewport.scrollTop = 0;
    this.isScrolling = false;
    this.btnToggleScroll.textContent = '▶ Start Scroll';
  }

  close() {
    this.stopScroll();
    this.modal.style.display = 'none';
  }

  renderText(text) {
    this.content.textContent = text;
  }

  toggleScroll() {
    if (this.isScrolling) {
      this.stopScroll();
    } else {
      this.startScroll();
    }
  }

  startScroll() {
    this.isScrolling = true;
    this.btnToggleScroll.textContent = '⏸ Pause';
    const scrollStep = () => {
      if (!this.isScrolling) return;
      this.viewport.scrollTop += this.scrollSpeed;
      if (this.viewport.scrollTop + this.viewport.clientHeight >= this.viewport.scrollHeight - 20) {
        this.stopScroll();
        return;
      }
      this.animationFrameId = requestAnimationFrame(scrollStep);
    };
    this.animationFrameId = requestAnimationFrame(scrollStep);
  }

  stopScroll() {
    this.isScrolling = false;
    this.btnToggleScroll.textContent = '▶ Start Scroll';
    if (this.animationFrameId) {
      cancelAnimationFrame(this.animationFrameId);
      this.animationFrameId = null;
    }
  }

  adjustSpeed(delta) {
    this.scrollSpeed = Math.max(0.6, Math.min(4.5, this.scrollSpeed + delta));
    const approxWpm = Math.round(this.scrollSpeed * 75);
    this.wpmDisplay.textContent = `Speed: ~${approxWpm} WPM (${this.scrollSpeed.toFixed(1)}x)`;
  }

  cycleFontSize() {
    this.fontSizeIndex = (this.fontSizeIndex + 1) % this.fontSizes.length;
    this.content.style.fontSize = this.fontSizes[this.fontSizeIndex];
  }

  toggleMirror() {
    this.isMirrored = !this.isMirrored;
    if (this.isMirrored) {
      this.viewport.classList.add('mirrored');
    } else {
      this.viewport.classList.remove('mirrored');
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.teleprompter = new TeleprompterController();
});
