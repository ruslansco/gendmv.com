(function () {
    const $themeConfig = {
        locale: "en", // en, da, de, el, es, fr, hu, it, ja, pl, pt, ru, sv, tr, zh
        theme: "dark", // light, dark, system
        menu: "collapsible-vertical", // vertical, collapsible-vertical, horizontal
        layout: "full", // full, boxed-layout
        rtlClass: "ltr", // rtl, ltr
        animation: "animate__fadeIn", // animate__fadeIn, animate__fadeInDown, animate__fadeInUp, animate__fadeInLeft, animate__fadeInRight, animate__slideInDown, animate__slideInLeft, animate__slideInRight, animate__zoomIn
        navbar: "navbar-sticky", // navbar-sticky, navbar-floating, navbar-static
        semidark: true,
    };
    window.addEventListener("load", function () {
        // screen loader
        const screen_loader = document.getElementsByClassName("screen_loader");
        if (screen_loader?.length) {
            screen_loader[0].classList.add("animate__fadeOut");
            setTimeout(() => {
                document.body.removeChild(screen_loader[0]);
            }, 200);
        }

        // set rtl layout
        Alpine.store("app").setRTLLayout();
        
        // set menu layout based on user authentication status
        Alpine.store("app").setMenuByUserAuth();
    });

    // set current year in footer
    const yearEle = document.querySelector("#footer-year");
    if (yearEle) {
        yearEle.innerHTML = new Date().getFullYear();
    }

    // perfect scrollbar
    const initPerfectScrollbar = () => {
        const container = document.querySelectorAll(".perfect-scrollbar");
        for (let i = 0; i < container.length; i++) {
            new PerfectScrollbar(container[i], {
                wheelPropagation: true,
                // suppressScrollX: true,
            });
        }
    };
    initPerfectScrollbar();

    document.addEventListener("alpine:init", () => {
        Alpine.data("collapse", () => ({
            collapse: false,

            collapseSidebar() {
                this.collapse = !this.collapse;
            },
        }));

        Alpine.data("dropdown", (initialOpenState = false) => ({
            open: initialOpenState,

            toggle() {
                this.open = !this.open;
            },
        }));
        Alpine.data("modal", (initialOpenState = false) => ({
            open: initialOpenState,

            toggle() {
                this.open = !this.open;
            },
        }));

        // Magic: $tooltip
        Alpine.magic("tooltip", (el) => (message, placement) => {
            let instance = tippy(el, {
                content: message,
                trigger: "manual",
                placement: placement || undefined,
                allowHTML: true,
            });

            instance.show();
        });

        Alpine.directive("dynamictooltip", (el, { expression }, { evaluate }) => {
            let string = evaluate(expression);
            tippy(el, {
                content: string.charAt(0).toUpperCase() + string.slice(1),
            });
        });

        // Directive: x-tooltip
        Alpine.directive("tooltip", (el, { expression }) => {
            tippy(el, {
                content: expression,
                placement: el.getAttribute("data-placement") || undefined,
                allowHTML: true,
                delay: el.getAttribute("data-delay") || 0,
                animation: el.getAttribute("data-animation") || "fade",
                theme: el.getAttribute("data-theme") || "",
            });
        });

        // Magic: $popovers
        Alpine.magic("popovers", (el) => (message, placement) => {
            let instance = tippy(el, {
                content: message,
                placement: placement || undefined,
                interactive: true,
                allowHTML: true,
                // hideOnClick: el.getAttribute("data-dismissable") ? true : "toggle",
                delay: el.getAttribute("data-delay") || 0,
                animation: el.getAttribute("data-animation") || "fade",
                theme: el.getAttribute("data-theme") || "",
                trigger: el.getAttribute("data-trigger") || "click",
            });

            instance.show();
        });

        // main - custom functions
        Alpine.data("main", (value) => ({}));

        Alpine.store("app", {
            // theme
            theme: Alpine.$persist($themeConfig.theme),
            isDarkMode: Alpine.$persist(false),
            toggleTheme(val) {
                if (!val) {
                    val = this.theme || $themeConfig.theme; // light|dark|system
                }

                this.theme = val;

                if (this.theme == "light") {
                    this.isDarkMode = false;
                } else if (this.theme == "dark") {
                    this.isDarkMode = true;
                } else if (this.theme == "system") {
                    if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
                        this.isDarkMode = true;
                    } else {
                        this.isDarkMode = false;
                    }
                }
            },

            // navigation menu
            menu: Alpine.$persist($themeConfig.menu),
            toggleMenu(val) {
                if (!val) {
                    val = this.menu || $themeConfig.menu; // vertical, collapsible-vertical, horizontal
                }
                this.sidebar = false; // reset sidebar state
                this.menu = val;
            },

            // layout
            layout: Alpine.$persist($themeConfig.layout),
            toggleLayout(val) {
                if (!val) {
                    val = this.layout || $themeConfig.layout; // full, boxed-layout
                }

                this.layout = val;
            },

            // rtl support
            rtlClass: Alpine.$persist($themeConfig.rtlClass),
            toggleRTL(val) {
                if (!val) {
                    val = this.rtlClass || $themeConfig.rtlClass; // rtl, ltr
                }

                this.rtlClass = val;
                this.setRTLLayout();
            },

            setRTLLayout() {
                document.querySelector("html").setAttribute("dir", this.rtlClass || $themeConfig.rtlClass);
            },

            // set menu layout based on user authentication status
            setMenuByUserAuth() {
                // Check if user is authenticated from backend
                const isUserAuthenticated = this.checkUserAuthentication();
                
                // Check if device is mobile (screen width < 1024px)
                const isMobile = window.innerWidth < 1024;
                
                if (isUserAuthenticated) {
                    this.toggleMenu('collapsible-vertical');
                } else {
                    this.toggleMenu('vertical');
                    // Only open sidebar for non-authenticated users on desktop
                    if (!isMobile) {
                        this.toggleSidebar(); // open sidebar for unauthenticated users on desktop only
                    }
                }
            },

            // check user authentication status from backend
            checkUserAuthentication() {
                // Method 1: Check for meta tag set by Django template (most reliable)
                const userAuthMeta = document.querySelector('meta[name="user-authenticated"]');
                if (userAuthMeta) {
                    return userAuthMeta.getAttribute('content') === 'true';
                }
                
                // Method 2: Check Alpine.js store data (if available)
                try {
                    const captchaElement = document.querySelector('[x-data*="captcha"]');
                    if (captchaElement && typeof Alpine !== 'undefined') {
                        const captchaData = Alpine.$data(captchaElement);
                        if (captchaData && captchaData.isSignedIn) {
                            return captchaData.isSignedIn === 'True' || captchaData.isSignedIn === true;
                        }
                    }
                } catch (e) {
                    console.log('Alpine data not available yet:', e);
                }
                
                // Method 3: Check for data attribute on body element  
                const bodyUserAuth = document.body.getAttribute('data-user-authenticated');
                if (bodyUserAuth) {
                    return bodyUserAuth === 'true';
                }
                
                // Default to false if no authentication indicators found
                return false;
            },

            // animation
            animation: Alpine.$persist($themeConfig.animation),
            toggleAnimation(val) {
                if (!val) {
                    val = this.animation || $themeConfig.animation; // animate__fadeIn, animate__fadeInDown, animate__fadeInLeft, animate__fadeInRight
                }

                val = val?.trim();

                this.animation = val;
            },

            // navbar type
            navbar: Alpine.$persist($themeConfig.navbar),
            toggleNavbar(val) {
                if (!val) {
                    val = this.navbar || $themeConfig.navbar; // navbar-sticky, navbar-floating, navbar-static
                }

                this.navbar = val;
            },

            // semidark
            semidark: Alpine.$persist($themeConfig.semidark),
            toggleSemidark(val) {
                if (!val) {
                    val = this.semidark || $themeConfig.semidark;
                }

                this.semidark = val;
            },

            // multi language
            locale: Alpine.$persist($themeConfig.locale),
            toggleLocale(val) {
                if (!val) {
                    val = this.locale || $themeConfig.locale;
                }

                this.locale = val;
                if (this.locale?.toLowerCase() === 'ae') {
                    this.toggleRTL('rtl');
                } else {
                    this.toggleRTL('ltr');
                }
            },

            // sidebar
            sidebar: false,
            toggleSidebar() {
                this.sidebar = !this.sidebar;
            },
        });
    });
})();
