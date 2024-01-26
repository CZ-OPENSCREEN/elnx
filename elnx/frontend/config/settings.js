import settings from "@screenx/core/config/settingsDefault";
settings.simpleForms.components.login = import("@screenx/elnx/LoginForm");
export default {
    ...settings,
    template: import("@screenx/elnx/ElnxTemplate")
}