class ImageCropper {
    constructor(container, options = {}) {
        this.container = container;
        this.image = null;
        this.canvas = null;
        this.ctx = null;
        this.cropBox = {
            x: 0,
            y: 0,
            width: 0,
            height: 0
        };
        this.isDragging = false;
        this.isResizing = false;
        this.dragStart = { x: 0, y: 0 };
        this.options = {
            aspectRatio: options.aspectRatio || null,
            minWidth: 50,
            minHeight: 50,
            ...options
        };
    }

    init(imageElement) {
        this.image = imageElement;
        this.container.innerHTML = '';
        
        this.canvas = document.createElement('canvas');
        this.ctx = this.canvas.getContext('2d');
        this.container.appendChild(this.canvas);
        
        const initializeCropper = () => {
            setTimeout(() => {
                this.setupCanvas();
                this.setupCropBox();
                this.setupEventListeners();
            }, 10);
        };
        
        if (this.image.complete && this.image.naturalWidth > 0) {
            initializeCropper();
        } else {
            this.image.onload = initializeCropper;
            this.image.onerror = () => {
                console.error('Failed to load image');
            };
        }
    }

    setupCanvas() {
        if (!this.image || !this.image.naturalWidth || !this.image.naturalHeight) {
            console.error('Image not loaded properly');
            return;
        }
        
        const containerRect = this.container.getBoundingClientRect();
        const imgAspect = this.image.naturalWidth / this.image.naturalHeight;
        const containerAspect = containerRect.width / containerRect.height;
        
        let displayWidth, displayHeight;
        
        if (imgAspect > containerAspect) {
            displayWidth = containerRect.width;
            displayHeight = containerRect.width / imgAspect;
        } else {
            displayHeight = containerRect.height;
            displayWidth = containerRect.height * imgAspect;
        }
        
        this.canvas.width = displayWidth;
        this.canvas.height = displayHeight;
        this.canvas.style.width = displayWidth + 'px';
        this.canvas.style.height = displayHeight + 'px';
        this.canvas.style.display = 'block';
        
        this.ctx.drawImage(this.image, 0, 0, displayWidth, displayHeight);
        
        this.scaleX = this.image.naturalWidth / displayWidth;
        this.scaleY = this.image.naturalHeight / displayHeight;
    }

    setupCropBox() {
        const canvasWidth = this.canvas.width;
        const canvasHeight = this.canvas.height;
        
        let cropWidth, cropHeight;
        
        if (this.options.aspectRatio) {
            if (this.options.aspectRatio > 1) {
                cropWidth = Math.min(canvasWidth, canvasHeight * this.options.aspectRatio);
                cropHeight = cropWidth / this.options.aspectRatio;
            } else {
                cropHeight = Math.min(canvasHeight, canvasWidth / this.options.aspectRatio);
                cropWidth = cropHeight * this.options.aspectRatio;
            }
        } else {
            cropWidth = canvasWidth * 0.8;
            cropHeight = canvasHeight * 0.8;
        }
        
        this.cropBox = {
            x: (canvasWidth - cropWidth) / 2,
            y: (canvasHeight - cropHeight) / 2,
            width: cropWidth,
            height: cropHeight
        };
        
        this.draw();
    }

    draw() {
        if (!this.image || !this.image.naturalWidth) return;
        
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        this.ctx.drawImage(this.image, 0, 0, this.canvas.width, this.canvas.height);
        
        const { x, y, width, height } = this.cropBox;
        
        this.ctx.fillStyle = 'rgba(0, 0, 0, 0.5)';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
        
        this.ctx.clearRect(x, y, width, height);
        
        this.ctx.drawImage(
            this.image,
            x * this.scaleX, y * this.scaleY, width * this.scaleX, height * this.scaleY,
            x, y, width, height
        );
        
        this.ctx.strokeStyle = '#fff';
        this.ctx.lineWidth = 2;
        this.ctx.strokeRect(x, y, width, height);
        
        const handleSize = 8;
        const handleX = x + width - handleSize/2;
        const handleY = y + height - handleSize/2;
        
        this.ctx.fillStyle = '#333';
        this.ctx.fillRect(handleX - handleSize/2, handleY - handleSize/2, handleSize, handleSize);
        this.ctx.strokeStyle = '#fff';
        this.ctx.strokeRect(handleX - handleSize/2, handleY - handleSize/2, handleSize, handleSize);
    }

    setupEventListeners() {
        this.canvas.addEventListener('mousedown', (e) => this.handleMouseDown(e));
        document.addEventListener('mousemove', (e) => this.handleMouseMove(e));
        document.addEventListener('mouseup', () => this.handleMouseUp());
    }

