<template>
    <q-form @submit.prevent="submit()">
        <slot name="header"></slot>
        <div class="d-grid grid-gap-05">
            <input type="hidden" name="csrfmiddlewaretoken" :value="csrf()">
            <q-input v-model="name" stack-label type="text" name="username" label="User name"></q-input>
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
                    <template #append v-if="twofaMethod == 'email' && expirationProgress < 0.75">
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
                :error-message="error || ''"
                :error="error !== false"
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
                v-if="login_options.length == 0"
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
                    <q-item clickable v-close-popup @click="onLoginClick(loginItem)" v-for="loginItem in login_options">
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
    </q-form>
</template>

<script>
    import axios from "axios";
    import {ref, toRefs} from "vue";
    import {urls} from "@screenx/core/utils";
    const otpFormat = /^\d{6}$/;

    const defaultError = "Username or password is not correct";
    export default {
        emits: ["persistence"],
        props: {
            defaultRedirect: String,
            reset: {
                type: Boolean,
                default: true
            },
            login_options: {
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
            const error = ref(false);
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
                error.value = false;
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

            async function onLoginClick(loginItem) {
                let imp = require(`@screenx/${loginItem.function}`);
                const res = await imp.authenticate();
                if(res.status){
                    redirect();
                }
                else{
                    this.error = res.message || defaultError;
                }
            }

            return {
                otpField: ref(null), resetHref, onLoginClick, redirect,
                expiration, expirationTimer, expirationProgress,
                loginSuccess, name, pass, loading, error, otp, otpRequired, otpError,
                twofaMethod, twofaHint
            }
        },
        methods: {
            async otpUpdate(val){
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
                this.$emit("persistence", false);
                const m = res.twofa_method;
                if(m){
                    this.twofaMethod = m;
                }
                if(res.twofa_failed){
                    this.otpError = "One time password is not correct";
                }
                else if(res.twofa_expired){
                    this.otpError = "One time password expired";
                }
                else if(res.twofa_method){
                    this.$emit("persistence", true);
                    this.otpRequired = true;
                    if(res.twofa_method == "auth"){
                       this.twofaHint = "Enter one time password from your authenticator";
                    }
                    else{
                        this.twofaHint = "Enter one time password from email";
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
                    this.error = defaultError;
                }
            }
        },
        computed: {
            mask(){
                return this.twofaMethod == 'email' ? "###-###" : "### ###";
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
                        color: "sx-dark-green",
                        label: "Sign in",
                    }
                }
            },
            
        }

    }
</script>
