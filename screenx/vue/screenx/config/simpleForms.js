export default {
    components: {
        invite: import("../components/InviteForm"),
        activate: import("../components/UserActivationForm"),
        login: import("../components/LoginForm"),
        passwordReset: import("../components/PasswordResetForm"),
    },
    header: import("../components/SimpleFormHeader"),
    icon: require("../assets/img/screenx-icon.svg"),
}
