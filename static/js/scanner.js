
let cameraStream = null;

const imageInput = document.getElementById("imageInput");
const previewArea = document.getElementById("previewArea");
const imagePreview = document.getElementById("imagePreview");
const selectedName = document.getElementById("selectedName");
const scanButton = document.getElementById("scanButton");
/* CAMERA START */

async function startCamera() {

    try {

        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: "environment"
            },
            audio: false
        });

        const video = document.getElementById("cameraVideo");

        video.srcObject = cameraStream;

        document.getElementById("cameraArea").hidden = false;

    } catch (error) {

        alert("Camera access unavailable. Please allow camera permission.");

        console.error(error);

    }

}
/* STOP CAMERA */

function stopCamera() {

    if (cameraStream) {

        cameraStream.getTracks().forEach(track => track.stop());

        cameraStream = null;

    }

    document.getElementById("cameraVideo").srcObject = null;

    document.getElementById("cameraArea").hidden = true;

}
/* CAMERA CAPTURE */

async function capturePhoto() {

    const video = document.getElementById("cameraVideo");

    if (!video.videoWidth) {
        alert("Camera is not ready.");
        return;
    }

    const canvas = document.createElement("canvas");

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const context = canvas.getContext("2d");

    context.drawImage(video, 0, 0);

    canvas.toBlob(function(blob) {

        if (!blob) {
            alert("Could not capture image.");
            return;
        }

        const file = new File(
            [blob],
            "devil_camera_capture.jpg",
            { type: "image/jpeg" }
        );

        const transfer = new DataTransfer();

        transfer.items.add(file);

        imageInput.files = transfer.files;

        showPreview(file);

        stopCamera();

    }, "image/jpeg", 0.92);

}
/* GALLERY IMAGE SELECTION */

if (imageInput) {
    imageInput.addEventListener("change", function() {

        if (this.files.length > 0) {

            const file = this.files[0];

            if (!file.type.startsWith("image/")) {
                alert("Please select an image.");
                this.value = "";
                return;
            }

            showPreview(file);

        }

    });
}


/* IMAGE PREVIEW */

function showPreview(file) {

    const reader = new FileReader();

    reader.onload = function(event) {

        imagePreview.src = event.target.result;

        selectedName.textContent = file.name;

        previewArea.hidden = false;

        scanButton.disabled = false;

    };

    reader.readAsDataURL(file);

}

/* SCAN LOADING EFFECT */

const scanForm = document.getElementById("scanForm");
const scanLoader = document.getElementById("scanLoader");

if (scanForm) {
    scanForm.addEventListener(
        "submit",
        function(event) {

            if (!imageInput || !imageInput.files.length) {

                event.preventDefault();

                alert("Please capture or select an image.");

                return;

            }

            if (scanButton) {
                scanButton.disabled = true;
            }

            if (scanLoader) {
                scanLoader.hidden = false;
            }

        }
    );
}

window.addEventListener("pageshow", function() {
    if (scanLoader) {
        scanLoader.hidden = true;
    }
    if (scanButton && imageInput) {
        scanButton.disabled = !imageInput.files.length;
    }
});
