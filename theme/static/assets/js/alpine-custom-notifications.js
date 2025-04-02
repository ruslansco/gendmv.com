// static/assets/js/alpine-custom-notifications.js
document.addEventListener('alpine:init', () => {
    Alpine.data('notificationManager', () => ({
        notifications: [],
        displayDuration: 8000,
        soundEffect: false,

        init() {
            window.addEventListener('notify', (event) => {
                this.addNotification(event.detail);
            });
        },

        addNotification({ variant = 'info', sender = null, title = null, message = null }) {
            const id = Date.now();
            const notification = { id, variant, sender, title, message };
            if (this.notifications.length >= 20) {
                this.notifications.shift();
            }
            this.notifications.push(notification);

            if (this.soundEffect) {
                const sound = new Audio('https://res.cloudinary.com/ds8pgw1pf/video/upload/v1728571480/penguinui/component-assets/sounds/ding.mp3');
                sound.play().catch((error) => {
                    console.error('Error playing sound:', error);
                    this.soundEffect = false;
                });
            }
        },

        removeNotification(id) {
            const index = this.notifications.findIndex(n => n.id === id);
            if (index !== -1) {
                this.notifications.splice(index, 1);
            }
        }
    }));
});