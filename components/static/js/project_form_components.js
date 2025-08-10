document.addEventListener('alpine:init', () => {
    Alpine.data('generalInformationSection', () => ({
        sectionTitle: "⚡ Tell Us About Your Project",
        sectionSubTitle: "Help us understand the core challenge you're looking to solve",
        sectionHelperText1: "Unlock Your",
        sectionHelperText2: "Digital Potential",

        organizationTypeName: '',
        organizationType: Alpine.store('projectFormStore').projectFormData.organization.type || '',
        organizationTypeItems: Alpine.store('projectFormStore').projectFormData.project_form.organization_types,

        selectedOrganizationTypeDetails: {},

        projectGoal: Alpine.store('projectFormStore').projectFormData.project.goal || '',
        projectGoalSlug: Alpine.store('projectFormStore').projectFormData.project.goal_slug || '',
        projectGoalItems: Alpine.store('projectFormStore').projectFormData.project_form.project_goals || {},

        projectName: Alpine.store('projectFormStore').projectFormData.project.project_name || '',
        projectTagline: Alpine.store('projectFormStore').projectFormData.project.tagline || '',
        projectDescription: Alpine.store('projectFormStore').projectFormData.project.description || '',
        projectIndustry: Alpine.store('projectFormStore').projectFormData.project.industry || '',
        
        projectPlatform: Alpine.store('projectFormStore').projectFormData.project.platform || '',
        projectPlatformSlug: Alpine.store('projectFormStore').projectFormData.project.platform_slug || '',
        projectPlatformItems: Alpine.store('projectFormStore').projectFormData.project_form.project_platforms || {},

        selectOrganizationType(organizationType) {
            this.selectedOrganizationTypeDetails = {}; // Clear the selected feature details
            
            this.organizationType = organizationType.org_type;
            this.organizationTypeName = organizationType.name;

            Alpine.store('projectFormStore').projectFormData.organization.type = this.organizationType;

            this.selectedOrganizationTypeDetails = {
                title: organizationType.name,
                description: organizationType.description,
                ...organizationType,
            };
            
            this.$nextTick(() => {
                const select = document.getElementById("project_goal_selectable");

                if (select) {
                    NiceSelect.bind(select, { searchable: false, placeholder: 'Select an option' });
                }
            });
        },

        clearSelectedOrganizationTypeDetails() {
            this.selectedOrganizationTypeDetails = {};
            return
        },

         init() {
            // if organizationType is True and not null or empty 
            if (this.organizationType && this.organizationType !== '') {
                // Find the organization type item that matches the selected organization type
                const matchedOrganizationType = this.organizationTypeItems.find(item => item.org_type === this.organizationType);
                if (matchedOrganizationType) {
                    this.organizationTypeName = matchedOrganizationType.name;
                    this.selectedOrganizationTypeDetails = {
                        title: matchedOrganizationType.name,
                        description: matchedOrganizationType.description,
                        ...matchedOrganizationType,
                    };
                }
            } 
            // Find the project goal item that matches the selected project goal
            const matchedProjectGoal = this.projectGoalItems.find(item => item.challenge_type === this.projectGoalSlug);
            if (matchedProjectGoal) {
                this.projectGoalSlug = matchedProjectGoal.challenge_type; // Access property from object
                this.projectGoal = matchedProjectGoal.name; // Access property from object

                // Sync Alpine.store if not already synced
                Alpine.store('projectFormStore').projectFormData.project.goal = this.projectGoal;
                Alpine.store('projectFormStore').projectFormData.project.goal_slug = this.projectGoalSlug;
                this.$nextTick(() => {
                    const select = document.getElementById("project_goal_selectable");
                    if (select) {
                        select.value = this.projectGoalSlug;
                        NiceSelect.bind(select, { searchable: false });
                    }
                });
            }
         },

        selectProjectGoal(event) {
            const selectedValue = event.target.value;
            // Correctly find the object where item.challenge_type matches selectedValue
            const matchedGoal = this.projectGoalItems.find(item => item.challenge_type === selectedValue);

            if (!matchedGoal) { // Use matchedGoal here
                this.$dispatch('notify', {
                    variant: 'error',
                    title: `Project Goal Error`, // More specific title
                    message: `Invalid project goal selected.`
                });
                return;
            }

            this.projectGoalSlug = matchedGoal.challenge_type; // Access property from object
            this.projectGoal = matchedGoal.name; // Access property from object

            Alpine.store('projectFormStore').projectFormData.project.goal = this.projectGoal;
            Alpine.store('projectFormStore').projectFormData.project.goal_slug = this.projectGoalSlug;
        },
        
        isFieldEmpty(fieldName) {
            if (fieldName === 'project_goal') {
                return this.projectGoalSlug && this.projectGoalSlug !== '';
            }
            // Add checks for other fields as needed, e.g., projectName
            if (fieldName === 'organization_type') {
                return this.organizationType.length > 2; // Assuming project name needs min length
            }
            if (fieldName === 'project_description') {
                return this.projectDescription && this.projectDescription !== '';
            }
            // ... other fields
            return false; // Default if fieldName not handled
        },

        isFieldValid(fieldName) {
            // For a select field, "valid" usually means "not empty"
            return this.isFieldEmpty(fieldName);
        },

        updateFormData() {
            Alpine.store('projectFormStore').projectFormData.project.description = this.projectDescription;
            Alpine.store('projectFormStore').projectFormData.project.goal_slug = this.projectGoalSlug;
        },
    }));
});
