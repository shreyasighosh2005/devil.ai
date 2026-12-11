
/* =================================
   EVIL.AI DASHBOARD JAVASCRIPT
================================= */


/* DARK / LIGHT MODE */

function toggleTheme() {

    document.body.classList.toggle("light-mode");

    const mode = document.body.classList.contains("light-mode")
        ? "light"
        : "dark";

    localStorage.setItem("devilTheme", mode);
}


/* LOAD SAVED THEME */

document.addEventListener("DOMContentLoaded", function() {

    if (localStorage.getItem("devilTheme") === "light") {
        document.body.classList.add("light-mode");
    }

});


/* PROFILE DROPDOWN */

function toggleProfileMenu() {

    const menu = document.getElementById("profileDropdown");

    if (menu) {
        menu.classList.toggle("show");
    }

}


/* SIDEBAR FOR MOBILE */

function toggleSidebar() {

    const sidebar = document.querySelector(".sidebar");

    if (sidebar) {
        sidebar.classList.toggle("open");
    }

}


/* PASSWORD SHOW / HIDE */

function togglePassword(id, button) {

    const input = document.getElementById(id);

    if (input.type === "password") {

        input.type = "text";
        button.innerText = "🙈";

    } else {

        input.type = "password";
        button.innerText = "👁";

    }

}


/* IMAGE FILE NAME */

document.addEventListener("DOMContentLoaded", function() {

    const imageInput = document.getElementById("imageFile");

    if (imageInput) {

        imageInput.addEventListener("change", function() {

            const fileName = this.files.length
                ? this.files[0].name
                : "No file selected";

            document.getElementById("imageFileName").innerText =
                fileName;

        });

    }

    const encryptedInput = document.getElementById("encryptedFile");

    if (encryptedInput) {

        encryptedInput.addEventListener("change", function() {

            const fileName = this.files.length
                ? this.files[0].name
                : "No file selected";

            document.getElementById("encryptedFileName").innerText =
                fileName;

        });

    }

});


/* PROFILE PHOTO PREVIEW */

function previewProfilePhoto(input) {

    if (input.files && input.files[0]) {

        const reader = new FileReader();

        reader.onload = function(event) {

            let preview = document.getElementById("profilePreview");

            if (!preview) {

                const placeholder = document.getElementById(
                    "profilePlaceholder"
                );

                if (placeholder) {

                    preview = document.createElement("img");
                    preview.id = "profilePreview";

                    placeholder.replaceWith(preview);

                }

            }

            if (preview) {
                preview.src = event.target.result;
            }

        };

        reader.readAsDataURL(input.files[0]);

    }

}
