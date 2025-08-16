// Project Cart Alpine.js Component
// Handles cart functionality including item display, calculations, and checkout

Alpine.data('cartSummary', () => ({
    isOpen: false,
    cartItems: [],
    
    init() {
        console.log('Cart Summary initialized');
        this.updateCartItems();
        
        // Watch for changes in the store and update cart
        this.$watch('$store.projectFormStore.projectFormData', () => {
            this.updateCartItems();
        });
    },

    toggleCart() {
        this.isOpen = !this.isOpen;
        if (this.isOpen) {
            this.updateCartItems();
        }
    },

    proceedToCheckout() {
        // Navigate to payment step if not already there
        if (this.$store.projectFormStore.projectFormData.project_form.current_step < 5) {
            // Validate and proceed to payment step
            this.$store.projectFormStore.switchStep(5);
        }
        this.isOpen = false;
        
        // Scroll to payment section
        setTimeout(() => {
            const paymentSection = document.querySelector('[x-show="$store.projectFormStore.projectFormData.project_form.current_step === 5"]');
            if (paymentSection) {
                paymentSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        }, 300);
    },

    updateCartItems() {
        const data = this.$store.projectFormStore.projectFormData;
        this.cartItems = [];

        // Project Information - Include all organization and project details
        const projectItems = [];
        if (data.organization.type) projectItems.push({ label: 'Organization Type', value: data.organization.type });
        if (data.organization.name) projectItems.push({ label: 'Organization Name', value: data.organization.name });
        if (data.organization.industry) projectItems.push({ label: 'Organization Industry', value: this.getIndustryLabel(data.organization.industry) });
        if (data.organization.existing_website_url) projectItems.push({ label: 'Organization URL', value: data.organization.existing_website_url });
        if (data.project.project_name) projectItems.push({ label: 'Project Name', value: data.project.project_name });
        if (data.project.estimated_budget) projectItems.push({ label: 'Project Budget', value: this.getBudgetLabel(data.project.estimated_budget) });
        if (data.project.domain) projectItems.push({ label: 'Project Domain', value: data.project.domain });
        if (data.project.goal) projectItems.push({ label: 'Project Goal', value: data.project.goal });

        if (projectItems.length > 0) {
            this.cartItems.push({
                type: 'project',
                title: 'Project Information',
                items: projectItems
            });
        }

        // Selected Template
        if (data.template.name) {
            this.cartItems.push({
                type: 'template',
                title: 'Selected Template',
                items: [
                    { label: 'Template', value: data.template.name }
                ]
            });
        }

        // Selected Features (Both Free and Paid)
        if (data.features.selected_features && data.features.selected_features.length > 0) {
            const allFeatures = data.features.selected_features;
            if (allFeatures.length > 0) {
                this.cartItems.push({
                    type: 'features',
                    title: 'Selected Features',
                    items: allFeatures.map(feature => ({
                        label: feature.name,
                        value: feature.price > 0 ? 
                            (feature.pricing_type === 'recurring' ? 
                                `$${feature.price}/month` : 
                                `$${feature.price} one-time`) :
                            'Free',
                        price: feature.price,
                        pricing_type: feature.pricing_type,
                        is_free: feature.price === 0
                    }))
                });
            }
        }

        // Selected Pages
        if (data.pages && data.pages.selected_pages && data.pages.selected_pages.length > 0) {
            this.cartItems.push({
                type: 'pages',
                title: 'Website Pages',
                items: data.pages.selected_pages.map(page => ({
                    label: page.name,
                    value: page.category,
                    required: page.is_required
                }))
            });
        }

        // Payment Plan
        if (data.payment.plan) {
            const plan = data.payment.plan;
            const paymentType = data.payment.payment_type || 'recurring';
            const baseCosts = {
                'Starter': { oneTime: 99.00, recurring: 9.00 },
                'Pro': { oneTime: 249.00, recurring: 19.00 },
                'E-Commerce': { oneTime: 499.00, recurring: 49.00 }
            };
            
            const cost = baseCosts[plan];
            if (cost) {
                this.cartItems.push({
                    type: 'plan',
                    title: 'Selected Plan',
                    items: [
                        { 
                            label: `${plan} Plan`, 
                            value: paymentType === 'recurring' ? 
                                `$${cost.recurring}/month` : 
                                `$${cost.oneTime} one-time`,
                            price: paymentType === 'recurring' ? cost.recurring : cost.oneTime,
                            pricing_type: paymentType
                        }
                    ]
                });
            }
        }
    },

    getIndustryLabel(industrySlug) {
        const industries = this.$store.projectFormStore.projectFormData.project_form.organization_industries;
        const industry = industries.find(([slug]) => slug === industrySlug);
        return industry ? industry[1] : industrySlug;
    },

    getBudgetLabel(budgetValue) {
        const budgets = this.$store.projectFormStore.projectFormData.project_form.project_budgets;
        const budget = budgets.find(item => item.value === budgetValue);
        return budget ? budget.label : budgetValue;
    },

    get totalOneTime() {
        return this.$store.projectFormStore.projectFormData.payment.total_one_time_cost || 0;
    },

    get totalRecurring() {
        return this.$store.projectFormStore.projectFormData.payment.total_recurring_cost || 0;
    },

    get totalDueToday() {
        return this.$store.projectFormStore.projectFormData.payment.total_cost || 0;
    },

    get hasItems() {
        return this.cartItems.length > 0;
    },

    get itemCount() {
        return this.cartItems.reduce((count, section) => count + section.items.length, 0);
    }
}));
