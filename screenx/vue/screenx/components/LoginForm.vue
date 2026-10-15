<template>
    <q-form @submit.prevent="submit()">
        <slot name="header"></slot>
        <div class="d-grid grid-gap-05">
            <input type="hidden" name="csrfmiddlewaretoken" :value="csrf()">
            <q-input v-model="name" stack-label type="text" name="username" label="User name"
                     :error-message="userError" :error="userError != null" />
            <div v-if="otpRequired === true">
                <input type="hidden" name="otp" :value="otp">
                <q-linear-progress
                    v-if="expiration"
                    color="accent" :value="expirationProgress"
                />
                <q-input
                    v-model="otp"
                    :error-message="otpError"
                    :error="otpError !== null"
                    label="One time password"
                    :hint="twofaHint"
                    ref="otpField"
                    :mask="mask"
                    fill-mask
                    unmasked-value
                    @update:model-value="otpUpdate"
                >
                    <template #append v-if="['email', 'email_unlock'].includes(twofaMethod) && expirationProgress < 0.75">
                        <q-btn
                            label="Resend" color="primary" flat
                            @click="submit(true)"
                        />
                    </template>
                </q-input>

            </div>
            <q-input
                stack-label
                v-show="otpRequired === false"
                v-model="pass"
                :error-message="error"
                :error="error != null"
                type="password"
                name="password"
                label="Password"
            ></q-input>
        </div>
        <div class="d-grid grid-col-2 grid-gap-05 q-pt-md" style="border-top: dashed #d2d2d2 1px">
            <q-btn
                v-bind="loginButton"
                :loading="loading"
                class="fs-08"
                size="sm"
                v-if="loginOptions.length == 0"
            >
            </q-btn>
            <q-btn-dropdown
                v-bind="loginButton"
                split
                :loading="loading"
                @click="submit()"
                v-else
            >
                 <q-list>
                    <q-item clickable v-close-popup @click="onLoginClick(loginItem)" v-for="loginItem in loginOptions">
                      <q-item-section>
                        <q-item-label>{{ loginItem.label }}</q-item-label>
                      </q-item-section>
                    </q-item>
                  </q-list>
            </q-btn-dropdown>
            <q-btn
                color="primary"
                label="Forgot password"
                icon="fa fa-question-circle"
                v-if="reset"
                :href="resetHref"
                type="a"
                class="fs-08"
            />
        </div>
        <q-dialog persistent :model-value="weakPasswordDialog != null" @hide="weakPasswordDialog = null">
            <q-card class="bg-sx-light-gray" style="max-width: 400px">
                <q-card-section class="row items-center q-pb-none">
                    <q-icon name="fa fa-exclamation-triangle" color="warning" size="md" class="q-mr-sm"/>
                    <div class="text-h6 q-mb-xs">Leaked password</div>
                </q-card-section>

                <q-card-section>
                    <p class="q-mb-sm">
                        This password has been found
                        <strong>{{ weakPasswordDialog?.pwned }}</strong> time{{ weakPasswordDialog?.pwned === 1 ? '' : 's' }}
                        in data‑breach databases
                        (according to the data from
                        <a href="https://haveibeenpwned.com/Passwords" target="_blank" rel="noopener">Have I Been Pwned</a>)
                    </p>
                    <p class="q-mb-sm">
                        This probably means you used this password on another web service, that service got hacked and your password leaked.
                        To avoid this in the future, it is recommended to use a unique password for each service,
                        using a password manager like Bitwarden, Keepass or any other.
                        We can also recommend to setup authentication using Passkeys (see "Webauthn devices" in {{SITE_TITLE}} settings).
                    </p>
                    <p class="q-mb-xs">
                        1. Change the password on any other service where you may have reused it.
                    </p>
                    <p class="q-mb-sm">
                        2. Reset your {{SITE_TITLE}} password using the button below.
                    </p>
                </q-card-section>

                <q-card-actions align="right">
                    <q-btn label="Reset password" color="primary" :href="resetHref" type="a" />
                    <q-btn label="Close" color="negative" @click="weakPasswordDialog = null" />
                </q-card-actions>
            </q-card>
        </q-dialog>
    </q-form>
</template>

