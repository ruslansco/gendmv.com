document.addEventListener("alpine:init", () => {
    const djangoMessage = document.getElementById('message_container');
    if (djangoMessage) {
        let classValue = djangoMessage.classList.item(0);
        let innerHTMLValue = djangoMessage.innerHTML;
        if (classValue === 'success') {
            showDjangoToast("success", innerHTMLValue);
        } else if (classValue === 'error') {
            showDjangoToast("danger", innerHTMLValue);
        } else if (classValue === 'warning') {
            showDjangoToast('warning', innerHTMLValue);
        }
    }

    async function showDjangoToast(type, message) {
        const toast = window.Swal.mixin({
            toast: true,
            position: 'bottom-start',
            showConfirmButton: false,
            timer: 4000,
            showCloseButton: true,
            animation: false,
            customClass: {
                popup: `color-${type}`
            },
            target: document.getElementById(type + '-toast')
        });
        toast.fire({
            title: message,
        });
    }
});

async function showNotificationlert(icon, title, position = 'top-end', showConfirmButton = false, timer = 3000) {
    const toast = window.Swal.mixin({
        toast: true,
        position: position,
        showConfirmButton: showConfirmButton,
        timer: timer,
    });
    toast.fire({
        icon: icon,
        title: title,
        padding: '2em',
    });
}

async function showAutoCloseAlert(title) {
    let timerInterval;
    new window.Swal({
        title: title,
        html: '<br>Closing in <b></b> seconds.',
        timer: 3000,
        timerProgressBar: true,
        didOpen: () => {
            window.Swal.showLoading();
            const b = window.Swal.getHtmlContainer().querySelector('b');
            timerInterval = setInterval(() => {
                b.textContent = (window.Swal.getTimerLeft() / 1000).toFixed(1);
            }, 100);
        },
        willClose: () => {
            clearInterval(timerInterval);
        },
    }).then((result) => {
        if (result.dismiss === window.Swal.DismissReason.timer) {
            console.log('I was closed by the timer');
        }
    });
}

async function showCofirmationAlert(title, text, icon = 'success') {
    new window.Swal({
        icon: icon,
        title: title,
        text: text,
        padding: '2em',
        margin: '2em',
    });
}

async function showAnimatedAlert(title, animation = false, animateShowClass = 'animate__animated animate__flip', animateHideClass = 'animate__animated animate__fadeOutUp') {
    new window.Swal({
        title: title,
        animation: animation,
        showClass: {
            popup: animateShowClass
        },
        hideClass: {
            popup: animateHideClass
        },
        padding: '2em',
    });
    /* 
        // Other possible options for the 'animateShowClass' variable:
        // animateShowClass: 'animate__animated animate__flip', // Default animation
        // animateShowClass: 'animate__animated animate__bounce', // Bounce animation
        // animateShowClass: 'animate__animated animate__shakeX', // Shake X animation
        // animateShowClass: 'animate__animated animate__shakeY', // Shake Y animation
        // animateShowClass: 'animate__animated animate__headShake', // Head shake animation
        // animateShowClass: 'animate__animated animate__swing', // Swing animation
        // animateShowClass: 'animate__animated animate__tada', // Tada animation
        // animateShowClass: 'animate__animated animate__wobble', // Wobble animation
        // animateShowClass: 'animate__animated animate__jello', // Jello animation
        // animateShowClass: 'animate__animated animate__heartBeat', // Heart beat animation
        // animateShowClass: 'animate__animated animate__backInDown', // Back in down animation
        // animateShowClass: 'animate__animated animate__backInLeft', // Back in left animation
        // animateShowClass: 'animate__animated animate__backInRight', // Back in right animation
        // animateShowClass: 'animate__animated animate__backInUp', // Back in up animation
        // animateShowClass: 'animate__animated animate__bounceIn', // Bounce in animation
        // animateShowClass: 'animate__animated animate__bounceInDown', // Bounce in down animation
        // animateShowClass: 'animate__animated animate__bounceInLeft', // Bounce in left animation
        // animateShowClass: 'animate__animated animate__bounceInRight', // Bounce in right animation
        // animateShowClass: 'animate__animated animate__bounceInUp', // Bounce in up animation
        // animateShowClass: 'animate__animated animate__fadeIn', // Fade in animation
    */
}