    getMousePos(e) {
        const rect = this.canvas.getBoundingClientRect();
        return {
            x: e.clientX - rect.left,
            y: e.clientY - rect.top
        };
    }

    isInCropBox(x, y) {
        const { x: bx, y: by, width, height } = this.cropBox;
        return x >= bx && x <= bx + width && y >= by && y <= by + height;
    }

    isInResizeHandle(x, y) {
        const handleSize = 8;
        const handleX = this.cropBox.x + this.cropBox.width - handleSize/2;
        const handleY = this.cropBox.y + this.cropBox.height - handleSize/2;
        return Math.abs(x - handleX) < handleSize && Math.abs(y - handleY) < handleSize;
    }

    handleMouseDown(e) {
        const pos = this.getMousePos(e);
        
        if (this.isInResizeHandle(pos.x, pos.y)) {
            this.isResizing = true;
        } else if (this.isInCropBox(pos.x, pos.y)) {
            this.isDragging = true;
        }
        
        this.dragStart = { ...pos };
        this.cropBoxStart = { ...this.cropBox };
    }

    handleMouseMove(e) {
        const pos = this.getMousePos(e);
        
        if (this.isResizing) {
            const deltaX = pos.x - this.dragStart.x;
            const deltaY = pos.y - this.dragStart.y;
            const delta = Math.max(Math.abs(deltaX), Math.abs(deltaY));
            const direction = deltaX > 0 || deltaY > 0 ? 1 : -1;
            
            let newWidth = Math.max(
                this.options.minWidth,
                Math.min(this.canvas.width - this.cropBoxStart.x, this.cropBoxStart.width + (delta * direction))
            );
            
            let newHeight = newWidth;
            if (this.options.aspectRatio) {
                newHeight = newWidth / this.options.aspectRatio;
                if (newHeight < this.options.minHeight || this.cropBoxStart.y + newHeight > this.canvas.height) {
                    newHeight = Math.min(
                        this.canvas.height - this.cropBoxStart.y,
                        Math.max(this.options.minHeight, this.cropBoxStart.height - (delta * direction))
                    );
                    newWidth = newHeight * this.options.aspectRatio;
                }
            } else {
                newHeight = Math.max(
                    this.options.minHeight,
                    Math.min(this.canvas.height - this.cropBoxStart.y, this.cropBoxStart.height + (delta * direction))
                );
            }
            
            this.cropBox = {
                x: this.cropBoxStart.x,
                y: this.cropBoxStart.y,
                width: newWidth,
                height: newHeight
            };
        } else if (this.isDragging) {
            const deltaX = pos.x - this.dragStart.x;
            const deltaY = pos.y - this.dragStart.y;
            
            let newX = this.cropBoxStart.x + deltaX;
            let newY = this.cropBoxStart.y + deltaY;
            
            newX = Math.max(0, Math.min(this.canvas.width - this.cropBox.width, newX));
            newY = Math.max(0, Math.min(this.canvas.height - this.cropBox.height, newY));
            
            this.cropBox = {
                ...this.cropBoxStart,
                x: newX,
                y: newY
            };
        }
        
        if (this.isDragging || this.isResizing) {
            this.draw();
        }
    }

    handleMouseUp() {
        this.isDragging = false;
        this.isResizing = false;
    }

    getCroppedCanvas() {
        if (!this.image || !this.cropBox) return null;
        
        const { x, y, width, height } = this.cropBox;
        
        const sourceX = x * this.scaleX;
        const sourceY = y * this.scaleY;
        const sourceWidth = width * this.scaleX;
        const sourceHeight = height * this.scaleY;
        
        const croppedCanvas = document.createElement('canvas');
        croppedCanvas.width = sourceWidth;
        croppedCanvas.height = sourceHeight;
        
        const croppedCtx = croppedCanvas.getContext('2d');
        
        croppedCtx.drawImage(
            this.image,
            sourceX, sourceY, sourceWidth, sourceHeight,
            0, 0, sourceWidth, sourceHeight
        );
        
        return croppedCanvas;
    }

    getCroppedImageData() {
        const canvas = this.getCroppedCanvas();
        if (!canvas) return Promise.resolve(null);
        
        return new Promise(resolve => {
            canvas.toBlob(resolve, 'image/jpeg', 0.9);
        });
    }

    destroy() {
        if (this.canvas) {
            this.canvas.removeEventListener('mousedown', this.handleMouseDown);
        }
        document.removeEventListener('mousemove', this.handleMouseMove);
        document.removeEventListener('mouseup', this.handleMouseUp);
    }
}

window.initImageCropper = function(containerId, imageElement, options = {}) {
    const container = document.getElementById(containerId);
    if (!container) return null;
    
    const cropper = new ImageCropper(container, options);
    cropper.init(imageElement);
    return cropper;
};
