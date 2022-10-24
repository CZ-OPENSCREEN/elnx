<template>
    <q-form @submit.prevent="submit()">
        <q-card>
            <q-card-section>
                <strong>Login</strong>
            </q-card-section>
            <q-card-section>
                <input type="hidden" name="csrfmiddlewaretoken" :value="csrf()">
                <q-input v-model="name" type="text" name="username" label="User name"></q-input>
                <div v-show="otpRequired === true">
                    <q-linear-progress
                        v-if="expiration"
                        color="accent" :value="expirationProgress"
                    />
                    <q-input
                        v-model="otp"
                        :error-message="otpError"
                        :error="otpError !== null"
                        name="otp"
                        label="One time password"
                        :hint="twofaHint"
                        ref="otpField"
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
                    v-show="otpRequired === false"
                    v-model="pass"
                    error-message="Username or password is not correct"
                    :error="error === true"
                    type="password"
                    name="password"
                    label="Password"
                ></q-input>
            </q-card-section>
            <q-card-actions>
                <q-btn
                    v-bind="loginButton"
                    :loading="loading"
                >
                </q-btn>
            </q-card-actions>
        </q-card>
    </q-form>
</template>

<script>
    import axios from "axios";
    import {ref} from "vue";

    import {urls} from "/src/screenx/utils";

    export default {
        emits: ["persistence"],
        data(){
            return {
                name: "",
                pass: "",
                loading: false,
                error: null,
                otp: "",
                otpRequired: false,
                otpError: null,
                twofaMethod: null,
                twofaHint: "",
                expiration: null,
                expirationProgress: null,
                expiationTimer: null,
            }
        },
        setup(){
            return {
                otpField: ref(null),
            }
        },
        methods: {
            csrf(){
                return this.$q.cookies.get("csrftoken");
            },
            async submit(resendOtp=false){
                const fd = new FormData(this.$el); 
                if(resendOtp){
                    fd.delete("otp");
                }
                this.loading = true;
                const res = (await axios({
                    url: await urls("login"),
                    method: "post",
                    data: fd,
                })).data;
                this.loading = false;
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
                       this.twofaHint = "Enter one time password from you authenticator";
                    }
                    else{
                        this.twofaHint = "Enter one time password from your email";
                        this.expiration = [new Date(), new Date(res.twofa_expires)];
                        this.expirationProgress = 1;
                        this.expiationTimer = setInterval(()=>{
                            const [s, e] = this.expiration;
                            let val = (e - new Date())/(e - s)
                            if(val <= 0){
                                val = 0
                                clearInterval(this.expiationTimer);
                                this.expiationTimer = null;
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
                }
                else if(res.status){
                    this.error = false;
                    setTimeout(()=>{
                        if(window.location.search.startsWith("?next=")){
                            window.location = window.location.search.substr(6) + window.location.hash;
                        }
                        else{
                            window.location.reload();
                        }
                    }, 500);
                }
                else{
                    this.error = true;
                }
            }
        },
        computed: {
            loginButton(){
                if(this.error === false){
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
                        color: "primary",
                        label: "Sign in",
                    }
                }
            },
            
        }

    }
</script>