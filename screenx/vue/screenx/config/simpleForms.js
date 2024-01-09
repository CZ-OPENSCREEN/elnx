export default {
    components: {
        invite: import("@screenx/core/components/InviteForm"),
        activate: import("@screenx/core/components/UserActivationForm"),
        login: import("@screenx/core/components/LoginForm"),
        passwordReset: import("@screenx/core/components/PasswordResetForm"),
    },
    icon: require("@screenx/core/assets/img/screenx-icon.svg"),
}
