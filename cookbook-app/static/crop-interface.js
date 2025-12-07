class CropInterface {
    constructor() {
        this.cropper = null;
        this.currentFile = null;
        this.cropModal = null;
    }

    showCropModal(file, options = {}) {
        this.currentFile = file;
        
        if (!this.cropModal) {
            this.createModal();
        }

        const reader = new FileReader();
        reader.onload = (e) => {
            const previewImg = document.getElementById('crop-preview-img');
            previewImg.src = e.target.result;
            
            this.cropper = window.initImageCropper('crop-container', previewImg, options);
        };
        reader.readAsDataURL(file);

        this.cropModal.style.display = 'flex';
    }

    createModal() {
        this.cropModal = document.createElement('div');
        this.cropModal.id = 'crop-modal';
        this.cropModal.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.8);
            display: none;
            justify-content: center;
            align-items: center;
            z-index: 1000;
        `;

        this.cropModal.innerHTML = `
            <div style="background: white; border-radius: 10px; padding: 20px; max-width: 90%; max-height: 90%;">
                <h3 style="margin: 0 0 10px 0; text-align: center;">Crop Your Image</h3>
                <p style="margin: 0 0 20px 0; text-align: center; color: #666; font-size: 14px;">
                    Drag to move • Click and drag corners to resize
                </p>
                <div id="crop-container" style="width: 500px; height: 400px; border: 2px solid #ddd; position: relative; margin: 0 auto; background: #f0f0f0; overflow: hidden;">
                    <img id="crop-preview-img" style="display: none;">
                </div>
                <div style="margin-top: 20px; text-align: center;">
                    <button id="crop-cancel" style="margin-right: 10px; padding: 10px 20px; background: #dc3545; color: white; border: none; border-radius: 5px; cursor: pointer;">Cancel</button>
                    <button id="crop-confirm" style="padding: 10px 20px; background: #28a745; color: white; border: none; border-radius: 5px; cursor: pointer;">Crop & Upload</button>
                </div>
            </div>
        `;

        document.body.appendChild(this.cropModal);

        document.getElementById('crop-cancel').addEventListener('click', () => this.hideModal());
        document.getElementById('crop-confirm').addEventListener('click', () => this.confirmCrop());
    }

    hideModal() {
        if (this.cropper) {
            this.cropper.destroy();
            this.cropper = null;
        }
        this.cropModal.style.display = 'none';
    }

    confirmCrop() {
        if (!this.cropper) return;

        this.cropper.getCroppedImageData().then(blob => {
            const croppedFile = new File([blob], this.currentFile.name, {
                type: 'image/jpeg',
                lastModified: Date.now()
            });

            this.uploadCroppedFile(croppedFile);
            this.hideModal();
        });
    }

    uploadCroppedFile(file) {
        console.log('Cropped file ready for upload:', file);
    }

    setUploadHandler(handler) {
        this.uploadCroppedFile = handler;
    }
}

window.cropInterface = new CropInterface();

function setupCroppingFileInput(inputId, uploadHandler, cropOptions = {}) {
    const fileInput = document.getElementById(inputId);
    if (!fileInput) return;

    fileInput.addEventListener('change', function(e) {
        const file = e.target.files[0];
        if (!file || !file.type.startsWith('image/')) return;

        window.cropInterface.setUploadHandler(uploadHandler);

        window.cropInterface.showCropModal(file, cropOptions);
    });
}