<script>
    import axios from "axios";
    import {ref, toRefs} from "vue";
    import {urls, processGlobImport} from "../utils.js";
    import { Notify } from 'quasar'

    const loginMethods = processGlobImport(
        /\/packages\/(\w+)\/config\/loginMethods.js/,
        import.meta.glob("/packages/*/config/loginMethods.js")
    )

    export default {
        emits: ["persistence"],
        props: {
            defaultRedirect: String,
            reset: {
                type: Boolean,
                default: true
            },
            loginOptions: {
                type: Object,
                default: []
            }
        },
        setup(props){
            const {reset, defaultRedirect} = toRefs(props);
            const resetHref = ref("");
            const name = ref("");
            const pass = ref("");
            const loading = ref(false);
            const error = ref(null);
            const userError = ref(null);
            const weakPasswordDialog = ref(null);
            const otp = ref("");
            const otpRequired = ref(false);
            const otpError = ref(null);
            const twofaMethod = ref(null);
            const twofaHint = ref("");
            const expiration = ref(null);
            const expirationProgress = ref(null);
            const expirationTimer = ref(null);
            const loginSuccess= ref(false);
            if(reset.value){
                urls("reset-password").then(u=>{
                    resetHref.value = u;
                });
            }

            function redirect() {
                loginSuccess.value = true;
                error.value = null;
                userError.value = null;
                weakPasswordDialog.value = null;
                otpError.value = null;
                setTimeout(()=>{
                    if(window.location.search.startsWith("?next=")){
                        const location = `${decodeURIComponent(window.location.search.substr(6))}${window.location.hash}`
                        const absoluteUrl = new URL(location, window.location.href)
                        if (absoluteUrl.origin == window.location.origin){
                            // check the link is internal (basic phishing protection)
                            window.location.href = absoluteUrl.href
                            return
                        }
                    }
                    if(defaultRedirect.value){
                        window.location = defaultRedirect.value;
                    }
                    else{
                        window.location.reload();
                    }
                }, 500);
            }

            function applyErrorResponse(res) {
                userError.value = null
                error.value = null
                weakPasswordDialog.value = null
                if (res.message) {
                    error.value = res.message
                } else if (res.user_deactivated) {
                    userError.value = "User is deactivated"
                } else if (res.user_exists === false) {
                    userError.value = "This user does not exist"
                } else if (res.pwned) {
                    error.value = "Password is too weak. Reset the password, please."
                    weakPasswordDialog.value = {
                        pwned: res.pwned
                    }
                } else {
                    error.value = res.user_exists ? "Password is not correct"
                                                  : "Username or password is not correct"
                }
            }

            async function onLoginClick(loginItem) {
                const imp = (await loginMethods[loginItem.module]()).default[loginItem.method];
                const res = await imp();
                if(res.status){
                    redirect();
                }
                else{
                    applyErrorResponse(res);
                }
            }

            return {
                otpField: ref(null), resetHref, onLoginClick, redirect,
                expiration, expirationTimer, expirationProgress,
                loginSuccess, name, pass, loading, error, userError, weakPasswordDialog,
                applyErrorResponse,
                otp, otpRequired, otpError, twofaMethod, twofaHint,
                SITE_TITLE: window.SITE_TITLE
            }
        },
        methods: {
            async otpUpdate(val){
                const otpFormat = this.twofaMethod == 'email_unlock' ? /^.{16}$/ : /^\d{6}$/;
                if(val.match(otpFormat)){
                    await this.$nextTick();
                    this.submit();
                }
            },
            csrf(){
                return this.$q.cookies.get("csrftoken");
            },
            async submit(resendOtp=false){
                if(this.loading || this.loginSuccess){
                    return;
                }
                try {
                    const fd = new FormData(this.$el);
                    if(resendOtp){
                        fd.delete("otp");
                    }
                    this.loading = true;
                    this.$emit("persistence", true);
                    const res = (await axios({
                        url: await urls("login"),
                        method: "post",
                        data: fd,
                    })).data;
                    this.loading = false;
                    this.otpError = null;
                    this.twofaHint = null;
                    this.expirationProgress = null;
                    clearInterval(this.expirationTimer);
                    this.$emit("persistence", false);
                    const method = res.twofa_method;
                    if(method){
                        this.twofaMethod = method;
                    }
                    if(res.twofa_locked === false) {
                        Notify.create({message: "You have successfuly unlocked your account." +
                                                  (method ? " Now please enter the one-time password from your authenticator app." : ""),
                                       type: "positive"})
                    }
                    if(res.twofa_failed){
                        this.otpError = "One-time password is not correct";
                    }
                    else if(res.twofa_expired){
                        this.otpError = "One-time password expired";
                    }
                    else if(method){
                        this.$emit("persistence", true);
                        this.otpRequired = true;
                        // clear OTP code: either it's the first request, or we got into the email unlock flow
                        this.otp = "";
                        if(res.twofa_method == "auth"){
                           this.twofaHint = "Enter one-time password from your authenticator";
                        }
                        else{
                            if(method == "email_unlock"){
                                Notify.create({message: "You have entered an invalid one-time password too many times." +
                                                          " We have sent you a longer verification password to your email.",
                                               type: "warning"})
                            }
                            this.twofaHint = "Enter one-time password from email";
                            this.expiration = [new Date(), new Date(res.twofa_expires)];
                            this.expirationProgress = 1;
                            this.expirationTimer = setInterval(()=>{
                                const [s, e] = this.expiration;
                                let val = (e - new Date())/(e - s)
                                if(val <= 0){
                                    val = 0
                                    clearInterval(this.expirationTimer);
                                    this.expirationTimer = null;
                                    // this.expiration = null;
                                    // this.expirationProgress = null;
                                }
                                else{
                                    this.expirationProgress = val;
                                }
                            }, 1000);
                        }
                        await this.$nextTick();
                        this.otpField.focus();
                        // console.log(this.otpField.$el);
                        this.otpField.$el.getElementsByClassName('q-field__native')[0].setSelectionRange(0, 0);
                    }
                    else if(res.status){
                        this.redirect();
                    }
                    else{
                        this.applyErrorResponse(res)
                    }
                } catch(e){
                    this.loading = false;
                    console.log("login error:", e)
                    Notify.create({message: `Login failed ${e}`,
                                   type: "negative"})
                    this.applyErrorResponse({message: `Login failed ${e}`})
                }
            }
        },
        computed: {
            mask(){
                return this.twofaMethod == 'email' ? "###-###" :
                       this.twofaMethod == 'email_unlock' ? 'xxxx-xxxx-xxxx-xxxx' :
                       this.twofaMethod == 'auth' ? "### ###" :
                       null;
            },
            loginButton(){
                if(this.loginSuccess){
                    return {
                        icon: "fa fa-check",
                        type: "button",
                        color: "positive",
                        label: "Success",
                    }
                }
                else{
                    return {
                        icon: "fa fa-sign-in",
                        type: "submit",
                        color: "accent",
                        label: "Sign in",
                    }
                }
            },

        }

    }
</script>
