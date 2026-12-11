
/* DARK / LIGHT MODE */

function toggleTheme() {
    document.body.classList.toggle("light-mode");

    const mode = document.body.classList.contains("light-mode")
        ? "light"
        : "dark";

    localStorage.setItem("DevilTheme", mode);
}

/* LOAD SAVED THEME */

window.addEventListener("DOMContentLoaded", function () {
    if (localStorage.getItem("DevilTheme") === "light") {
        document.body.classList.add("light-mode");
    }
});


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


/* LOGIN / REGISTER SWITCH */

function showRegister() {
    document.getElementById("loginBox").style.display = "none";
    document.getElementById("registerBox").style.display = "block";
}

function showLogin() {
    document.getElementById("registerBox").style.display = "none";
    document.getElementById("loginBox").style.display = "block";
}


/* AUTOMATIC HERO SLIDER */

let currentSlide = 0;

function changeSlide() {
    const slides = document.querySelectorAll(".slide");

    slides.forEach(slide => {
        slide.classList.remove("active");
    });

    currentSlide = (currentSlide + 1) % slides.length;

    slides[currentSlide].classList.add("active");
}

setInterval(changeSlide, 4500);


/* COMING SOON */

function showComingSoon() {
    alert("Coming Soon! New features will be available soon.");
}


/* REGISTER PASSWORD MATCH */

document.addEventListener("DOMContentLoaded", function () {

    const registerForm = document.querySelector(
        "#registerBox form"
    );

    registerForm.addEventListener("submit", function(event) {

        const password =
            document.getElementById("regPassword").value;

        const confirmPassword =
            document.getElementById("confirmPassword").value;

        if (password.length < 6) {
            event.preventDefault();
            alert("Password must contain at least 6 characters.");
            return;
        }

        if (password !== confirmPassword) {
            event.preventDefault();
            alert("Passwords do not match!");
        }
    });

});
