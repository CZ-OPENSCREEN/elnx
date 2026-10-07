import icon from "../assets/img/screenx-icon.svg";

export default {
    components: {
        invite: ()=>import("../components/InviteForm.vue"),
        activate: ()=>import("../components/UserActivationForm.vue"),
        login: ()=>import("../components/LoginForm.vue"),
        passwordReset: ()=>import("../components/PasswordResetForm.vue"),
    },
    header: ()=>import("../components/SimpleFormHeader.vue"),
    icon,
}
